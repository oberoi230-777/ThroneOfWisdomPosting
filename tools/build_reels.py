#!/usr/bin/env python3
"""Build 20 Upanishad reel packages: fine-etch base stills, seamless particle
loops (GIF + MP4) and text covers.

Uses the generated hero art in assets/reel-art/ when present; otherwise draws a
procedural fine-etch motif at the same resolution so every reel is complete.

Requires Pillow, numpy, imageio, imageio-ffmpeg.  Run:
    python tools/build_reels.py [--only 1-20 | 5 | 11-20]
"""
from __future__ import annotations

import argparse
import math
import random
import textwrap
from pathlib import Path

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "assets" / "reel-art"
OUT = ROOT / "assets" / "reels"

W, H = 720, 1280          # loop / base canvas, rendered natively at this size
CW, CH = 1080, 1920       # cover canvas
IVORY = "#F3EBDD"
MUTED = "#C7C0B5"
RED = "#D9381E"

SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
SERIF_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"

# ---------------------------------------------------------------- reel data --

REELS = [
    dict(n=1, slug="01-the-fourth-state", motif="lake", flow=dict(kind="still", cx=.5, cy=.62),
         hook="There is a part of you that never sleeps.",
         credit="Māṇḍūkya Upaniṣad 3–7 · the fourth state"),
    dict(n=2, slug="02-neti-neti", motif="mirror", flow=dict(kind="rise", cx=.5, cy=.55),
         hook="You are not the part of you that's worried.",
         credit="Bṛhadāraṇyaka Upaniṣad 2.3.6 · neti, neti"),
    dict(n=3, slug="03-tat-tvam-asi", motif="droplet", flow=dict(kind="radial_out", cx=.5, cy=.44),
         hook="The oldest “you are enough” is three words long.",
         credit="Chāndogya Upaniṣad 6.8.7 · tat tvam asi"),
    dict(n=4, slug="04-two-birds", motif="birds", flow=dict(kind="rise", cx=.5, cy=.58, fan=.22),
         hook="One part of you eats the fruit. One part just watches.",
         credit="Muṇḍaka Upaniṣad 3.1.1 · the two birds"),
    dict(n=5, slug="05-the-chariot", motif="wheel", flow=dict(kind="swirl", cx=.5, cy=.6, turn=.9),
         hook="Who is holding the reins of your day?",
         credit="Kaṭha Upaniṣad 3.3–3.5 · the chariot"),
    dict(n=6, slug="06-the-unborn", motif="lamp", flow=dict(kind="rise", cx=.5, cy=.52),
         hook="What in you doesn't die?",
         credit="Kaṭha Upaniṣad 1.2.18 · the unborn"),
    dict(n=7, slug="07-lead-me-to-the-real", motif="boat", flow=dict(kind="converge", tx=.5, ty=.34),
         hook="Three lines people have prayed for three thousand years.",
         credit="Bṛhadāraṇyaka Upaniṣad 1.3.28 · lead me to the real"),
    dict(n=8, slug="08-space-within", motif="keyhole", flow=dict(kind="radial_in", cx=.5, cy=.55),
         hook="What if there's a room inside you that holds the sky?",
         credit="Chāndogya Upaniṣad 8.1.1–3 · the space within"),
    dict(n=9, slug="09-salt-in-water", motif="bowl", flow=dict(kind="rise", cx=.5, cy=.55),
         hook="How do you find something you can't see?",
         credit="Chāndogya Upaniṣad 6.13 · the salt in the water"),
    dict(n=10, slug="10-arise-awake", motif="ridge", flow=dict(kind="rise", cx=.5, cy=.82, fan=.5),
         hook="Arise. Awake. The day is not a rehearsal.",
         credit="Kaṭha Upaniṣad 1.3.14 · arise, awake"),
    dict(n=11, slug="11-the-tiny-seed", motif="seed", flow=dict(kind="rise", cx=.5, cy=.72, fan=.3),
         hook="Break open the smallest thing you own.",
         credit="Chāndogya Upaniṣad 6.12 · the tiny seed"),
    dict(n=12, slug="12-hold-the-world-lightly", motif="leaves", flow=dict(kind="drift", dx=-.3, dy=-1),
         hook="You can live in the world without being owned by it.",
         credit="Īśā Upaniṣad 1 · enjoy through renunciation"),
    dict(n=13, slug="13-the-knot", motif="knot", flow=dict(kind="swirl", cx=.5, cy=.52, turn=.5),
         hook="Your doubt is not a wall. It's a knot.",
         credit="Muṇḍaka Upaniṣad 2.2.8 · the knot of the heart"),
    dict(n=14, slug="14-om-the-sound", motif="bell", flow=dict(kind="radial_out", cx=.5, cy=.52),
         hook="There is one sound you have never heard silence without.",
         credit="Māṇḍūkya Upaniṣad 1 · OM"),
    dict(n=15, slug="15-where-duality-ends", motif="silhouettes", flow=dict(kind="converge", tx=.5, ty=.55),
         hook="Who would you fight if you truly saw yourself in them?",
         credit="Bṛhadāraṇyaka Upaniṣad 2.4.14 · where duality ends"),
    dict(n=16, slug="16-the-boy-who-asked-death", motif="door", flow=dict(kind="still", cx=.5, cy=.6),
         hook="A boy walked into Death's house and refused every gift.",
         credit="Kaṭha Upaniṣad 1.1.20 · Nachiketas"),
    dict(n=17, slug="17-rivers-into-the-sea", motif="rivers", flow=dict(kind="converge", tx=.5, ty=.42),
         hook="Every river loses its name. That's not loss. That's arrival.",
         credit="Muṇḍaka Upaniṣad 3.2.8 · rivers into the sea"),
    dict(n=18, slug="18-the-spiders-web", motif="web", flow=dict(kind="swirl", cx=.5, cy=.5, turn=.35),
         hook="The universe, according to a spider.",
         credit="Muṇḍaka Upaniṣad 1.1.7 · the spider's web"),
    dict(n=19, slug="19-the-golden-lid", motif="veil", flow=dict(kind="rise", cx=.5, cy=.6, fan=.18),
         hook="Even gold can be a covering.",
         credit="Īśā Upaniṣad 15 · the golden lid"),
    dict(n=20, slug="20-the-whole", motif="moon", flow=dict(kind="still", cx=.5, cy=.55),
         hook="You cannot subtract yourself from what's whole.",
         credit="Īśā Upaniṣad · pūrṇamadaḥ"),
]

# ------------------------------------------------------ procedural motifs --
# Fallback fine-etch scenes, drawn directly as tiny stipple marks so the
# particles themselves form the artwork.  Every motif is a function of the
# canvas size so it can be drawn at loop or cover resolution.

WHITE = (232, 227, 218)
GREY = (196, 190, 180)


def _mark(d, x, y, rng, col=WHITE, ln=(1, 3), ang=None):
    a = rng.uniform(0, math.tau) if ang is None else ang
    L = rng.uniform(*ln)
    d.line((x, y, x + L * math.cos(a), y + L * math.sin(a)), fill=col, width=1)


def stipple_line(d, x1, y1, x2, y2, n, rng, col=WHITE, ln=(1, 3), jitter=2.0):
    for i in range(n):
        t = rng.random()
        x = x1 + (x2 - x1) * t + rng.uniform(-jitter, jitter)
        y = y1 + (y2 - y1) * t + rng.uniform(-jitter, jitter)
        _mark(d, x, y, rng, col, ln, math.atan2(y2 - y1, x2 - x1) + rng.uniform(-.5, .5))


def stipple_arc(d, cx, cy, rx, ry, a0, a1, n, rng, col=WHITE, ln=(1, 3), jitter=1.6):
    for _ in range(n):
        a = rng.uniform(a0, a1)
        x = cx + rx * math.cos(a) + rng.uniform(-jitter, jitter)
        y = cy + ry * math.sin(a) + rng.uniform(-jitter, jitter)
        _mark(d, x, y, rng, col, ln, a + math.pi / 2 + rng.uniform(-.6, .6))


def stipple_blob(d, cx, cy, rx, ry, n, rng, col=WHITE, ln=(1, 3), core=0.0):
    for _ in range(n):
        t = rng.random() ** .6
        a = rng.uniform(0, math.tau)
        x = cx + rx * t * math.cos(a)
        y = cy + ry * t * math.sin(a)
        if rng.random() < core:
            x, y = cx + rng.uniform(-rx, rx) * .5, cy + rng.uniform(-ry, ry) * .5
        _mark(d, x, y, rng, col, ln)


def starfield(d, w, h, n, rng, y0=0, y1=None, col=WHITE):
    y1 = h - 60 if y1 is None else y1
    for _ in range(n):
        x, y = rng.uniform(8, w - 8), rng.uniform(y0, y1)
        r = rng.choice([.7, .9, 1.1, 1.4])
        d.ellipse((x - r, y - r, x + r, y + r), fill=col)


def crescent(d, cx, cy, r, rng):
    stipple_arc(d, cx, cy, r, r, 0, math.tau, int(r * 14), rng, WHITE, (1, 2))
    d.ellipse((cx - r * .92, cy - r * .92 + r * .34, cx + r * .92, cy + r * .92 + r * .34), fill=(3, 3, 3))
    stipple_arc(d, cx, cy, r, r, -2.2, 2.2, int(r * 8), rng, WHITE, (1, 2))


def ember(d, x, y, r=4):
    d.ellipse((x - r, y - r, x + r, y + r), fill=RED)
    d.ellipse((x - r * 2.6, y - r * 2.6, x + r * 2.6, y + r * 2.6), outline=(90, 30, 22), width=1)


def draw_motif(kind: str, w: int, h: int, seed: int) -> Image.Image:
    rng = random.Random(seed)
    im = Image.new("RGB", (w, h), (3, 3, 3))
    d = ImageDraw.Draw(im)
    s = w / 720.0
    starfield(d, w, h, int(220 * s * s), rng, 0, h * .92, (216, 211, 202))
    cx = w / 2

    def X(v): return v * w
    def Y(v): return v * h

    if kind == "lake":
        hy = Y(.58)
        stipple_line(d, 0, hy, w, hy, int(420 * s), rng, GREY, (1, 2), 1.2)
        crescent(d, X(.62), Y(.2), 26 * s, rng)
        for i, r in enumerate((.12, .19, .27)):
            stipple_arc(d, X(.5), Y(.72), r * w, r * w * .32, math.pi * 1.05, math.pi * 1.95, int(240 * s), rng, WHITE, (1, 2))
        stipple_line(d, X(.2), Y(.72), X(.8), Y(.72), int(260 * s), rng, GREY, (1, 2), 2.2)
        starfield(d, w, h * .4, int(60 * s * s), rng, Y(.5), Y(.85))
        d.ellipse((X(.5) - 3, Y(.72) - 3, X(.5) + 3, Y(.72) + 3), fill=(220, 216, 208))
        ember(d, X(.5), Y(.78), 4 * s)
    elif kind == "mirror":
        fx, fy, fw, fh = X(.3), Y(.18), X(.4), Y(.52)
        for inset in (0, 10 * s):
            stipple_line(d, fx + inset, fy + inset, fx + fw - inset, fy + inset, int(120 * s), rng)
            stipple_line(d, fx + fw - inset, fy + inset, fx + fw - inset, fy + fh - inset, int(160 * s), rng)
            stipple_line(d, fx + fw - inset, fy + fh - inset, fx + inset, fy + fh - inset, int(120 * s), rng)
            stipple_line(d, fx + inset, fy + fh - inset, fx + inset, fy + inset, int(160 * s), rng)
        for t in range(9):
            xx = fx + fw * t / 8
            d.ellipse((xx - 3 * s, fy - 8 * s, xx + 3 * s, fy - 2 * s), outline=GREY)
        starfield(d, fw - 20 * s, fh - 20 * s, int(120 * s * s), rng)
        inner = Image.new("RGB", (int(fw - 20 * s), int(fh - 20 * s)), (3, 3, 3))
        dd = ImageDraw.Draw(inner)
        starfield(dd, inner.width, inner.height, int(150 * s * s), rng)
        im.paste(inner, (int(fx + 10 * s), int(fy + 10 * s)))
        d = ImageDraw.Draw(im)
        stipple_blob(d, X(.5), Y(.42), 30 * s, 60 * s, int(150 * s), rng, GREY, (1, 2))
        ember(d, X(.5), Y(.42), 4 * s)
    elif kind == "droplet":
        bx, by, br = X(.5), Y(.4), 52 * s
        stipple_arc(d, bx, by + br * .4, br, br * 1.05, 0, math.tau, int(300 * s), rng, WHITE, (1, 2))
        stipple_line(d, bx, by - br * 1.5, bx - br * .55, by + br * .2, int(90 * s), rng)
        stipple_line(d, bx, by - br * 1.5, bx + br * .55, by + br * .2, int(90 * s), rng)
        stipple_blob(d, bx, by, br * .75, br * .75, int(160 * s), rng, GREY, (1, 2), .4)
        for i, r in enumerate((.14, .22, .3)):
            stipple_arc(d, X(.5), Y(.66), r * w, r * w * .2, math.pi * 1.02, math.pi * 1.98, int(200 * s), rng, WHITE, (1, 2))
        stipple_line(d, 0, Y(.66), w, Y(.66), int(300 * s), rng, GREY, (1, 2), 1.6)
        ember(d, bx, by, 4 * s)
    elif kind == "birds":
        by = Y(.52)
        stipple_line(d, X(.12), by, X(.88), by - Y(.02), int(320 * s), rng, GREY, (1, 3), 1.6)
        for bx, up in ((X(.38), Y(.4)), (X(.62), Y(.3))):
            stipple_blob(d, bx, up + 34 * s, 34 * s, 22 * s, int(190 * s), rng, WHITE, (1, 2), .5)
            stipple_blob(d, bx + 30 * s, up + 8 * s, 14 * s, 13 * s, int(80 * s), rng, WHITE, (1, 2))
            stipple_line(d, bx + 40 * s, up + 6 * s, bx + 52 * s, up + 10 * s, int(16 * s), rng, WHITE, (1, 2))
            stipple_arc(d, bx - 6 * s, up + 30 * s, 26 * s, 14 * s, math.pi * .15, math.pi * .85, int(60 * s), rng, GREY, (1, 2))
            stipple_line(d, bx - 30 * s, up + 40 * s, bx - 52 * s, up + 30 * s, int(28 * s), rng, GREY, (1, 2))
            stipple_line(d, bx - 8 * s, up + 52 * s, bx - 10 * s, by, int(20 * s), rng, GREY, (1, 2))
            stipple_line(d, bx + 8 * s, up + 52 * s, bx + 12 * s, by, int(20 * s), rng, GREY, (1, 2))
        ember(d, X(.38), Y(.47), 4 * s)
    elif kind == "wheel":
        wx, wy, wr = X(.5), Y(.58), 150 * s
        stipple_arc(d, wx, wy, wr, wr, 0, math.tau, int(900 * s), rng, WHITE, (1, 2))
        stipple_arc(d, wx, wy, wr * .82, wr * .82, 0, math.tau, int(600 * s), rng, GREY, (1, 2))
        for k in range(12):
            a = k * math.tau / 12
            stipple_line(d, wx + wr * .18 * math.cos(a), wy + wr * .18 * math.sin(a),
                         wx + wr * .8 * math.cos(a), wy + wr * .8 * math.sin(a), int(60 * s), rng, GREY, (1, 2))
        stipple_arc(d, wx, wy, wr * .18, wr * .18, 0, math.tau, int(120 * s), rng, WHITE, (1, 2))
        stipple_line(d, wx - wr * .3, wy - wr * 1.15, wx + wr * 1.25, wy - wr * .85, int(220 * s), rng, GREY, (1, 3), 1.8)
        stipple_line(d, wx - wr * .3, wy - wr * 1.02, wx + wr * 1.25, wy - wr * .72, int(180 * s), rng, GREY, (1, 3), 1.8)
        stipple_line(d, 0, Y(.86), w, Y(.86), int(260 * s), rng, GREY, (1, 2), 1.4)
        ember(d, wx, wy, 4 * s)
    elif kind == "lamp":
        lx, ly = X(.5), Y(.6)
        stipple_arc(d, lx, ly, 92 * s, 30 * s, math.pi * .08, math.pi * .92, int(320 * s), rng, WHITE, (1, 2))
        stipple_line(d, lx - 92 * s, ly, lx + 92 * s, ly, int(120 * s), rng, GREY, (1, 2))
        stipple_line(d, lx - 70 * s, ly + 26 * s, lx + 70 * s, ly + 26 * s, int(110 * s), rng, GREY, (1, 2))
        fx, fy = lx, ly - 86 * s
        stipple_arc(d, fx, fy, 22 * s, 34 * s, math.pi * .5, math.pi * 1.5, int(90 * s), rng, WHITE, (1, 2))
        stipple_line(d, fx, fy - 38 * s, fx - 10 * s, fy + 6 * s, int(40 * s), rng, WHITE, (1, 2))
        stipple_line(d, fx, fy - 38 * s, fx + 10 * s, fy + 6 * s, int(40 * s), rng, WHITE, (1, 2))
        for i in range(26):
            t = i / 25
            sx = fx + rng.uniform(-10 * s, 10 * s) * (1 + t)
            sy = fy - 40 * s - t * Y(.32)
            _mark(d, sx, sy, rng, GREY, (1, 2))
        ember(d, fx, fy, 4 * s)
    elif kind == "boat":
        hy = Y(.36)
        stipple_line(d, 0, hy, w, hy, int(320 * s), rng, GREY, (1, 2), 1.2)
        for i in range(6):
            yy = Y(.52) + i * Y(.05)
            stipple_line(d, X(.06) + i * 6 * s, yy, X(.94) - i * 6 * s, yy, int(140 * s), rng, GREY, (1, 2), 2.2)
        bx, by = X(.5), Y(.5)
        stipple_arc(d, bx, by, 92 * s, 26 * s, math.pi * .12, math.pi * .88, int(260 * s), rng, WHITE, (1, 2))
        stipple_line(d, bx - 88 * s, by, bx + 88 * s, by, int(80 * s), rng, GREY, (1, 2))
        stipple_blob(d, bx, by - 46 * s, 12 * s, 30 * s, int(70 * s), rng, WHITE, (1, 2), .5)
        stipple_line(d, bx - 20 * s, by - 4 * s, bx + 34 * s, by - 74 * s, int(46 * s), rng, GREY, (1, 2))
        stipple_blob(d, X(.5), Y(.3), 3 * w, 4 * s, int(70 * s), rng, (150, 145, 136), (1, 2))
        ember(d, bx + 34 * s, by - 74 * s, 4 * s)
    elif kind == "keyhole":
        kx, ky = X(.5), Y(.42)
        rr = 108 * s
        stipple_arc(d, kx, ky, rr, rr, 0, math.tau, int(720 * s), rng, WHITE, (1, 2))
        stipple_line(d, kx - rr * .52, ky + rr * .78, kx - rr * .95, Y(.78), int(120 * s), rng, WHITE, (1, 2))
        stipple_line(d, kx + rr * .52, ky + rr * .78, kx + rr * .95, Y(.78), int(120 * s), rng, WHITE, (1, 2))
        stipple_line(d, kx - rr * .95, Y(.78), kx + rr * .95, Y(.78), int(120 * s), rng, WHITE, (1, 2))
        inner = Image.new("RGB", int(rr * 1.9), int(rr * 1.9), (3, 3, 3))
        dd = ImageDraw.Draw(inner)
        starfield(dd, inner.width, inner.height, int(160 * s * s), rng)
        im.paste(inner, (int(kx - rr * .95), int(ky - rr * .95)))
        d = ImageDraw.Draw(im)
        crescent(d, kx + rr * .3, ky - rr * .35, 16 * s, rng)
        stipple_blob(d, kx, ky, rr * .8, rr * .8, int(140 * s), rng, GREY, (1, 2), .3)
        ember(d, kx, ky, 4 * s)
    elif kind == "bowl":
        bx, by = X(.5), Y(.58)
        stipple_arc(d, bx, by, 150 * s, 88 * s, math.pi * .06, math.pi * .94, int(520 * s), rng, WHITE, (1, 2))
        stipple_line(d, bx - 150 * s, by, bx + 150 * s, by, int(120 * s), rng, GREY, (1, 2))
        stipple_line(d, bx - 110 * s, by + 64 * s, bx + 110 * s, by + 64 * s, int(110 * s), rng, GREY, (1, 2))
        stipple_line(d, bx - 130 * s, by + 22 * s, bx + 130 * s, by + 22 * s, int(160 * s), rng, GREY, (1, 2), 1.4)
        for i in range(46):
            t = rng.random()
            sx = bx + rng.uniform(-120 * s, 120 * s)
            sy = by - 12 * s - t * Y(.3)
            _mark(d, sx, sy, rng, GREY, (1, 2))
        stipple_blob(d, bx - 100 * s, by - 6 * s, 26 * s, 12 * s, int(60 * s), rng, WHITE, (1, 2))
        stipple_blob(d, bx + 100 * s, by - 6 * s, 26 * s, 12 * s, int(60 * s), rng, WHITE, (1, 2))
        ember(d, bx, by + 8 * s, 4 * s)
    elif kind == "ridge":
        pts = [(0, Y(.62)), (X(.18), Y(.54)), (X(.34), Y(.6)), (X(.5), Y(.5)), (X(.68), Y(.58)), (X(.85), Y(.52)), (w, Y(.6))]
        for i in range(len(pts) - 1):
            stipple_line(d, *pts[i], *pts[i + 1], int(150 * s), rng, WHITE, (1, 2), 1.6)
        for i in range(len(pts) - 1):
            stipple_line(d, pts[i][0], pts[i][1] + 14 * s, pts[i + 1][0], pts[i + 1][1] + 14 * s, int(90 * s), rng, GREY, (1, 2), 3.2)
        fx, fy = X(.46), Y(.47)
        stipple_blob(d, fx, fy - 22 * s, 8 * s, 9 * s, int(30 * s), rng, WHITE, (1, 2), .6)
        stipple_blob(d, fx, fy - 2 * s, 11 * s, 22 * s, int(60 * s), rng, WHITE, (1, 2), .6)
        stipple_line(d, X(.1), Y(.52), X(.9), Y(.52), int(120 * s), rng, (150, 145, 136), (1, 2), 2.0)
        ember(d, X(.72), Y(.525), 4 * s)
    elif kind == "seed":
        hx, hy = X(.5), Y(.68)
        stipple_arc(d, hx, hy, 120 * s, 56 * s, math.pi * 1.1, math.pi * 1.9, int(320 * s), rng, WHITE, (1, 2))
        stipple_line(d, hx - 112 * s, hy - 8 * s, hx + 112 * s, hy - 8 * s, int(120 * s), rng, GREY, (1, 2))
        stipple_blob(d, hx, hy - 22 * s, 14 * s, 11 * s, int(60 * s), rng, WHITE, (1, 2), .6)
        stipple_line(d, hx, hy - 80 * s, hx, Y(.42), int(70 * s), rng, GREY, (1, 2))
        for k in range(7):
            a = math.pi * (.2 + .6 * k / 6)
            stipple_line(d, hx, Y(.42), hx + 130 * s * math.cos(a) * (1 if k % 2 else -1), Y(.42) - 90 * s * math.sin(a), int(60 * s), rng, GREY, (1, 2), 2.4)
        stipple_blob(d, hx, Y(.3), 190 * s, 110 * s, int(320 * s), rng, (120, 116, 108), (1, 2), .1)
        ember(d, hx, hy - 22 * s, 4 * s)
    elif kind == "leaves":
        for side in (-1, 1):
            hx = X(.5) + side * X(.2)
            stipple_arc(d, hx, Y(.66), 74 * s, 40 * s, math.pi * 1.05, math.pi * 1.95, int(220 * s), rng, WHITE, (1, 2))
            stipple_line(d, hx - 66 * s, Y(.66), hx + 66 * s, Y(.66), int(90 * s), rng, GREY, (1, 2))
            for f in range(4):
                fx0 = hx + side * f * 16 * s
                stipple_line(d, fx0, Y(.66), fx0 + side * 10 * s, Y(.66) - 34 * s, int(26 * s), rng, GREY, (1, 2))
        for i in range(64):
            t = rng.random()
            lx = X(.5) + rng.uniform(-.32, .32) * w - t * X(.1)
            ly = Y(.58) - t * Y(.42)
            a = rng.uniform(0, math.tau)
            stipple_arc(d, lx, ly, 7 * s, 4 * s, a, a + math.tau * .7, int(10 * s), rng, WHITE, (1, 2))
        ember(d, X(.42), Y(.4), 4 * s)
    elif kind == "knot":
        kx, ky = X(.5), Y(.5)
        for ring in range(4):
            rr = (60 - ring * 11) * s
            a0 = ring * 1.3
            stipple_arc(d, kx, ky, rr * 1.5, rr, a0, a0 + math.tau * .82, int(300 * s), rng, WHITE if ring % 2 else GREY, (1, 2))
        stipple_line(d, kx - 210 * s, ky - 130 * s, kx - 60 * s, ky - 30 * s, int(220 * s), rng, GREY, (1, 3), 1.8)
        stipple_line(d, kx + 210 * s, ky + 130 * s, kx + 60 * s, ky + 30 * s, int(220 * s), rng, GREY, (1, 3), 1.8)
        stipple_line(d, kx + 30 * s, ky - 40 * s, kx + 190 * s, ky - 150 * s, int(120 * s), rng, WHITE, (1, 2), 1.8)
        ember(d, kx, ky, 4 * s)
    elif kind == "bell":
        bx, by = X(.5), Y(.5)
        stipple_arc(d, bx, by, 96 * s, 110 * s, math.pi * 1.02, math.pi * 1.98, int(520 * s), rng, WHITE, (1, 2))
        stipple_line(d, bx - 96 * s, by, bx + 96 * s, by, int(120 * s), rng, WHITE, (1, 2))
        stipple_line(d, bx - 110 * s, by + 10 * s, bx + 110 * s, by + 10 * s, int(120 * s), rng, GREY, (1, 2))
        stipple_line(d, bx, by - 110 * s, bx, by - 150 * s, int(40 * s), rng, GREY, (1, 2))
        d.ellipse((bx - 12 * s, by + 6 * s, bx + 12 * s, by + 30 * s), outline=GREY)
        for r in (1.25, 1.6, 2.0):
            stipple_arc(d, bx, by - 30 * s, 150 * s * r, 120 * s * r, 0, math.tau, int(300 * s * r), rng, GREY, (1, 2))
        ember(d, bx + 66 * s, by - 4 * s, 4 * s)
    elif kind == "silhouettes":
        for side in (-1, 1):
            px = X(.5) + side * X(.16)
            stipple_blob(d, px, Y(.34), 26 * s, 30 * s, int(160 * s), rng, WHITE, (1, 2), .55)
            stipple_blob(d, px, Y(.56), 52 * s, 90 * s, int(320 * s), rng, WHITE, (1, 2), .5)
            stipple_line(d, px - side * 20 * s, Y(.5), px - side * 62 * s, Y(.56), int(60 * s), rng, WHITE, (1, 2))
            stipple_blob(d, px + side * 30 * s, Y(.4), 20 * s, 60 * s, int(90 * s), rng, (110, 106, 98), (1, 2), .2)
        stipple_blob(d, X(.5), Y(.5), 40 * s, 120 * s, int(220 * s), rng, (120, 116, 108), (1, 2), .3)
        ember(d, X(.5), Y(.5), 4 * s)
    elif kind == "door":
        dx, dy, dw, dh = X(.28), Y(.18), X(.44), Y(.62)
        stipple_line(d, dx, dy + dh, dx, dy, int(320 * s), rng, WHITE, (1, 2))
        stipple_line(d, dx, dy, dx + dw, dy, int(220 * s), rng, WHITE, (1, 2))
        stipple_line(d, dx + dw, dy, dx + dw, dy + dh, int(320 * s), rng, WHITE, (1, 2))
        for inset in (26 * s, 52 * s):
            stipple_line(d, dx + inset, dy + dh, dx + inset, dy + inset * .4, int(120 * s), rng, GREY, (1, 2))
            stipple_line(d, dx + dw - inset, dy + dh, dx + dw - inset, dy + inset * .4, int(120 * s), rng, GREY, (1, 2))
        stipple_line(d, dx + 52 * s, dy + 120 * s, dx + dw - 52 * s, dy + 120 * s, int(80 * s), rng, GREY, (1, 2))
        stipple_line(d, dx + 52 * s, dy + 300 * s, dx + dw - 52 * s, dy + 300 * s, int(80 * s), rng, GREY, (1, 2))
        fx, fy = X(.36), Y(.68)
        stipple_blob(d, fx, fy - 20 * s, 7 * s, 8 * s, int(24 * s), rng, WHITE, (1, 2), .6)
        stipple_blob(d, fx, fy, 9 * s, 19 * s, int(48 * s), rng, WHITE, (1, 2), .6)
        stipple_arc(d, X(.62), Y(.7), 26 * s, 12 * s, math.pi * 1.1, math.pi * 1.9, int(60 * s), rng, WHITE, (1, 2))
        stipple_line(d, X(.62) - 24 * s, Y(.7), X(.62) + 24 * s, Y(.7), int(30 * s), rng, GREY, (1, 2))
        ember(d, X(.62), Y(.685), 4 * s)
    elif kind == "rivers":
        hy = Y(.42)
        stipple_line(d, 0, hy, w, hy, int(360 * s), rng, GREY, (1, 2), 1.2)
        for k in range(4):
            x0 = X(.5) + (k - 1.5) * X(.26)
            for i in range(30):
                t = i / 29
                yy = hy - (1 - t) * Y(.28)
                xx = x0 + (X(.5) - x0) * t + math.sin(t * 5 + k) * 12 * s
                _mark(d, xx, yy, rng, WHITE if t > .7 else GREY, (1, 2))
        stipple_blob(d, X(.5), hy, 46 * s, 12 * s, int(120 * s), rng, WHITE, (1, 2), .4)
        starfield(d, w, h * .3, int(60 * s * s), rng, Y(.44), Y(.72))
        ember(d, X(.5), hy, 4 * s)
    elif kind == "web":
        wx, wy = X(.5), Y(.48)
        for k in range(14):
            a = k * math.tau / 14
            stipple_line(d, wx, wy, wx + 240 * s * math.cos(a), wy + 240 * s * math.sin(a) * .9, int(90 * s), rng, GREY, (1, 2))
        for r in range(5):
            rr = (48 + r * 44) * s
            stipple_arc(d, wx, wy, rr, rr * .9, 0, math.tau, int(360 * s + r * 60), rng, WHITE, (1, 2))
        for i in range(120):
            a = rng.uniform(0, math.tau)
            r = rng.uniform(40 * s, 250 * s)
            d.point((wx + r * math.cos(a), wy + r * math.sin(a) * .9), fill=(225, 220, 210))
        stipple_blob(d, wx, wy, 12 * s, 10 * s, int(50 * s), rng, WHITE, (1, 2), .6)
        ember(d, wx, wy, 4 * s)
    elif kind == "veil":
        fx, fy = X(.5), Y(.5)
        stipple_blob(d, fx, fy, 88 * s, 112 * s, int(560 * s), rng, WHITE, (1, 2), .35)
        stipple_line(d, fx - 44 * s, fy - 20 * s, fx - 16 * s, fy - 22 * s, int(30 * s), rng, (20, 18, 16), (1, 2))
        stipple_line(d, fx + 16 * s, fy - 22 * s, fx + 44 * s, fy - 20 * s, int(30 * s), rng, (20, 18, 16), (1, 2))
        stipple_line(d, fx - 18 * s, fy + 52 * s, fx + 18 * s, fy + 52 * s, int(24 * s), rng, (20, 18, 16), (1, 2))
        for i in range(9):
            t = i / 8
            stipple_arc(d, fx, fy - 130 * s - i * 12 * s, 130 * s + i * 16 * s, 30 * s, math.pi * 1.05, math.pi * 1.95, int(160 * s), rng, GREY, (1, 2))
        stipple_blob(d, fx, fy + 40 * s, 60 * s, 60 * s, int(120 * s), rng, (120, 116, 108), (1, 2), .3)
        ember(d, fx, fy + 30 * s, 4 * s)
    elif kind == "moon":
        mx, my, mr = X(.5), Y(.38), 110 * s
        stipple_blob(d, mx, my, mr, mr, int(900 * s), rng, WHITE, (1, 2), .7)
        stipple_arc(d, mx, my, mr, mr, 0, math.tau, int(380 * s), rng, WHITE, (1, 2))
        stipple_line(d, 0, Y(.56), w, Y(.56), int(320 * s), rng, GREY, (1, 2), 1.2)
        stipple_blob(d, mx, Y(.74), mr, mr * .95, int(700 * s), rng, (150, 145, 136), (1, 2), .6)
        stipple_arc(d, mx, Y(.74), mr, mr * .95, 0, math.tau, int(300 * s), rng, GREY, (1, 2))
        starfield(d, w, h * .5, int(60 * s * s), rng, Y(.58), Y(.9))
        ember(d, mx, Y(.56), 4 * s)

    # global fine grain so fallback scenes share the etched texture
    for _ in range(int(2200 * s * s)):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        if rng.random() < .5:
            _mark(d, x, y, rng, (96, 92, 86), (1, 2))
    return im


# ------------------------------------------------------------ composition --

def compose_base(reel, size=(W, H)):
    """Full base still: hero art or fallback motif, starfield seams, footer.

    Returns (canvas, particle_source, (scale, ox, oy)) — particles are sampled
    from the full-resolution source so the fine marks stay crisp.
    """
    w, h = size
    rng = random.Random(1000 + reel["n"] * 37)
    src = ART / f"{reel['slug']}.png"
    canvas = Image.new("RGB", (w, h), (3, 3, 3))
    if src.exists():
        art = Image.open(src).convert("RGB")
        scale = min(w / art.width, h / art.height)
        nw, nh = int(art.width * scale), int(art.height * scale)
        art_r = art.resize((nw, nh), Image.Resampling.LANCZOS)
        ox, oy = (w - nw) // 2, (h - nh) // 2
        canvas.paste(art_r, (ox, oy))
        # fade the pasted edges into the black field (mask: white at the
        # border, black through the centre — black pastes only on the edges)
        mask = Image.new("L", (nw, nh), 0)
        md = ImageDraw.Draw(mask)
        fade = int(min(nh, nw) * .10)
        for i in range(fade):
            v = int(255 * (1 - i / fade))
            md.line((i, 0, i, nh), fill=v)
            md.line((nw - 1 - i, 0, nw - 1 - i, nh), fill=v)
            md.line((0, i, nw, i), fill=v)
            md.line((0, nh - 1 - i, nw, nh - 1 - i), fill=v)
        black = Image.new("RGB", (nw, nh), (3, 3, 3))
        canvas.paste(black, (ox, oy), mask)
        psrc, xf = art, (scale, ox, oy)
    else:
        canvas = draw_motif(reel["motif"], w, h, seed=500 + reel["n"] * 101)
        psrc, xf = canvas.copy(), (1.0, 0, 0)
    # ambient starfield across the whole frame
    d = ImageDraw.Draw(canvas)
    starfield(d, w, h, int(70 * (w / 720) ** 2), rng, 0, h * .92, (120, 116, 110))
    return canvas, psrc, xf


def stamp_footer(im: Image.Image) -> Image.Image:
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(SERIF, 15 if im.width <= W else 22)
    d.text((26, im.height - 36), "@thethroneofwisdom", font=f, fill=(220, 215, 205))
    return im


# -------------------------------------------------------------- particles --

def box_density(mask: np.ndarray, k: int = 9) -> np.ndarray:
    ii = mask.cumsum(0).cumsum(1).astype(np.float32)
    ii = np.pad(ii, ((1, 0), (1, 0)))
    s = ii[k:, k:] - ii[:-k, k:] - ii[k:, :-k] + ii[:-k, :-k]
    out = np.zeros_like(mask, dtype=np.float32)
    out[k // 2:k // 2 + s.shape[0], k // 2:k // 2 + s.shape[1]] = s / (k * k)
    return out


def flow_vectors(kind: str, x: np.ndarray, y: np.ndarray, w: int, h: int, p: dict):
    cx = p.get("cx", .5) * w
    cy = p.get("cy", .55) * h
    dx, dy = x - cx, y - cy
    rr = np.maximum(1.0, np.hypot(dx, dy))
    if kind == "rise":
        fan = p.get("fan", .34)
        vx = (x - cx) / (w / 2) * fan
        vy = -np.ones_like(x)
    elif kind == "radial_out":
        vx, vy = dx / rr, dy / rr
    elif kind == "radial_in":
        vx, vy = -dx / rr, -dy / rr
    elif kind == "swirl":
        t = p.get("turn", 1.0)
        vx, vy = -dy / rr * t, dx / rr * t
    elif kind == "converge":
        tx, ty = p.get("tx", .5) * w, p.get("ty", .35) * h
        ddx, ddy = tx - x, ty - y
        r2 = np.maximum(1.0, np.hypot(ddx, ddy))
        vx, vy = ddx / r2, ddy / r2
    elif kind == "drift":
        vx = np.full_like(x, p.get("dx", 0.0))
        vy = np.full_like(x, p.get("dy", -1.0))
    else:  # still halo
        vx, vy = dx / rr * .22, dy / rr * .22
    mag = np.maximum(.001, np.hypot(vx, vy))
    return vx / mag, vy / mag


def render_loop(base: Image.Image, reel, out_dir: Path, psrc: Image.Image, xf):
    rng = np.random.default_rng(700 + reel["n"] * 53)
    scale, ox, oy = xf
    h, w = base.size[1], base.size[0]
    arr_s = np.asarray(psrc)
    hs, ws, _ = arr_s.shape
    gray = arr_s.max(axis=2)
    lit = gray > 90
    density = box_density(lit.astype(np.float32), k=9)
    protect = density > .26
    for dy in (-3, 0, 3):
        for dx in (-3, 0, 3):
            protect |= np.roll(np.roll(protect, dy, 0), dx, 1)

    ys, xs = np.where(lit)
    # map full-resolution source marks onto the canvas
    cx_all = xs * scale + ox
    cy_all = ys * scale + oy
    keep = (cy_all < h - 56) & (cx_all >= 0) & (cx_all < w) & (cy_all >= 0)
    xs, ys, cx_all, cy_all = xs[keep], ys[keep], cx_all[keep], cy_all[keep]
    n_all = len(xs)
    target = 42000
    keep_p = min(.72, target / max(1, n_all))
    sel = rng.random(n_all) < keep_p
    xs, ys, cx_all, cy_all = xs[sel], ys[sel], cx_all[sel], cy_all[sel]
    n = len(xs)

    x = cx_all.astype(np.float32)
    y = cy_all.astype(np.float32)
    colors = arr_s[ys, xs].astype(np.uint8)
    ember_mask = (colors[:, 0] > 100) & (colors[:, 0] > colors[:, 1] * 1.25)
    life = rng.choice(np.array([12, 24], dtype=np.int32), n)
    phase = rng.integers(0, 24, n)
    trail = rng.integers(0, 3, n)

    vx, vy = flow_vectors(reel["flow"]["kind"], x, y, w, h, reel["flow"])
    speed = rng.uniform(1.5, 4.8, n)
    prot = protect[ys, xs] | ember_mask
    speed = np.where(prot, speed * .17, speed)
    esc = (~prot) & (rng.random(n) < .035)
    speed = np.where(esc, rng.uniform(7, 12, n), speed)
    vx, vy = vx * speed, vy * speed

    out_colors = colors.copy()
    out_colors[ember_mask] = np.array([205, 44, 26], dtype=np.uint8)

    frames = []
    fidx = np.arange(n)
    for f in range(24):
        frame = np.full((h, w, 3), 3, dtype=np.uint8)
        progress = ((f - phase) % life) / life
        vis = (progress < .92)
        px = np.rint(x + vx * progress).astype(np.int32)
        py = np.rint(y + vy * progress).astype(np.int32)
        ok = vis & (px >= 0) & (px < w) & (py >= 0) & (py < h)
        frame[py[ok], px[ok]] = out_colors[ok]
        tmask = ok & (trail > 0) & (progress > .28)
        tx = np.rint(px - vx * .4).astype(np.int32)
        ty = np.rint(py - vy * .4).astype(np.int32)
        tok = tmask & (tx >= 0) & (tx < w) & (ty >= 0) & (ty < h)
        frame[ty[tok], tx[tok]] = out_colors[tok]
        frames.append(Image.fromarray(frame))

    gif_dir = frames[0].resize((400, 711), Image.Resampling.LANCZOS)
    gif_frames = [fr.resize((400, 711), Image.Resampling.LANCZOS) for fr in frames]
    gif = out_dir / "reel-loop.gif"
    gif_frames[0].save(gif, save_all=True, append_images=gif_frames[1:],
                       duration=40, loop=0, disposal=2, optimize=True)
    mp4 = out_dir / "reel-loop.mp4"
    writer = imageio.get_writer(str(mp4), fps=25, codec="libx264", quality=6,
                                macro_block_size=1, ffmpeg_log_level="error")
    try:
        for _ in range(6):
            for fr in frames:
                writer.append_data(np.asarray(fr))
    finally:
        writer.close()
    return n


# ------------------------------------------------------------------ cover --

def _spaced(d, text, x, y, font, fill, tracking):
    for ch in text:
        d.text((x, y), ch, font=font, fill=fill)
        x += d.textlength(ch, font=font) + tracking
    return x


def render_cover(reel):
    im, _, _ = compose_base(reel, size=(CW, CH))
    # top veil for typography
    veil = Image.new("L", (CW, CH), 0)
    vd = ImageDraw.Draw(veil)
    for i in range(760):
        vd.line((0, i, CW, i), fill=int(210 * (1 - i / 760) ** 1.25))
    im = Image.composite(Image.new("RGB", (CW, CH), (3, 4, 7)), im, veil)
    d = ImageDraw.Draw(im)
    f_brand = ImageFont.truetype(SERIF, 26)
    bw = sum(d.textlength(c, font=f_brand) + 9 for c in "THE THRONE OF WISDOM")
    _spaced(d, "THE THRONE OF WISDOM", (CW - bw) / 2, 130, f_brand, (243, 235, 221), 9)

    f_hook = ImageFont.truetype(SERIF_BOLD, 74)
    lines = []
    for para in reel["hook"].split("\n"):
        lines += textwrap.wrap(para, width=19, break_long_words=False)
    y = 250
    for ln in lines:
        d.text((110, y), ln, font=f_hook, fill=(243, 235, 221))
        y += 100

    f_ref = ImageFont.truetype(SERIF, 36)
    for ln in textwrap.wrap(reel["credit"], width=38):
        d.text((112, y + 18), ln, font=f_ref, fill=(199, 192, 181))
        y += 54

    d.line((110, CH - 190, CW - 110, CH - 190), fill=(243, 235, 221, 60), width=2)
    f_foot = ImageFont.truetype(SERIF, 30)
    d.text((110, CH - 150), "@thethroneofwisdom", font=f_foot, fill=(243, 235, 221))
    d.text((CW - 110 - d.textlength(f"REEL {reel['n']:02d} / 20", font=f_foot), CH - 150),
           f"REEL {reel['n']:02d} / 20", font=f_foot, fill=(243, 235, 221))
    return im


# ------------------------------------------------------------------- main --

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
        out_dir = OUT / reel["slug"]
        out_dir.mkdir(parents=True, exist_ok=True)
        base, psrc, xf = compose_base(reel)
        base = stamp_footer(base)
        base.save(out_dir / "reel-base.png", optimize=True)
        n = render_loop(base, reel, out_dir, psrc, xf)
        cover = render_cover(reel)
        cover.save(out_dir / "reel-cover.jpg", quality=90, optimize=True, progressive=True)
        print(f"reel {reel['n']:02d}  {reel['slug']:<28} particles={n:>6}  flow={reel['flow']['kind']}")

    print(f"Done. Reel packages beneath {OUT}")


if __name__ == "__main__":
    main()
