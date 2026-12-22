#!/usr/bin/env python3
"""Cinematic explainer v2: The Fourth State (Mandukya Upanishad 3-7), ~42s.

Ten scenes with crossfades, Ken Burns motion, drifting stipple particles,
animated sound-ring pulses, and a mixed voiceover + ambient pad.

Voice segments live in assets/explainers/01-fourth-state-explained/voice/seg-1..10.mp3
(scene timings derive from their measured durations).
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
ART = ROOT / "assets" / "explainers" / "art"
HERO = ROOT / "assets" / "reel-art" / "01-the-fourth-state.png"
VIG_WHY = ROOT / "assets" / "carousel-art" / "01-the-fourth-state-why.png"
OUT = ROOT / "assets" / "explainers" / "01-fourth-state-explained"
VOICE = OUT / "voice"

W, H = 2160, 3840
FPS = 25
GAP = 0.5          # breathing room after each voice segment
LEAD = 0.25        # voice starts this long after a scene begins
END_HOLD = 1.4     # final hold after the CTA line
XFADE = 0.55       # crossfade between scenes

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


def pulse_rings(draw, t, cx, cy, n=4, maxr=1150, speed=300, spread=1.0):
    for k in range(n):
        r = ((t * speed * spread + k * maxr / n) % maxr)
        if r < 40:
            continue
        a = int(200 * (1 - r / maxr))
        m = max(36, int(2 * math.pi * r / 13))
        for j in range(m):
            ang = math.tau * j / m + k * 0.4
            x = cx + r * math.cos(ang)
            y = cy + r * math.sin(ang) * 0.94
            s = 2.1
            draw.ellipse((x - s, y - s, x + s, y + s), fill=(150, 110, 235, a))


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

    durs = [measure_mp3(VOICE / f"seg-{i}.mp3") for i in range(1, 11)]
    bounds = [0.0]
    for i, d in enumerate(durs):
        hold = END_HOLD if i == 9 else GAP
        bounds.append(bounds[-1] + d + LEAD + hold)
    total = bounds[-1]
    vstarts = [bounds[i] + LEAD for i in range(10)]
    print("bounds:", [f"{b:.2f}" for b in bounds], f"total={total:.2f}s", flush=True)

    hero = tint_art(Image.open(HERO).convert("RGB"))
    why = tint_art(Image.open(VIG_WHY).convert("RGB"))
    aum = tint_art(Image.open(ART / "aum.png").convert("RGB"))
    waking = tint_art(Image.open(ART / "waking.png").convert("RGB"))
    dreaming = tint_art(Image.open(ART / "dreaming.png").convert("RGB"))
    sleep = tint_art(Image.open(ART / "sleep.png").convert("RGB"))
    silence = tint_art(Image.open(ART / "silence.png").convert("RGB"))
    SRC = {"hero": hero, "why": why, "aum": aum, "waking": waking,
           "dreaming": dreaming, "sleep": sleep, "silence": silence}

    def K(text, y=1280):
        return {"text": text, "y": y, "size": 52, "font": SERIF, "fill": HUE,
                "spaced": True, "spacing": 10}

    def S(text, y):
        return {"text": text, "y": y, "size": 46, "font": SERIF, "fill": SOURCE}

    scenes = [
        {"bg": "hero", "z": (1.00, 1.07), "bias": 0.42, "fx": None, "text": [
            K("THE FOURTH STATE", 1180),
            {"text": "There's a state of you\nthat never sleeps.", "y": 1320, "size": 150,
             "font": SERIF_B, "fill": IVORY, "lh": 190},
            S("M\u0101\u1e47\u1e0dkya Upani\u1e63ad 3\u20137", 1810)]},
        {"bg": "aum", "z": (1.02, 1.10), "bias": 0.5, "fx": "rings", "text": [
            K("ONE SOUND \u00b7 AUM"),
            {"text": "Your whole life\nis one sound: AUM.", "y": 1420, "size": 92,
             "font": SERIF, "fill": IVORY, "lh": 132},
            S("M\u0101\u1e47\u1e0dkya Upani\u1e63ad 3\u20137", 1800)]},
        {"bg": "waking", "z": (1.06, 1.00), "bias": 0.5, "fx": None, "text": [
            K("A \u00b7 WAKING"),
            {"text": "What you see,\nright now.", "y": 1440, "size": 92,
             "font": SERIF, "fill": IVORY, "lh": 132},
            S("the outward-facing state", 1810)]},
        {"bg": "dreaming", "z": (1.00, 1.06), "bias": 0.45, "fx": None, "text": [
            K("U \u00b7 DREAMING"),
            {"text": "The world behind\nclosed eyes.", "y": 1440, "size": 92,
             "font": SERIF, "fill": IVORY, "lh": 132},
            S("made of memory and desire", 1810)]},
        {"bg": "sleep", "z": (1.02, 1.05), "bias": 0.55, "fx": None, "dim": 0.45, "text": [
            K("M \u00b7 DEEP SLEEP"),
            {"text": "Silence,\nwithout dreams.", "y": 1440, "size": 92,
             "font": SERIF, "fill": IVORY, "lh": 132},
            S("no self, no world, no wanting", 1810)]},
        {"bg": "silence", "z": (1.00, 1.08), "bias": 0.5, "fx": "pulse", "text": [
            K("THE FOURTH"),
            {"text": "The silence after\nthe sound ends.", "y": 1440, "size": 92,
             "font": SERIF, "fill": IVORY, "lh": 132},
            S("AUM has one part that is not a sound", 1810)]},
        {"bg": "why", "z": (1.08, 1.02), "bias": 0.45, "fx": None, "text": [
            K("TUR\u012aYA \u00b7 THE FOURTH"),
            {"text": "Not asleep. Not awake.", "y": 1420, "size": 88,
             "font": SERIF_B, "fill": IVORY, "lh": 128},
            {"text": "Awareness itself.", "y": 1570, "size": 88,
             "font": SERIF_B, "fill": HUE, "lh": 128},
            S("the witness of all three", 1800)]},
        {"bg": "aum", "z": (1.16, 1.00), "bias": 0.5, "fx": None, "text": [
            {"text": "It never sleeps,", "y": 1440, "size": 120,
             "font": SERIF_B, "fill": IVORY, "lh": 165},
            {"text": "so it cannot be lost.", "y": 1620, "size": 120,
             "font": SERIF_B, "fill": HUE, "lh": 165}]},
        {"bg": "hero", "z": (1.06, 1.00), "bias": 0.47, "fx": None, "text": [
            {"text": "\u201cYou were never\nthe weather.", "y": 1310, "size": 116,
             "font": SERIF_B, "fill": IVORY, "lh": 168},
            {"text": "You are the sky.\u201d", "y": 1660, "size": 116,
             "font": SERIF_B, "fill": HUE, "lh": 168},
            S("\u2014 M\u0101\u1e47\u1e0dkya Upani\u1e63ad 3\u20137", 1930)]},
        {"bg": "hero", "z": (1.02, 1.02), "bias": 0.5, "fx": "halo", "text": [
            {"text": "@thethroneofwisdom", "y": 1520, "size": 60,
             "font": SERIF, "fill": IVORY},
            {"text": "Follow \u2014 one Upanishad at a time.", "y": 1660, "size": 64,
             "font": SERIF_B, "fill": HUE},
            {"text": "THE UPANISHAD REELS", "y": 1810, "size": 44, "font": SERIF,
             "fill": SOURCE, "spaced": True, "spacing": 8}]},
    ]
    layers = [text_layer(sc["text"]) for sc in scenes]

    rng = np.random.default_rng(2026)
    n_p = 5200
    px0 = rng.uniform(0, W, n_p)
    py0 = rng.uniform(0, H, n_p)
    pvx = rng.uniform(-9, 9, n_p)
    pvy = rng.uniform(-16, -3, n_p)
    psz = rng.uniform(0.8, 2.6, n_p)
    pcol = ramp_colour(rng.random(n_p), RAMP)
    pbright = rng.uniform(0.25, 1.0, n_p)

    def render(i, t):
        sc = scenes[i]
        local = t - bounds[i]
        dur = max(0.001, bounds[i + 1] - bounds[i])
        prog = min(1.0, max(0.0, local / dur))
        z0, z1 = sc["z"]
        zoom = z0 + (z1 - z0) * prog
        base = cover(SRC[sc["bg"]], int(W * zoom), int(H * zoom), bias=sc["bias"])
        x0 = (base.width - W) // 2
        y0 = (base.height - H) // 2
        frame = vgrad_darken(base.crop((x0, y0, x0 + W, y0 + H)))

        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(overlay)
        xs = (px0 + pvx * t) % W
        ys = (py0 + pvy * t) % H
        dim = sc.get("dim", 1.0)
        for j in range(n_p):
            c = tuple(int(v * pbright[j] * dim) for v in pcol[j])
            s = psz[j]
            d.ellipse((xs[j] - s, ys[j] - s, xs[j] + s, ys[j] + s), fill=c + (200,))
        if sc["fx"] == "rings":
            pulse_rings(d, local, W / 2, H * 0.42, n=5, maxr=1250, speed=330)
        elif sc["fx"] == "pulse":
            pulse_rings(d, local, W / 2, H * 0.5, n=2, maxr=520, speed=90, spread=0.8)
        elif sc["fx"] == "halo":
            halo_marks(d, W / 2, 1180, 320, 1600, np.random.default_rng(7), alpha=0.9)
        frame = Image.alpha_composite(frame.convert("RGBA"), overlay).convert("RGB")

        tin = min(1.0, max(0.0, local / 0.55))
        tout = min(1.0, max(0.0, (bounds[i + 1] - t) / 0.45))
        s_txt = min(tin, tout)
        if s_txt > 0:
            lay = mask_alpha(layers[i], s_txt)
            frame = Image.alpha_composite(frame.convert("RGBA"), lay).convert("RGB")
        return frame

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
        i = max(k for k in range(10) if t >= bounds[k] - 1e-6)
        cur = render(i, t)
        half = XFADE / 2
        if i > 0 and t < bounds[i] + half:
            k = (t - (bounds[i] - half)) / XFADE
            k = min(1.0, max(0.0, k))
            prev = render(i - 1, t)
            cur = Image.blend(prev, cur, k)
        writer.append_data(np.asarray(cur))
        if fi % 150 == 0:
            print(f"frame {fi}/{n_frames}", flush=True)
    writer.close()

    pad = OUT / "pad.wav"
    build_pad(total, pad)
    parts = ["-i", str(pad)]
    fc = ["[0:a]volume=0.16[pad]"]
    mixes = ["[pad]"]
    for i in range(10):
        parts += ["-i", str(VOICE / f"seg-{i + 1}.mp3")]
        off = int(vstarts[i] * 1000)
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

    reader = imageio.get_reader(str(final))
    poster_t = bounds[8] + 1.4
    Image.fromarray(reader.get_data(int(poster_t * FPS))).save(OUT / "poster.png", optimize=True)
    reader.close()
    tmp.unlink()
    (OUT / "pad.wav").unlink(missing_ok=True)
    print("Done:", final, f"({total:.1f}s)")


if __name__ == "__main__":
    main()
