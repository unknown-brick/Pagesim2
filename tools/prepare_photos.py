"""Turn any photos in assets/members/ (JPG, JPEG, WEBP, PNG, BMP...) into 72x72 PNGs that PageSim can show.

Usage (needs Pillow once):   pip install pillow
                             python tools/prepare_photos.py

For every  name.jpg  it writes  name.png  next to it (face-friendly square crop, zoomed in).
Then set  "photo": "assets/members/name.png"  in team.json.
Options:  --zoom 0.72   smaller = tighter on the face     --top 0.0   0 = keep the top, 0.5 = centre
"""
import argparse
import os
import sys

try:
    from PIL import Image, ImageOps
except ImportError:
    sys.exit("Pillow is needed for this helper:  pip install pillow")

SIZE = 72
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOLDER = os.path.join(HERE, "assets", "members")
EXTS = (".jpg", ".jpeg", ".webp", ".png", ".bmp", ".gif", ".tif", ".tiff")


def crop_square(im, zoom, top):
    w, h = im.size
    side = int(min(w, h) * zoom)
    left = (w - side) // 2
    upper = int((h - side) * top)
    return im.crop((left, upper, left + side, upper + side))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--zoom", type=float, default=0.72)
    ap.add_argument("--top", type=float, default=0.0)
    a = ap.parse_args()
    done = 0
    for f in sorted(os.listdir(FOLDER)):
        stem, ext = os.path.splitext(f)
        if ext.lower() not in EXTS:
            continue
        src = os.path.join(FOLDER, f)
        im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
        if ext.lower() == ".png" and im.size == (SIZE, SIZE):
            continue                                   # already prepared
        out = crop_square(im, a.zoom, a.top).resize((SIZE, SIZE), Image.LANCZOS)
        out.save(os.path.join(FOLDER, stem + ".png"))
        print(f"{f} -> {stem}.png")
        done += 1
    print(f"Done. {done} photo(s) converted.")


if __name__ == "__main__":
    main()
