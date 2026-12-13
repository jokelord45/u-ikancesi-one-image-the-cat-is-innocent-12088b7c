#!/usr/bin/env python3
"""One Image: The Cat Is Innocent.

A single-frame visual gag, drawn with flat shapes using only the Python
standard library: a composed orange cat sits with its chin up and eyes
serenely closed, while a trail of muddy pawprints leads in a dead-straight
line from a toppled flowerpot to the one muddy paw it is sitting on.
Writes a 1024x1024 PNG to /output/entry.png.
"""
import math
import os
import struct
import zlib

SS = 2                      # supersampling factor for smooth edges
W = H = 1024
SW = SH = W * SS
buf = bytearray(SW * SH * 3)


def put(x, y, rgb, a=255):
    if 0 <= x < SW and 0 <= y < SH:
        i = (y * SW + x) * 3
        if a >= 255:
            buf[i], buf[i + 1], buf[i + 2] = rgb
        else:
            t = a / 255.0
            buf[i] = int(buf[i] * (1 - t) + rgb[0] * t)
            buf[i + 1] = int(buf[i + 1] * (1 - t) + rgb[1] * t)
            buf[i + 2] = int(buf[i + 2] * (1 - t) + rgb[2] * t)


def rect(x0, y0, x1, y1, rgb, a=255):
    for y in range(int(y0 * SS), int(y1 * SS)):
        for x in range(int(x0 * SS), int(x1 * SS)):
            put(x, y, rgb, a)


def ellipse(cx, cy, rx, ry, rgb, a=255, rot=0.0):
    cr, sr = math.cos(rot), math.sin(rot)
    ext = max(rx, ry) + 2
    for y in range(int((cy - ext) * SS), int((cy + ext) * SS)):
        for x in range(int((cx - ext) * SS), int((cx + ext) * SS)):
            dx, dy = x / SS - cx, y / SS - cy
            u = (dx * cr + dy * sr) / rx
            v = (-dx * sr + dy * cr) / ry
            if u * u + v * v <= 1.0:
                put(x, y, rgb, a)


def circle(cx, cy, r, rgb, a=255):
    ellipse(cx, cy, r, r, rgb, a)


def polygon(pts, rgb, a=255):
    ys = [p[1] for p in pts]
    for y in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
        fy = y / SS
        nodes = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= fy < y2) or (y2 <= fy < y1):
                nodes.append(x1 + (fy - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(int(nodes[i] * SS), int(nodes[i + 1] * SS) + 1):
                put(x, y, rgb, a)


def line(x1, y1, x2, y2, width, rgb, a=255):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(2, int(dist * SS))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, rgb, a)


def polyline(pts, width, rgb, a=255):
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], width, rgb, a)


def arc(cx, cy, r, a0, a1, width, rgb, alpha=255):
    steps = 90
    pts = [(cx + r * math.cos(a0 + (a1 - a0) * i / steps),
            cy + r * math.sin(a0 + (a1 - a0) * i / steps)) for i in range(steps + 1)]
    polyline(pts, width, rgb, alpha)


# ---- palette -------------------------------------------------------------
WALL = (168, 216, 208)      # soft teal wall
WALL_D = (146, 198, 190)
FLOOR = (238, 205, 160)     # warm boards
FLOOR_D = (222, 184, 134)
RUG = (196, 84, 76)
RUG_D = (172, 66, 60)
CAT = (244, 150, 58)        # orange tabby
CAT_D = (214, 110, 38)
CREAM = (255, 240, 214)
PINK = (244, 140, 150)
INK = (52, 40, 36)
POT = (196, 96, 62)         # terracotta
POT_D = (164, 74, 46)
SOIL = (84, 56, 36)
SOIL_D = (62, 40, 24)
LEAF = (72, 160, 84)
LEAF_D = (50, 128, 64)


def pawprint(cx, cy, s, rot):
    """One muddy pawprint: main pad plus four toes, rotated by rot."""
    cr, sr = math.cos(rot), math.sin(rot)

    def place(dx, dy):
        return cx + dx * cr - dy * sr, cy + dx * sr + dy * cr

    px, py = place(0, 8 * s)
    ellipse(px, py, 20 * s, 16 * s, SOIL_D, 235, rot)
    for dx, dy in ((-24, -10), (-9, -20), (8, -20), (23, -10)):
        tx, ty = place(dx * s, dy * s)
        ellipse(tx, ty, 8.5 * s, 11 * s, SOIL_D, 235, rot)


def draw():
    # room: wall, skirting, floorboards, rug
    rect(0, 0, W, 660, WALL)
    rect(0, 660, W, H, FLOOR)
    rect(0, 640, W, 664, WALL_D)
    for i, y in enumerate(range(712, H, 64)):
        rect(0, y, W, y + 5, FLOOR_D)
    ellipse(500, 905, 470, 118, RUG)
    ellipse(500, 905, 408, 92, RUG_D)
    ellipse(500, 905, 346, 68, RUG)

    # soft contact shadows
    ellipse(392, 918, 235, 42, (120, 70, 40), 70)
    ellipse(792, 884, 190, 36, (120, 70, 40), 70)

    # ---- the evidence: toppled flowerpot, spilled soil, splayed plant ----
    # soil spill spreading from the pot mouth toward the cat
    ellipse(700, 862, 150, 40, SOIL)
    ellipse(612, 876, 92, 30, SOIL)
    ellipse(742, 838, 96, 30, SOIL_D)
    for x, y, r in ((560, 884, 13), (640, 848, 10), (700, 896, 12),
                    (780, 820, 9), (596, 856, 8), (736, 874, 8)):
        circle(x, y, r, SOIL_D)
    # plant spilling out of the pot mouth, leaves splayed on the floor
    for (x2, y2, wdt, col) in ((598, 768, 30, LEAF), (624, 716, 28, LEAF_D),
                               (676, 700, 30, LEAF), (580, 822, 26, LEAF_D),
                               (648, 762, 24, LEAF)):
        line(706, 800, x2, y2, wdt, col)
        ellipse(x2, y2, 38, 18, col, 255, math.atan2(y2 - 800, x2 - 706))
    # tapered flowerpot on its side: wide rim toward the cat, narrow base
    polygon([(712, 744), (898, 798), (898, 878), (712, 860)], POT)
    polygon([(712, 744), (898, 798), (898, 828), (712, 782)], POT_D)
    ellipse(898, 838, 24, 42, POT_D)            # base
    ellipse(712, 802, 34, 62, POT_D)            # chunky rim
    ellipse(712, 802, 22, 49, SOIL_D)           # dark mouth with soil
    line(756, 768, 868, 808, 7, (226, 140, 102))  # highlight

    # ---- the giveaway: big pawprints in the foreground, pot -> cat ----
    pawprint(648, 938, 1.25, -0.55)
    pawprint(552, 962, 1.25, -0.5)
    pawprint(468, 946, 1.2, -0.45)

    # ---- the suspect: sitting up straight, far too calm ----
    cx = 372
    # tail curling neatly around the far side, keeping the evidence clear
    arc(cx - 96, 812, 150, math.pi + 0.5, math.pi - 1.9, 46, CAT)
    arc(cx - 96, 812, 150, math.pi - 1.35, math.pi - 1.9, 46, CAT_D)
    # haunches and upright body
    ellipse(cx - 118, 838, 86, 76, CAT)
    ellipse(cx + 118, 838, 86, 76, CAT)
    ellipse(cx, 700, 152, 196, CAT)
    ellipse(cx, 748, 96, 142, CREAM)            # chest bib
    # tabby stripes on the shoulders
    for dx, dy in ((-128, 612), (128, 612), (-142, 676), (142, 676)):
        line(cx + dx, dy, cx + dx * 0.78, dy + 26, 15, CAT_D)
    # front legs planted together like a statue
    ellipse(cx - 44, 812, 34, 96, CAT)
    ellipse(cx + 44, 812, 34, 96, CAT)
    # clean paw (left) and the muddy paw (right, nearest the evidence)
    ellipse(cx - 46, 906, 46, 26, CREAM)
    ellipse(cx + 48, 906, 46, 26, SOIL)
    ellipse(cx + 48, 898, 38, 19, SOIL_D)
    for dx in (-18, 0, 18):                     # toe beans in the mud
        circle(cx + 48 + dx, 912, 7, (40, 26, 16))
    line(cx - 46, 892, cx - 46, 914, 5, CAT_D)  # toe lines, clean paw

    # ears, pricked and unbothered
    polygon([(cx - 158, 352), (cx - 176, 176), (cx - 58, 268)], CAT)
    polygon([(cx + 158, 352), (cx + 176, 176), (cx + 58, 268)], CAT)
    polygon([(cx - 138, 322), (cx - 150, 218), (cx - 80, 276)], PINK)
    polygon([(cx + 138, 322), (cx + 150, 218), (cx + 80, 276)], PINK)
    # head held high
    ellipse(cx, 392, 184, 158, CAT)
    ellipse(cx, 452, 104, 78, CREAM)            # muzzle
    for dx in (-52, 0, 52):                     # forehead stripes
        line(cx + dx, 252, cx + dx, 300, 15, CAT_D)
    # eyes serenely closed, chin up: the perfect alibi face
    arc(cx - 76, 392, 34, math.pi * 0.12, math.pi * 0.88, 11, INK)
    arc(cx + 76, 392, 34, math.pi * 0.12, math.pi * 0.88, 11, INK)
    polygon([(cx - 17, 446), (cx + 17, 446), (cx, 466)], PINK)   # nose
    arc(cx - 20, 462, 21, math.pi * 0.05, math.pi * 0.95, 8, INK)  # mouth
    arc(cx + 20, 462, 21, math.pi * 0.05, math.pi * 0.95, 8, INK)
    ellipse(cx - 128, 456, 30, 16, PINK, 130)   # innocent blush
    ellipse(cx + 128, 456, 30, 16, PINK, 130)
    # whiskers, perfectly still
    for sgn in (-1, 1):
        for dy, tilt in ((-16, -14), (2, 0), (20, 14)):
            line(cx + sgn * 84, 448 + dy, cx + sgn * 196, 448 + dy + tilt,
                 6, (255, 255, 255), 220)


def write_png(path):
    # box-downsample the supersampled buffer, then encode a PNG by hand
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * SW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            n = SS * SS
            raw += bytes((r // n, g // n, b // n))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


if __name__ == "__main__":
    draw()
    out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    print("wrote", out, write_png(out), "bytes")
