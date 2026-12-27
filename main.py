#!/usr/bin/env python3
"""One image, no words: an innocent cat beside the sofa it never touched.

Pure-stdlib procedural illustration. Writes a 1024x1024 PNG to
/output/entry.png (falls back to ./output/entry.png when /output is absent).
"""
import math
import os
import struct
import zlib

W = H = 1024
px = bytearray(W * H * 3)


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i:i + 3] = bytes(c)


def blend(x, y, c, a):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        for k in range(3):
            px[i + k] = int(px[i + k] * (1 - a) + c[k] * a)


def rect(x0, y0, x1, y1, c):
    for y in range(max(0, y0), min(H, y1)):
        row = y * W * 3
        seg = bytes(c) * (min(W, x1) - max(0, x0))
        px[row + max(0, x0) * 3: row + min(W, x1) * 3] = seg


def ellipse(cx, cy, rx, ry, c, a=1.0):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        for x in range(int(cx - dx), int(cx + dx) + 1):
            if a >= 1:
                put(x, y, c)
            else:
                blend(x, y, c, a)


def circle(cx, cy, r, c, a=1.0):
    ellipse(cx, cy, r, r, c, a)


def rrect(x0, y0, x1, y1, r, c):
    rect(x0 + r, y0, x1 - r, y1, c)
    rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, c)


def line(x0, y0, x1, y1, w, c, a=1.0):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0)))
    for s in range(steps + 1):
        t = s / steps
        circle(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t), w / 2, c, a)


def poly(pts, c):
    ys = [p[1] for p in pts]
    for y in range(min(ys), max(ys) + 1):
        xs = []
        for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
            if (ay <= y < by) or (by <= y < ay):
                xs.append(ax + (y - ay) * (bx - ax) / (by - ay))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            rect(int(xs[i]), y, int(xs[i + 1]) + 1, y + 1, c)


def arc(cx, cy, rx, ry, a0, a1, w, c):
    steps = 90
    prev = None
    for s in range(steps + 1):
        t = a0 + (a1 - a0) * s / steps
        p = (cx + rx * math.cos(t), cy + ry * math.sin(t))
        if prev:
            line(int(prev[0]), int(prev[1]), int(p[0]), int(p[1]), w, c)
        prev = p


# palette
WALL = (246, 231, 205); WALL2 = (238, 216, 184); FLOOR = (176, 124, 84)
FLOOR2 = (156, 106, 68); RUG = (196, 84, 76); RUG2 = (222, 158, 120)
SOFA = (38, 128, 128); SOFA_D = (27, 99, 103); SOFA_L = (66, 156, 152)
CUSH = (232, 176, 84); CUSH2 = (214, 96, 84); CREAM = (252, 244, 224)
CAT = (240, 148, 52); CAT_D = (205, 108, 32); CAT_L = (252, 196, 120)
INK = (52, 38, 34); WHITE = (255, 252, 246); PINK = (244, 150, 150)

# room: wall with soft vertical bands, floorboards
rect(0, 0, W, 700, WALL)
for x in range(0, W, 128):
    rect(x, 0, x + 60, 700, WALL2)
rect(0, 700, W, H, FLOOR)
for y in range(716, H, 56):
    rect(0, y, W, y + 5, FLOOR2)
for x in range(40, W, 220):
    rect(x, 700, x + 5, H, FLOOR2)
rect(0, 688, W, 704, (214, 188, 152))

# tilted picture frame (someone bumped it) - abstract sun, no text
poly([(96, 96), (330, 70), (352, 268), (118, 296)], (120, 84, 56))
poly([(118, 116), (312, 94), (330, 248), (136, 272)], (196, 226, 232))
circle(196, 168, 42, (248, 196, 76))
poly([(136, 272), (230, 196), (330, 248)], (110, 168, 120))

# rug
ellipse(470, 900, 440, 118, RUG)
ellipse(470, 900, 380, 92, RUG2)
ellipse(470, 900, 310, 68, RUG)

# ---- sofa (left/centre, big so it reads at thumbnail size) ----
ellipse(400, 838, 360, 42, (0, 0, 0), 0.18)          # shadow
rrect(70, 330, 660, 640, 46, SOFA_D)                  # back
rrect(92, 352, 638, 560, 38, SOFA)
# back cushions
rrect(120, 376, 352, 548, 34, SOFA_L)
rrect(372, 376, 606, 548, 34, SOFA_L)
# seat cushions: left one sagging with a cat-shaped dent
rrect(112, 548, 366, 660, 30, SOFA)
rrect(380, 548, 620, 660, 30, SOFA)
ellipse(238, 596, 104, 40, SOFA_D)                    # the dent
ellipse(238, 588, 88, 30, (20, 80, 84))
ellipse(196, 578, 34, 22, (16, 66, 70))               # curled-cat hollow
ellipse(272, 582, 40, 24, (16, 66, 70))
# armrests
rrect(48, 470, 150, 740, 42, SOFA_D)
rrect(580, 470, 682, 740, 42, SOFA_D)
ellipse(99, 478, 52, 26, SOFA)
ellipse(631, 478, 52, 26, SOFA)
rect(92, 740, 122, 792, (90, 60, 40))
rect(608, 740, 638, 792, (90, 60, 40))
# throw pillows: one upright, one toppled onto the floor
rrect(140, 430, 262, 552, 26, CUSH)
ellipse(201, 491, 16, 16, CUSH2)
poly([(452, 452), (566, 428), (588, 540), (474, 566)], CUSH2)   # askew pillow
poly([(300, 742), (452, 716), (486, 812), (334, 842)], CUSH)    # toppled cushion
ellipse(392, 778, 18, 14, CUSH2)

# ---- the evidence: claw slashes, stuffing, fur ----
def slashes(x, y, n, length, ang):
    # claw tears: dark groove with pale frayed fabric either side
    for i in range(n):
        ox, oy = i * 19, i * 6
        ex, ey = x + ox + int(length * math.cos(ang)), y + oy + int(length * math.sin(ang))
        line(x + ox + 3, y + oy + 3, ex + 3, ey + 3, 11, (18, 74, 78))
        line(x + ox, y + oy, ex, ey, 8, CREAM)
        line(x + ox, y + oy, ex, ey, 3, (226, 208, 172))

slashes(70, 524, 4, 74, 1.05)          # left armrest shredded
slashes(600, 516, 4, 78, 1.15)         # right armrest shredded
slashes(414, 474, 4, 92, 0.9)          # back cushion
slashes(154, 566, 3, 64, 1.2)          # seat edge
# sofa seams / piping so the cushions read as cushions
line(362, 392, 362, 540, 6, SOFA_D)
line(112, 548, 620, 548, 6, SOFA_D)
arc(238, 596, 104, 40, 0.05 * math.pi, 0.95 * math.pi, 6, SOFA_L)
# torn seam with stuffing bursting out
poly([(470, 600), (560, 586), (576, 640), (486, 656)], (18, 74, 78))
for cx, cy, r in ((500, 606, 30), (540, 596, 26), (522, 632, 28), (566, 624, 20), (486, 632, 20)):
    circle(cx, cy, r, WHITE)
    circle(cx - 6, cy - 6, r // 2, CREAM)
for cx, cy, r in ((430, 700, 16), (596, 700, 13), (330, 700, 12), (660, 742, 15), (250, 726, 11)):
    circle(cx, cy, r, WHITE)           # escaped stuffing on the floor

def fur(x, y, s=1.0):
    # a shed tuft: a few loose orange strands lying flat
    for dx, dy, ln, c in ((-16, -4, 30, CAT), (-12, 3, 34, CAT_L),
                          (-8, 9, 26, CAT_D), (-14, -10, 22, CAT_L)):
        line(x + int(dx * s), y + int(dy * s),
             x + int((dx + ln) * s), y + int((dy + 5) * s), 5, c)

for x, y, s in ((238, 580, 1.4), (300, 606, 1.1), (180, 610, 1.0), (520, 470, 1.2),
                (620, 486, 1.0), (120, 486, 1.0), (400, 640, 1.2), (700, 820, 1.1),
                (560, 850, 1.0), (330, 880, 1.2), (180, 830, 1.0), (760, 700, 0.9)):
    fur(x, y, s)                       # orange fur absolutely everywhere

# paw-print trail from the sofa straight to the suspect
def paw(x, y, s=1.0, a=0.55):
    ellipse(x, y, int(15 * s), int(12 * s), (120, 78, 52), a)
    for dx, dy in ((-18, -14), (-6, -20), (7, -20), (18, -13)):
        ellipse(x + int(dx * s), y + int(dy * s), int(6 * s), int(8 * s), (120, 78, 52), a)

for x, y in ((520, 856), (596, 896), (668, 852), (736, 894)):
    paw(x, y, 1.15, 0.7)

# unravelled yarn ball, front-left where it can be seen
ellipse(176, 946, 52, 14, (0, 0, 0), 0.16)
circle(176, 906, 42, (150, 96, 190))
for a0 in (0.2, 1.2, 2.3, 3.4, 4.5):
    arc(176, 906, 40, 40, a0, a0 + 2.4, 5, (118, 70, 160))
line(214, 928, 330, 950, 6, (150, 96, 190))
line(330, 950, 430, 928, 6, (150, 96, 190))
line(430, 928, 520, 946, 6, (150, 96, 190))

# the pristine, untouched scratching post standing right beside the suspect
ellipse(968, 922, 52, 16, (0, 0, 0), 0.16)
rrect(922, 896, 1014, 924, 10, (150, 110, 76))
rect(946, 560, 990, 900, (216, 188, 146))
for y in range(572, 896, 26):
    line(946, y, 990, y + 10, 5, (186, 156, 112))
rrect(928, 528, 1008, 566, 14, (196, 96, 84))
ellipse(968, 532, 40, 12, (222, 130, 112))
line(968, 566, 968, 606, 5, (120, 90, 60))
circle(968, 622, 17, (232, 176, 84))   # dangling toy, also untouched

# ---- the suspect: sitting primly beside the sofa, halo of innocence ----
ellipse(838, 922, 128, 30, (0, 0, 0), 0.18)
# tail wrapped primly around the front paws, stuffing stuck to the tip
arc(838, 862, 122, 58, 0.08 * math.pi, 0.92 * math.pi, 36, CAT)
for t in (0.25, 0.45, 0.65):
    a = t * math.pi
    line(int(838 + 104 * math.cos(a)), int(862 + 44 * math.sin(a)),
         int(838 + 140 * math.cos(a)), int(862 + 72 * math.sin(a)), 11, CAT_D)
circle(716, 884, 21, CAT_L)
circle(706, 864, 15, WHITE)            # stuffing on the tail tip
circle(728, 858, 11, WHITE)
# body
ellipse(838, 800, 104, 122, CAT)
ellipse(838, 836, 62, 84, CREAM)       # white chest/belly
for y in (736, 776, 816):              # flank stripes only, belly stays clean
    line(748, y, 786, y + 14, 11, CAT_D)
    line(928, y, 890, y + 14, 11, CAT_D)
# front legs straight down, paws together like a statue
rrect(788, 806, 826, 916, 18, CAT)
rrect(850, 806, 888, 916, 18, CAT)
ellipse(807, 918, 28, 15, CAT_L)
ellipse(869, 918, 28, 15, CAT_L)
for x in (796, 807, 818, 858, 869, 880):
    line(x, 908, x, 922, 4, CAT_D)
circle(884, 900, 13, WHITE)            # stuffing stuck to one paw
circle(898, 890, 9, WHITE)
# head, tilted, eyes wide and looking away from the sofa
for sgn in (-1, 1):                    # tall ears, outlined so they read
    poly([(838 + sgn * 96, 548), (838 + sgn * 26, 622), (838 + sgn * 104, 664)], CAT_D)
    poly([(838 + sgn * 90, 560), (838 + sgn * 38, 624), (838 + sgn * 96, 656)], CAT)
    poly([(838 + sgn * 82, 580), (838 + sgn * 52, 626), (838 + sgn * 88, 646)], PINK)
circle(838, 652, 104, CAT)
ellipse(838, 706, 56, 40, CREAM)       # muzzle
for dx in (-44, 0, 44):                # forehead stripes
    line(838 + dx, 556, 838 + dx, 592, 9, CAT_D)
# huge innocent eyes, pupils slid sideways away from the crime scene
for cx in (792, 884):
    ellipse(cx, 648, 30, 36, WHITE)
    circle(cx + 13, 640, 17, (70, 140, 90))
    circle(cx + 15, 640, 9, INK)
    circle(cx + 20, 632, 5, WHITE)
    arc(cx, 612, 34, 18, 1.15 * math.pi, 1.85 * math.pi, 7, CAT_D)   # raised brows
# tiny nose + prim little mouth
poly([(826, 690), (850, 690), (838, 702)], PINK)
arc(826, 700, 13, 10, 0.1 * math.pi, 0.95 * math.pi, 5, INK)
arc(850, 700, 13, 10, 0.05 * math.pi, 0.9 * math.pi, 5, INK)
ellipse(758, 692, 22, 13, PINK, 0.55)  # blush
ellipse(918, 692, 22, 13, PINK, 0.55)
for sgn in (-1, 1):                    # whiskers, one with stuffing on it
    for dy in (-12, 0, 12):
        line(838 + sgn * 44, 696 + dy // 2, 838 + sgn * 128, 688 + dy, 4, WHITE)
circle(952, 676, 12, WHITE)
circle(966, 686, 8, WHITE)
# halo, slightly crooked
arc(838, 520, 66, 20, 0, 2 * math.pi, 11, (250, 206, 84))
arc(838, 520, 66, 20, 0, 2 * math.pi, 5, (252, 228, 140))


def write_png(path):
    raw = b"".join(b"\x00" + bytes(px[y * W * 3:(y + 1) * W * 3]) for y in range(H))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


if __name__ == "__main__":
    out = "/output/entry.png" if os.path.isdir("/output") else "output/entry.png"
    print(out, write_png(out), "bytes")
