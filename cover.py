"""Big-letter album cover generator (free variable fonts).

Single:  python cover.py LR "#8E3A1F" "#EDE4D3" "LYR" "Rituals" out.png
Batch:   python cover.py --csv covers.csv --outdir covers/
         CSV columns: letters,bg,fg,artist,title[,file]
"""
import argparse, csv, os, re
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "fonts", "ArchivoVar.ttf")   # axes: wght 100-900, wdth 62-125

# Layout measured from the reference covers (fractions of canvas size)
TOP = 0.03
CAP = 0.79
FILL = 1.05          # the letter pair spans 105% of the width (2nd letter bleeds right)
GAP = 0.012        # hairline gap so touching letters stay readable
WEIGHT = 760
MARGIN = 0.052
NAME_BASE, NAME_CAP, NAME_W, NAME_WD = 0.912, 0.032, 700, 72
TITLE_BASE, TITLE_CAP, TITLE_W, TITLE_WD = 0.950, 0.019, 400, 80
TITLE_TRACK = 0.10


def vfont(size, wght, wdth):
    f = ImageFont.truetype(FONT, size)
    names = [a["name"] for a in f.get_variation_axes()]
    vals = {b"Weight": wght, b"Width": wdth, "Weight": wght, "Width": wdth}
    f.set_variation_by_axes([vals.get(n, 400) for n in names])
    return f


def cap_font(cap_px, wght, wdth):
    b = vfont(1000, wght, wdth).getbbox("H")
    return vfont(max(1, round(1000 * cap_px / (b[3] - b[1]))), wght, wdth)


def masks(letters, font):
    s = font.size
    out = []
    H = Image.new("L", (s * 2, s * 2)); ImageDraw.Draw(H).text((s // 2, s // 2), "H", font=font, fill=255)
    hb = H.getbbox()
    for ch in letters:
        L = Image.new("L", (s * 2, s * 2)); ImageDraw.Draw(L).text((s // 2, s // 2), ch, font=font, fill=255)
        gb = L.getbbox()
        out.append(L.crop((gb[0], min(gb[1], hb[1]), gb[2], max(gb[3], hb[3]))))
    return out, hb


def fit_width(letters, S):
    """Pick the width axis so the pair fills FILL * S, like the references."""
    lo, hi = 70.0, 100.0
    for _ in range(14):
        mid = (lo + hi) / 2
        f = cap_font(CAP * S, WEIGHT, mid)
        w = sum(m.width for m in masks(letters, f)[0]) + GAP * S * (len(letters) - 1)
        lo, hi = (mid, hi) if w < FILL * S else (lo, mid)
    return (lo + hi) / 2


def tracked(d, x, y, text, font, fill, track):
    for ch in text:
        d.text((x, y), ch, font=font, fill=fill, anchor="ls")
        x += font.getlength(ch) + track


def make(letters, bg, fg, artist, title, out, S=3000, grain=True):
    img = Image.new("RGB", (S, S), bg)
    d = ImageDraw.Draw(img)

    f = cap_font(CAP * S, WEIGHT, fit_width(letters, S))
    ms, _ = masks(letters, f)
    x, top = 0, round(TOP * S)
    for m in ms:
        img.paste(Image.new("RGB", m.size, fg), (x, top), m)
        x += m.width + round(GAP * S)

    mg = round(MARGIN * S)
    d.text((mg, round(NAME_BASE * S)), artist.upper(),
           font=cap_font(NAME_CAP * S, NAME_W, NAME_WD), fill=fg, anchor="ls")
    tracked(d, mg, round(TITLE_BASE * S), title.upper(),
            cap_font(TITLE_CAP * S, TITLE_W, TITLE_WD), fg, TITLE_TRACK * TITLE_CAP * S)

    if grain:
        a = np.asarray(img).astype(np.float32) + np.random.normal(0, 5, (S, S, 1))
        img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.5))
    img.save(out, quality=95)
    return out


def slug(s):
    return re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("args", nargs="*")
    p.add_argument("--csv"); p.add_argument("--outdir", default=".")
    p.add_argument("--size", type=int, default=3000)
    a = p.parse_args()
    if a.csv:
        os.makedirs(a.outdir, exist_ok=True)
        with open(a.csv, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                name = r.get("file") or f"{slug(r['artist'])}_{slug(r['title'])}.png"
                print(make(r["letters"], r["bg"], r["fg"], r["artist"], r["title"],
                           os.path.join(a.outdir, name), a.size))
    else:
        make(*a.args[:6], S=a.size)
