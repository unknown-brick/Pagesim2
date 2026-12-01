"""Crop the team logo and make the sizes the app uses.

Put your logo at assets/logo/source.png, then run (needs Pillow once: pip install pillow):
    python tools/prepare_logo.py
It trims the empty border around the logo and writes assets/logo/logo_110.png ... logo_300.png.
Option:  --pad 0.05   extra breathing room around the logo (fraction of its size)
"""
import argparse
import os
import sys

try:
    from PIL import Image, ImageChops
except ImportError:
    sys.exit("Pillow is needed for this helper:  pip install pillow")

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOLDER = os.path.join(HERE, "assets", "logo")
WIDTHS = (110, 140, 170, 200, 240, 300)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pad", type=float, default=0.05)
    a = ap.parse_args()
    src = os.path.join(FOLDER, "source.png")
    if not os.path.isfile(src):
        sys.exit(f"Put your logo at {src}")
    im = Image.open(src).convert("RGB")
    bg = Image.new("RGB", im.size, im.getpixel((0, 0)))
    diff = ImageChops.difference(im, bg).convert("L").point(lambda v: 255 if v > 8 else 0)
    box = diff.getbbox()
    if not box:
        sys.exit("Could not find the logo (the image looks empty).")
    px, py = int((box[2] - box[0]) * a.pad), int((box[3] - box[1]) * a.pad)
    box = (max(0, box[0] - px), max(0, box[1] - py), min(im.width, box[2] + px), min(im.height, box[3] + py))
    crop = im.crop(box)
    print("cropped", crop.size)
    for w in WIDTHS:
        h = round(crop.height * w / crop.width)
        crop.resize((w, h), Image.LANCZOS).save(os.path.join(FOLDER, f"logo_{w}.png"))
        print(f"logo_{w}.png  {w}x{h}")


if __name__ == "__main__":
    main()
