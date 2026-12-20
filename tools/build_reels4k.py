#!/usr/bin/env python3
"""Build the 20 Upanishad reels to the 4K vertical reel specification.

Per reel (assets/reels/<slug>/):
    reel-4k.mp4     2160x3840 H.264, 25 fps, 192 frames (4 x 48) = 7.68 s,
                    silent, seamless loop, rendered natively at 4K
    reel-still.png  2160x3840 matching still with the same burnt-in text

The artwork is a living fine-particle etching in ONE luminous hue per reel
(purple or gold): every particle moves — contours gently dance, interior
marks flow with the form, emitted particles travel outward and fade, and a
few dim accents drift in the negative space.  The static on-reel text is
parsed from content/reels/reel-<slug>.md ("On-reel text (exact)") so the
render always matches the copy package word for word.

Requires Pillow, numpy, imageio, imageio-ffmpeg.  Run:
    python tools/build_reels4k.py [--only 1-20 | 6 | 11-20]
"""
from __future__ import annotations

import argparse
import math
import re
import sys
import time
from pathlib import Path

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_reels import REELS, box_density, draw_motif, flow_vectors  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "assets" / "reel-art"
OUT = ROOT / "assets" / "reels"
CONTENT = ROOT / "content" / "reels"

W, H = 2160, 3840                  # portrait 4K, rendered natively
ART_X, ART_Y, ART_W, ART_H = 180, 1120, 1800, 2340
ART_RECT = (ART_X, ART_Y, ART_W, ART_H)
FRAMES, REPEATS, FPS = 48, 4, 25   # 192 frames / 25 fps = 7.68 s
TARGET_PARTICLES = 140000

IVORY = (243, 235, 221)
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
SERIF_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"

RAMPS = {
    "gold":   [(118, 80, 22), (216, 168, 74), (255, 236, 182)],
    "purple": [(84, 50, 165), (150, 110, 235), (218, 194, 255)],
}


# ------------------------------------------------------------- copy package --

def parse_reel_md(slug: str) -> dict:
    text = (CONTENT / f"reel-{slug}.md").read_text(encoding="utf-8")

    def field(name: str) -> str:
        m = re.search(rf"\*\*{re.escape(name)}:\*\*[ \t]*(.+)", text)
        if not m:
            raise SystemExit(f"reel-{slug}.md: missing '{name}'")
        return m.group(1).strip()

    colour = "purple" if "purple" in field("Particle colour").lower() else "gold"
    return {
        "title": field("Title"),
        "lines": [field("Caption line 1"), field("Caption line 2"), field("Closing line")],
        "source": field("Source"),
        "colour": colour,
    }


def wrap(text: str, width: int) -> list[str]:
    words, rows, cur = text.split(), [], ""
    for w in words:
        trial = f"{cur} {w}".strip()
        if len(trial) <= width:
            cur = trial
        else:
            rows.append(cur)
            cur = w
    if cur:
        rows.append(cur)
    return rows


def build_text_layer(copy: dict) -> np.ndarray:
    im = Image.new("RGB", (W, H), (3, 3, 3))
    d = ImageDraw.Draw(im)

    def centered(text, y, font, tracking=0, fill=IVORY):
        if tracking:
            widths = [d.textlength(c, font=font) + tracking for c in text]
            x = (W - sum(widths)) / 2
            for c, cw in zip(text, widths):
                d.text((x, y), c, font=font, fill=fill)
                x += cw
        else:
            d.text(((W - d.textlength(text, font=font)) / 2, y), text, font=font, fill=fill)

    f_title = ImageFont.truetype(SERIF_BOLD, 132 if len(copy["title"]) <= 22 else 112)
    centered(copy["title"], 300, f_title)

    f_body = ImageFont.truetype(SERIF, 58)
    y = 588
    for line in copy["lines"]:
        for row in wrap(line, 46):
            centered(row, y, f_body)
            y += 88
        y += 18

    centered(copy["source"], y + 8, ImageFont.truetype(SERIF, 42), fill=(172, 161, 143))
    centered("@thethroneofwisdom", 3568, ImageFont.truetype(SERIF, 52))
    return np.asarray(im)


# ---------------------------------------------------------------- particles --

def ramp_colour(b: np.ndarray, ramp) -> np.ndarray:
    lo, mid, hi = (np.array(c, dtype=np.float32) for c in ramp)
    out = np.empty((len(b), 3), np.float32)
    lo_m = b <= 0.55
    out[lo_m] = lo + (mid - lo) * (b[lo_m] / 0.55)[:, None]
    out[~lo_m] = mid + (hi - mid) * ((b[~lo_m] - 0.55) / 0.45)[:, None]
    return out


def gather_particles(reel: dict, rng: np.random.Generator):
    ax, ay, aw, ah = ART_RECT
    src = ART / f"{reel['slug']}.png"
    if src.exists():
        art = Image.open(src).convert("RGB")
        scale = min(aw / art.width, ah / art.height)
        nw, nh = int(art.width * scale), int(art.height * scale)
        ox, oy = ax + (aw - nw) // 2, ay + (ah - nh) // 2
        arr_s = np.asarray(art)
    else:
        art = draw_motif(reel["motif"], aw, ah, seed=500 + reel["n"] * 101)
        scale, ox, oy = 1.0, ax, ay
        arr_s = np.asarray(art)

    gray = arr_s.max(axis=2)
    # adaptive threshold: faint etching art keeps its marks
    thr = 90
    for cand in (90, 75, 60, 45):
        thr = cand
        ys, xs = np.where(gray > cand)
        if len(xs) >= 60000:
            break
    n_all = len(xs)
    keep_p = min(0.72, TARGET_PARTICLES / max(1, n_all))
    lit = gray > thr
    density = box_density(lit.astype(np.float32), k=9)
    # keep generous black gaps: thin the densest areas harder, keep contours
    thin = 1 - 0.55 * np.clip(density[ys, xs] - 0.30, 0, 0.7)
    sel = rng.random(n_all) < keep_p * thin
    xs, ys = xs[sel], ys[sel]
    n = len(xs)
    g = gray[ys, xs].astype(np.float32)
    dens = density[ys, xs]

    # classes: contour/detail (bright), interior, negative-space accents, emitted
    contour = g >= 180
    accents = dens < 0.12
    interior = ~contour & ~accents
    emitted = (contour | interior) & (dens >= 0.18) & (rng.random(n) < 0.09)
    accents &= ~emitted
    contour &= ~emitted
    interior &= ~emitted

    # brightness hierarchy: contours brightest -> interior -> away/accent
    b = np.empty(n, np.float32)
    b[contour] = 0.95 + 0.05 * rng.random(contour.sum())
    b[interior] = 0.65 + 0.25 * rng.random(interior.sum())
    b[accents] = 0.30 + 0.16 * rng.random(accents.sum())
    b[emitted] = 0.92
    b *= 0.72 + 0.28 * np.clip(g / max(120.0, float(np.percentile(g, 99.5))), 0, 1)

    return xs, ys, scale, ox, oy, n, contour, interior, accents, emitted, b


# ------------------------------------------------------------------ motion --

def build_motion(reel, x0, y0, n, contour, interior, accents, emitted, rng):
    fx, fy = flow_vectors(reel["flow"]["kind"], x0, y0, W, H, reel["flow"])
    nrm_x, nrm_y = -fy, fx

    amp = np.zeros(n, np.float32)
    wob = np.zeros(n, np.float32)
    k = np.ones(n, np.int32)
    trav = np.zeros(n, np.float32)

    def set_arr(mask, arr, lo, hi):
        arr[mask] = rng.uniform(lo, hi, int(mask.sum()))

    set_arr(contour, amp, 6, 12)
    set_arr(contour, wob, 2, 5)
    k[contour] = rng.choice([1, 2], int(contour.sum()))
    set_arr(interior, amp, 16, 36)
    set_arr(interior, wob, 5, 12)
    k[interior] = rng.choice([1, 2, 3], int(interior.sum()))
    set_arr(accents, amp, 15, 40)
    set_arr(accents, wob, 4, 10)
    k[accents] = rng.choice([1, 2], int(accents.sum()))
    set_arr(emitted, trav, 40, 150)          # emitted travel outward, far
    set_arr(emitted, wob, 10, 30)            # curve as they go
    k[emitted] = rng.choice([1, 2], int(emitted.sum()))

    ph1 = rng.uniform(0, math.tau, n).astype(np.float32)
    ph2 = rng.uniform(0, math.tau, n).astype(np.float32)
    life = rng.choice(np.array([12, 24, 48], np.int32), n, p=[0.2, 0.35, 0.45])
    phf = rng.integers(0, FRAMES, n).astype(np.int32)

    # short, slightly curved organic marks
    tang = np.arctan2(fy, fx) + rng.uniform(-0.7, 0.7, n).astype(np.float32)
    length = rng.uniform(5, 11, n).astype(np.float32)
    bulge = rng.uniform(-3, 3, n).astype(np.float32)

    return dict(fx=fx, fy=fy, nx=nrm_x, ny=nrm_y, amp=amp, wob=wob, k=k, trav=trav,
                ph1=ph1, ph2=ph2, life=life, phf=phf, tang=tang, length=length,
                bulge=bulge, emitted=emitted)


# ------------------------------------------------------------------ render --

def render_reel(reel, copy, out_dir: Path):
    rng = np.random.default_rng(4000 + reel["n"] * 71)
    xs, ys, scale, ox, oy, n, contour, interior, accents, emitted, b = gather_particles(reel, rng)
    x0 = (xs * scale + ox).astype(np.float32)
    y0 = (ys * scale + oy).astype(np.float32)

    base_rgb = ramp_colour(np.clip(b, 0, 1), RAMPS[copy["colour"]])
    m = build_motion(reel, x0, y0, n, contour, interior, accents, emitted, rng)
    text_layer = build_text_layer(copy)

    out_dir.mkdir(parents=True, exist_ok=True)
    mp4 = out_dir / "reel-4k.mp4"
    writer = imageio.get_writer(str(mp4), fps=FPS, codec="libx264", quality=None,
                                macro_block_size=1, ffmpeg_log_level="error",
                                output_params=["-crf", "24", "-preset", "medium",
                                               "-x264-params", "deblock=-2,-2:aq-mode=3",
                                               "-movflags", "+faststart"])
    first_frame = None
    t0 = time.time()
    try:
        for rep in range(REPEATS):
            for f in range(FRAMES):
                prog = ((f - m["phf"]) % m["life"]) / m["life"]
                ang = math.tau * prog + m["ph1"]
                ang2 = math.tau * m["k"] * prog + m["ph2"]
                wob_amp = m["wob"] * (1 + 0.8 * prog * m["emitted"])
                x = x0 + m["fx"] * (m["amp"] * np.sin(ang) + m["trav"] * prog) + m["nx"] * wob_amp * np.sin(ang2)
                y = y0 + m["fy"] * (m["amp"] * np.sin(ang) + m["trav"] * prog) + m["ny"] * wob_amp * np.sin(ang2)

                env = np.clip(0.88 + 0.12 * np.sin(ang), 0.6, 1.0)
                fade_in = np.clip(prog / 0.12, 0, 1)
                fade_out = np.clip((1 - prog) / 0.45, 0, 1)
                env = np.where(m["emitted"], fade_in * fade_out, env)

                cols = np.clip(base_rgb * env[:, None], 0, 255).astype(np.uint8)

                ca, sa = np.cos(m["tang"]), np.sin(m["tang"])
                half = m["length"] * 0.5
                px = np.rint(np.concatenate([x - ca * half, x - sa * m["bulge"], x + ca * half])).astype(np.int32)
                py = np.rint(np.concatenate([y - sa * half, y + ca * m["bulge"], y + sa * half])).astype(np.int32)
                cols3 = np.concatenate([cols, cols, cols])
                ok = (px >= 0) & (px < W) & (py >= 0) & (py < H)
                frame = np.full((H, W, 3), 3, np.uint8)
                frame[py[ok], px[ok]] = cols3[ok]
                np.maximum(frame, text_layer, out=frame)
                if first_frame is None:
                    first_frame = frame.copy()
                writer.append_data(frame)
    finally:
        writer.close()

    Image.fromarray(first_frame).save(out_dir / "reel-still.png", optimize=True)
    return n, time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="e.g. 5, 11-20")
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

    for reel in REELS:
        if reel["n"] not in wanted:
            continue
        copy = parse_reel_md(reel["slug"])
        n, dt = render_reel(reel, copy, OUT / reel["slug"])
        print(f"reel {reel['n']:02d}  {reel['slug']:<28} particles={n:>7}  "
              f"colour={copy['colour']:<6} flow={reel['flow']['kind']:<10} {dt:5.1f}s", flush=True)

    print("Done. 4K reel packages written beneath", OUT)


if __name__ == "__main__":
    main()
