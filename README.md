# TopLatino

Cancionero de Top Latino para tablet Android, con desplazamiento automático de la letra.

## Qué hace
- **95 canciones** del cancionero general, con colores por tipo de línea:
  voz (blanco), **coro** (rojo), **pregón** (azul), **2ª voz** (rosa), **música/puentes** (verde) y subtítulos de los mix (dorado).
- **Velocidad fija:** la letra baja sola a la velocidad que guardes para cada canción, con espera para la intro.
- **Calibrar:** tocas MARCAR al empezar cada línea y la app guarda los tiempos reales, con las pausas y los puentes.
  Después la letra sigue esos tiempos, y el tempo se ajusta en vivo con − / +.
- **Sincronizar en vivo:** si la orquesta se adelanta o se atrasa, toca la línea que estás cantando y la letra se ajusta.
- **Editar tiempos** línea por línea (±0.1 s, ±0.5 s, mover todo, recalibrar desde una línea).
- **Editor de letra:** agrega canciones nuevas y marca coros, pregones, etc. con botones.
- **Repertorios:** arma la lista de cada presentación y pasa de una canción a la siguiente.
- **Modo ensayo:** vincula el MP3 de la grabación y la letra sigue el audio, como karaoke.
- **Seguir Spotify:** la app reconoce la canción que suena en Spotify (u otro reproductor), la abre sola y la letra sigue la posición de Spotify. También se puede calibrar con Spotify. Necesita el permiso de *acceso a notificaciones*.
- **Respaldo entre cantantes:** cada cantante guarda solo sus canciones; al restaurar se combinan sin borrar tus calibraciones (eliges de qué cantantes traer y qué hacer si ambos calibraron la misma canción).

## Marcado de la letra
```
Línea normal (voz principal)
C: línea de coro
P: ¡pregón!
V2: segunda voz
M: PUENTE MUSICAL
## Nombre de la parte (en los mix)
Amo su inocencia {C:(17 años)}
```

## Compilar
Al hacer `push` a `main`, GitHub Actions compila el APK (pestaña **Actions** → la ejecución → **TopLatino-apk**).

## Actualizar el cancionero
Si corriges las letras (en Word o PDF):
```
pip install pymupdf python-docx
python herramientas/actualizar_cancionero.py CANCIONERO.docx
```
Conserva los identificadores de las canciones. Al instalar la nueva versión, la app corrige las letras
que no editaste a mano y conserva la calibración de las líneas que siguen igual (también las que se
unieron o se corrigieron). Las canciones que editaste en la tablet no se tocan.

## Firma (para que las actualizaciones se instalen encima)
El APK se firma siempre con la misma llave, guardada como secreto en GitHub
(Settings → Secrets and variables → Actions):
- `TOPLATINO_KEYSTORE`: el archivo `toplatino.keystore` en base64
- `TOPLATINO_KEY_PASSWORD`: la clave de la llave

Guarda una copia de `toplatino.keystore` y su clave en un lugar seguro: si se pierde, la siguiente
versión ya no se podrá instalar encima (habría que desinstalar y perder los datos de la tablet).
