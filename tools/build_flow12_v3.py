#!/usr/bin/env python3
"""Reel 12 FLOW v3 — hand-drawn bend-and-slip method.

Correction vs v1/v2 (tools/build_flow12.py): YUDHO's *Grasping the Void*
(Steam workshop 3754093226) is a "12 frames digitally hand-drawn animation",
NOT a particle simulation. So v3 inverts the approach:
  * the drawn stipple image (12-flow-test.png) stays CRISP and intact
  * a smooth travelling warp bends/slips it (amplitude grows away from the
    star fingertip anchor, biggest in the sleeves), stepped at 12fps so it
    feels like frames being redrawn — the "boiling" hand-drawn wobble
  * only a thin layer of detach-streams (bright edge/star particles) flows
    on top, leaving clean trails — the form itself never dissolves to noise
  * star-burst rays pulse at the fingertip anchor

Output: assets/explainers/12-hold-the-world-lightly-flow/explainer-1080.mp4
        assets/explainers/12-hold-the-world-lightly-flow/poster.png
Usage:  .venv/bin/python tools/build_flow12_v3.py [--preview]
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
GAP, LEAD, END_HOLD = 0.45, 0.35, 1.2
N_STREAM = 2400
IVORY, SOURCE, HUE, STROKE = (255, 253, 248), (222, 212, 190), (185, 150, 255), (10, 8, 18)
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
    pad = (0.30 * np.sin(2 * np.pi * 110 * t) + 0.22 * np.sin(2 * np.pi * 164.8 * t + 0.6)
           + 0.16 * np.sin(2 * np.pi * 220 * t + 1.2) + 0.10 * np.sin(2 * np.pi * 329.6 * t + 2.0))
    pad *= (0.75 + 0.25 * np.sin(2 * np.pi * 0.09 * t)) * np.minimum(1.0, t / 2.5) \
        * np.minimum(1.0, (seconds - t) / 2.5)
    data = (np.clip(pad, -1, 1) * 12000).astype(np.int16)
    with wave.open(str(path), "w") as w_:
        w_.setnchannels(2); w_.setsampwidth(2); w_.setframerate(sr)
        w_.writeframes(np.repeat(data[:, None], 2, axis=1).tobytes())


class HandDrawnFlow:
    """Crisp drawn base + travelling bend warp (12fps stepped) + thin streams."""

    def __init__(self, seed=2037):
        self.rng = np.random.default_rng(seed)
        im = cover(Image.open(SRC_IMG).convert("RGB"), W, H)
        self.base = np.asarray(im).astype(np.float32)
        self.base_flat = self.base.reshape(-1, 3)
        lum = self.base.max(axis=2)
        bh = bw = 12
        small = lum[:H // bh * bh, :W // bw * bw].reshape(H // bh, bh, W // bw, bw).mean(axis=(1, 3))
        by, bx = np.unravel_index(int(np.argmax(small)), small.shape)
        self.sx, self.sy = float(bx * bw + 6), float(by * bh + 6)
        self.star = (self.sx, self.sy)
        # coarse warp grid (8px blocks, upscaled per frame)
        gy, gx = np.mgrid[0:H:8, 0:W:8].astype(np.float32)
        dist = np.hypot(gx - self.sx, gy - self.sy)
        self.amp = np.clip(2.0 + dist * 0.014, 2.0, 18.0)
        edge = np.minimum(np.minimum(gx, W - gx), np.minimum(gy, H - gy))
        self.amp = (self.amp * np.clip(edge / 70.0, 0.12, 1.0)).astype(np.float32)
        self.phase = (dist * 0.004 + gx * 0.0012 + gy * 0.0018).astype(np.float32)
        self.grid_x = np.tile(np.arange(W, dtype=np.float32), (H, 1))
        self.grid_y = np.tile(np.arange(H, dtype=np.float32)[:, None], (1, W))
        yy = np.arange(H, dtype=np.float32)
        self.text_profile = (1 - 0.55 * np.exp(-(((yy - 480) / 260.0) ** 2))).astype(np.float32)[:, None, None]
        # detach-stream particles sampled from bright marks (+ star cluster)
        cand = np.argwhere(lum > 60)
        self.cand = cand
        self.cand_col = self.base[cand[:, 0], cand[:, 1]] / 255.0
        pick = self.rng.integers(0, len(cand), N_STREAM)
        hx = cand[pick, 1].astype(np.float32); hy = cand[pick, 0].astype(np.float32)
        hcol = self.cand_col[pick].copy()
        n_star = 600
        hx[:n_star] = np.clip(self.sx + self.rng.normal(0, 55, n_star), 0, W - 1)
        hy[:n_star] = np.clip(self.sy + self.rng.normal(0, 55, n_star), 0, H - 1)
        hcol[:n_star] = np.array([0.85, 0.72, 1.0], np.float32)
        self.home_x, self.home_y, self.colour = hx, hy, hcol.astype(np.float32)
        d = np.hypot(hx - self.sx, hy - self.sy) + 1e-3
        self.out_x = (hx - self.sx) / d; self.out_y = (hy - self.sy) / d
        self.star_w = np.exp(-((d / 170.0) ** 2)).astype(np.float32)
        self.x, self.y = hx.copy(), hy.copy()
        self.phase_p = self.rng.uniform(0, 2 * np.pi, N_STREAM).astype(np.float32)
        self.life = self.rng.uniform(0.9, 2.2, N_STREAM).astype(np.float32)
        self.age = self.rng.uniform(0, 1, N_STREAM).astype(np.float32) * self.life
        self.canvas = np.zeros((H * W, 3), np.float32)
        self.n = N_STREAM
        self.t = 0.0
        self._tb = -1.0

    def _warp_frame(self, tb):
        w1 = 2 * np.pi / 2.4   # main bend period 2.4s
        w2 = 2 * np.pi / 1.7
        dx_c = self.amp * (np.sin(tb * w1 + self.phase)
                           + 0.35 * np.sin(tb * w2 - self.phase * 1.3))
        dy_c = self.amp * 0.70 * (np.cos(tb * w1 * 0.9 + self.phase * 0.8)
                                  + 0.35 * np.cos(tb * w2 * 1.1 - self.phase))
        dx = np.repeat(np.repeat(dx_c, 8, axis=0), 8, axis=1)[:H, :W]
        dy = np.repeat(np.repeat(dy_c, 8, axis=0), 8, axis=1)[:H, :W]
        xs = np.clip(self.grid_x + dx, 0, W - 1).astype(np.int32)
        ys = np.clip(self.grid_y + dy, 0, H - 1).astype(np.int32)
        return self.base_flat[(ys * W + xs).ravel()].reshape(H, W, 3)

    def step(self, dt=1 / FPS):
        self.t += dt
        tb = math.floor(self.t * 12) / 12.0
        if tb > self._tb:  # streams advance on the 12fps redraw clock
            elapsed = (tb - self._tb) * FPS if self._tb >= 0 else 2.0  # in frames
            self._tb = tb
            self.age += elapsed / FPS
            vx = 1.5 + 0.7 * np.sin(0.010 * self.y + tb * 3.0 + self.phase_p) \
                + self.out_x * self.star_w * 2.2
            vy = 0.85 + 0.6 * np.cos(0.009 * self.x + tb * 2.6) \
                + self.out_y * self.star_w * 2.2
            self.x += vx * elapsed; self.y += vy * elapsed
            dead = self.age > self.life
            if dead.any():
                k = int(dead.sum())
                pick = self.rng.integers(0, len(self.cand), k)
                self.home_x[dead] = self.cand[pick, 1]; self.home_y[dead] = self.cand[pick, 0]
                self.colour[dead] = self.cand_col[pick]
                self.x[dead] = self.home_x[dead]; self.y[dead] = self.home_y[dead]
                d = np.hypot(self.home_x[dead] - self.sx, self.home_y[dead] - self.sy) + 1e-3
                self.out_x[dead] = (self.home_x[dead] - self.sx) / d
                self.out_y[dead] = (self.home_y[dead] - self.sy) / d
                self.star_w[dead] = np.exp(-((d / 170.0) ** 2))
                self.age[dead] = 0
                self.life[dead] = self.rng.uniform(0.9, 2.2, k)
        # stamp streams every frame (positions hold between redraws)
        frac = self.age / self.life
        alpha = (np.clip(self.age / 0.25, 0, 1)
                 * np.where(frac < 0.7, 1.0, np.clip(1 - (frac - 0.7) / 0.3, 0, 1))
                 * (0.75 + 0.25 * np.sin(tb * 8 + self.phase_p * 5))).astype(np.float32)
        rx = np.clip(self.x.astype(np.int32), 0, W - 2)
        ry = np.clip(self.y.astype(np.int32), 0, H - 2)
        vals = (self.colour * (alpha * 150.0)[:, None]).astype(np.float32)
        self.canvas *= 0.84
        np.add.at(self.canvas, ry * W + rx, vals)

    def frame(self):
        tb = math.floor(self.t * 12) / 12.0
        arr = self._warp_frame(tb) * self.text_profile \
            + self.canvas.reshape(H, W, 3) * 0.9
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
        # pulsing star-burst rays at the fingertip anchor (12fps stepped)
        d = ImageDraw.Draw(im)
        pulse = 0.5 + 0.5 * math.sin(tb * 2 * math.pi / 2.4)
        for k in range(12):
            ang = math.tau * k / 12 + 0.13 * math.sin(tb * 1.3 + k)
            ln = (70 + 90 * pulse) * (1.0 if k % 2 == 0 else 0.55)
            x2 = self.sx + ln * math.cos(ang); y2 = self.sy + ln * math.sin(ang) * 0.92
            d.line([(self.sx, self.sy), (x2, y2)], fill=(215, 190, 255), width=2)
        return im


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
        [K("THE OPENING"), M("The \u012c\u015b\u0101 Upani\u1e63ad opens", 400, size=48), M("with a strange, generous line.", 480, fill=HUE, size=48), S("the first verse", 595)],
        [K("THE FIRST LINE"), M("The whole world is pervaded.", 400), M("So live in it.", 480, fill=HUE), S("live in it, lightly", 595)],
        [K("THE INSTRUCTION"), M("Enjoy through renunciation.", 400), M("Do not covet what is anyone's.", 480, fill=HUE), S("the Isha Upanishad, verse one", 595)],
        [K("THE MEANING"), M("It is not telling you to leave.", 400), M("It is telling you how to stay.", 480, fill=HUE), S("participate fully, hold loosely", 595)],
        [K("THE IMAGE"), M("Hold things like water,", 400), M("not like a fist.", 480, fill=HUE), S("like water in an open hand", 595)],
        [K("THE TRUTH"), M("Everything you hold is on loan.", 395, size=46), M("The years, the roles,", 465, fill=HUE, size=46), M("the people you love.", 535, fill=HUE, size=46), S("on loan \u2014 not owned", 615)],
        [M("\u201cThe Lord pervades all this.", 340, lh=80, size=55), M("Enjoy through renunciation.", 420, lh=80, size=55), M("Do not covet what is anyone's.\u201d", 500, lh=80, size=55, fill=HUE), S("\u2014 \u012c\u015b\u0101 Upani\u1e63ad 1", 605)],
        [K("THE PRACTICE"), M("Renunciation here is warmth,", 385, size=48), M("not coldness.", 460, fill=HUE, size=48), M("Loosen one grip today.", 535, size=44), S("just one is enough", 625)],
        [{"text": "@thethroneofwisdom", "y": 445, "size": 33, "font": SANS, "fill": IVORY, "stroke": 3},
         M("Follow \u2014 one Upanishad at a time.", 525, lh=45, size=35, fill=HUE),
         {"text": "THE UPANISHAD REELS", "y": 625, "size": 26, "font": SANS, "fill": SOURCE, "spaced": True, "spacing": 5, "stroke": 2}],
    ]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if args.preview:
        bounds, total = [0.0, 6.0], 6.0
    else:
        voice_files = trimmed_voice_files()
        durs = [wav_dur(f) for f in voice_files]
        print("trimmed durations:", [f"{d:.2f}" for d in durs], flush=True)
        bounds = [0.0]
        for i, d in enumerate(durs):
            bounds.append(bounds[-1] + d + LEAD + (END_HOLD if i == 9 else GAP))
        total = bounds[-1]
        print("bounds:", [f"{b:.2f}" for b in bounds], f"total={total:.2f}s", flush=True)
    layers = [text_layer(sc) for sc in make_scenes()]
    system = HandDrawnFlow()
    print(f"star at {system.star}, streams={system.n}", flush=True)
    for _ in range(50):
        system.step()
    tmp = OUT / ("preview-silent.mp4" if args.preview else "silent-1080.mp4")
    writer = imageio.get_writer(str(tmp), fps=FPS, codec="libx264", quality=None,
                                macro_block_size=1, ffmpeg_log_level="error",
                                output_params=["-crf", "28", "-preset", "medium", "-pix_fmt", "yuv420p"])
    n_frames = int(round(total * FPS))
    for fi in range(n_frames):
        t = fi / FPS
        system.step()
        frame = system.frame()
        if args.preview:
            s_txt = min(1.0, t / 0.8)
            frame = Image.alpha_composite(frame.convert("RGBA"), mask_alpha(layers[0], s_txt)).convert("RGB")
            if fi == int(3.0 * FPS):
                frame.save(OUT / "preview-frame.png", optimize=True)
            if fi == int(4.5 * FPS):
                frame.save(OUT / "preview-frame2.png", optimize=True)
        else:
            i = max(k for k in range(10) if t >= bounds[k] - 1e-6)
            tin = min(1.0, max(0.0, (t - bounds[i]) / 0.55))
            tout = min(1.0, max(0.0, (bounds[i + 1] - t) / 0.45))
            s_txt = min(tin, tout)
            if s_txt > 0:
                frame = Image.alpha_composite(frame.convert("RGBA"), mask_alpha(layers[i], s_txt)).convert("RGB")
            if fi == int((bounds[7] + 1.6) * FPS):
                frame.save(OUT / "poster.png", optimize=True)
        writer.append_data(np.asarray(frame))
        if fi % 150 == 0:
            print(f"frame {fi}/{n_frames}", flush=True)
    writer.close()
    if args.preview:
        print("preview:", tmp); return
    pad = OUT / "pad.wav"; build_pad(total, pad)
    vstarts = [bounds[i] + LEAD for i in range(10)]
    parts = ["-i", str(pad)]; fc = ["[0:a]volume=0.16[pad]"]; mixes = ["[pad]"]
    for i in range(10):
        parts += ["-i", str(voice_files[i])]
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
