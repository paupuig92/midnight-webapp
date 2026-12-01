#!/usr/bin/env python3
"""Moodboard (01-12-2026): prepara les imatges de referència d'un festival per a l'app «Moodboard» (pestanya Apps).

    python3 mood.py <festival-id> <imatge> [<imatge>…]     (o una carpeta: agafa totes les imatges de dins)

Per a cada imatge fa dues còpies lleugeres a festivals/<id>/img/mood/ (el que es publica):
  <nom>.webp    la gran (com a molt 1600 px pel costat llarg) → visor a pantalla completa
  <nom>.t.webp  la miniatura (480 px)                         → graella (la que es baixa en obrir l'app)
i escriu les línies per enganxar a FEST.mood (bloc del festival a index.html / festivals/<id>/festival.js).
Els originals NO es copien al repositori (és públic): deixa'ls on eren.
Cal Pillow (pip install pillow).
"""
import re, sys, unicodedata
from pathlib import Path
from PIL import Image, ImageOps

BIG, THUMB = 1600, 480
EXT = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".tif", ".tiff", ".bmp", ".gif"}

def slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:40] or "img"

def save(im, side, path, q):
    im = im.copy(); im.thumbnail((side, side), Image.LANCZOS)
    im.save(path, "WEBP", quality=q, method=6)
    return path.stat().st_size // 1024

if len(sys.argv) < 3:
    sys.exit(__doc__)
root = Path(__file__).resolve().parent
dest = root / "festivals" / sys.argv[1] / "img" / "mood"
if not dest.parent.is_dir():
    sys.exit(f"ERROR: no existeix festivals/{sys.argv[1]}/img/")
dest.mkdir(exist_ok=True)
files = []
for a in sys.argv[2:]:
    p = Path(a)
    files += sorted(f for f in p.iterdir() if f.suffix.lower() in EXT) if p.is_dir() else [p]
total = 0
for f in files:
    try:
        im = ImageOps.exif_transpose(Image.open(f)).convert("RGB")
    except Exception as e:
        print(f"  ✗ {f.name}: no la puc obrir ({e})"); continue
    n = slug(f.stem)
    kb = save(im, BIG, dest / f"{n}.webp", 80) + save(im, THUMB, dest / f"{n}.t.webp", 72)
    total += kb
    print(f"      ['{n}', ''],   // {f.name} → {kb} KB")
print(f"Fet: {len(files)} imatges a {dest.relative_to(root)} ({total} KB). Enganxa les línies a FEST.mood (sections[].imgs) i posa-hi el peu de foto.")
