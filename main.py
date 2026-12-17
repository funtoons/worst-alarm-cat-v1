#!/usr/bin/env python3
"""World's worst alarm clock: the cat treats the vibrating clock as a massage.

Pure stdlib raster art. Writes /output/entry.png (1024x1024).
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2  # supersample factor for smooth edges
SW = W * SS
SH = H * SS

buf = bytearray(SW * SH * 3)


def blend(px, py, color, alpha=1.0):
    if px < 0 or py < 0 or px >= SW or py >= SH:
        return
    i = (py * SW + px) * 3
    if alpha >= 1.0:
        buf[i], buf[i + 1], buf[i + 2] = color
    else:
        buf[i] = int(buf[i] * (1 - alpha) + color[0] * alpha)
        buf[i + 1] = int(buf[i + 1] * (1 - alpha) + color[1] * alpha)
        buf[i + 2] = int(buf[i + 2] * (1 - alpha) + color[2] * alpha)


def span(py, x0, x1, color, alpha=1.0):
    if py < 0 or py >= SH:
        return
    x0 = max(0, int(math.ceil(x0)))
    x1 = min(SW - 1, int(math.floor(x1)))
    if x1 < x0:
        return
    if alpha >= 1.0:
        row = bytes(color) * (x1 - x0 + 1)
        i = (py * SW + x0) * 3
        buf[i:i + len(row)] = row
    else:
        for px in range(x0, x1 + 1):
            blend(px, py, color, alpha)


def ellipse(cx, cy, rx, ry, color, rot=0.0, alpha=1.0):
    """Filled rotated ellipse via scanline quadratic solve. Coords in output px."""
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    c, s = math.cos(rot), math.sin(rot)
    ext = math.sqrt((rx * c) ** 2 + (ry * s) ** 2)
    exty = math.sqrt((rx * s) ** 2 + (ry * c) ** 2)
    y0, y1 = int(cy - exty), int(cy + exty)
    # ( (dx c + dy s)/rx )^2 + ( (-dx s + dy c)/ry )^2 = 1
    a = (c / rx) ** 2 + (s / ry) ** 2
    for py in range(y0, y1 + 1):
        dy = py - cy
        b = 2 * dy * (c * s / rx ** 2 - s * c / ry ** 2)
        cc = (dy * s / rx) ** 2 + (dy * c / ry) ** 2 - 1
        disc = b * b - 4 * a * cc
        if disc < 0:
            continue
        sq = math.sqrt(disc)
        span(py, cx + (-b - sq) / (2 * a), cx + (-b + sq) / (2 * a), color, alpha)


def polygon(points, color, alpha=1.0):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for py in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= py < y2) or (y2 <= py < y1):
                xs.append(x1 + (py - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(py, xs[i], xs[i + 1], color, alpha)


def capsule(x1, y1, x2, y2, r, color, alpha=1.0):
    """Thick line segment with round caps."""
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / max(1.0, r * 0.5)))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, r, color, alpha=alpha)


def polyline(points, r, color, alpha=1.0):
    for i in range(len(points) - 1):
        capsule(points[i][0], points[i][1], points[i + 1][0], points[i + 1][1],
                r, color, alpha)


def arc(cx, cy, rx, ry, a0, a1, r, color, alpha=1.0, rot=0.0):
    steps = max(8, int(abs(a1 - a0) * max(rx, ry) / max(1.0, r * 0.6)))
    pts = []
    c, s = math.cos(rot), math.sin(rot)
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        ex, ey = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + ex * c - ey * s, cy + ex * s + ey * c))
    polyline(pts, r, color, alpha)


def outlined_ellipse(cx, cy, rx, ry, fill, line, lw=6, rot=0.0, alpha=1.0):
    ellipse(cx, cy, rx + lw, ry + lw, line, rot, alpha)
    ellipse(cx, cy, rx, ry, fill, rot, alpha)


# Palette
INK = (74, 44, 36)
WALL_TOP = (126, 196, 196)
WALL_BOT = (196, 231, 220)
FLOOR = (222, 168, 116)
FLOOR_LINE = (196, 138, 90)
RUG = (253, 240, 214)
RUG_RING = (240, 164, 140)
CAT = (247, 150, 62)
CAT_DARK = (222, 112, 38)
CAT_LIGHT = (255, 196, 120)
CREAM = (255, 238, 205)
PINK = (248, 150, 160)
BLUSH = (250, 170, 150)
RED = (214, 48, 49)
RED_DARK = (168, 32, 40)
GOLD = (250, 190, 60)
GOLD_DARK = (214, 144, 32)
FACE = (255, 250, 235)
WHITE = (255, 255, 255)
SWEAT = (96, 180, 235)
PILLOW = (250, 205, 92)
PILLOW_DARK = (226, 170, 60)


def background():
    for y in range(H):
        t = y / H
        if y < 770:
            col = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * (y / 770))
                        for i in range(3))
        else:
            col = FLOOR
        span(y * SS, 0, SW - 1, col)
        span(y * SS + 1, 0, SW - 1, col)
    # soft morning window glow, left
    ellipse(150, 190, 210, 210, (255, 244, 190), alpha=0.35)
    ellipse(150, 190, 140, 140, (255, 248, 210), alpha=0.35)
    # floor boards
    for y in (820, 885, 950):
        capsule(0, y, W, y, 3, FLOOR_LINE, alpha=0.55)
    for x in (180, 470, 760):
        capsule(x, 770, x - 60, H, 3, FLOOR_LINE, alpha=0.4)
    # rug
    outlined_ellipse(512, 822, 452, 148, RUG, RUG_RING, lw=10)
    ellipse(512, 822, 392, 116, RUG_RING, alpha=0.35)
    ellipse(512, 822, 350, 98, RUG)


def heart(cx, cy, s, color, alpha=1.0):
    ellipse(cx - s * 0.42, cy - s * 0.25, s * 0.46, s * 0.46, color, alpha=alpha)
    ellipse(cx + s * 0.42, cy - s * 0.25, s * 0.46, s * 0.46, color, alpha=alpha)
    polygon([(cx - s * 0.85, cy - s * 0.05), (cx + s * 0.85, cy - s * 0.05),
             (cx, cy + s * 0.95)], color, alpha)


def sweat_drop(cx, cy, s, rot=0.0):
    ellipse(cx, cy + s * 0.25, s * 0.55, s * 0.7, SWEAT, rot)
    polygon([(cx - s * 0.5, cy + s * 0.3), (cx + s * 0.5, cy + s * 0.3),
             (cx, cy - s)], SWEAT)
    ellipse(cx - s * 0.18, cy + s * 0.35, s * 0.16, s * 0.28, WHITE, alpha=0.8)


def cat():
    # tail curling out to the right, tip up
    tail = [(800, 720), (895, 700), (945, 625), (930, 540), (875, 500)]
    polyline(tail, 40, INK)
    polyline(tail, 33, CAT)
    for p in [(905, 665), (938, 590), (905, 525)]:
        capsule(p[0] - 26, p[1] + 14, p[0] + 22, p[1] - 18, 9, CAT_DARK)
    ellipse(872, 498, 34, 34, CAT_LIGHT)
    ellipse(872, 498, 34, 34, INK, alpha=0.0)

    # pillow under head
    outlined_ellipse(252, 640, 205, 92, PILLOW, PILLOW_DARK, lw=7, rot=-0.16)
    arc(252, 640, 168, 62, math.pi * 0.15, math.pi * 0.85, 4, PILLOW_DARK,
        alpha=0.7, rot=-0.16)

    # body sprawled on its back
    outlined_ellipse(548, 672, 348, 205, CAT, INK, lw=7, rot=-0.05)
    # body stripes peeking at the sides
    for x, y, a in [(252, 640, 0.5), (268, 712, 0.35), (838, 612, -0.5),
                    (852, 688, -0.35)]:
        capsule(x, y - 34, x + 30 * math.sin(a), y + 34, 10, CAT_DARK, alpha=0.85)
    # big cream belly
    ellipse(572, 700, 238, 148, CREAM, rot=-0.05)
    ellipse(572, 742, 190, 100, (255, 246, 224), rot=-0.05)

    # hind paws kicked out, totally relaxed
    outlined_ellipse(300, 838, 104, 52, CAT, INK, lw=6, rot=0.28)
    outlined_ellipse(806, 846, 108, 54, CAT, INK, lw=6, rot=-0.24)
    for cx, cy, rot in [(258, 862, 0.28), (848, 868, -0.24)]:
        ellipse(cx, cy, 34, 24, PINK, rot)
        for dx in (-40, 0, 40):
            ellipse(cx + dx, cy - 26, 13, 11, PINK, rot)

    # head, tilted back in bliss
    # ears first
    for pts in [[(128, 500), (118, 372), (238, 440)],
                [(300, 428), (398, 344), (420, 486)]]:
        polygon([(x, y) for x, y in pts], INK)
        cx = sum(p[0] for p in pts) / 3
        cy = sum(p[1] for p in pts) / 3
        inner = [(cx + (x - cx) * 0.82, cy + (y - cy) * 0.82) for x, y in pts]
        polygon(inner, CAT)
        inner2 = [(cx + (x - cx) * 0.5, cy + (y - cy) * 0.5) for x, y in pts]
        polygon(inner2, PINK)
    outlined_ellipse(272, 548, 178, 156, CAT, INK, lw=7, rot=-0.10)
    # forehead stripes
    for dx in (-52, 0, 52):
        capsule(272 + dx, 408, 272 + dx * 1.15, 452, 9, CAT_DARK)
    # muzzle
    ellipse(272, 612, 96, 64, CREAM, rot=-0.06)
    # closed blissful eyes (happy arcs)
    arc(196, 540, 40, 30, math.pi * 1.08, math.pi * 1.92, 8, INK)
    arc(348, 528, 40, 30, math.pi * 1.08, math.pi * 1.92, 8, INK)
    # nose + contented w mouth + tiny tongue
    polygon([(252, 584), (292, 584), (272, 606)], (232, 104, 120))
    arc(248, 606, 26, 20, math.pi * 0.05, math.pi * 0.95, 6, INK)
    arc(298, 606, 26, 20, math.pi * 0.05, math.pi * 0.95, 6, INK)
    outlined_ellipse(274, 642, 20, 26, PINK, (232, 104, 120), lw=3)
    # blush + whiskers
    ellipse(150, 600, 36, 20, BLUSH, alpha=0.75)
    ellipse(398, 584, 36, 20, BLUSH, alpha=0.75)
    for x1, y1, x2, y2 in [(150, 596, 52, 578), (152, 620, 58, 632),
                           (396, 580, 492, 556), (398, 604, 490, 612)]:
        capsule(x1, y1, x2, y2, 4, INK, alpha=0.65)


def clock():
    cx, cy = 578, 452
    # vibration arcs around the whole clock
    for r, a0, a1 in [(196, -2.6, -1.9), (196, -1.2, -0.5),
                      (222, -2.75, -2.15), (222, -0.95, -0.35)]:
        arc(cx, cy, r, r, a0, a1, 9, RED_DARK, alpha=0.75)
    for r, a0, a1 in [(196, 2.6, 3.3), (196, -0.35, 0.35)]:
        arc(cx, cy, r, r, a0, a1, 9, RED_DARK, alpha=0.55)

    # flailing little arms (behind body)
    polyline([(462, 470), (392, 420), (356, 348)], 13, INK)
    polyline([(694, 470), (768, 408), (812, 330)], 13, INK)
    for hx, hy in [(352, 338), (816, 320)]:
        outlined_ellipse(hx, hy, 30, 30, WHITE, INK, lw=5)
        for ang in (-0.9, -0.3, 0.35, 0.95):
            capsule(hx, hy, hx + 44 * math.sin(ang), hy - 44 * math.cos(ang),
                    8, INK)
    # kicking legs
    polyline([(512, 578), (478, 640), (430, 652)], 13, INK)
    polyline([(648, 578), (688, 636), (738, 640)], 13, INK)
    outlined_ellipse(420, 654, 34, 20, RED_DARK, INK, lw=5, rot=0.2)
    outlined_ellipse(750, 642, 34, 20, RED_DARK, INK, lw=5, rot=-0.15)

    # bells, shaking
    for bx, by, rot in [(478, 318, -0.55), (682, 312, 0.55)]:
        capsule(cx + (bx - cx) * 0.55, cy - 118, bx, by + 26, 11, INK)
        outlined_ellipse(bx, by, 66, 46, GOLD, GOLD_DARK, lw=6, rot=rot)
        ellipse(bx - 18, by - 14, 26, 13, (255, 228, 150), rot=rot, alpha=0.9)
    # hammer blurred between bells
    for dx, alpha in [(-34, 0.35), (0, 0.9), (34, 0.35)]:
        capsule(cx, cy - 128, cx + dx, cy - 178, 8, INK, alpha=alpha)
        ellipse(cx + dx, cy - 186, 17, 17, RED, alpha=alpha)

    # body
    outlined_ellipse(cx, cy, 142, 142, RED, INK, lw=7)
    ellipse(cx - 52, cy - 66, 58, 30, (240, 110, 105), rot=-0.6, alpha=0.8)
    outlined_ellipse(cx, cy, 116, 116, FACE, RED_DARK, lw=5)
    # tick marks only -- no numbers anywhere
    for i in range(12):
        a = i * math.pi / 6
        r1 = 96 if i % 3 == 0 else 102
        capsule(cx + r1 * math.sin(a), cy - r1 * math.cos(a),
                cx + 108 * math.sin(a), cy - 108 * math.cos(a),
                5 if i % 3 == 0 else 3, (150, 120, 100))
    # short trembling hands tucked between eyes and mouth:
    # minute hand straight up between the eyes, hour hand down-right
    for dx, alpha in [(-7, 0.3), (0, 0.95), (7, 0.3)]:
        capsule(cx, cy + 18, cx + dx, cy - 26, 6, RED_DARK, alpha=alpha)
    capsule(cx, cy + 18, cx + 30, cy + 36, 8, RED_DARK)
    ellipse(cx, cy + 18, 8, 8, INK)

    # panicking face: bulging eyes staring at the cat, screaming mouth
    for ex in (cx - 44, cx + 44):
        outlined_ellipse(ex, cy - 38, 30, 36, WHITE, INK, lw=5)
        ellipse(ex - 9, cy - 24, 11, 13, INK)
        ellipse(ex - 13, cy - 30, 4, 5, WHITE)
    # raised alarmed brows
    capsule(cx - 76, cy - 92, cx - 22, cy - 104, 8, INK)
    capsule(cx + 22, cy - 104, cx + 76, cy - 92, 8, INK)
    # open scream
    outlined_ellipse(cx, cy + 72, 32, 38, (120, 34, 44), INK, lw=5)
    ellipse(cx, cy + 92, 20, 15, PINK)
    polygon([(cx - 28, cy + 46), (cx + 28, cy + 46), (cx + 22, cy + 62),
             (cx - 22, cy + 62)], WHITE)

    # sweat flying off
    sweat_drop(408, 300, 30, -0.4)
    sweat_drop(756, 282, 34, 0.4)
    sweat_drop(382, 452, 24, -0.7)
    sweat_drop(788, 448, 24, 0.7)
    sweat_drop(578, 196, 26)


def cat_paws_holding():
    """Front paws wrapped lovingly around the clock, pinning it to the belly."""
    # left arm from shoulder to clock's lower-left
    polyline([(392, 612), (440, 556), (478, 540)], 40, INK)
    polyline([(392, 612), (440, 556), (478, 540)], 32, CAT)
    # right arm
    polyline([(764, 600), (724, 552), (686, 540)], 40, INK)
    polyline([(764, 600), (724, 552), (686, 540)], 32, CAT)
    # paws gripping the rim
    outlined_ellipse(478, 538, 46, 38, CAT, INK, lw=6, rot=0.5)
    outlined_ellipse(688, 538, 46, 38, CAT, INK, lw=6, rot=-0.5)
    for cx, cy in [(478, 538), (688, 538)]:
        ellipse(cx, cy + 6, 17, 13, PINK)
        for dx in (-24, 0, 24):
            ellipse(cx + dx, cy - 18, 8, 8, PINK)


def bliss_marks():
    # short vibration ticks where the clock buzzes against the belly
    for x, y, dx, dy in [(368, 646, -34, -16), (352, 700, -38, 2),
                         (780, 646, 34, -16), (796, 700, 38, 2)]:
        capsule(x, y, x + dx, y + dy, 7, (240, 164, 140), alpha=0.85)
    # hearts drifting up from the cat
    heart(196, 300, 34, (240, 110, 140), alpha=0.95)
    heart(300, 226, 24, (248, 150, 170), alpha=0.85)
    heart(120, 404, 20, (248, 150, 170), alpha=0.8)


def render():
    background()
    cat()
    clock()
    cat_paws_holding()
    bliss_marks()
    # downsample SSxSS box filter
    out = bytearray(W * H * 3)
    n = SS * SS
    for y in range(H):
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * SW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += buf[i]
                    g += buf[i + 1]
                    b += buf[i + 2]
            o = (y * W + x) * 3
            out[o], out[o + 1], out[o + 2] = r // n, g // n, b // n
    return out


def write_png(path, pixels):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    pixels = render()
    try:
        os.makedirs("/output", exist_ok=True)
        path = "/output/entry.png"
        size = write_png(path, pixels)
    except OSError:
        os.makedirs("output", exist_ok=True)
        path = "output/entry.png"
        size = write_png(path, pixels)
    print(f"wrote {path} {size} bytes")


if __name__ == "__main__":
    main()
