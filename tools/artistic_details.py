"""Extra ornament and hand-drawn detail used by the vector art generator."""

def draw_detail(s, scene, etch):
    ivory = "#E8E3DA" if etch else "#D7D1C6"
    gold = "#DAB675"
    red = "#D9381E"
    hair = 1.0 if etch else 1.5
    opacity = .58 if etch else .50
    if scene in ("chairs", "dawn"):
        # Inlaid chair crests, carved rails, distressed stone, and the threshold between them.
        for cx in (350, 730):
            s.path(f"M{cx-47} 952 Q{cx} 914 {cx+47} 952 M{cx-40} 963 Q{cx} 934 {cx+40} 963", ivory, hair, opacity)
            s.circle(cx,947,5,ivory,.62)
            for dx in (-63,-50,50,63):
                s.path(f"M{cx+dx} 1028 q{-8 if dx<0 else 8} 9 0 18 q{-8 if dx<0 else 8} 9 0 18",ivory,.7,.4)
            s.path(f"M{cx-62} 1142 Q{cx} 1160 {cx+62} 1142",ivory,.8,.38)
        # Etched, receding arch and broken stones
        s.path("M115 1232 L115 1030 Q540 820 965 1030 L965 1232",ivory,1.1,.19)
        for i in range(52):
            x=s.rng.randrange(110,970); y=s.rng.randrange(1190,1280)
            s.line(x,y,x+s.rng.randrange(2,7),y-1,ivory,.55,s.rng.uniform(.12,.38))
        s.path("M495 1065 Q540 1048 585 1065", "#F06443", .7,.58)
    elif scene == "bathroom":
        # Mirror bevels, a washbasin, tiled wall, and the jawline reflection.
        s.path("M298 844 L298 1108 M767 844 L767 1108",ivory,.65,.30)
        s.path("M278 1148 Q530 1120 795 1148 L760 1187 Q530 1165 310 1187 Z",ivory,1.2,.43)
        s.path("M485 1164 Q530 1194 575 1164",ivory,1,.48)
        for x in range(330,760,36): s.line(x,1125,x+1,1131,ivory,.55,.22)
        s.path("M489 973 Q531 922 570 974 M502 985 Q530 1000 556 984",ivory,.9,.45)
        s.circle(524,1009,2,red,.9)
    elif scene == "door":
        # Carved portal bands and tiny marks that lead toward the opening.
        s.path("M286 1240 L286 884 Q540 765 794 884 L794 1240",ivory,1.1,.35)
        s.path("M325 1230 L325 915 Q540 815 755 915 L755 1230",ivory,.8,.36)
        for side in (0,1):
            x=300 if side==0 else 780
            for y in range(925,1200,25):
                s.path(f"M{x} {y} q12 -8 0 -16 q-12 -8 0 -16",ivory,.7,.35)
        for i in range(8):
            s.circle(540+(i%2*2-1)*(25+i*13),1120+i*13,.8,ivory,.48)
        s.path("M548 942 L548 1210", "#F06443", .7,.72)
    elif scene == "breath":
        # A clearer palm resting over the sternum, five curved fingers, one quiet breath ribbon.
        s.path("M467 1170 Q451 1140 456 1105 Q458 1090 468 1097 Q476 1101 473 1133 L479 1090 Q482 1077 491 1082 Q499 1086 494 1125 L503 1080 Q506 1066 515 1071 Q522 1075 517 1114 L528 1087 Q533 1075 541 1081 Q548 1087 540 1120 Q559 1110 568 1121 Q574 1130 561 1145 L535 1172",ivory,1.1,.7)
        s.path("M472 1135 Q496 1148 520 1136 Q542 1128 559 1140",ivory,.75,.5)
        for k in range(4):
            s.path(f"M{486+k*12} 1022 C{450+k*10} 980 {485+k*16} 955 {526+k*7} 928",ivory,.75,.3)
        s.path("M495 1183 Q520 1190 542 1181", "#E65A3D", .7,.55)
    elif scene == "bridge":
        # Mist layers, lantern halo rings, stone seams, and watery reflections.
        s.add('<ellipse cx="572" cy="1108" rx="90" ry="75" fill="url(#warm)" opacity=".26"/>')
        for r in (20,37,58): s.add(f'<circle cx="572" cy="1108" r="{r}" fill="none" stroke="{gold}" stroke-width=".7" opacity=".32"/>')
        for y in (1190,1210,1230,1250):
            s.path(f"M140 {y} Q540 {y-55} 940 {y}",gold,.65,.22)
        for i in range(14):
            x=180+i*53; y=930+(i%4)*43
            s.path(f"M{x} {y} q22 -9 44 0", "#B8BBC2",1.2,.17)
        s.path("M516 1062 Q540 1047 563 1061",gold,.8,.65)
    elif scene == "hall":
        # Ribbed vault, floor reflections, seated meditator, and drifting thought-stars.
        s.path("M70 990 Q540 640 1010 990 M145 1040 Q540 750 935 1040",gold,1,.28)
        for x in (170,380,700,910):
            s.path(f"M{x-62} 1220 L{x-62} 916 M{x+62} 1220 L{x+62} 916",gold,.8,.24)
            for y in range(960,1190,35): s.line(x-65,y,x-58,y,gold,.8,.28)
        s.path("M490 1175 Q540 1110 590 1175 M500 1150 Q540 1122 580 1150",ivory,1.1,.55)
        for x,y,r in ((400,920,5),(675,880,4),(458,860,3),(622,990,4),(520,930,3)):
            s.circle(x,y,r,gold,.9); s.circle(x,y,r*3,gold,.12)
            s.path(f"M{x-8} {y+10} Q{x} {y+22} {x+9} {y+10}",gold,.6,.32)
    elif scene == "water":
        # Star-reflection column, shoreline grasses, and a carefully etched mountain horizon.
        s.path("M75 986 L215 845 L300 934 L400 815 L520 958 M650 950 L790 830 L870 909 L965 820 L1050 956",ivory,1.1,.48)
        for x in range(90,1000,42):
            y=1210+s.rng.randrange(-16,18)
            s.path(f"M{x} {y} q-7 -20 -3 -34 M{x+5} {y} q10 -16 8 -29",gold,.7,.25)
        for i in range(15):
            y=1040+i*11; span=24+i*9
            s.line(540-span,y,540+span,y,gold,.55,max(.10,.40-i*.017))
        s.circle(540,1055,3,gold,.92)
    elif scene == "flame":
        # Curled fingers with subtle gold reflected in the palm and a floating halo.
        s.add('<ellipse cx="540" cy="1178" rx="190" ry="115" fill="url(#warm)" opacity=".22"/>')
        s.path("M300 1180 Q330 1142 377 1149 Q409 1155 440 1180 M780 1180 Q750 1142 703 1149 Q671 1155 640 1180",ivory,.9,.60)
        for i in range(4):
            s.path(f"M{360+i*18} 1180 Q{390+i*12} {1200+i*9} {425+i*10} {1211+i*7}",ivory,.75,.46)
            s.path(f"M{720-i*18} 1180 Q{690-i*12} {1200+i*9} {655-i*10} {1211+i*7}",ivory,.75,.46)
        s.path("M530 1140 Q540 1120 550 1140",gold,.9,.84)
        for a in range(0,360,45):
            import math
            x=540+math.cos(math.radians(a))*125; y=1085+math.sin(math.radians(a))*75
            s.circle(x,y,1.3,gold,.66)
    elif scene == "home":
        # Distant peak layers, warmly lit panes, smoke thread, and wayfinding stars.
        s.path("M60 1045 L250 925 L358 1010 L495 875 L610 1006 L766 896 L1020 1070",ivory,1.15,.35)
        s.path("M0 1110 Q230 1015 430 1115 T850 1090 T1120 1080",gold,.9,.28)
        s.path("M755 810 Q790 760 750 725 Q718 690 752 654",ivory,.8,.30)
        s.path("M745 965 L745 1050 M775 965 L775 1050 M745 1005 L775 1005",gold,1,.52)
        for x,y in ((170,830),(300,760),(920,760),(1010,890)):
            s.line(x-5,y,x+5,y,gold,.65,.52); s.line(x,y-5,x,y+5,gold,.65,.52)
    elif scene == "nebula":
        # Spiral-out rays, micrometeor trails, crater rim and eye-like core details.
        import math
        for arm in range(5):
            for k in range(18):
                t=.3+k*.28+arm*math.tau/5; r=65+t*28
                x=540+math.cos(t)*r; y=1000+math.sin(t)*r*.52
                s.line(x,y,x+math.cos(t)*s.rng.randrange(3,10),y+math.sin(t)*s.rng.randrange(2,7),ivory,.6,s.rng.uniform(.18,.48))
        s.add('<ellipse cx="540" cy="1000" rx="27" ry="15" fill="none" stroke="#F1DCC1" stroke-width=".8" opacity=".66"/>')
        s.circle(540,1000,2.5,"#FFE2A0",.98)
        s.path("M130 1252 Q280 1190 420 1245 M680 1245 Q830 1187 980 1255",ivory,.85,.38)
        for i in range(13):
            x=180+i*61; y=1080+s.rng.randrange(-35,42)
            s.circle(x,y,s.rng.choice([.7,1,1.4]),ivory,s.rng.uniform(.25,.62))
    elif scene == "desk":
        # Frosted window and snow roofs behind the warm pool of page light.
        s.path("M75 1030 L75 790 L345 790 L345 1040 M210 790 L210 1040 M75 910 L345 910",ivory,1,.36)
        s.path("M92 965 L150 910 L195 955 L258 875 L330 952",ivory,1,.39)
        for _ in range(45):
            x=s.rng.randrange(82,338); y=s.rng.randrange(800,1025)
            s.circle(x,y,.8,ivory,s.rng.uniform(.18,.48))
        s.path("M385 1098 Q470 1082 555 1098 M385 1125 Q500 1111 635 1125 M390 1150 Q520 1140 655 1150",gold,.65,.37)
        s.path("M800 1000 C785 967 820 946 807 922 C848 954 837 981 800 1000",gold,1,.8)
    elif scene == "compass":
        # Engraved cardinal fleurons and fine zodiac-like ticks, not decorative clutter.
        import math
        cx,cy=540,1080
        for deg,label in ((-90,"N"),(0,"E"),(90,"S"),(180,"W")):
            a=math.radians(deg); x=cx+math.cos(a)*305; y=cy+math.sin(a)*305
            s.text_lines([label],x-5,y+5,11,ivory,12,"400","DejaVu Serif",0,.6)
            s.circle(cx+math.cos(a)*220,cy+math.sin(a)*220,2,gold,.72)
        s.path("M540 810 Q525 850 540 885 Q555 850 540 810 Z",ivory,.75,.50)
        for i in range(24):
            a=math.tau*i/24; x=cx+math.cos(a)*195; y=cy+math.sin(a)*195
            s.circle(x,y,.9,ivory,.55)
        s.circle(cx,cy,19,"#09090B",.88)
    elif scene == "writing":
        # Hand, nib, candle pool and journal crease.
        s.path("M430 1050 Q448 1018 469 1039 L513 1090 L548 1072 Q561 1066 570 1078 Q579 1091 563 1103 L504 1145 Q480 1158 458 1137 L417 1103",ivory,1.15,.66)
        s.path("M645 1180 L655 1140 M662 1180 L672 1140",ivory,.8,.36)
        s.path("M398 1075 Q393 1000 422 978 Q447 1014 432 1077",gold,.9,.52)
        s.path("M540 1028 Q515 990 540 957 Q568 995 540 1028 Z",gold,.9,.74,gold)
        s.add('<ellipse cx="540" cy="1050" rx="170" ry="120" fill="url(#warm)" opacity=".15"/>')
        s.path("M540 1160 L540 1215",ivory,.6,.35)
    elif scene == "path":
        # Layered moonlit ridges, path stones, star motes and a lone wayfarer.
        s.path("M70 1270 Q255 1110 410 1210 T760 1180 T1050 1260",ivory,.9,.31)
        s.path("M145 1300 Q300 1160 435 1245 M650 1240 Q815 1120 960 1290",ivory,.8,.28)
        for i in range(8):
            s.path(f"M{455+i*12} {1190-i*29} q22 -5 45 0",gold,.7,.32)
        for x,y in ((290,890),(800,870),(920,960),(170,1050)):
            s.circle(x,y,1.2,ivory,.72)
            s.line(x-4,y,x+4,y,ivory,.6,.55)
            s.line(x,y-4,x,y+4,ivory,.6,.55)
        s.path("M600 820 Q630 790 660 820",red,.8,.54)
