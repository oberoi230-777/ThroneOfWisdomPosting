#!/usr/bin/env python3
"""30-second cinematic explainer: The Fourth State (Mandukya Upanishad 3-7).

Renders a 2160x3840 narrated reel: five scenes (hook / three states / the
fourth / verse / CTA) with Ken Burns motion, drifting stipple particles,
fading text beats, and a mixed voiceover + ambient pad.

Voice segments live in assets/explainers/01-the-fourth-state-30s/voice/seg-1..5.mp3
(scene timings are derived from their measured durations).
"""
import argparse
import math
import re
import subprocess
import wave
from pathlib import Path

import numpy as np
import imageio.v2 as imageio
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
HERO = ROOT / "assets" / "reel-art" / "01-the-fourth-state.png"
VIG_IDEA = ROOT / "assets" / "carousel-art" / "01-the-fourth-state-idea.png"
VIG_WHY = ROOT / "assets" / "carousel-art" / "01-the-fourth-state-why.png"
OUT = ROOT / "assets" / "explainers" / "01-the-fourth-state-30s"
VOICE = OUT / "voice"

W, H = 2160, 3840
FPS = 25
GAP = 0.85         # breathing room after each voice segment
LEAD = 0.25        # voice starts this long after a scene begins
END_HOLD = 1.2     # final hold after the CTA line

BG = (5, 6, 9)
IVORY = (243, 235, 221)
MUTED = (199, 192, 181)
SOURCE = (185, 171, 142)
HUE = (155, 114, 232)
RAMP = [(84, 50, 165), (150, 110, 235), (218, 194, 255)]

FD = "/usr/share/fonts/truetype/dejavu/"
SERIF = FD + "DejaVuSerif.ttf"
SERIF_B = FD + "DejaVuSerif-Bold.ttf"

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def ramp_colour(b, ramp):
    lo, mid, hi = (np.array(c, dtype=np.float32) for c in ramp)
    out = np.empty((len(b), 3), np.float32)
    m = b <= 0.55
    out[m] = lo + (mid - lo) * (b[m] / 0.55)[:, None]
    out[~m] = mid + (hi - mid) * ((b[~m] - 0.55) / 0.45)[:, None]
    return out


def tint_art(im, gain=1.15):
    a = np.asarray(im.convert("RGB")).astype(np.float32)
    g = a.max(axis=2) / 255.0
    b = np.clip(g * gain, 0, 1)
    col = ramp_colour(b.ravel(), RAMP).reshape(*g.shape, 3)
    col[g < 0.04] *= (g[g < 0.04] / 0.04)[:, None]
    return Image.fromarray(np.clip(col, 0, 255).astype(np.uint8))


def cover(im, tw, th, bias=0.5):
    s = max(tw / im.width, th / im.height)
    nw, nh = int(math.ceil(im.width * s)), int(math.ceil(im.height * s))
    im = im.resize((nw, nh), Image.LANCZOS)
    x = (nw - tw) // 2
    y = int((nh - th) * bias)
    return im.crop((x, y, x + tw, y + th))


def darken(im, k):
    return Image.fromarray((np.asarray(im).astype(np.float32) * k).astype(np.uint8))


def vgrad_darken(im, top_rows=700, bot_rows=900, top_k=0.35, mid_k=0.62, bot_k=0.30):
    a = np.asarray(im).astype(np.float32)
    h = a.shape[0]
    prof = np.full(h, mid_k, np.float32)
    prof[:top_rows] = np.linspace(top_k, mid_k, top_rows)
    prof[h - bot_rows:] = np.linspace(mid_k, bot_k, bot_rows)
    a *= prof[:, None, None]
    return Image.fromarray(a.astype(np.uint8))


def text_layer(items, w=W, h=H):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for it in items:
        font = ImageFont.truetype(it.get("font", SERIF), it["size"])
        raw = it["text"] if isinstance(it["text"], list) else [it["text"]]
        lines = []
        for r in raw:
            lines.extend(r.split("\n"))
        y = it["y"]
        for ln in lines:
            if it.get("spaced"):
                widths = [d.textlength(ch, font=font) for ch in ln]
                total = sum(widths) + it.get("spacing", 6) * max(0, len(ln) - 1)
                x = (w - total) / 2
                for ch, cw in zip(ln, widths):
                    d.text((x, y), ch, font=font, fill=it["fill"])
                    x += cw + it.get("spacing", 6)
            else:
                tw_ = d.textlength(ln, font=font)
                d.text(((w - tw_) / 2, y), ln, font=font, fill=it["fill"])
            y += it.get("lh", int(it["size"] * 1.35))
    return im


def mask_alpha(layer, s):
    if s >= 1.0:
        return layer
    out = layer.copy()
    a = np.asarray(out).astype(np.float32)
    a[:, :, 3] *= s
    return Image.fromarray(a.astype(np.uint8))


def halo_marks(draw, cx, cy, r, n, rng, alpha=1.0):
    cols = ramp_colour(rng.random(n), RAMP)
    for i in range(n):
        ang = rng.uniform(0, math.tau)
        rad = r + rng.normal(0, 46) + 30 * math.sin(3 * ang + 1.2)
        x = cx + rad * math.cos(ang)
        y = cy + rad * math.sin(ang) * 0.88
        s = rng.uniform(0.8, 2.4)
        c = tuple(int(v * rng.uniform(0.55, 1.0) * alpha) for v in cols[i])
        draw.ellipse((x - s, y - s, x + s, y + s), fill=c)


def measure_mp3(path):
    r = subprocess.run([FFMPEG, "-i", str(path)], capture_output=True, text=True)
    m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", r.stderr)
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def build_pad(seconds, path):
    sr = 44100
    t = np.arange(int(seconds * sr)) / sr
    pad = (0.30 * np.sin(2 * np.pi * 110 * t)
           + 0.22 * np.sin(2 * np.pi * 164.8 * t + 0.6)
           + 0.16 * np.sin(2 * np.pi * 220 * t + 1.2)
           + 0.10 * np.sin(2 * np.pi * 329.6 * t + 2.0))
    trem = 0.75 + 0.25 * np.sin(2 * np.pi * 0.09 * t)
    pad *= trem * np.minimum(1.0, t / 2.5) * np.minimum(1.0, (seconds - t) / 2.5)
    data = (np.clip(pad, -1, 1) * 12000).astype(np.int16)
    stereo = np.repeat(data[:, None], 2, axis=1)
    with wave.open(str(path), "w") as w_:
        w_.setnchannels(2)
        w_.setsampwidth(2)
        w_.setframerate(sr)
        w_.writeframes(stereo.tobytes())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quality", default="26")
    args = ap.parse_args()

    durs = [measure_mp3(VOICE / f"seg-{i}.mp3") for i in range(1, 6)]
    scenes = []
    t = 0.0
    for i, d in enumerate(durs):
        hold = END_HOLD if i == 4 else GAP
        scenes.append({"t0": t, "t1": t + d + LEAD + hold, "voice": i, "vstart": t + LEAD})
        t += d + LEAD + hold
    total = t
    print("timeline:", [f"{s['t0']:.2f}-{s['t1']:.2f}" for s in scenes], f"total={total:.2f}s", flush=True)

    hero = tint_art(Image.open(HERO).convert("RGB"))
    idea = tint_art(Image.open(VIG_IDEA).convert("RGB"))
    why = tint_art(Image.open(VIG_WHY).convert("RGB"))

    f_title = ImageFont.truetype(SERIF_B, 150)
    f_line = ImageFont.truetype(SERIF, 66)
    f_small = ImageFont.truetype(SERIF, 48)
    f_beat = ImageFont.truetype(SERIF, 72)
    f_quote = ImageFont.truetype(SERIF_B, 104)
    f_handle = ImageFont.truetype(SERIF, 60)
    f_cta = ImageFont.truetype(SERIF_B, 64)

    layers = [
        text_layer([
            {"text": "THE FOURTH STATE", "y": 1180, "size": 52, "font": SERIF, "fill": HUE, "spaced": True, "spacing": 10},
            {"text": "There's a state of you\nthat never sleeps.", "y": 1320, "size": 150, "font": SERIF_B, "fill": IVORY, "lh": 190},
            {"text": "M\u0101\u1e47\u1e0dkya Upani\u1e63ad 3\u20137", "y": 1810, "size": 48, "font": SERIF, "fill": SOURCE},
        ]),
        text_layer([
            {"text": "THE THREE STATES", "y": 1330, "size": 52, "font": SERIF, "fill": HUE, "spaced": True, "spacing": 10},
            {"text": ["Every day you move through", "three states:"], "y": 1470, "size": 72, "font": SERIF, "fill": IVORY, "lh": 108},
            {"text": "waking \u00b7 dreaming \u00b7 deep sleep", "y": 1720, "size": 72, "font": SERIF_B, "fill": HUE, "lh": 108},
            {"text": "The M\u0101\u1e47\u1e0dkya Upani\u1e63ad calls these\nthree quarters of what you are.", "y": 1880, "size": 60, "font": SERIF, "fill": MUTED, "lh": 92},
        ]),
        text_layer([
            {"text": "THE FOURTH \u00b7 TUR\u012aYA", "y": 1300, "size": 52, "font": SERIF, "fill": HUE, "spaced": True, "spacing": 10},
            {"text": ["And it names a fourth \u2014", "the awareness watching", "all three."], "y": 1440, "size": 72, "font": SERIF, "fill": IVORY, "lh": 108},
            {"text": "It never sleeps,\nso it cannot be lost.", "y": 1840, "size": 66, "font": SERIF_B, "fill": HUE, "lh": 100},
        ]),
        text_layer([
            {"text": ["\u201cYou were never the weather.", "You are the sky.\u201d"], "y": 1500, "size": 104, "font": SERIF_B, "fill": IVORY, "lh": 150},
            {"text": "\u2014 M\u0101\u1e47\u1e0dkya Upani\u1e63ad 3\u20137", "y": 1900, "size": 52, "font": SERIF, "fill": SOURCE},
            {"text": "Tur\u012bya \u00b7 the fourth state", "y": 1990, "size": 44, "font": SERIF, "fill": SOURCE},
        ]),
        text_layer([
            {"text": "@thethroneofwisdom", "y": 1520, "size": 60, "font": SERIF, "fill": IVORY},
            {"text": "Follow \u2014 one Upanishad at a time.", "y": 1660, "size": 64, "font": SERIF_B, "fill": HUE},
            {"text": "The Upanishad Reels", "y": 1810, "size": 44, "font": SERIF, "fill": SOURCE, "spaced": True, "spacing": 8},
        ]),
    ]

    # drifting particles
    rng = np.random.default_rng(2026)
    n_p = 5200
    px0 = rng.uniform(0, W, n_p)
    py0 = rng.uniform(0, H, n_p)
    pvx = rng.uniform(-9, 9, n_p)
    pvy = rng.uniform(-16, -3, n_p)
    psz = rng.uniform(0.8, 2.6, n_p)
    pcol = ramp_colour(rng.random(n_p), RAMP)
    pbright = rng.uniform(0.25, 1.0, n_p)

    OUT.mkdir(parents=True, exist_ok=True)
    tmp = OUT / "silent-4k.mp4"
    writer = imageio.get_writer(str(tmp), fps=FPS, codec="libx264", quality=None,
                                macro_block_size=1, ffmpeg_log_level="error",
                                output_params=["-crf", args.quality, "-preset", "medium",
                                               "-x264-params", "deblock=-2,-2:aq-mode=3",
                                               "-pix_fmt", "yuv420p"])
    n_frames = int(round(total * FPS))
    for fi in range(n_frames):
        t = fi / FPS
        si = max(i for i, s in enumerate(scenes) if t >= s["t0"] - 1e-6)
        sc = scenes[si]
        prog = (t - sc["t0"]) / max(0.001, sc["t1"] - sc["t0"])

        # background with Ken Burns
        if si == 0:
            src = hero
            zoom = 1.0 + 0.07 * prog
            bias = 0.42
        elif si == 1:
            src = idea
            zoom = 1.0 + 0.05 * prog
            bias = 0.5
        elif si == 2:
            src = why
            zoom = 1.06 - 0.05 * prog
            bias = 0.45
        elif si == 3:
            src = hero
            zoom = 1.10 - 0.06 * prog
            bias = 0.5
        else:
            src = hero
            zoom = 1.04
            bias = 0.5
        base = cover(src, int(W * zoom), int(H * zoom), bias=bias)
        x0 = (base.width - W) // 2
        y0 = (base.height - H) // 2
        frame = base.crop((x0, y0, x0 + W, y0 + H))
        frame = vgrad_darken(frame)

        # particles
        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        tt = t
        xs = (px0 + pvx * tt) % W
        ys = (py0 + pvy * tt) % H
        for i in range(n_p):
            c = tuple(int(v * pbright[i]) for v in pcol[i])
            s = psz[i]
            d.ellipse((xs[i] - s, ys[i] - s, xs[i] + s, ys[i] + s), fill=c + (200,))
        if si == 4:
            halo_marks(d, W / 2, 1180, 320, 1600, np.random.default_rng(7), alpha=0.9)
        frame = Image.alpha_composite(frame.convert("RGBA"), overlay).convert("RGB")

        # text with fades
        tin = min(1.0, (t - sc["t0"]) / 0.55)
        tout = min(1.0, (sc["t1"] - t) / 0.45)
        s_txt = max(0.0, min(tin, tout))
        if s_txt > 0:
            lay = mask_alpha(layers[si], s_txt)
            frame = Image.alpha_composite(frame.convert("RGBA"), lay).convert("RGB")

        writer.append_data(np.asarray(frame))
        if fi % 100 == 0:
            print(f"frame {fi}/{n_frames}", flush=True)
    writer.close()

    # audio: pad + voice segments at measured offsets
    pad = OUT / "pad.wav"
    build_pad(total, pad)
    parts = ["-i", str(pad)]
    fc = ["[0:a]volume=0.16[pad]"]
    mixes = ["[pad]"]
    for i, s in enumerate(scenes):
        parts += ["-i", str(VOICE / f"seg-{i + 1}.mp3")]
        off = int(s["vstart"] * 1000)
        fc.append(f"[{i + 1}:a]adelay={off}|{off}[v{i}]")
        mixes.append(f"[v{i}]")
    fc.append("".join(mixes) + f"amix=inputs={len(mixes)}:duration=longest:normalize=0[out]")
    subprocess.run([FFMPEG, "-y", *parts, "-filter_complex", ";".join(fc),
                    "-map", "[out]", "-ar", "44100", "-ac", "2", str(OUT / "voice-track.wav")],
                   check=True, capture_output=True)

    final = OUT / "explainer-4k.mp4"
    subprocess.run([FFMPEG, "-y", "-i", str(tmp), "-i", str(OUT / "voice-track.wav"),
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", str(final)],
                   check=True, capture_output=True)
    small = OUT / "explainer-1080.mp4"
    subprocess.run([FFMPEG, "-y", "-i", str(final), "-vf", "scale=1080:1920",
                    "-c:v", "libx264", "-crf", "22", "-preset", "medium",
                    "-c:a", "copy", "-movflags", "+faststart", str(small)],
                   check=True, capture_output=True)

    imageio.get_reader(str(final)).get_data(n_frames // 2)
    Image.fromarray(imageio.get_reader(str(final)).get_data(30)).save(OUT / "poster.png", optimize=True)
    tmp.unlink()
    print("Done:", final, f"({total:.1f}s)")


if __name__ == "__main__":
    main()
