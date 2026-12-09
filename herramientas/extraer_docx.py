"""Extrae el cancionero en Word (.docx) al mismo formato que extraer.py.
Uso: python3 extraer_docx.py CANCIONERO.docx app/src/main/assets/canciones.js
"""
import json, re, sys
import docx
from extraer import role_of, to_markup, split_title, to_seed


def run_color(r):
    try:
        if r.font.color is not None and r.font.color.type is not None and r.font.color.rgb is not None:
            return int(str(r.font.color.rgb), 16)
    except Exception:
        pass
    return 0x000000


def extract_docx(path):
    d = docx.Document(path)
    songs, cur = [], None

    def add_blank():
        if cur and cur["lines"] and cur["lines"][-1] != "":
            cur["lines"].append("")

    for p in d.paragraphs:
        style = p.style.name if p.style is not None else ""
        text = p.text.strip()
        if style == "Heading 1":
            if not text:
                add_blank()
                continue
            if text.upper().startswith("ÍNDICE"):
                cur = None
                continue
            title, singer = split_title(re.sub(r"\s+", " ", text))
            cur = {"title": title, "singer": singer, "lines": []}
            songs.append(cur)
            continue
        if cur is None:
            continue
        if style == "Heading 2":
            if text:
                add_blank()
                cur["lines"].append("## " + re.sub(r"\s+", " ", text))
            continue
        runs = [r for r in p.runs if r.text]
        if not text:
            add_blank()
            continue
        # subtítulo escrito como párrafo normal en azul de título y negrita
        visible = [r for r in runs if r.text.strip()]
        if visible and all(run_color(r) in (0x0000FF, 0x1155CC) and r.bold for r in visible):
            add_blank()
            cur["lines"].append("## " + text)
            continue
        # un párrafo puede tener saltos de línea internos (Shift+Enter): cada uno es un renglón
        renglones = [[]]
        for r in runs:
            partes = r.text.replace("\r", "\n").replace("\v", "\n").split("\n")
            for k, t in enumerate(partes):
                if k > 0:
                    renglones.append([])
                if t:
                    renglones[-1].append((role_of(run_color(r), t), t))
        for segs in renglones:
            ml = to_markup(segs) if segs else None
            if ml:
                cur["lines"].append(ml)
            elif len(renglones) > 1:
                add_blank()
    out = []
    for s in songs:
        while s["lines"] and s["lines"][0] == "":
            s["lines"].pop(0)
        while s["lines"] and s["lines"][-1] == "":
            s["lines"].pop()
        if not s["lines"]:
            continue
        out.append({"title": s["title"], "singer": s["singer"], "text": "\n".join(s["lines"])})
    return out


if __name__ == "__main__":
    data = extract_docx(sys.argv[1])
    dest = sys.argv[2] if len(sys.argv) > 2 else "app/src/main/assets/canciones.js"
    with open(dest, "w", encoding="utf-8") as f:
        if dest.endswith(".js"):
            f.write("window.SEED_SONGS = " + json.dumps(to_seed(data), ensure_ascii=False) + ";\n")
        else:
            json.dump(data, f, ensure_ascii=False, indent=1)
    print(len(data), "canciones ->", dest)
