#!/usr/bin/env python3
"""Build ready-to-post carousel PNGs and two fine-etch loop animations.

Requires cairosvg, Pillow, imageio, and imageio-ffmpeg. Run:
    python tools/build_carousels.py
"""
from __future__ import annotations

import math
import random
import textwrap
import base64
import io
from pathlib import Path
from xml.sax.saxutils import escape

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
import subprocess
import tempfile
from artistic_details import draw_detail

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "carousels"
IVORY = "#F3EBDD"
MUTED = "#C7C0B5"
RED = "#D9381E"
GOLD = "#D7AC62"
INDIGO = "#11172B"

POSTS = [
    {
        "slug": "01-midnight-replay", "mode": "etch",
        "slides": [
            ("Why do you win the argument in your head at midnight?", "The replay is trying to tell you something.", ""),
            ("The perfect reply, ten minutes too late", "", "You're brushing your teeth. Suddenly you're back in that conversation, saying the perfect reply you never said. Your jaw tightens. Ten minutes pass. Nothing has changed outside, yet your body is arguing as if it's happening right now."),
            ("What the replay points to", "", 'A replay is often about more than the words. It can point to something unmet: wanting to be heard, respected, or understood. Rehearsing feels like action, but it can keep the hurt alive. A more useful question than "What should I have said?" is "What did I need in that moment?"'),
            ("A gentle reset, if it feels okay", "", '1. Name it silently: "Replaying."\n2. Rest a hand on your chest and feel one slow, natural breath.\n3. Finish this sentence once: "What I needed was..."\n\nThen let the scene go, or choose one small real step.'),
            ("An unanswered need, knocking", "", "The replay isn't a flaw. It's an unanswered need, knocking. Answer it once, kindly, and the argument often loses its audience. Save this for your next sleepless replay."),
        ],
    },
    {
        "slug": "02-the-return", "mode": "cinema",
        "slides": [
            ("What if a wandering mind isn't meditation failing?", "It may be the exact moment practice begins.", ""),
            ("Minute three", "", "You sit down for five minutes. By minute one, you're planning dinner. By minute two, you're replaying an email. By minute three, you decide you're bad at this and open your eyes. Many people who sit have met this exact scene."),
            ("The skill is the return", "", "Many mindfulness teachers describe meditation less as stopping thoughts and more as noticing that you've wandered, then coming back. Each return is a repetition, like exercising a muscle. A wandering mind isn't the failure. It's the material you practise with."),
            ("Two minutes, once today", "", '1. Sit comfortably. Choose one anchor: the sounds around you, or your feet on the floor.\n2. When you notice you\'ve wandered, silently say "back."\n3. Return without scolding. Count each return as a success.\n\nStop sooner if it feels uncomfortable.'),
            ("Come home gently", "", "You were never meant to hold the sky perfectly still. You were meant to notice when the clouds carry you off, and come home gently. Save this for tomorrow's two minutes."),
        ],
    },
    {
        "slug": "03-one-word-year", "mode": "hybrid",
        "slides": [
            ("What if the new year didn't need a resolution?", "Try a quieter beginning.", ""),
            ("The list that becomes a verdict", "", "It's the last week of December. Notes app open, a list forming: lose weight, wake earlier, be calmer. By mid-February, the list feels like a verdict, and you feel behind on a year that has barely begun."),
            ("Resolution or intention?", "", 'A resolution often asks, "Who should I become?" An intention asks, "How do I want to meet what comes?" Goals can still be useful. But an intention gives you something to return to when plans fall apart, because it describes a way of being, not a result.'),
            ("A ten-minute year-end reflection", "", '1. Write one moment this year you handled better than you expected.\n2. Write one thing you\'re ready to set down.\n3. Finish: "This year I want to meet things with..." and choose one word.\n\nOptional, and kind to yourself.'),
            ("A compass, not a contract", "", "Choose one word, not ten goals. Let it be a compass, not a contract. Save this for the last night of the year."),
        ],
    },
]

# Exact per-slide visual descriptions, drawn in restrained SVG linework.
SCENES = {
    "01-midnight-replay": ["chairs", "bathroom", "door", "breath", "dawn"],
    "02-the-return": ["bridge", "hall", "water", "flame", "home"],
    "03-one-word-year": ["nebula", "desk", "compass", "writing", "path"],
}

class SVG:
    def __init__(self, w: int, h: int, seed: int):
        self.w, self.h = w, h
        self.rng = random.Random(seed)
        self.parts: list[str] = []

    def add(self, s: str): self.parts.append(s)
    def line(self, x1, y1, x2, y2, color=MUTED, width=2, opacity=.7, extra=""):
        self.add(f'<path d="M{x1:.1f},{y1:.1f} L{x2:.1f},{y2:.1f}" fill="none" stroke="{color}" stroke-width="{width}" opacity="{opacity}" {extra}/>')
    def circle(self, x, y, r, color=IVORY, opacity=.7, extra=""):
        self.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.2f}" fill="{color}" opacity="{opacity:.3f}" {extra}/>')
    def path(self, d, stroke=IVORY, width=2, opacity=.7, fill="none", extra=""):
        self.add(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" opacity="{opacity}" stroke-linecap="round" stroke-linejoin="round" {extra}/>')
    def rect(self, x,y,w,h,fill,opacity=1,rx=0,extra=""):
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" opacity="{opacity}" {extra}/>')
    def text_lines(self, lines, x, y, size, color, line_h, weight="400", family="DejaVu Serif", tracking=0, opacity=1):
        for i, line in enumerate(lines):
            self.add(f'<text x="{x}" y="{y+i*line_h}" fill="{color}" opacity="{opacity}" font-family="{family}" font-size="{size}px" font-weight="{weight}" letter-spacing="{tracking}px">{escape(line)}</text>')
    def finish(self):
        return f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}">' + ''.join(self.parts) + '</svg>'


def wrap(text: str, width: int):
    out = []
    for paragraph in text.split("\n"):
        out.extend(textwrap.wrap(paragraph, width=width, break_long_words=False, break_on_hyphens=False) if paragraph else [""])
    return out


def raster_svg(svg: str, destination: Path, width: int, height: int):
    with tempfile.NamedTemporaryFile("w", suffix=".svg", encoding="utf-8", delete=False) as f:
        f.write(svg)
        source = Path(f.name)
    try:
        subprocess.run(["node", str(ROOT / "tools" / "render-svg.cjs"), str(source), str(destination), str(width), str(height)], check=True)
    finally:
        source.unlink(missing_ok=True)


def starfield(s: SVG, y0=80, y1=900, n=170, color=IVORY, opacity=.5):
    for _ in range(n):
        x=s.rng.randrange(25,s.w-25); y=s.rng.randrange(y0,min(y1,s.h-80)); r=s.rng.choice([.7,.9,1.1,1.4,1.8])
        s.circle(x,y,r,color,opacity*s.rng.uniform(.28,1))


def hatch(s: SVG, x, y, w, h, count=200, color="#DAD5CB", maxop=.65):
    for _ in range(count):
        px=s.rng.uniform(x,x+w); py=s.rng.uniform(y,y+h); ln=s.rng.choice([1.2,1.8,2.5,3.2,4.0])
        s.line(px,py,px+ln*s.rng.uniform(.2,.7),py-ln*s.rng.uniform(.4,1.1),color,s.rng.choice([.7,1,1.2]),s.rng.uniform(.12,maxop))


def base(s: SVG, kind: str):
    if kind in ("etch", "hybrid-etch"):
        s.add('<defs><radialGradient id="ink" cx="50%" cy="72%" r="78%"><stop offset="0" stop-color="#14100F"/><stop offset=".56" stop-color="#070708"/><stop offset="1" stop-color="#010102"/></radialGradient><radialGradient id="ember-haze"><stop stop-color="#D9381E" stop-opacity=".16"/><stop offset="1" stop-color="#D9381E" stop-opacity="0"/></radialGradient></defs>')
        s.rect(0,0,s.w,s.h,"url(#ink)")
        starfield(s, 55, s.h-130, 280, "#E8E4DC", .60)
        # Fine printmaking dust and sparse directional hatch; intentionally no raster-like blocks.
        for _ in range(180):
            x=s.rng.randrange(30,s.w-30); y=s.rng.randrange(650,s.h-95)
            s.line(x,y,x+s.rng.choice([1,2,3]),y-s.rng.choice([1,2,3]),"#D0C8B8",.65,s.rng.uniform(.10,.28))
    else:
        s.add(f'<defs><linearGradient id="bg" x1="0" y1="0" x2=".8" y2="1"><stop offset="0" stop-color="#080B18"/><stop offset=".42" stop-color="#131A31"/><stop offset=".78" stop-color="#222438"/><stop offset="1" stop-color="#080A12"/></linearGradient><radialGradient id="warm"><stop stop-color="#FFE1A2" stop-opacity=".93"/><stop offset=".18" stop-color="#D8A75F" stop-opacity=".48"/><stop offset="1" stop-color="#D89F55" stop-opacity="0"/></radialGradient><linearGradient id="veil" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#060812" stop-opacity=".97"/><stop offset=".72" stop-color="#070A13" stop-opacity=".86"/><stop offset="1" stop-color="#070A13" stop-opacity=".05"/></linearGradient><linearGradient id="aurora" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#546780" stop-opacity="0"/><stop offset=".48" stop-color="#77808A" stop-opacity=".16"/><stop offset=".74" stop-color="#C5A276" stop-opacity=".12"/><stop offset="1" stop-color="#546780" stop-opacity="0"/></linearGradient></defs>')
        s.rect(0,0,s.w,s.h,"url(#bg)")
        # Broad, quiet aurora veils and a soft celestial glow, built from layered curves.
        s.path('M-80 410 C160 150 350 220 540 410 S890 650 1190 330 L1190 740 C870 850 680 610 500 520 S140 450 -80 760 Z',"url(#aurora)",0,1,"url(#aurora)")
        s.add('<ellipse cx="780" cy="610" rx="420" ry="300" fill="url(#warm)" opacity=".42"/>')
        starfield(s, 38, 1120, 235, "#E8E0D1", .70)
        # Tiny cross-stars, soft notches of gilded light, and a few meteor traces.
        for _ in range(24):
            x=s.rng.randrange(45,s.w-45); y=s.rng.randrange(100,820)
            if s.rng.random()<.45:
                s.line(x-3,y,x+3,y,GOLD,.7,.36); s.line(x,y-3,x,y+3,GOLD,.7,.36)
        for _ in range(5):
            x=s.rng.randrange(70,s.w-100); y=s.rng.randrange(90,650)
            s.line(x,y,x+ s.rng.randrange(9,22),y-s.rng.randrange(3,9),"#D9D5CE",.7,.3)


def draw_scene(s: SVG, scene: str, etch: bool):
    w,h=s.w,s.h
    white="#E8E3DA" if etch else "#C8C2B8"
    thin=1.2 if etch else 2.2
    op=.74 if etch else .54
    # Main scenes intentionally occupy the lower part of the poster beneath text.
    if scene in ("chairs","dawn"):
        if scene == "dawn":
            s.add(f'<defs><linearGradient id="dawn" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#08090B"/><stop offset=".68" stop-color="#11100F"/><stop offset="1" stop-color="#261510"/></linearGradient></defs>')
            s.rect(0,760,w,590,"url(#dawn)")
            s.path("M0 1100 Q280 1020 520 1100 T1080 1060", "#C7B9A2",1.2,.55)
            # doorframe
            s.path("M215 1240 L215 930 Q540 795 865 930 L865 1240",white,2,.55)
            s.path("M244 1220 L244 947 Q540 837 836 947 L836 1220",white,1,.42)
        # moon
        s.circle(760,740,35,white,.62)
        s.circle(775,728,34,"#030303",1)
        # two engraved armchairs
        for cx in (350,730):
            side=-1 if cx<500 else 1
            s.path(f"M{cx-88} 1130 L{cx-88} 1000 Q{cx-82} 925 {cx} 925 Q{cx+80} 925 {cx+88} 1000 L{cx+88} 1130",white,2.4,.78)
            s.path(f"M{cx-76} 1010 L{cx+76} 1010 M{cx-78} 1055 Q{cx} 1033 {cx+78} 1055 M{cx-67} 1130 L{cx-79} 1230 M{cx+67} 1130 L{cx+79} 1230",white,1.4,.7)
            for k in range(18):
                xx=cx-70+k*8
                s.line(xx,943,xx+2,1000,white,.7,s.rng.uniform(.22,.55))
            hatch(s,cx-68,1016,136,97,34,white,.56)
        # ground perspective + single ember
        s.path("M90 1260 Q540 1170 990 1260",white,1.3,.35)
        for j in range(12):
            s.line(540,1130+j*10,540+(j-6)*26,1270,white,.7,.25)
        s.circle(540,1065,6,RED,.98); s.circle(540,1065,13,RED,.16)
    elif scene in ("bathroom",):
        s.path("M250 800 L250 1200 L815 1200 L815 800 Z",white,2,.46)
        s.path("M285 830 L780 830 L780 1120 L285 1120 Z",white,1.2,.56)
        s.path("M530 830 L530 1120 M285 980 L780 980",white,1,.35)
        s.circle(700,870,25,white,.55); s.circle(710,860,23,"#030303",1)
        # shoulders/head silhouette
        s.circle(534,1010,48,white,.13)
        s.path("M480 1060 Q530 1020 584 1060 L620 1235 L442 1235 Z",white,1.4,.56)
        s.path("M487 1072 Q532 1050 578 1075",RED,2,.85)
        hatch(s,450,1070,165,155,110,white,.5)
        s.path("M310 1170 Q530 1155 750 1170",white,1,.38)
    elif scene == "door":
        s.path("M310 1235 L310 900 Q540 810 770 900 L770 1235",white,2.4,.72)
        s.path("M350 1230 L350 925 Q540 855 730 925 L730 1230",white,1.2,.48)
        s.path("M550 920 L550 1220 Q636 1190 702 1230 L702 940",RED,2.3,.84)
        s.path("M250 1240 L830 1240",white,1.4,.5)
        for i in range(12):
            s.path(f"M{500-i*18} {1240-i*8} L{600+i*18} {1240-i*8}",white,.8,.28)
        hatch(s,340,900,185,300,95,white,.5)
    elif scene == "breath":
        # seated torso and open palm
        s.path("M345 1320 Q355 1150 430 1100 Q500 1075 540 1150 Q585 1080 660 1110 Q730 1170 740 1320",white,1.5,.62)
        s.path("M465 1150 Q460 1080 495 1065 Q530 1055 550 1084 Q570 1115 545 1150",white,1.2,.64)
        s.path("M395 1180 Q445 1135 505 1150 Q530 1160 540 1190",white,1.2,.65)
        for r in (30,52,76,104):
            s.path(f"M540 {1080-r*.1:.1f} C{540-r} {1035-r} {540+r} {1035-r} 540 {1000-r*.1:.1f}",white,1,.42)
        s.circle(540,1165,5,RED,.95); hatch(s,410,1140,250,180,130,white,.42)
    elif scene == "bridge":
        # mist and bridge perspective
        s.add('<defs><linearGradient id="mist" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#151B2B" stop-opacity="0"/><stop offset=".5" stop-color="#ADB4BE" stop-opacity=".18"/><stop offset="1" stop-color="#101522" stop-opacity="0"/></linearGradient></defs>')
        s.rect(0,760,w,390,"url(#mist)")
        s.path("M70 1230 Q540 1000 1010 1230 M85 1180 Q540 965 995 1180",GOLD,2,.47)
        for x in range(120,1000,105):
            yy=1160+int(abs(x-540)*.12)
            s.path(f"M{x} {yy} L{x-16} {yy-80} M{x} {yy} L{x+15} {yy-80} M{x-15} {yy-80} L{x+15} {yy-80}",GOLD,1.2,.38)
        # figure, lantern
        s.circle(540,1030,19,IVORY,.78)
        s.path("M540 1050 L540 1145 M540 1075 L507 1112 M540 1075 L568 1108 M540 1145 L515 1190 M540 1145 L563 1190",IVORY,4,.7)
        s.circle(572,1108,9,GOLD,.95); s.circle(572,1108,38,GOLD,.18)
        s.path("M0 1260 Q540 1195 1080 1260",GOLD,1.2,.36)
    elif scene == "hall":
        for x in (170,380,700,910):
            s.path(f"M{x-100} 1220 L{x-100} 900 Q{x} 760 {x+100} 900 L{x+100} 1220",GOLD,2,.35)
        s.path("M130 1230 L950 1230 M250 1170 L830 1170",GOLD,1.5,.35)
        s.circle(540,1040,30,IVORY,.4)
        s.path("M470 1200 Q540 1080 610 1200",IVORY,2,.48)
        for x,y in [(470,1000),(615,960),(425,900),(660,870),(520,880)]:
            s.circle(x,y,5,GOLD,.88); s.circle(x,y,18,GOLD,.12)
    elif scene == "water":
        s.path("M0 1020 Q180 990 360 1020 T720 1020 T1080 1020",GOLD,1.2,.38)
        s.path("M0 1125 Q220 1098 440 1125 T880 1125 T1080 1120",GOLD,1,.25)
        for r in (48,86,128,176):
            s.add(f'<ellipse cx="540" cy="1080" rx="{r}" ry="{r*.29:.1f}" fill="none" stroke="{GOLD}" stroke-width="1.5" opacity=".46"/>')
        s.circle(540,1080,5,GOLD,.95)
        s.path("M0 1220 Q540 1170 1080 1220",IVORY,1,.3)
        s.path("M70 995 L210 860 L350 986 M720 985 L850 835 L1020 1000",IVORY,1.4,.42)
    elif scene == "flame":
        # cupped hands and small flame
        s.path("M250 1175 Q360 1070 470 1135 Q505 1155 540 1185 Q575 1155 610 1135 Q720 1070 830 1175 L755 1270 Q650 1310 540 1280 Q430 1310 325 1270 Z",IVORY,2,.62)
        s.path("M305 1190 Q420 1165 510 1230 M775 1190 Q660 1165 570 1230",IVORY,1.5,.55)
        s.path("M540 1150 C480 1100 545 1060 540 1005 C620 1065 600 1110 540 1150 Z",GOLD,1.6,.94,GOLD)
        s.circle(540,1080,76,GOLD,.09)
    elif scene == "home":
        s.path("M90 1240 Q300 1150 470 1185 Q640 1210 1010 1100",GOLD,2,.5)
        s.path("M610 1130 L610 930 L900 930 L900 1120 M580 930 L755 810 L930 930",IVORY,2,.55)
        s.rect(720,1000,70,100,GOLD,.75,2)
        s.circle(755,1045,85,GOLD,.13)
        s.circle(410,1145,15,IVORY,.68)
        s.path("M410 1160 L410 1200 M410 1170 L392 1185 M410 1170 L428 1183 M410 1200 L395 1220 M410 1200 L425 1220",IVORY,2,.65)
    elif scene == "nebula":
        # spiral arms and central ember
        for arm in range(4):
            pts=[]
            for i in range(90):
                t=i/89*2.5*math.pi
                r=30+t*48
                a=t+arm*math.pi/2
                pts.append((540+math.cos(a)*r,1000+math.sin(a)*r*.52))
            d='M'+' '.join((f'{x:.1f},{y:.1f}' if i==0 else f'L{x:.1f},{y:.1f}') for i,(x,y) in enumerate(pts))
            s.path(d,IVORY,1.2,.33)
            for i in range(75):
                t=s.rng.uniform(0,2.5*math.pi); r=35+t*46; a=t+arm*math.pi/2+s.rng.uniform(-.12,.12)
                s.circle(540+math.cos(a)*r,1000+math.sin(a)*r*.52,s.rng.choice([.7,1,1.4]),IVORY,s.rng.uniform(.23,.72))
        s.circle(540,1000,12,RED,.94); s.circle(540,1000,42,RED,.11)
        # ridgeline and figure
        s.path("M100 1240 L270 1170 L390 1200 L540 1135 L680 1190 L820 1130 L1000 1245",IVORY,1.6,.6)
        s.circle(540,1170,10,IVORY,.8)
        s.path("M540 1180 L540 1225 M540 1190 L523 1205 M540 1190 L557 1205 M540 1225 L526 1240 M540 1225 L554 1240",IVORY,1.8,.72)
        s.circle(830,845,28,IVORY,.62); s.circle(840,835,27,"#030303",1)
        hatch(s,180,1160,720,115,80,IVORY,.42)
    elif scene == "desk":
        s.path("M160 1190 L925 1190 L865 1250 L220 1250 Z",GOLD,2,.55)
        s.path("M330 1175 L360 950 L750 950 L790 1175 Z",IVORY,1.8,.65)
        s.path("M370 980 L735 980 M380 1015 L650 1015 M380 1045 L675 1045 M380 1075 L620 1075",GOLD,1,.52)
        s.path("M805 1150 C760 1090 825 1050 805 1010 C875 1070 870 1115 805 1150 Z",GOLD,1.4,.82,GOLD)
        s.circle(805,1085,48,GOLD,.12)
        s.path("M90 920 L90 850 L260 850 L260 990 M90 920 L260 920",IVORY,1.5,.38)
        for i in range(10): s.line(105+i*15,930,106+i*15,935,IVORY,1,.35)
    elif scene == "compass":
        cx,cy=540,1080
        for r in (95,155,220,285): s.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{IVORY}" stroke-width="1.1" opacity=".43"/>')
        for a in range(0,360,15):
            rad=math.radians(a); r1=260 if a%45 else 235; r2=285
            s.line(cx+math.cos(rad)*r1,cy+math.sin(rad)*r1,cx+math.cos(rad)*r2,cy+math.sin(rad)*r2,IVORY,.9,.52)
        s.path(f"M{cx} {cy-190} L{cx+17} {cy} L{cx} {cy+190} L{cx-17} {cy} Z",IVORY,1.2,.62)
        s.path(f"M{cx} {cy-130} L{cx} {cy+150}",RED,2.4,.9)
        s.circle(cx,cy,6,RED,.95)
        for _ in range(160):
            a=s.rng.uniform(0,math.tau); r=s.rng.uniform(105,280)
            s.circle(cx+math.cos(a)*r,cy+math.sin(a)*r,s.rng.choice([.7,1,1.3]),IVORY,s.rng.uniform(.18,.6))
    elif scene == "writing":
        s.path("M240 1230 L850 1230 L780 1040 L310 1040 Z",GOLD,1.6,.5)
        s.path("M330 1150 L750 1150 M340 1180 L710 1180 M355 1115 L700 1115",IVORY,1.1,.55)
        s.path("M410 1000 L650 1160 L675 1135 L445 975 Z",GOLD,4,.84)
        s.path("M640 1153 L675 1135 L663 1170 Z",IVORY,1,.75)
        s.circle(410,1000,48,GOLD,.13)
        for r in (210,300): s.add(f'<circle cx="540" cy="1040" r="{r}" fill="none" stroke="{GOLD}" stroke-width=".8" opacity=".16"/>')
    elif scene == "path":
        s.path("M330 1340 Q380 1260 490 1200 Q600 1140 520 1080 Q460 1030 560 970 Q660 910 600 840",IVORY,2,.58)
        s.path("M750 1340 Q690 1260 580 1200 Q470 1140 550 1080 Q610 1030 510 970 Q410 910 470 840",IVORY,2,.58)
        s.circle(600,835,8,RED,.95); s.circle(600,835,43,RED,.12)
        s.circle(492,1160,8,IVORY,.8)
        s.path("M492 1170 L492 1200 M492 1180 L480 1190 M492 1180 L504 1190 M492 1200 L482 1213 M492 1200 L502 1213",IVORY,1.5,.65)
        for i in range(80):
            x=s.rng.randrange(100,980); y=s.rng.randrange(790,1320)
            s.circle(x,y,s.rng.choice([.6,.9,1.2]),IVORY,s.rng.uniform(.12,.42))


def cover_art_data(slug: str):
    names={
        "01-midnight-replay":"01-midnight-replay-cover.png",
        "02-the-return":"02-the-return-cover.png",
        "03-one-word-year":"03-one-word-year-cover.png",
    }
    source=ROOT/"assets"/"carousel-art"/names[slug]
    image=Image.open(source).convert("RGB")
    target=1080/1350
    ratio=image.width/image.height
    if ratio>target:
        width=int(image.height*target); left=(image.width-width)//2
        image=image.crop((left,0,left+width,image.height))
    else:
        height=int(image.width/target); top=(image.height-height)//2
        image=image.crop((0,top,image.width,top+height))
    image=image.resize((1080,1350),Image.Resampling.LANCZOS)
    buf=io.BytesIO(); image.save(buf,format="JPEG",quality=93,optimize=True,progressive=True)
    return "data:image/jpeg;base64,"+base64.b64encode(buf.getvalue()).decode("ascii")


def render_slide(post, index, slide, scene):
    mode=post["mode"]
    etch=mode=="etch" or (mode=="hybrid" and index in (0,2,4))
    theme="etch" if etch else "cinema"
    s=SVG(1080,1350,seed=(index+1)*99+sum(map(ord,post["slug"])))
    hero=(index==0)
    if hero:
        uri=cover_art_data(post["slug"])
        s.add(f'<image x="0" y="0" width="1080" height="1350" preserveAspectRatio="none" href="{uri}"/>')
    else:
        base(s, "etch" if etch else "cinema")
        draw_scene(s,scene,etch)
        draw_detail(s,scene,etch)
    # Restrained editorial veil keeps exact typography readable without burying the artwork.
    if hero:
        s.add('<defs><linearGradient id="copyshade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#030407" stop-opacity=".70"/><stop offset=".32" stop-color="#030407" stop-opacity=".42"/><stop offset=".56" stop-color="#030407" stop-opacity=".08"/><stop offset="1" stop-color="#030407" stop-opacity="0"/></linearGradient></defs>')
        s.rect(0,0,1080,760,"url(#copyshade)")
    else:
        s.add('<defs><linearGradient id="copyshade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#030407" stop-opacity=".99"/><stop offset=".72" stop-color="#030407" stop-opacity=".94"/><stop offset="1" stop-color="#030407" stop-opacity=".50"/></linearGradient></defs>')
        s.rect(0,0,1080,875,"url(#copyshade)")
    # Header
    s.add(f'<text x="540" y="86" text-anchor="middle" fill="{IVORY}" opacity=".94" font-family="DejaVu Serif" font-size="17px" font-weight="400" letter-spacing="4px">THE THRONE OF WISDOM</text>')
    headline,support,body=slide
    hlines=wrap(headline,29)
    title_size=47 if len(hlines)<3 else 43
    title_y=205
    s.text_lines(hlines,94,title_y,title_size,IVORY,int(title_size*1.28),"400","DejaVu Serif",0,1)
    after=title_y+len(hlines)*int(title_size*1.28)+15
    if support:
        slines=wrap(support,58)
        s.text_lines(slines,96,after,27,MUTED,39,"400","DejaVu Serif",0,.98)
        after+=len(slines)*39+23
    if body:
        # Keep list steps visually distinct and paragraphs comfortably legible.
        paragraphs=body.split("\n")
        lines=[]
        for p in paragraphs:
            if not p:
                lines.append("")
            elif p[:2] in ("1.","2.","3."):
                lines += wrap(p,56)
            else:
                lines += wrap(p,59)
        font=26 if len(lines)>9 else 28
        line_h=38 if font==26 else 41
        s.text_lines(lines,96,after,font,IVORY,line_h,"400","DejaVu Serif",0,.97)
    # Frame, footer and slide index
    s.line(94,1241,986,1241,IVORY,.7,.2)
    s.text_lines(["@thethroneofwisdom"],94,1284,17,IVORY,22,"400","DejaVu Serif",0,.82)
    s.text_lines([f"{index+1:02d} / 05"],882,1284,17,IVORY,22,"400","DejaVu Serif",0,.82)
    svg=s.finish()
    dest=OUT/post["slug"]/f"slide-{index+1:02d}.png"
    dest.parent.mkdir(parents=True,exist_ok=True)
    raster_svg(svg,dest,1080,1350)
    # Keep editable vector masters alongside PNG exports.
    (dest.with_suffix('.svg')).write_text(svg,encoding='utf-8')


def animation_still(name: str, seed: int):
    # Use the selected full-detail hero art as the actual animation source, rather than
    # drawing unrelated particles over a simplified substitute.
    sources={"chairs":"01-midnight-replay-cover.png","nebula":"03-one-word-year-cover.png"}
    source=ROOT/"assets"/"carousel-art"/sources[name]
    image=Image.open(source).convert("RGB")
    image=ImageOps.fit(image,(768,768),method=Image.Resampling.LANCZOS,centering=(.5,.5))
    draw=ImageDraw.Draw(image)
    font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",11)
    draw.text((24,738),"@thethroneofwisdom",font=font,fill=(220,215,205),stroke_width=0)
    path=OUT/"animations"/f"{name}-base.png"
    path.parent.mkdir(parents=True,exist_ok=True)
    image.save(path,optimize=True)
    return path


def make_loop(base_path: Path, name: str, seed: int):
    im=Image.open(base_path).convert("RGB")
    footer=im.crop((0,728,768,768))
    arr=np.asarray(im)
    gray=arr.max(axis=2)
    ys,xs=np.where(gray>115)
    # Use each luminous source pixel as its own tiny engraved mark. Deterministic spatial
    # subsampling retains fine lines while keeping GIF encoding efficient.
    rng=random.Random(seed)
    pts=[]
    for x,y in zip(xs.tolist(),ys.tolist()):
        if y >= 728 or rng.random() > .70: continue
        color=tuple(int(v) for v in arr[y,x])
        if color[0]>100 and color[0]>color[1]*1.25:
            kind="ember"
        else:
            kind="mark"
        life=rng.choice((12,24)); phase=rng.randrange(24)
        if name=="chairs":
            # Gentle upward field with a subtle outward fan from the ground.
            vx=(x-384)/384*.34; vy=-1.0
            # Keep the chairs, crescent and ember nearly fixed for instant recognition.
            protected=(80<x<340 and 300<y<625) or (428<x<690 and 300<y<625) or (abs(x-384)<18 and 475<y<520) or (abs(x-384)<36 and 340<y<390)
        else:
            # Smooth regional blend, aligned to the selected image: spiral core ~(.50,.35),
            # moon upper-right, figure lower-left-of-centre, and rising ground.
            core_x,core_y=388,271
            dx=x-core_x; dy=y-core_y; rr=max(1,math.hypot(dx,dy))
            if y<430 and 145<x<630:
                vx=dx/rr*.78 - dy/rr*.12; vy=dy/rr*.78 + dx/rr*.12
            elif x>585 and y<150:
                mx=x-650; my=y-45; mr=max(1,math.hypot(mx,my)); vx=mx/mr*.55; vy=my/mr*.55
            elif y>590 and x<440:
                vx=(x-246)/384*.24; vy=-.78
            else:
                vx=(x-384)/384*.28; vy=-.82
            protected=(abs(x-core_x)<30 and abs(y-core_y)<25) or (abs(x-650)<42 and abs(y-45)<35) or (270<x<345 and 625<y<720) or (200<x<300 and 660<y<715)
        speed=rng.uniform(1.5,4.8)
        if protected: speed*=.17
        if rng.random()<.035 and not protected: speed=rng.uniform(7,12)
        mag=max(.001,math.hypot(vx,vy)); vx=vx/mag; vy=vy/mag
        pts.append((x,y,color,life,phase,vx*speed,vy*speed,kind,rng.randrange(0,3)))
    frames=[]
    for f in range(24):
        frame=Image.new("RGB",(768,768),(3,3,3)); draw=ImageDraw.Draw(frame)
        for x,y,col,life,phase,vx,vy,kind,trail in pts:
            age=(f-phase)%life
            progress=age/life
            # Source is restored at cycle boundary; strokes are short, sharp one-pixel traces.
            px=x+vx*progress; py=y+vy*progress
            if kind=="ember": c=(max(col[0],190),max(col[1],38),max(col[2],22))
            else: c=col
            # Every mark remains independently phased; limited low-age visibility suggests quiet shedding.
            if progress<.92:
                x0=int(round(px)); y0=int(round(py))
                if trail and progress>.28:
                    tx=int(round(vx*.4)); ty=int(round(vy*.4))
                    draw.line((x0-tx,y0-ty,x0,y0),fill=c,width=1)
                else: draw.point((x0,y0),fill=c)
        frame.paste(footer,(0,728))
        frames.append(frame)
    gif=base_path.with_name(f"{name}-loop.gif")
    frames[0].save(gif,save_all=True,append_images=frames[1:],duration=40,loop=0,disposal=2,optimize=True)
    # 6 repeats of 24 frames = 5.76 s at 25 fps.
    mp4=base_path.with_name(f"{name}-loop.mp4")
    writer=imageio.get_writer(str(mp4),fps=25,codec="libx264",quality=8,macro_block_size=1,ffmpeg_log_level="error")
    try:
        for _ in range(6):
            for frame in frames: writer.append_data(np.asarray(frame))
    finally: writer.close()


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    for post in POSTS:
        for i,slide in enumerate(post["slides"]):
            render_slide(post,i,slide,SCENES[post["slug"]][i])
    for name,seed in (("chairs",711),("nebula",992)):
        still=animation_still(name,seed)
        make_loop(still,name,seed+13)
    print(f"Wrote carousel PNG/SVGs and loop files beneath {OUT}")

if __name__=="__main__": main()
