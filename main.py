#!/usr/bin/env python3
"""One image: the cat who definitely didn't touch the sofa.

Pure-stdlib rasterizer (no PIL in the grader): span-filled shapes on an
RGB buffer, encoded as PNG with zlib + struct. Writes /output/entry.png
(falls back to ./entry.png when /output is not writable, for local runs).
"""
import math
import os
import struct
import zlib

W = H = 1024
buf = bytearray(W * H * 3)

# palette
INK = (58, 38, 32)
WALL_T = (250, 231, 199)
WALL_B = (243, 210, 166)
FLOOR = (176, 118, 74)
FLOOR_D = (150, 97, 58)
RUG = (196, 84, 70)
RUG_D = (168, 66, 56)
SOFA = (38, 128, 124)
SOFA_L = (62, 158, 150)
SOFA_D = (26, 96, 94)
SOFA_XD = (18, 72, 72)
CUSHION = (240, 178, 62)
CUSHION_D = (214, 150, 40)
CAT = (244, 150, 60)
CAT_L = (252, 183, 102)
CAT_D = (214, 112, 38)
CREAM = (255, 240, 214)
PINK = (244, 150, 160)
WHITE = (255, 252, 246)
SCRATCH = (222, 240, 232)
STUFFING = (250, 246, 232)


def px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i:i + 3] = bytes(c)


def span(y, x0, x1, c):
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0)); x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, c):
    for y in range(int(y0), int(y1) + 1):
        span(y, x0, x1, c)


def ellipse(cx, cy, rx, ry, c):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(y, cx - dx, cx + dx, c)


def rrect(x0, y0, x1, y1, r, c):
    rect(x0 + r, y0, x1 - r, y1, c)
    rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        ellipse(cx, cy, r, r, c)


def polygon(pts, c):
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, xs[i], xs[i + 1], c)


def disc(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def line(x0, y0, x1, y1, wdt, c):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0)))
    for i in range(steps + 1):
        t = i / steps
        disc(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, wdt / 2, c)


def polyline(pts, wdt, c):
    for a, b in zip(pts, pts[1:]):
        line(a[0], a[1], b[0], b[1], wdt, c)


def outlined_ellipse(cx, cy, rx, ry, fill, ow=7):
    ellipse(cx, cy, rx + ow, ry + ow, INK)
    ellipse(cx, cy, rx, ry, fill)


def outlined_rrect(x0, y0, x1, y1, r, fill, ow=7):
    rrect(x0 - ow, y0 - ow, x1 + ow, y1 + ow, r + ow, INK)
    rrect(x0, y0, x1, y1, r, fill)


def fur_tuft(cx, cy, s, c=CAT_L):
    """Little clump of shed fur: a few curved hair strokes, not a star."""
    for dx, dy, bend in ((-1.0, 0.35, -0.35), (-0.55, -0.55, -0.5),
                         (0.15, -0.85, 0.25), (0.85, -0.3, 0.45),
                         (0.65, 0.55, 0.3), (-0.35, 0.8, -0.25)):
        mx, my = cx + dx * s * 0.55, cy + dy * s * 0.55 + bend * s * 0.3
        polyline([(cx, cy), (mx, my), (cx + dx * s, cy + dy * s)],
                 max(3, s * 0.16), c)
    disc(cx, cy, s * 0.26, c)


def stuffing_puff(cx, cy, r):
    """Cluster of soft white puffs bursting from torn fabric."""
    for dx, dy, rr in ((-0.55, 0.15, 0.62), (0.0, -0.35, 0.72),
                       (0.58, 0.1, 0.6), (0.05, 0.35, 0.66)):
        disc(cx + dx * r, cy + dy * r, rr * r + 4, INK)
    for dx, dy, rr in ((-0.55, 0.15, 0.62), (0.0, -0.35, 0.72),
                       (0.58, 0.1, 0.6), (0.05, 0.35, 0.66)):
        disc(cx + dx * r, cy + dy * r, rr * r, STUFFING)
    disc(cx - r * 0.2, cy - r * 0.35, r * 0.3, WHITE)


def paw_print(cx, cy, s, c, flip=1):
    ellipse(cx, cy + s * 0.35, s * 0.62, s * 0.48, c)
    for dx, dy in ((-0.75, -0.35), (-0.28, -0.62), (0.28, -0.62), (0.75, -0.35)):
        ellipse(cx + dx * s * flip, cy + dy * s, s * 0.24, s * 0.32, c)


# ---------------------------------------------------------------- room
for y in range(0, 730):  # wall gradient
    t = y / 730
    span(y, 0, W - 1, tuple(int(WALL_T[i] + (WALL_B[i] - WALL_T[i]) * t)
                            for i in range(3)))
rect(0, 730, W - 1, H - 1, FLOOR)
for i, y in enumerate(range(762, H, 46)):  # floor boards
    rect(0, y, W - 1, y + 5, FLOOR_D)
    rect((i * 263) % W, y - 40, (i * 263) % W + 5, y, FLOOR_D)
rect(0, 714, W - 1, 732, (222, 186, 140))  # skirting
ellipse(470, 905, 470, 105, INK)
ellipse(470, 905, 458, 96, RUG)
ellipse(470, 905, 380, 72, RUG_D)
ellipse(470, 905, 300, 52, RUG)

# crooked picture frame on the wall (knocked askew, of course)
frame = [(120, 92), (330, 128), (306, 292), (96, 256)]
polygon([(x, y) for x, y in frame], INK)
polygon([(138, 112), (312, 142), (292, 272), (118, 242)], (196, 224, 232))
disc(248, 168, 26, CUSHION)                       # painted sun
polygon([(140, 238), (200, 178), (248, 238)], SOFA)   # painted hills
polygon([(216, 242), (268, 192), (292, 246)], SOFA_D)

# ---------------------------------------------------------------- sofa
# shadow
ellipse(400, 838, 360, 42, (140, 88, 52))
# legs
for lx in (128, 648):
    polygon([(lx, 760), (lx + 34, 760), (lx + 26, 836), (lx + 6, 836)], INK)
# backrest
outlined_rrect(96, 300, 712, 580, 58, SOFA)
# back cushions
outlined_rrect(150, 332, 392, 548, 44, SOFA_L, 6)
outlined_rrect(414, 332, 656, 548, 44, SOFA_L, 6)
# seat base + seat cushions
outlined_rrect(96, 548, 712, 782, 40, SOFA)
outlined_rrect(150, 560, 392, 688, 34, SOFA_L, 6)
outlined_rrect(414, 560, 656, 688, 34, SOFA_L, 6)
# armrests
outlined_rrect(66, 452, 196, 742, 52, SOFA)
outlined_rrect(612, 452, 742, 742, 52, SOFA)
ellipse(131, 470, 58, 30, SOFA_L)
ellipse(677, 470, 58, 30, SOFA_L)

# --- evidence 1: cat-shaped dent pressed into the right seat cushion
ellipse(535, 642, 108, 40, SOFA_D)          # body dent
ellipse(535, 640, 92, 32, SOFA_XD)
disc(462, 612, 34, SOFA_D)                  # head dent
disc(462, 612, 26, SOFA_XD)
polygon([(438, 592), (446, 566), (462, 588)], SOFA_XD)   # ear dents
polygon([(466, 586), (486, 566), (490, 594)], SOFA_XD)
polyline([(628, 648), (664, 632), (672, 604)], 17, SOFA_XD)  # tail groove
for fx, fy, fs in ((486, 626, 17), (548, 652, 20), (600, 626, 15),
                   (512, 668, 14), (576, 672, 16)):
    fur_tuft(fx, fy, fs)                    # orange fur all over the dent

# --- evidence 2: claw rakes shredding the left back cushion
for rake_y, rake_x in ((392, 196), (486, 232)):
    for k in range(4):                      # four parallel diagonal slashes
        x = rake_x + k * 34
        pts = [(x, rake_y), (x - 26, rake_y + 44), (x - 44, rake_y + 88)]
        polyline(pts, 13, INK)
        polyline(pts, 7, SCRATCH)
stuffing_puff(258, 448, 30)                 # stuffing bursting out
stuffing_puff(196, 536, 22)
stuffing_puff(340, 402, 20)
# scratches low on the right armrest too (clear of the cat's face)
for k in range(3):
    x = 652 + k * 28
    pts = [(x, 606), (x - 16, 652), (x - 26, 700)]
    polyline(pts, 12, INK)
    polyline(pts, 7, SCRATCH)
stuffing_puff(700, 668, 18)

# --- evidence 3: cushion toppled onto the floor, leaning, with thickness
polygon([(206, 818), (400, 778), (448, 884), (254, 930)], INK)      # side
polygon([(206, 818), (254, 930), (238, 946), (196, 840)], CUSHION_D)
toppled = [(196, 800), (392, 762), (436, 872), (240, 918)]
polygon([(x, y + 8) for x, y in toppled], INK)
polygon(toppled, CUSHION)
polygon([(232, 806), (380, 776), (410, 856), (262, 890)], CUSHION_D)
polygon([(252, 812), (368, 788), (392, 846), (276, 874)], CUSHION)
for cx_, cy_ in toppled:                    # puffy rounded corners
    disc(cx_, cy_, 17, INK)
    disc(cx_, cy_, 12, CUSHION)
disc(322, 832, 13, INK)                     # button
disc(322, 832, 8, CUSHION_D)
fur_tuft(300, 806, 18); fur_tuft(372, 850, 15)
paw_print(322, 848, 26, CAT_D)

# paw-print trail from the sofa to the suspect
for cx, cy, s, f in ((486, 826, 24, 1), (566, 862, 26, -1),
                     (648, 836, 24, 1), (716, 876, 26, -1)):
    paw_print(cx, cy, s, (122, 74, 44), f)

# ---------------------------------------------------------------- the cat
# sitting bolt upright beside the sofa, facing the camera, halo of innocence
CX = 838
ellipse(CX, 906, 128, 30, (140, 88, 52))            # shadow
# tail curled around the front, tip twitching up
polyline([(CX - 96, 842), (CX - 128, 896), (CX - 70, 932), (CX + 44, 934),
          (CX + 116, 906), (CX + 128, 852)], 44, INK)
polyline([(CX - 96, 842), (CX - 128, 896), (CX - 70, 932), (CX + 44, 934),
          (CX + 116, 906), (CX + 128, 852)], 32, CAT)
for tx, ty in ((CX - 118, 884), (CX - 84, 920), (CX - 20, 934), (CX + 52, 928),
               (CX + 108, 896)):
    line(tx, ty - 14, tx + 8, ty + 14, 11, CAT_D)   # tail stripes
# tail tip curling up beside the haunch, unmistakably a tail
polyline([(CX + 122, 866), (CX + 146, 806), (CX + 138, 748)], 40, INK)
polyline([(CX + 122, 866), (CX + 146, 806), (CX + 138, 748)], 28, CAT)
line(CX + 132, 782, CX + 156, 790, 11, CAT_D)
line(CX + 128, 752, CX + 150, 746, 11, CAT_D)
# haunches + body
outlined_ellipse(CX - 82, 812, 58, 86, CAT)
outlined_ellipse(CX + 82, 812, 58, 86, CAT)
outlined_ellipse(CX, 726, 104, 158, CAT)
ellipse(CX, 762, 62, 104, CREAM)                    # chest/belly
for sx, sy in ((CX - 88, 664), (CX + 88, 664), (CX - 96, 724), (CX + 96, 724)):
    line(sx - 16, sy, sx + 16, sy + 10, 12, CAT_D)  # body stripes
# front legs straight down, paws neatly together (but see the thread)
for lx in (CX - 40, CX + 40):
    outlined_rrect(lx - 27, 742, lx + 27, 898, 26, CAT, 6)
    ellipse(lx, 896, 34, 24, INK)
    ellipse(lx, 894, 28, 19, CAT_L)
    for tx in (-12, 0, 12):
        line(lx + tx, 884, lx + tx, 900, 5, CAT_D)  # toes
# a teal thread of sofa fabric still trailing from the left paw
polyline([(CX - 62, 888), (CX - 116, 862), (CX - 150, 824), (CX - 138, 786)],
         7, SOFA_XD)
polyline([(CX - 62, 888), (CX - 116, 862), (CX - 150, 824), (CX - 138, 786)],
         4, SOFA_L)
fur_tuft(CX - 70, 872, 14)
# head
for ex, sgn in ((CX - 78, -1), (CX + 78, 1)):       # ears
    polygon([(ex - 44 * sgn, 470), (ex + 6 * sgn, 348), (ex + 52 * sgn, 452)], INK)
    polygon([(ex - 32 * sgn, 462), (ex + 4 * sgn, 372), (ex + 40 * sgn, 448)], CAT)
    polygon([(ex - 16 * sgn, 452), (ex + 4 * sgn, 398), (ex + 24 * sgn, 444)], PINK)
outlined_ellipse(CX, 512, 118, 104, CAT)
# forehead stripes
for dx in (-44, 0, 44):
    line(CX + dx, 420, CX + dx, 458, 13, CAT_D)
# muzzle
ellipse(CX, 568, 62, 42, CREAM)
# huge innocent eyes, gazing up and away from the sofa
for ex in (CX - 52, CX + 52):
    ellipse(ex, 508, 34, 40, INK)
    ellipse(ex, 508, 29, 35, WHITE)
    disc(ex - 9, 492, 17, INK)                      # pupil up-left, away
    disc(ex - 15, 484, 6, WHITE)                    # sparkle
    disc(ex - 2, 502, 3, WHITE)
    # brows raised high in innocent arcs (never angled = never angry)
    polyline([(ex - 32, 466), (ex - 12, 450), (ex + 14, 448), (ex + 32, 462)],
             8, CAT_D)
# tiny nose + small "who, me?" mouth
polygon([(CX - 15, 548), (CX + 15, 548), (CX, 566)], INK)
polygon([(CX - 11, 550), (CX + 11, 550), (CX, 563)], PINK)
polyline([(CX, 566), (CX, 574)], 6, INK)
ellipse(CX, 586, 13, 11, INK)               # tiny round "who, me?" mouth
ellipse(CX, 586, 8, 7, (146, 74, 66))
disc(CX - 84, 556, 17, (250, 178, 150))             # blush
disc(CX + 84, 556, 17, (250, 178, 150))
# whiskers
for sgn in (-1, 1):
    for dy, tilt in ((-16, -22), (0, 0), (16, 22)):
        line(CX + sgn * 52, 556 + dy, CX + sgn * 152, 556 + dy + tilt, 5, INK)

# a slightly crooked halo of innocence above the ears
for t in range(0, 360, 4):
    a = math.radians(t)
    hx = CX + 74 * math.cos(a)
    hy = 330 + 20 * math.sin(a) + 10 * math.cos(a)
    disc(hx, hy, 9, INK)
for t in range(0, 360, 4):
    a = math.radians(t)
    hx = CX + 74 * math.cos(a)
    hy = 330 + 20 * math.sin(a) + 10 * math.cos(a)
    disc(hx, hy, 5, CUSHION)

# fur drifting in the air between sofa and cat
for fx, fy, fs in ((700, 392, 16), (756, 470, 13), (716, 300, 12),
                   (790, 356, 11), (664, 322, 13)):
    fur_tuft(fx, fy, fs)


def write_png(path):
    raw = b"".join(b"\x00" + bytes(buf[y * W * 3:(y + 1) * W * 3])
                   for y in range(H))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
        n = write_png(out)
    except OSError:
        out = os.path.join(os.getcwd(), "entry.png")
        n = write_png(out)
    print(f"wrote {out} ({n} bytes, {W}x{H})")


if __name__ == "__main__":
    main()
