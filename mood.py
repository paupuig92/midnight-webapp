#!/usr/bin/env python3
"""Moodboard (01-12-2026): prepara les imatges de referència d'un festival per a l'app «Moodboard» (pestanya Apps).

    python3 mood.py <festival-id> <imatge> [<imatge>…]     (o una carpeta: agafa totes les imatges de dins)

Per a cada imatge fa dues còpies lleugeres a festivals/<id>/img/mood/ (el que es publica):
  <nom>.webp    la gran (com a molt 1600 px pel costat llarg) → visor a pantalla completa
  <nom>.t.webp  la miniatura (480 px)                         → graella (la que es baixa en obrir l'app)
Vídeos i GIF animats (.gif .mp4 .mov .m4v): a més, <nom>.mp4 (H.264 sense so, com a molt 960 px, en bucle al visor) i la
<nom>.webp és un fotograma (pòster). Cal ffmpeg. A FEST.mood porten { v: 1 } (i, si vols, url: l'enllaç a l'original).
i escriu les línies per enganxar a FEST.mood (bloc del festival a index.html / festivals/<id>/festival.js).
Els originals NO es copien al repositori (és públic): deixa'ls on eren.
Cal Pillow (pip install pillow).
"""
import re, subprocess, sys, tempfile, unicodedata
from pathlib import Path
from PIL import Image, ImageOps

BIG, THUMB = 1600, 480
VID = {".gif", ".mp4", ".mov", ".m4v"}
EXT = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".tif", ".tiff", ".bmp"} | VID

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
    n = slug(f.stem)
    vid = f.suffix.lower() in VID
    try:
        if vid:
            mp4 = dest / f"{n}.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(f), "-an", "-c:v", "libx264", "-crf", "28", "-preset", "slow",
                            "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-vf", "scale='min(960,iw)':-2", str(mp4)], check=True)
            dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp4)],
                                       capture_output=True, text=True).stdout.strip() or 0)
            with tempfile.TemporaryDirectory() as td:
                fr = Path(td) / "f.png"
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{dur * .3:.2f}", "-i", str(mp4), "-frames:v", "1", str(fr)], check=True)
                im = Image.open(fr).convert("RGB")
        else:
            im = ImageOps.exif_transpose(Image.open(f)).convert("RGB")
    except Exception as e:
        print(f"  ✗ {f.name}: no la puc convertir ({e})"); continue
    kb = save(im, BIG, dest / f"{n}.webp", 80) + save(im, THUMB, dest / f"{n}.t.webp", 72) + ((dest / f"{n}.mp4").stat().st_size // 1024 if vid else 0)
    total += kb
    print(f"      ['{n}', ''{", { v: 1, url: '' }" if vid else ""}],   // {f.name} → {kb} KB")
print(f"Fet: {len(files)} imatges a {dest.relative_to(root)} ({total} KB). Enganxa les línies a FEST.mood (sections[].imgs) i posa-hi el peu de foto.")
