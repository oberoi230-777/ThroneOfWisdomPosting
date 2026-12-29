#!/usr/bin/env python3
"""Reel 12 FLOW version — particle flow-field proof of concept.

Unlike build_explainer12.py (static art + Ken Burns zoom + ambient dust),
here the subject itself is a living system of streak-particles sampled from
assets/explainers/art/12-flow-test.png:
  * particles stream along a wind flow-field following the form's contours
  * the whole form bends/slips with a 12fps hand-drawn "boiling" wobble
  * edges fray: particles detach, trail away, dissolve, then regather
  * fingertip particles burst outward from the star-point, then settle
A persistent decaying canvas turns point stamps into comet-like streaks.

Output (1080x1920 preview reel, same narration + text beats as Explainer 12):
  assets/explainers/12-hold-the-world-lightly-flow/explainer-1080.mp4
  assets/explainers/12-hold-the-world-lightly-flow/poster.png

Usage:
  .venv/bin/python tools/build_flow12.py             # full ~44s reel
  .venv/bin/python tools/build_flow12.py --preview   # 6s silent test clip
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
SRC_IMG = ROOT / "assets" / "explainers" / "art" / "12-flow-test.png"
VOICE = ROOT / "assets" / "explainers" / "12-hold-the-world-lightly-explained" / "voice"
OUT = ROOT / "assets" / "explainers" / "12-hold-the-world-lightly-flow"

W, H = 1080, 1920
FPS = 25
GAP, LEAD, END_HOLD, XFADE = 0.4, 0.25, 1.2, 0.55
N_FORM, N_AMBIENT = 24000, 900

IVORY = (255, 253, 248)
SOURCE = (222, 212, 190)
HUE = (185, 150, 255)
STROKE = (10, 8, 18)
FD = "/usr/share/fonts/truetype/dejavu/"
SANS, SANS_B = FD + "DejaVuSans.ttf", FD + "DejaVuSans-Bold.ttf"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def cover(im, tw, th):
    s = max(tw / im.width, th / im.height)
    nw, nh = int(math.ceil(im.width * s)), int(math.ceil(im.height * s))
    im = im.resize((nw, nh), Image.LANCZOS)
    x, y = (nw - tw) // 2, (nh - th) // 2
    return im.crop((x, y, x + tw, y + th))


def measure_mp3(path):
    r = subprocess.run([FFMPEG, "-i", str(path)], capture_output=True, text=True)
    m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", r.stderr)
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def build_pad(seconds, path):
    sr = 44100
    t = np.arange(int(seconds * sr)) / sr
    pad = (0.30 * np.sin(2 * np.pi * 110 * t) + 0.22 * np.sin(2 * np.pi * 164.8 * t + 0.6)
           + 0.16 * np.sin(2 * np.pi * 220 * t + 1.2) + 0.10 * np.sin(2 * np.pi * 329.6 * t + 2.0))
    pad *= (0.75 + 0.25 * np.sin(2 * np.pi * 0.09 * t)) * np.minimum(1.0, t / 2.5) \
        * np.minimum(1.0, (seconds - t) / 2.5)
    data = (np.clip(pad, -1, 1) * 12000).astype(np.int16)
    with wave.open(str(path), "w") as w_:
        w_.setnchannels(2); w_.setsampwidth(2); w_.setframerate(sr)
        w_.writeframes(np.repeat(data[:, None], 2, axis=1).tobytes())


# ---------------- particle system ----------------
class FlowParticles:
    def __init__(self, seed=2037):
        rng = np.random.default_rng(seed)
        self.rng = rng
        im = cover(Image.open(SRC_IMG).convert("RGB"), W, H)
        a = np.asarray(im).astype(np.float32)
        lum = a.max(axis=2)
        # star-burst focal point = densest bright block (12px means), not a stray white pixel
        bh = bw = 12
        small = lum[:H // bh * bh, :W // bw * bw].reshape(H // bh, bh, W // bw, bw).mean(axis=(1, 3))
        by, bx = np.unravel_index(int(np.argmax(small)), small.shape)
        sx, sy = float(bx * bw + 6), float(by * bh + 6)
        self.star = (sx, sy)
        # darken the upper text zone so burnt-in words stay crisp over the flow
        yy = np.arange(H, dtype=np.float32)
        self.text_profile = (1 - 0.55 * np.exp(-(((yy - 480) / 260.0) ** 2))).astype(np.float32)[:, None, None]
        cand = np.argwhere(lum > 42)
        weights = lum[lum > 42] ** 1.5
        pick = rng.choice(len(cand), size=N_FORM, replace=True, p=weights / weights.sum())
        hy = cand[pick, 0].astype(np.float32)
        hx = cand[pick, 1].astype(np.float32)
        col = a[cand[pick, 0], cand[pick, 1]] / 255.0
        # ambient stray particles across the void
        ax = rng.uniform(0, W, N_AMBIENT).astype(np.float32)
        ay = rng.uniform(0, H, N_AMBIENT).astype(np.float32)
        acol = np.tile(np.array([0.45, 0.32, 0.85], np.float32), (N_AMBIENT, 1)) \
            * rng.uniform(0.25, 0.6, (N_AMBIENT, 1)).astype(np.float32)
        self.home_x = np.concatenate([hx, ax]); self.home_y = np.concatenate([hy, ay])
        self.colour = np.concatenate([col, acol]).astype(np.float32)
        d = np.hypot(self.home_x - sx, self.home_y - sy) + 1e-3
        self.out_x = (self.home_x - sx) / d; self.out_y = (self.home_y - sy) / d
        self.star_w = np.exp(-((d / 140.0) ** 2)).astype(np.float32)
        self.star_w[N_FORM:] = 0.0
        self.n = len(self.home_x)
        self.x = self.home_x.copy(); self.y = self.home_y.copy()
        self.phase = rng.uniform(0, 2 * np.pi, self.n).astype(np.float32)
        self.life = rng.uniform(2.5, 6.0, self.n).astype(np.float32)
        self.age = rng.uniform(0, 1, self.n).astype(np.float32) * self.life
        self.canvas = np.zeros((H * W, 3), np.float32)
        self.t = 0.0

    def step(self, dt=1 / FPS):
        self.t += dt
        tb = math.floor(self.t * 12) / 12.0          # 12fps boiling clock
        self.age += dt
        frac = self.age / self.life
        # spring back to home while attached; release during last 30% of life
        spring = np.where(frac < 0.70, 0.20,
                          0.20 * np.clip(1 - (frac - 0.70) / 0.30, 0, 1) ** 2).astype(np.float32)
        # wind flow-field (down-right stream + curl-ish undulation)
        vx = 0.55 + 0.35 * np.sin(0.011 * self.y + tb * 1.8 + 0.004 * self.x) \
            + 0.20 * np.sin(0.006 * self.x - tb * 1.2 + self.phase * 0.15)
        vy = 0.30 + 0.35 * np.cos(0.009 * self.x + tb * 1.5) \
            + 0.18 * np.sin(0.013 * self.y - tb * 1.1)
        # fingertip burst: outward from the star point
        vx = vx * (1 - self.star_w) + (self.out_x * 1.7 + vx * 0.3) * self.star_w
        vy = vy * (1 - self.star_w) + (self.out_y * 1.7 + vy * 0.3) * self.star_w
        # detached particles accelerate away on the wind
        det = np.clip((frac - 0.70) / 0.30, 0, 1).astype(np.float32)
        vx *= (1 + 1.2 * det); vy *= (1 + 1.2 * det)
        self.x += vx + (self.home_x - self.x) * spring
        self.y += vy + (self.home_y - self.y) * spring
        # respawn at home
        dead = self.age > self.life
        if dead.any():
            self.x[dead] = self.home_x[dead]; self.y[dead] = self.home_y[dead]
            self.age[dead] = 0
            self.life[dead] = self.rng.uniform(2.5, 6.0, int(dead.sum()))
            frac = self.age / self.life
        # render: boiling jitter (12fps) + fade in/out + decay trails
        jx = 0.9 * np.sin(tb * 3.1 + self.phase * 3.0)
        jy = 0.9 * np.cos(tb * 2.7 + self.phase * 2.0)
        fade_in = np.clip(self.age / 0.45, 0, 1)
        fade_out = np.where(frac < 0.75, 1.0, np.clip(1 - (frac - 0.75) / 0.25, 0, 1))
        flick = 0.72 + 0.28 * np.sin(tb * 9.0 + self.phase * 5.0)
        alpha = (fade_in * fade_out * flick).astype(np.float32)
        rx = np.clip((self.x + jx).astype(np.int32), 0, W - 2)
        ry = np.clip((self.y + jy).astype(np.int32), 0, H - 2)
        base = ry * W + rx
        vals = (self.colour * (alpha * 230.0)[:, None]).astype(np.float32)
        self.canvas *= 0.90
        np.add.at(self.canvas, base, vals)
        np.add.at(self.canvas, base + 1, vals * 0.55)
        np.add.at(self.canvas, base + W, vals * 0.55)

    def frame(self):
        arr = self.canvas.reshape(H, W, 3) * self.text_profile
        return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


# ---------------- text (scaled x0.5 from Explainer 12) ----------------
def text_layer(items):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for it in items:
        font = ImageFont.truetype(it.get("font", SANS), it["size"])
        raw = it["text"] if isinstance(it["text"], list) else [it["text"]]
        lines = []
        for r in raw:
            lines.extend(r.split("\n"))
        y = it["y"]
        for ln in lines:
            kw = dict(font=font, fill=it["fill"], stroke_width=it.get("stroke", 3), stroke_fill=STROKE)
            if it.get("spaced"):
                widths = [d.textlength(ch, font=font) for ch in ln]
                total = sum(widths) + it.get("spacing", 5) * max(0, len(ln) - 1)
                x = (W - total) / 2
                for ch, cw in zip(ln, widths):
                    d.text((x, y), ch, **kw); x += cw + it.get("spacing", 5)
            else:
                d.text(((W - d.textlength(ln, font=font)) / 2, y), ln, **kw)
            y += it.get("lh", int(it["size"] * 1.35))
    return im


def mask_alpha(layer, s):
    if s >= 1.0:
        return layer
    out = layer.copy()
    a = np.asarray(out).astype(np.float32); a[:, :, 3] *= s
    return Image.fromarray(a.astype(np.uint8))


def make_scenes():
    def K(text, y=315): return {"text": text, "y": y, "size": 29, "font": SANS_B, "fill": HUE, "spaced": True, "spacing": 6, "stroke": 2}
    def S(text, y): return {"text": text, "y": y, "size": 27, "font": SANS, "fill": SOURCE, "stroke": 2}
    def M(text, y, lh=75, size=52, fill=IVORY): return {"text": text, "y": y, "size": size, "font": SANS_B, "fill": fill, "lh": lh, "stroke": 3}
    return [
        [K("HOLD THE WORLD LIGHTLY", 300), M("You can live in the world\nwithout being owned by it.", 360, lh=100, size=70), S("\u012c\u015b\u0101 Upani\u1e63ad 1", 565)],
        [K("THE OPENING"), M("The whole world is pervaded.", 400), M("So live in it.", 480, fill=HUE), S("a strange, generous line", 595)],
        [K("THE INSTRUCTION"), M("Enjoy through renunciation.", 400), M("Do not covet what is anyone's.", 480, fill=HUE), S("the Isha Upanishad, verse one", 595)],
        [K("THE MEANING"), M("It is not telling you to leave.", 400), M("It is telling you how to stay.", 480, fill=HUE), S("participate fully, hold loosely", 595)],
        [K("THE IMAGE"), M("Hold things like water,", 400), M("not like a fist.", 480, fill=HUE), S("everything you hold is on loan", 595)],
        [K("THE TRUTH"), M("The years, the roles,", 400), M("the people you love.", 480, fill=HUE), S("they are guests, not possessions", 595)],
        [K("THE SHAPE OF IT"), M("Renunciation here is warmth,\nnot coldness.", 400, lh=100, size=60), S("you enjoy more by strangling less", 595)],
        [M("\u201cThe Lord pervades all this.", 340, lh=80, size=55), M("Enjoy through renunciation.", 420, lh=80, size=55), M("Do not covet what is anyone's.\u201d", 500, lh=80, size=55, fill=HUE), S("\u2014 \u012c\u015b\u0101 Upani\u1e63ad 1", 605)],
        [K("THE PRACTICE"), M("Loosen one grip today.", 390, size=56), M("Notice the world in an open hand.", 470, fill=HUE, size=56), S("just one is enough", 595)],
        [{"text": "@thethroneofwisdom", "y": 445, "size": 33, "font": SANS, "fill": IVORY, "stroke": 3},
         M("Follow \u2014 one Upanishad at a time.", 525, lh=45, size=35, fill=HUE),
         {"text": "THE UPANISHAD REELS", "y": 625, "size": 26, "font": SANS, "fill": SOURCE, "spaced": True, "spacing": 5, "stroke": 2}],
    ]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true", help="render 6s silent clip only")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    if args.preview:
        bounds = [0.0, 6.0]; total = 6.0; vstarts = [0.25]
    else:
        durs = [measure_mp3(VOICE / f"seg-{i}.mp3") for i in range(1, 11)]
        bounds = [0.0]
        for i, d in enumerate(durs):
            bounds.append(bounds[-1] + d + LEAD + (END_HOLD if i == 9 else GAP))
        total = bounds[-1]
        vstarts = [bounds[i] + LEAD for i in range(10)]
        print("bounds:", [f"{b:.2f}" for b in bounds], f"total={total:.2f}s", flush=True)

    layers = [text_layer(sc) for sc in make_scenes()]
    system = FlowParticles()
    print(f"star at {system.star}, particles={system.n}", flush=True)
    for _ in range(75):                      # warm-up so streams/trails develop
        system.step()

    tmp = OUT / ("preview-silent.mp4" if args.preview else "silent-1080.mp4")
    writer = imageio.get_writer(str(tmp), fps=FPS, codec="libx264", quality=None,
                                macro_block_size=1, ffmpeg_log_level="error",
                                output_params=["-crf", "28", "-preset", "medium",
                                               "-pix_fmt", "yuv420p"])
    n_frames = int(round(total * FPS))
    for fi in range(n_frames):
        t = fi / FPS
        system.step()
        frame = system.frame()
        if not args.preview:
            i = max(k for k in range(10) if t >= bounds[k] - 1e-6)
            # crossfade text video-style: fade text in/out at scene edges
            tin = min(1.0, max(0.0, (t - bounds[i]) / 0.55))
            tout = min(1.0, max(0.0, (bounds[i + 1] - t) / 0.45))
            s_txt = min(tin, tout)
            if s_txt > 0:
                frame = Image.alpha_composite(frame.convert("RGBA"), mask_alpha(layers[i], s_txt)).convert("RGB")
            if fi == int((bounds[7] + 1.6) * FPS):
                frame.save(OUT / "poster.png", optimize=True)
            if args.preview:
                pass
        else:
            # preview gets the hook text so the look can be judged with type
            s_txt = min(1.0, t / 0.8)
            frame = Image.alpha_composite(frame.convert("RGBA"), mask_alpha(layers[0], s_txt)).convert("RGB")
            if fi == int(3.0 * FPS):
                frame.save(OUT / "preview-frame.png", optimize=True)
        writer.append_data(np.asarray(frame))
        if fi % 150 == 0:
            print(f"frame {fi}/{n_frames}", flush=True)
    writer.close()
    if args.preview:
        print("preview:", tmp); return

    pad = OUT / "pad.wav"; build_pad(total, pad)
    parts = ["-i", str(pad)]; fc = ["[0:a]volume=0.16[pad]"]; mixes = ["[pad]"]
    for i in range(10):
        parts += ["-i", str(VOICE / f"seg-{i + 1}.mp3")]
        off = int(vstarts[i] * 1000)
        fc.append(f"[{i + 1}:a]adelay={off}|{off}[v{i}]"); mixes.append(f"[v{i}]")
    fc.append("".join(mixes) + f"amix=inputs={len(mixes)}:duration=longest:normalize=0[out]")
    subprocess.run([FFMPEG, "-y", *parts, "-filter_complex", ";".join(fc), "-map", "[out]",
                    "-ar", "44100", "-ac", "2", str(OUT / "voice-track.wav")], check=True, capture_output=True)
    final = OUT / "explainer-1080.mp4"
    subprocess.run([FFMPEG, "-y", "-i", str(tmp), "-i", str(OUT / "voice-track.wav"),
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(final)],
                   check=True, capture_output=True)
    tmp.unlink()
    for p in ("pad.wav", "voice-track.wav"):
        (OUT / p).unlink(missing_ok=True)
    print("Done:", final, f"({total:.1f}s)")


if __name__ == "__main__":
    main()
