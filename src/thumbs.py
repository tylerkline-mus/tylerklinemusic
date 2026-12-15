# Small pictures for the store list. Run from the repository root after adding covers or sample pages: python3 src/thumbs.py
import pathlib
from PIL import Image
for kind,src in(('covers','assets/web/covers'),('previews','assets/web/previews'),('samples','assets/samples')):
    for f in pathlib.Path(src).rglob('*.webp'):
        t=pathlib.Path('assets/thumbs')/kind/f.relative_to(src)
        if t.exists() and t.stat().st_mtime>=f.stat().st_mtime: continue
        t.parent.mkdir(parents=True,exist_ok=True); im=Image.open(f).convert('RGB'); im.thumbnail((320,320)); im.save(t,quality=80)
