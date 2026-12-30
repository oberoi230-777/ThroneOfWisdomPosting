#!/usr/bin/env python3
"""Cinematic explainer: Hold the World Lightly (Isa Upanishad 1), ~42s.

Ten scenes with crossfades, Ken Burns motion, drifting stipple particles,
animated ring pulses, and a mixed voiceover + ambient pad.
Purple identity to match reels 01,02,08,09,13,15,16,17,18. Heavy sans-serif outlined text.

Voice segments live in assets/explainers/12-hold-the-world-lightly-explained/voice/seg-1..10.mp3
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
REEL_ART = ROOT / "assets" / "reel-art"
CAR_ART = ROOT / "assets" / "carousel-art"
HERO = next(iter(sorted(REEL_ART.glob("12-*.png"))))
VIG_IDEA = next(iter(sorted(CAR_ART.glob("12-*-idea.png"))))
VIG_WHY = next(iter(sorted(CAR_ART.glob("12-*-why.png"))))
OUT = ROOT / "assets" / "explainers" / "12-hold-the-world-lightly-explained"
VOICE = OUT / "voice"

W, H = 2160, 3840
FPS = 25
GAP = 0.45
LEAD = 0.35
END_HOLD = 1.2
XFADE = 0.55

IVORY = (255, 253, 248)
SOURCE = (222, 212, 190)
HUE = (185, 150, 255)       # purple accent
STROKE = (10, 8, 18)
RAMP = [(84, 50, 165), (150, 110, 235), (218, 194, 255)]   # purple ramp

FD = "/usr/share/fonts/truetype/dejavu/"
SANS = FD + "DejaVuSans.ttf"
SANS_B = FD + "DejaVuSans-Bold.ttf"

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


def vgrad_darken(im, top_rows=700, bot_rows=900, top_k=0.35, mid_k=0.58, bot_k=0.30):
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
        font = ImageFont.truetype(it.get("font", SANS), it["size"])
        stroke = it.get("stroke", 5)
        raw = it["text"] if isinstance(it["text"], list) else [it["text"]]
        lines = []
        for r in raw:
            lines.extend(r.split("\n"))
        y = it["y"]
        for ln in lines:
            kw = dict(font=font, fill=it["fill"],
                      stroke_width=stroke, stroke_fill=STROKE)
            if it.get("spaced"):
                widths = [d.textlength(ch, font=font) for ch in ln]
                total = sum(widths) + it.get("spacing", 6) * max(0, len(ln) - 1)
                x = (w - total) / 2
                for ch, cw in zip(ln, widths):
                    d.text((x, y), ch, **kw)
                    x += cw + it.get("spacing", 6)
            else:
                tw_ = d.textlength(ln, font=font)
                d.text(((w - tw_) / 2, y), ln, **kw)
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


def trimmed_voice_files():
    """Decode each seg and trim leading/trailing silence (exact sync)."""
    d = OUT / "voice-trimmed"; d.mkdir(parents=True, exist_ok=True)
    files = []
    for i in range(1, 11):
        out = d / f"seg-{i}.wav"
        subprocess.run([FFMPEG, "-y", "-i", str(VOICE / f"seg-{i}.mp3"), "-af",
                        "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,"
                        "areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,areverse",
                        "-ar", "44100", "-ac", "2", str(out)], check=True, capture_output=True)
        files.append(out)
    return files


def wav_dur(path):
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()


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

    voice_files = trimmed_voice_files()
    durs = [wav_dur(f) for f in voice_files]
    print("trimmed durations:", [f"{d:.2f}" for d in durs], flush=True)
    bounds = [0.0]
    for i, d in enumerate(durs):
        hold = END_HOLD if i == 9 else GAP
        bounds.append(bounds[-1] + d + LEAD + hold)
    total = bounds[-1]
    vstarts = [bounds[i] + LEAD for i in range(10)]
    print("bounds:", [f"{b:.2f}" for b in bounds], f"total={total:.2f}s", flush=True)

    hero = tint_art(Image.open(HERO).convert("RGB"))
    idea = tint_art(Image.open(VIG_IDEA).convert("RGB"))
    why = tint_art(Image.open(VIG_WHY).convert("RGB"))
    hands = tint_art(Image.open(ART / "12-hands.png").convert("RGB"))
    leaves = tint_art(Image.open(ART / "12-leaves.png").convert("RGB"))
    fist = tint_art(Image.open(ART / "12-fist.png").convert("RGB"))
    openhand = tint_art(Image.open(ART / "12-openhand.png").convert("RGB"))
    SRC = {"hero": hero, "idea": idea, "why": why, "hands": hands,
           "leaves": leaves, "fist": fist, "openhand": openhand}

    def K(text, y=1270):
        return {"text": text, "y": y, "size": 58, "font": SANS_B, "fill": HUE,
                "spaced": True, "spacing": 11, "stroke": 4}

    def S(text, y):
        return {"text": text, "y": y, "size": 54, "font": SANS, "fill": SOURCE,
                "stroke": 4}

    def M(text, y, lh=150, size=104, fill=IVORY, font=SANS_B):
        return {"text": text, "y": y, "size": size, "font": font, "fill": fill,
                "lh": lh, "stroke": 6}

    scenes = [
        {"bg": "hands", "z": (1.00, 1.07), "bias": 0.42, "fx": "rings", "text": [
            K("HOLD THE WORLD LIGHTLY", 1160),
            M("You can live in the world\nwithout being owned by it.", 1300, lh=200, size=140),
            S("\u012c\u015b\u0101 Upani\u1e63ad 1", 1810)]},
        {"bg": "leaves", "z": (1.02, 1.10), "bias": 0.5, "fx": "pulse", "text": [
            K("THE OPENING"),
            M("The \u012c\u015b\u0101 Upani\u1e63ad opens", 1420, size=96),
            M("with a strange, generous line.", 1580, fill=HUE, size=96),
            S("the first verse", 1810)]},
        {"bg": "fist", "z": (1.04, 1.00), "bias": 0.5, "fx": "halo", "text": [
            K("THE FIRST LINE"),
            M("The whole world is pervaded.", 1420),
            M("So live in it.", 1580, fill=HUE),
            S("live in it, lightly", 1810)]},
        {"bg": "openhand", "z": (1.00, 1.06), "bias": 0.45, "fx": "rings", "text": [
            K("THE INSTRUCTION"),
            M("Enjoy through renunciation.", 1420),
            M("Do not covet what is anyone's.", 1580, fill=HUE),
            S("the Isha Upanishad, verse one", 1810)]},
        {"bg": "hands", "z": (1.06, 1.00), "bias": 0.5, "fx": None, "text": [
            K("THE MEANING"),
            M("It is not telling you to leave.", 1420),
            M("It is telling you how to stay.", 1580, fill=HUE),
            S("participate fully, hold loosely", 1810)]},
        {"bg": "leaves", "z": (1.02, 1.05), "bias": 0.5, "fx": "pulse", "text": [
            K("THE IMAGE"),
            M("Hold things like water,", 1420),
            M("not like a fist.", 1580, fill=HUE),
            S("like water in an open hand", 1810)]},
        {"bg": "fist", "z": (1.08, 1.02), "bias": 0.45, "fx": "halo", "text": [
            K("THE TRUTH"),
            M("Everything you hold is on loan.", 1400, size=92),
            M("The years, the roles,", 1540, fill=HUE, size=92),
            M("the people you love.", 1680, fill=HUE, size=92),
            S("on loan \u2014 not owned", 1920)]},
        {"bg": "openhand", "z": (1.16, 1.00), "bias": 0.5, "fx": None, "text": [
            M("\u201cThe Lord pervades all this.", 1300, lh=160, size=110),
            M("Enjoy through renunciation.", 1460, lh=160, size=110),
            M("Do not covet what is anyone's.\u201d", 1620, lh=160, size=110, fill=HUE),
            S("\u2014 \u012c\u015b\u0101 Upani\u1e63ad 1", 1820)]},
        {"bg": "openhand", "z": (1.10, 1.02), "bias": 0.5, "fx": "halo", "text": [
            K("THE PRACTICE"),
            M("Renunciation here is warmth,", 1400, size=96),
            M("not coldness.", 1540, fill=HUE, size=96),
            M("Loosen one grip today.", 1680, size=88),
            S("just one is enough", 1880)]},
        {"bg": "hands", "z": (1.02, 1.02), "bias": 0.5, "fx": "rings", "text": [
            {"text": "@thethroneofwisdom", "y": 1510, "size": 66, "font": SANS,
             "fill": IVORY, "stroke": 5},
            M("Follow \u2014 one Upanishad at a time.", 1670, lh=90, size=70, fill=HUE),
            {"text": "THE UPANISHAD REELS", "y": 1830, "size": 52, "font": SANS,
             "fill": SOURCE, "spaced": True, "spacing": 9, "stroke": 4}]},
   ]
    layers = [text_layer(sc["text"]) for sc in scenes]

    rng = np.random.default_rng(2037)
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
        for j in range(n_p):
            c = tuple(int(v * pbright[j]) for v in pcol[j])
            s = psz[j]
            d.ellipse((xs[j] - s, ys[j] - s, xs[j] + s, ys[j] + s), fill=c + (200,))
        if sc["fx"] == "rings":
            pulse_rings(d, local, W / 2, H * 0.42, n=5, maxr=1250, speed=330)
        elif sc["fx"] == "pulse":
            pulse_rings(d, local, W / 2, H * 0.5, n=2, maxr=520, speed=90, spread=0.8)
        elif sc["fx"] == "halo":
            halo_marks(d, W / 2, 1180, 320, 1600, np.random.default_rng(9), alpha=0.9)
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
        parts += ["-i", str(voice_files[i])]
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
    poster_t = bounds[7] + 1.6
    Image.fromarray(reader.get_data(int(poster_t * FPS))).save(OUT / "poster.png", optimize=True)
    reader.close()
    tmp.unlink()
    (OUT / "pad.wav").unlink(missing_ok=True)
    (OUT / "voice-track.wav").unlink(missing_ok=True)
    print("Done:", final, f"({total:.1f}s)")


if __name__ == "__main__":
    main()
