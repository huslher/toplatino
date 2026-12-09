"""Actualiza app/src/main/assets/canciones.js con un cancionero nuevo (PDF o Word)
conservando los identificadores de las canciones y anotando la versión anterior de
cada letra, para que la app actualice las letras sin perder las calibraciones.

Uso: python3 herramientas/actualizar_cancionero.py CANCIONERO.docx|pdf
"""
import json, re, sys, difflib, os

sys.path.insert(0, os.path.dirname(__file__))
from extraer import to_seed

DEST = os.path.join(os.path.dirname(__file__), "..", "app", "src", "main", "assets", "canciones.js")


def hash_text(t):
    """Mismo cálculo que hashText() en index.html (unidades UTF-16)."""
    h = 5381
    b = t.encode("utf-16-le")
    for i in range(0, len(b), 2):
        c = b[i] | (b[i + 1] << 8)
        h = ((h * 33) ^ c) & 0xFFFFFFFF
    return format(h, "x")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.loads(f.read().split("=", 1)[1].strip().rstrip(";"))


def main(src):
    if src.lower().endswith(".docx"):
        from extraer_docx import extract_docx
        data = extract_docx(src)
    else:
        from extraer import extract
        data = extract(src)
    new = to_seed(data)
    old = {s["id"]: s for s in load(DEST)} if os.path.exists(DEST) else {}

    # títulos repetidos: asignar el id viejo a la versión más parecida
    groups = {}
    for s in new:
        base = re.sub(r"-\d+$", "", s["id"])
        groups.setdefault(base, []).append(s)
    for base, items in groups.items():
        if len(items) < 2:
            continue
        ids = [s["id"] for s in items]
        olds = [old[i] for i in ids if i in old]
        if not olds:
            continue
        free = list(items)
        for o in olds:
            best = max(free, key=lambda s: difflib.SequenceMatcher(None, o["text"], s["text"]).ratio())
            best["_id"] = o["id"]
            free.remove(best)
        rest = [i for i in ids if i not in {s["_id"] for s in items if "_id" in s}]
        for s in free:
            s["_id"] = rest.pop(0)
        for s in items:
            s["id"] = s.pop("_id")

    cambiadas = nuevas = 0
    for s in new:
        o = old.get(s["id"])
        if not o:
            nuevas += 1
            continue
        prev = list(o.get("prev", []))
        if o["text"] != s["text"]:
            cambiadas += 1
            h = hash_text(o["text"])
            if h not in prev:
                prev.append(h)
        if prev:
            s["prev"] = prev
    new.sort(key=lambda s: s["id"])
    with open(DEST, "w", encoding="utf-8") as f:
        f.write("window.SEED_SONGS = " + json.dumps(new, ensure_ascii=False) + ";\n")
    print(f"{len(new)} canciones · {cambiadas} letras corregidas · {nuevas} nuevas")


if __name__ == "__main__":
    main(sys.argv[1])
