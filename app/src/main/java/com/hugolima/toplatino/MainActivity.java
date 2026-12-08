package com.hugolima.toplatino;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.database.Cursor;
import android.net.Uri;
import android.os.Bundle;
import android.provider.OpenableColumns;
import android.view.View;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;

/**
 * TopLatino: contenedor nativo del cancionero.
 * - Muestra la app (assets/index.html) y mantiene la pantalla encendida.
 * - Guarda los datos (canciones, tiempos, repertorios) en un archivo interno.
 * - Permite vincular grabaciones (MP3) para ensayar y hacer respaldos.
 */
public class MainActivity extends Activity {

    private static final int REQ_AUDIO = 1;
    private static final int REQ_EXPORT = 2;
    private static final int REQ_IMPORT = 3;

    private WebView web;
    private String pendingAudioId = null;
    private String pendingExport = null;
    private boolean immersive = false;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);

        web = new WebView(this);
        web.setBackgroundColor(0xFF0D0D12);
        setContentView(web);

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(true);                   // para reproducir las grabaciones guardadas
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setTextZoom(100);                           // ignora el tamaño de letra del sistema
        web.setWebViewClient(new WebViewClient());
        web.addJavascriptInterface(new Bridge(), "Android");
        web.loadUrl("file:///android_asset/index.html");
    }

    // ---------- pantalla completa solo en el visor de letras ----------
    @SuppressWarnings("deprecation")
    private void applySystemBars() {
        View d = getWindow().getDecorView();
        if (immersive) {
            d.setSystemUiVisibility(View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
                    | View.SYSTEM_UI_FLAG_FULLSCREEN
                    | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION);
        } else {
            d.setSystemUiVisibility(View.SYSTEM_UI_FLAG_VISIBLE);
        }
    }

    @Override
    public void onWindowFocusChanged(boolean hasFocus) {
        super.onWindowFocusChanged(hasFocus);
        if (hasFocus) applySystemBars();
    }

    @Override
    protected void onResume() {
        super.onResume();
        web.onResume();
    }

    @Override
    protected void onPause() {
        web.evaluateJavascript("window.onAppPause && window.onAppPause()", null);
        web.onPause();
        super.onPause();
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        web.evaluateJavascript("window.handleBack ? window.handleBack() : false", value -> {
            if (!"true".equals(value)) finish();
        });
    }

    @Override
    protected void onDestroy() {
        if (web != null) web.destroy();
        super.onDestroy();
    }

    // ---------- utilidades ----------
    private File dataFile() { return new File(getFilesDir(), "toplatino.json"); }

    private File audioDir() {
        File d = new File(getFilesDir(), "audio");
        if (!d.exists()) d.mkdirs();
        return d;
    }

    private static String safe(String id) {
        return id == null ? "x" : id.replaceAll("[^A-Za-z0-9_-]", "_");
    }

    private void js(String code) {
        runOnUiThread(() -> web.evaluateJavascript(code, null));
    }

    private void message(String text) {
        js("window.onNativeMessage && window.onNativeMessage(" + JSONObject.quote(text) + ")");
    }

    private String displayName(Uri uri) {
        String name = null;
        try (Cursor c = getContentResolver().query(uri, null, null, null, null)) {
            if (c != null && c.moveToFirst()) {
                int i = c.getColumnIndex(OpenableColumns.DISPLAY_NAME);
                if (i >= 0) name = c.getString(i);
            }
        } catch (Exception ignored) { }
        return name != null ? name : "grabacion";
    }

    private static byte[] readAll(InputStream in) throws Exception {
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        byte[] buf = new byte[65536];
        int n;
        while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
        return out.toByteArray();
    }

    // ---------- resultados de los selectores de archivos ----------
    @Override
    @SuppressWarnings("deprecation")
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (resultCode != RESULT_OK || data == null || data.getData() == null) return;
        final Uri uri = data.getData();

        if (requestCode == REQ_AUDIO) {
            final String id = pendingAudioId;
            new Thread(() -> copyAudio(id, uri)).start();
        } else if (requestCode == REQ_EXPORT) {
            final String content = pendingExport;
            pendingExport = null;
            new Thread(() -> {
                try (OutputStream out = getContentResolver().openOutputStream(uri, "wt")) {
                    out.write(content.getBytes(StandardCharsets.UTF_8));
                    message("💾 Respaldo guardado");
                } catch (Exception e) {
                    message("No se pudo guardar el respaldo: " + e.getMessage());
                }
            }).start();
        } else if (requestCode == REQ_IMPORT) {
            new Thread(() -> {
                try (InputStream in = getContentResolver().openInputStream(uri)) {
                    String text = new String(readAll(in), StandardCharsets.UTF_8);
                    js("window.onImportData(" + JSONObject.quote(text) + ")");
                } catch (Exception e) {
                    message("No se pudo leer el respaldo: " + e.getMessage());
                }
            }).start();
        }
    }

    private void copyAudio(String id, Uri uri) {
        try {
            String name = displayName(uri);
            String ext = "mp3";
            int dot = name.lastIndexOf('.');
            if (dot >= 0 && dot < name.length() - 1) ext = name.substring(dot + 1).toLowerCase().replaceAll("[^a-z0-9]", "");
            String base = safe(id);
            File[] old = audioDir().listFiles();
            if (old != null) for (File f : old) if (f.getName().startsWith(base + ".")) f.delete();
            File dest = new File(audioDir(), base + "." + ext);
            try (InputStream in = getContentResolver().openInputStream(uri);
                 OutputStream out = new FileOutputStream(dest)) {
                byte[] buf = new byte[65536];
                int n;
                while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
            }
            String url = Uri.fromFile(dest).toString();
            js("window.onAudioPicked(" + JSONObject.quote(id) + "," + JSONObject.quote(url) + "," + JSONObject.quote(name) + ")");
        } catch (Exception e) {
            js("window.onAudioError && window.onAudioError(" + JSONObject.quote(String.valueOf(e.getMessage())) + ")");
        }
    }

    /** Funciones nativas disponibles para la app como window.Android */
    class Bridge {
        private final Object lock = new Object();

        @JavascriptInterface
        public String loadData() {
            synchronized (lock) {
                File f = dataFile();
                if (!f.exists()) return null;
                try (InputStream in = new FileInputStream(f)) {
                    return new String(readAll(in), StandardCharsets.UTF_8);
                } catch (Exception e) {
                    return null;
                }
            }
        }

        @JavascriptInterface
        public void saveData(String json) {
            synchronized (lock) {
                File tmp = new File(getFilesDir(), "toplatino.tmp");
                try (OutputStream out = new FileOutputStream(tmp)) {
                    out.write(json.getBytes(StandardCharsets.UTF_8));
                } catch (Exception e) {
                    message("No se pudo guardar: " + e.getMessage());
                    return;
                }
                File dest = dataFile();
                if (!tmp.renameTo(dest)) {
                    dest.delete();
                    tmp.renameTo(dest);
                }
            }
        }

        @JavascriptInterface
        public void pickAudio(String id) {
            runOnUiThread(() -> {
                pendingAudioId = id;
                Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
                i.addCategory(Intent.CATEGORY_OPENABLE);
                i.setType("audio/*");
                try {
                    startActivityForResult(i, REQ_AUDIO);
                } catch (Exception e) {
                    message("No hay una app para elegir archivos de audio");
                }
            });
        }

        @JavascriptInterface
        public void deleteAudio(String id) {
            String base = safe(id);
            File[] files = audioDir().listFiles();
            if (files != null) for (File f : files) if (f.getName().startsWith(base + ".")) f.delete();
        }

        @JavascriptInterface
        public void exportData(String json, String fileName) {
            runOnUiThread(() -> {
                pendingExport = json;
                Intent i = new Intent(Intent.ACTION_CREATE_DOCUMENT);
                i.addCategory(Intent.CATEGORY_OPENABLE);
                i.setType("application/json");
                i.putExtra(Intent.EXTRA_TITLE, fileName);
                try {
                    startActivityForResult(i, REQ_EXPORT);
                } catch (Exception e) {
                    message("No se pudo abrir el selector de archivos");
                }
            });
        }

        @JavascriptInterface
        public void importData() {
            runOnUiThread(() -> {
                Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
                i.addCategory(Intent.CATEGORY_OPENABLE);
                i.setType("*/*");
                try {
                    startActivityForResult(i, REQ_IMPORT);
                } catch (Exception e) {
                    message("No se pudo abrir el selector de archivos");
                }
            });
        }

        @JavascriptInterface
        public void setImmersive(boolean on) {
            runOnUiThread(() -> {
                immersive = on;
                applySystemBars();
            });
        }
    }
}
