"""Extrae el cancionero PDF a JSON con marcado de roles por color.

Marcado (una línea por renglón):
  sin prefijo  -> voz principal
  C: ...       -> coro
  P: ...       -> pregón / grito / dicho
  M: ...       -> música (puente, solo, instrumental)
  V2: ...      -> segunda voz (dueto)
  ## ...       -> subtítulo (parte de un mix)
  inline {C:texto} {P:texto} {M:texto} {V2:texto} {V:texto}
Uso: python3 extraer.py cancionero.pdf salida.json
"""
import json, re, sys, unicodedata
import pymupdf

MUSIC_RE = re.compile(r"[♫♬♪♩]|PUENTE MUSICAL|\bSOLO DE\b|INSTRUMENTAL|INTERMEDIO|COMPASES|PALMADAS", re.I)
SINGERS = {"julio", "frank", "hugo", "francisco", "valeria"}


def norm(s):
    s = unicodedata.normalize("NFD", s.upper())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^A-Z0-9]+", " ", s).strip()


def role_of(color, text):
    if color == 0xFFFFFF:
        return "X"  # texto oculto (omitir)
    r, g, b = (color >> 16) & 255, (color >> 8) & 255, color & 255
    if max(r, g, b) < 0x70:
        return "V"
    if color == 0x0B5394:
        return "V"
    if r > 0xC0 and g < 0x60 and b < 0x60:
        return "C"
    if color in (0xEA9999, 0xDD7E6B):
        return "V2"
    if g > r and g > b and g > 0x60 and b < 0x60:
        return "M"
    if b > r:
        return "P"
    return "V"


def parse_index(doc):
    entries = []
    for pn in range(4):
        for b in doc[pn].get_text("dict")["blocks"]:
            for l in b.get("lines", []):
                t = "".join(s["text"] for s in l["spans"])
                m = re.match(r"\s*(.+?)\s*\.{2,}\s*(\d+)\s*$", t)
                if not m or m.group(1).upper().startswith("ÍNDICE"):
                    continue
                bold = any(s["flags"] & 16 for s in l["spans"] if s["text"].strip())
                entries.append({"title": m.group(1).strip(), "page": int(m.group(2)), "sub": not bold})
    songs = []
    for e in entries:
        if e["sub"] and songs:
            songs[-1]["parts"].append(e["title"])
        else:
            songs.append({"title": e["title"], "page": e["page"], "parts": []})
    return songs


def split_title(t):
    m = re.match(r"^(.*?)\s*\(([^)]+)\)\s*$", t)
    if m and m.group(2).strip().lower() in SINGERS:
        return m.group(1).strip(), m.group(2).strip().capitalize()
    return t.strip(), ""


def page_lines(page):
    out = []
    for b in page.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            spans = [s for s in l["spans"] if s["text"]]
            if not "".join(s["text"] for s in spans).strip():
                continue
            out.append({"y0": l["bbox"][1], "y1": l["bbox"][3], "x0": l["bbox"][0], "spans": spans})
    out.sort(key=lambda r: (round(r["y0"]), r["x0"]))
    # unir renglones en la misma altura
    merged = []
    for r in out:
        if merged and abs(merged[-1]["y0"] - r["y0"]) < 3:
            merged[-1]["spans"] += r["spans"]
            merged[-1]["y1"] = max(merged[-1]["y1"], r["y1"])
        else:
            merged.append(r)
    return merged


def to_markup(segs):
    """segs: lista de (rol, texto). Devuelve una línea de marcado."""
    # fusionar contiguos
    m = []
    for r, t in segs:
        if r == "X":
            continue
        if m and m[-1][0] == r:
            m[-1][1] += t
        else:
            m.append([r, t])
    # espacios en blanco toman el rol del vecino
    m = [x for x in m if x[1] != ""]
    if not m:
        return None
    text = "".join(t for _, t in m)
    if not text.strip():
        return None
    roles = {r for r, t in m if t.strip()}
    if MUSIC_RE.search(text) and len(text.strip()) < 40:
        return "M: " + re.sub(r"\s+", " ", text).strip()
    if len(roles) == 1:
        r = roles.pop()
        body = re.sub(r"\s+", " ", text).strip()
        return body if r == "V" else f"{r}: {body}"
    # línea mixta: rol base = el de más texto
    tot = {}
    for r, t in m:
        tot[r] = tot.get(r, 0) + len(t.strip())
    base = max(tot, key=tot.get)
    parts = []
    for r, t in m:
        if r == base or not t.strip():
            parts.append(t)
        else:
            lead = t[: len(t) - len(t.lstrip())]
            trail = t[len(t.rstrip()):]
            parts.append(f"{lead}{{{r}:{t.strip()}}}{trail}")
    body = re.sub(r"\s+", " ", "".join(parts)).strip()
    return body if base == "V" else f"{base}: {body}"


def extract(path):
    doc = pymupdf.open(path)
    songs = parse_index(doc)
    total = len(doc)
    result = []
    for i, s in enumerate(songs):
        start = s["page"]
        end = songs[i + 1]["page"] - 1 if i + 1 < len(songs) else total
        if end < start:
            end = start
        part_norms = {norm(p): p for p in s["parts"]}
        lines = []
        title_seen = False
        for pn in range(start - 1, end):
            prev_y1 = None
            for r in page_lines(doc[pn]):
                spans = r["spans"]
                text = "".join(x["text"] for x in spans).strip()
                n = norm(text)
                is_blue_title = any(x["color"] in (0x0000FF, 0x1155CC) for x in spans if x["text"].strip())
                bold = any(x["flags"] & 16 for x in spans if x["text"].strip())
                # título principal
                if not title_seen and is_blue_title and (bold or n == norm(s["title"])):
                    title_seen = True
                    prev_y1 = r["y1"]
                    continue
                # subtítulo de mix
                if is_blue_title and (n in part_norms or bold):
                    if lines and lines[-1] != "":
                        lines.append("")
                    lines.append("## " + text)
                    prev_y1 = r["y1"]
                    continue
                h = r["y1"] - r["y0"]
                if prev_y1 is not None and r["y0"] - prev_y1 > 0.6 * h and lines and lines[-1] != "":
                    lines.append("")
                segs = [(role_of(x["color"], x["text"]), x["text"]) for x in spans]
                ml = to_markup(segs)
                if ml:
                    lines.append(ml)
                prev_y1 = r["y1"]
        while lines and lines[-1] == "":
            lines.pop()
        title, singer = split_title(s["title"])
        result.append({"title": title, "singer": singer, "text": "\n".join(lines), "parts": s["parts"]})
    return result


def to_seed(data):
    seen, out = set(), []
    for s in data:
        base = unicodedata.normalize("NFD", s["title"]).encode("ascii", "ignore").decode().lower()
        base = re.sub(r"[^a-z0-9]+", "-", base).strip("-")
        sid, n = base, 2
        while sid in seen:
            sid, n = f"{base}-{n}", n + 1
        seen.add(sid)
        out.append({"id": "s-" + sid, "title": s["title"], "singer": s["singer"], "text": s["text"]})
    return out


if __name__ == "__main__":
    data = extract(sys.argv[1])
    dest = sys.argv[2] if len(sys.argv) > 2 else "app/src/main/assets/canciones.js"
    with open(dest, "w", encoding="utf-8") as f:
        if dest.endswith(".js"):
            # Las canciones nuevas se agregan en la app; las ya existentes no se sobrescriben.
            f.write("window.SEED_SONGS = " + json.dumps(to_seed(data), ensure_ascii=False) + ";\n")
        else:
            json.dump(data, f, ensure_ascii=False, indent=1)
    print(len(data), "canciones ->", dest)
