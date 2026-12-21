#!/usr/bin/env python3
"""Compose the 5-slide Instagram carousels (1080x1350) for the Upanishad reels.

Reads content/carousels/slides.json, hero art from assets/reel-art/, generated
vignettes from assets/carousel-art/ (<slug>-idea.png / <slug>-why.png), and
writes assets/carousels/<slug>/slide-{1..5}.png + strip.png + overview.png.

Art is fine-etch white/grey on black; it is tinted here into each reel's
single hue (purple or gold) so carousel and reel share one look.
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ART = ROOT / "assets" / "reel-art"
VIG = ROOT / "assets" / "carousel-art"
OUT = ROOT / "assets" / "carousels"
COPY = ROOT / "content" / "carousels" / "slides.json"

W, H = 1080, 1350
BG = (5, 6, 9)
IVORY = (243, 235, 221)
MUTED = (199, 192, 181)
SOURCE = (185, 171, 142)
HUES = {"gold": (215, 172, 98), "purple": (155, 114, 232)}
RAMPS = {
    "gold": [(118, 80, 22), (216, 168, 74), (255, 236, 182)],
    "purple": [(84, 50, 165), (150, 110, 235), (218, 194, 255)],
}

FD = "/usr/share/fonts/truetype/dejavu/"
SERIF = FD + "DejaVuSerif.ttf"
SERIF_B = FD + "DejaVuSerif-Bold.ttf"
try:
    ImageFont.truetype(FD + "DejaVuSerif-Italic.ttf", 20)
    SERIF_I = FD + "DejaVuSerif-Italic.ttf"
except OSError:
    SERIF_I = SERIF


def ramp_colour(b: np.ndarray, ramp) -> np.ndarray:
    lo, mid, hi = (np.array(c, dtype=np.float32) for c in ramp)
    out = np.empty((len(b), 3), np.float32)
    m = b <= 0.55
    out[m] = lo + (mid - lo) * (b[m] / 0.55)[:, None]
    out[~m] = mid + (hi - mid) * ((b[~m] - 0.55) / 0.45)[:, None]
    return out


def tint_art(im: Image.Image, hue: str, gain: float = 1.15) -> Image.Image:
    """White/grey etch -> luminous hue ramp, background kept near-black."""
    a = np.asarray(im.convert("RGB")).astype(np.float32)
    g = a.max(axis=2) / 255.0
    b = np.clip(g * gain, 0, 1)
    col = ramp_colour(b.ravel(), RAMPS[hue]).reshape(*g.shape, 3)
    col[g < 0.04] *= (g[g < 0.04] / 0.04)[:, None]
    return Image.fromarray(np.clip(col, 0, 255).astype(np.uint8))


def cover(im: Image.Image, tw: int, th: int, bias: float = 0.5) -> Image.Image:
    s = max(tw / im.width, th / im.height)
    nw, nh = int(math.ceil(im.width * s)), int(math.ceil(im.height * s))
    im = im.resize((nw, nh), Image.LANCZOS)
    x = (nw - tw) // 2
    y = int((nh - th) * bias)
    return im.crop((x, y, x + tw, y + th))


def fade_band(canvas: Image.Image, box, toward_bottom=True):
    """Composite a black->transparent (or reversed) gradient over box=(x0,y0,x1,y1)."""
    x0, y0, x1, y1 = box
    grad = Image.new("L", (1, y1 - y0))
    g = np.linspace(0, 255, y1 - y0) if toward_bottom else np.linspace(255, 0, y1 - y0)
    grad.putdata([int(v) for v in g])
    grad = grad.resize((x1 - x0, y1 - y0))
    overlay = Image.new("RGB", (x1 - x0, y1 - y0), (0, 0, 0))
    canvas.paste(Image.composite(overlay, canvas.crop(box).convert("RGB"), grad), (x0, y0))


def letterspace(draw, cx, y, text, font, fill, spacing=6):
    widths = [draw.textlength(ch, font=font) for ch in text]
    total = sum(widths) + spacing * max(0, len(text) - 1)
    x = cx - total / 2
    for ch, w in zip(text, widths):
        draw.text((x, y), ch, font=font, fill=fill)
        x += w + spacing


def wrap(text, font, max_w):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        trial = (cur + " " + w_).strip()
        if draw_ctx.textlength(trial, font=font) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    return lines


draw_ctx = ImageDraw.Draw(Image.new("RGB", (8, 8)))


def draw_para(img, text, y, font, fill, max_w=880, line_h=None, center=True):
    d = ImageDraw.Draw(img)
    line_h = line_h or int(font.size * 1.55)
    for ln in wrap(text, font, max_w):
        if center:
            x = (W - d.textlength(ln, font=font)) / 2
        else:
            x = (W - max_w) / 2
        d.text((x, y), ln, font=font, fill=fill)
        y += line_h
    return y


def halo_marks(img, cx, cy, r, hue, n=2200, seed=7):
    """Ring of stipple marks (the verse slide's only visual)."""
    rng = np.random.default_rng(seed)
    d = ImageDraw.Draw(img)
    cols = ramp_colour(rng.random(n), RAMPS[hue])
    for i in range(n):
        ang = rng.uniform(0, math.tau)
        rad = r + rng.normal(0, 42) + 26 * math.sin(3 * ang + 1.2)
        x = cx + rad * math.cos(ang)
        y = cy + rad * math.sin(ang) * 0.86
        s = rng.uniform(0.7, 2.0)
        c = tuple(int(v * rng.uniform(0.55, 1.0)) for v in cols[i])
        d.ellipse((x - s, y - s, x + s, y + s), fill=c)
    for i in range(n // 6):  # faint scatter inside
        ang = rng.uniform(0, math.tau)
        rad = rng.uniform(0, r * 0.92)
        x, y = cx + rad * math.cos(ang), cy + rad * math.sin(ang) * 0.86
        c = tuple(int(v * 0.35) for v in ramp_colour(np.array([rng.random()]), RAMPS[hue])[0])
        d.point((x, y), fill=c)


def fallback_panel(hue, seed):
    im = Image.new("RGB", (W, 780), BG)
    halo_marks(im, W // 2, 390, 300, hue, n=1500, seed=seed)
    return im


def slide_hook(hero, s, meta, hue):
    im = cover(tint_art(hero, hue, gain=1.05), W, H, bias=0.42)
    a = np.asarray(im).astype(np.float32) * 0.52
    im = Image.fromarray(a.astype(np.uint8))
    fade_band(im, (0, 0, W, 360), toward_bottom=False)
    fade_band(im, (0, H - 330, W, H), toward_bottom=True)
    d = ImageDraw.Draw(im)
    f_kick = ImageFont.truetype(SERIF, 23)
    f_head = ImageFont.truetype(SERIF_B, 56 if len(s["headline"]) <= 46 else 46)
    f_sub = ImageFont.truetype(SERIF, 25)
    f_h = ImageFont.truetype(SERIF, 21)
    letterspace(d, W / 2, 150, s["kicker"], f_kick, HUES[hue], spacing=7)
    d.line((W / 2 - 55, 196, W / 2 + 55, 196), fill=HUES[hue], width=2)
    draw_para(im, s["headline"], 236, f_head, IVORY, max_w=860, line_h=68)
    draw_para(im, s["sub"], H - 210, f_sub, SOURCE, max_w=880, line_h=38)
    draw_para(im, "@thethroneofwisdom", H - 84, f_h, MUTED, max_w=880, line_h=28)
    return im


def slide_text(vig, s, meta, hue, seed):
    im = Image.new("RGB", (W, H), BG)
    if vig is not None:
        panel = cover(tint_art(vig, hue), W, 780, bias=0.45)
    else:
        panel = fallback_panel(hue, seed)
    im.paste(panel, (0, 0))
    fade_band(im, (0, 620, W, 790), toward_bottom=True)
    d = ImageDraw.Draw(im)
    f_eye = ImageFont.truetype(SERIF, 22)
    f_head = ImageFont.truetype(SERIF_B, 43 if len(s["headline"]) <= 34 else 38)
    f_body = ImageFont.truetype(SERIF, 28)
    f_h = ImageFont.truetype(SERIF, 21)
    letterspace(d, W / 2, 832, s["eyebrow"], f_eye, HUES[hue], spacing=7)
    d.line((W / 2 - 40, 876, W / 2 + 40, 876), fill=HUES[hue], width=2)
    y = draw_para(im, s["headline"], 912, f_head, IVORY, max_w=880, line_h=54)
    draw_para(im, s["body"], y + 22, f_body, MUTED, max_w=880, line_h=45)
    draw_para(im, "@thethroneofwisdom", H - 84, f_h, MUTED, max_w=880, line_h=28)
    return im


def slide_verse(s, meta, hue, seed):
    im = Image.new("RGB", (W, H), BG)
    halo_marks(im, W // 2, 400, 292, hue, seed=seed)
    d = ImageDraw.Draw(im)
    f_eye = ImageFont.truetype(SERIF, 22)
    f_q = ImageFont.truetype(SERIF_I, 34)
    f_attr = ImageFont.truetype(SERIF_I, 23)
    f_h = ImageFont.truetype(SERIF, 21)
    letterspace(d, W / 2, 758, s["eyebrow"], f_eye, HUES[hue], spacing=7)
    d.line((W / 2 - 40, 802, W / 2 + 40, 802), fill=HUES[hue], width=2)
    y = 842
    for qline in s["quote"]:
        y = draw_para(im, "\u201c" + qline + "\u201d", y, f_q, IVORY, max_w=880, line_h=50) + 12
    draw_para(im, s["attribution"], y + 12, f_attr, SOURCE, max_w=880, line_h=34)
    draw_para(im, "@thethroneofwisdom", H - 84, f_h, MUTED, max_w=880, line_h=28)
    return im


def slide_practice(hero, s, meta, hue):
    im = Image.new("RGB", (W, H), BG)
    # circular emblem from hero art
    cx, cy, r = W // 2, 396, 236
    art = tint_art(hero, hue, gain=1.1)
    sq = cover(art, 2 * r, 2 * r, bias=0.55)
    mask = Image.new("L", (2 * r, 2 * r), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, 2 * r, 2 * r), fill=255)
    im.paste(sq, (cx - r, cy - r), mask)
    halo_marks(im, cx, cy, r + 22, hue, n=900, seed=meta["n"] * 13 + 5)
    d = ImageDraw.Draw(im)
    f_eye = ImageFont.truetype(SERIF, 22)
    f_head = ImageFont.truetype(SERIF_B, 41 if len(s["headline"]) <= 34 else 36)
    f_body = ImageFont.truetype(SERIF, 27)
    f_cta = ImageFont.truetype(SERIF_B, 27)
    f_h = ImageFont.truetype(SERIF, 21)
    letterspace(d, W / 2, 728, s["eyebrow"], f_eye, HUES[hue], spacing=7)
    d.line((W / 2 - 40, 772, W / 2 + 40, 772), fill=HUES[hue], width=2)
    y = draw_para(im, s["headline"], 808, f_head, IVORY, max_w=880, line_h=52)
    y = draw_para(im, s["body"], y + 18, f_body, MUTED, max_w=880, line_h=44)
    draw_para(im, s["cta"], y + 26, f_cta, HUES[hue], max_w=880, line_h=40)
    draw_para(im, "@thethroneofwisdom", H - 84, f_h, MUTED, max_w=880, line_h=28)
    return im


def build_one(slug, meta):
    hue = meta["hue"]
    hero_path = ART / f"{slug}.png"
    hero = Image.open(hero_path).convert("RGB") if hero_path.exists() else Image.new("RGB", (1024, 1536), BG)
    vig_idea = VIG / f"{slug}-idea.png"
    vig_why = VIG / f"{slug}-why.png"
    slides = meta["slides"]
    out = [
        slide_hook(hero, slides[0], meta, hue),
        slide_text(Image.open(vig_idea).convert("RGB") if vig_idea.exists() else None, slides[1], meta, hue, seed=meta["n"] * 101 + 1),
        slide_text(Image.open(vig_why).convert("RGB") if vig_why.exists() else None, slides[2], meta, hue, seed=meta["n"] * 101 + 2),
        slide_verse(slides[3], meta, hue, seed=meta["n"] * 101 + 3),
        slide_practice(hero, slides[4], meta, hue),
    ]
    od = OUT / slug
    od.mkdir(parents=True, exist_ok=True)
    for i, im in enumerate(out, 1):
        im.save(od / f"slide-{i}.png", optimize=True)
    strip = Image.new("RGB", (5 * 432, 540), BG)
    for i, im in enumerate(out):
        strip.paste(im.resize((432, 540), Image.LANCZOS), (i * 432, 0))
    strip.save(od / "strip.png", optimize=True)
    return out


def build_overview(all_first):
    cols, rows, cw, ch = 5, 4, 368, 460
    gap, top = 22, 120
    sheet = Image.new("RGB", (cols * cw + (cols + 1) * gap, top + rows * ch + (rows + 1) * gap), (10, 11, 15))
    d = ImageDraw.Draw(sheet)
    f_t = ImageFont.truetype(SERIF_B, 34)
    f_s = ImageFont.truetype(SERIF, 18)
    d.text((gap + 4, 38), "The Upanishad Carousels \u2014 20 \u00d7 5 slides \u00b7 1080\u00d71350", font=f_t, fill=IVORY)
    for idx, (slug, im) in enumerate(all_first):
        r, c = divmod(idx, cols)
        x = gap + c * (cw + gap)
        y = top + r * (ch + gap)
        sheet.paste(im.resize((cw, ch), Image.LANCZOS), (x, y))
        d.text((x + 2, y + ch + 2), slug[:26], font=f_s, fill=MUTED)
    sheet.save(OUT / "overview.png", optimize=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="e.g. 1-5,12")
    args = ap.parse_args()
    wanted = set(range(1, 21))
    if args.only:
        wanted = set()
        for part in args.only.split(","):
            if "-" in part:
                a, b = part.split("-")
                wanted |= set(range(int(a), int(b) + 1))
            else:
                wanted.add(int(part))

    data = json.loads(COPY.read_text(encoding="utf-8"))
    firsts = []
    for slug, meta in data.items():
        if meta["n"] not in wanted:
            continue
        out = build_one(slug, meta)
        firsts.append((slug, out[0]))
        print(f"carousel {meta['n']:02d}  {slug:<30} 5 slides  hue={meta['hue']}", flush=True)
    if wanted == set(range(1, 21)):
        build_overview(firsts)
    print("Done. Carousels written beneath", OUT)


if __name__ == "__main__":
    main()
