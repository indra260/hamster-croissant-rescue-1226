#!/usr/bin/env python3
"""Hamster vs. Croissant: The Wordless Rescue.

The tiny hamster leans back at full stretch, feet dug in with skid
marks, hauling a giant croissant by its near tip diagonally across
the counter toward the empty plate and its waiting butter pat, while
the far tip teeters over the counter's edge and crumbs fall below.
No words anywhere. Pure-stdlib deterministic renderer: shapes are
scanline-filled at 2x and box-downsampled to 1024x1024.
Release revision leaves the rendered image itself unchanged.
"""
import math
import os
import struct
import zlib

S = 2                      # supersample factor (2x, downsampled)
W = H = 1024 * S           # gate: 1024x1024 PNG
px = bytearray(W * H * 3)   # RGB framebuffer at supersampled size


def span(y, x0, x1, c):
    y = int(y)
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0))
    x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    px[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)


def rect(x, y, w, h, c):
    for yy in range(int(y * S), int((y + h) * S)):
        span(yy, x * S, (x + w) * S, c)


def poly(pts, c):
    pts = [(x * S, y * S) for x, y in pts]
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= yy < y1) or (y1 <= yy < y0):
                xs.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(yy, xs[i], xs[i + 1], c)


def ellipse(cx, cy, rx, ry, c, rot=0.0):
    if rot == 0.0:
        cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            t = (yy - cy) / ry
            if abs(t) >= 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            span(yy, cx - dx, cx + dx, c)
    else:
        pts = []
        for i in range(44):
            a = i / 44 * 2 * math.pi
            x, y = rx * math.cos(a), ry * math.sin(a)
            pts.append((cx + x * math.cos(rot) - y * math.sin(rot),
                        cy + x * math.sin(rot) + y * math.cos(rot)))
        poly(pts, c)


def ribbon(pts, w0, w1, c):
    left, right = [], []
    n = len(pts)
    for i, (x, y) in enumerate(pts):
        if i == 0:
            dx, dy = pts[1][0] - x, pts[1][1] - y
        elif i == n - 1:
            dx, dy = x - pts[i - 1][0], y - pts[i - 1][1]
        else:
            dx, dy = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1]
        m = math.hypot(dx, dy) or 1.0
        w = (w0 + (w1 - w0) * i / (n - 1)) / 2
        left.append((x - dy / m * w, y + dx / m * w))
        right.append((x + dy / m * w, y - dx / m * w))
    poly(left + right[::-1], c)
    ellipse(pts[0][0], pts[0][1], w0 / 2, w0 / 2, c)
    ellipse(pts[-1][0], pts[-1][1], w1 / 2, w1 / 2, c)


def bez(p0, p1, p2, steps=30):
    out = []
    for i in range(steps + 1):
        t = i / steps
        out.append(((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                    (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]))
    return out


# palette: morning bakery kitchen, honey and cream
INK = (74, 44, 30)
WALL = (246, 226, 196)
WALL2 = (238, 210, 172)
SKY = (178, 220, 236)
SUN = (255, 214, 110)
WOOD = (176, 120, 72)
WOOD2 = (146, 94, 54)
WOOD3 = (116, 72, 42)
DROP = (92, 66, 54)
DROP2 = (70, 48, 40)
CRUST = (214, 138, 62)
CRUST2 = (196, 116, 48)
CRUST3 = (234, 166, 88)
CRUMB = (240, 196, 130)
FUR = (234, 172, 112)
FUR2 = (214, 144, 84)
CREAM = (252, 240, 222)
PINK = (244, 160, 150)
JAM = (196, 52, 66)
LEAF = (110, 168, 96)



def croissant():
    """Segmented crescent on a diagonal spine, far tip over the edge."""
    spine = bez((498, 486), (706, 236), (936, 536), steps=44)
    n = len(spine)
    for grow, tones in ((10, None), (0, (CRUST, CRUST2, CRUST3))):
        for i in range(0, n, 2):
            t = i / (n - 1)
            x, y = spine[i]
            r = 26 + 118 * (math.sin(math.pi * (0.07 + 0.86 * t)) ** 1.25)
            j = min(i + 1, n - 1)
            ang = math.atan2(spine[j][1] - y, spine[j][0] - x)
            c = INK if tones is None else tones[(i // 6) % 3]
            ellipse(x, y, r * 0.62 + grow, r + grow, c, rot=ang)
    ribbon(bez((560, 400), (724, 300), (884, 478)), 36, 22, CRUST3)
    ribbon(bez((596, 376), (726, 316), (846, 460)), 16, 10, (248, 200, 130))
    for t in (0.2, 0.36, 0.52, 0.68, 0.84):
        i = int(t * (n - 1))
        x, y = spine[i]
        r = 26 + 118 * (math.sin(math.pi * (0.07 + 0.86 * t)) ** 1.25)
        ribbon(bez((x - r * 0.3, y - r * 0.72), (x + 8, y - r * 0.2),
                   (x - r * 0.24, y + r * 0.55), steps=12), 10, 10, (170, 96, 40))
    for rr in (32, 21, 12):
        ellipse(502, 478, rr, rr * 0.82, CRUST2 if rr != 21 else CRUST3)


def hamster():
    """Tiny hero leaning back, hauling the near tip toward the plate."""
    ribbon(bez((300, 668), (252, 692), (232, 660)), 16, 9, PINK)   # tail
    # legs braced wide, feet dug into the counter
    ribbon(bez((352, 676), (306, 706), (268, 720)), 38, 27, INK)
    ribbon(bez((352, 676), (306, 706), (268, 720)), 30, 20, FUR)
    ellipse(256, 722, 27, 16, PINK)
    ribbon(bez((408, 684), (448, 706), (486, 714)), 38, 27, INK)
    ribbon(bez((408, 684), (448, 706), (486, 714)), 30, 20, FUR)
    ellipse(496, 716, 27, 16, PINK)
    # body leaning back-left, cream belly
    ellipse(356, 612, 92, 86, INK, rot=-0.42)
    ellipse(356, 608, 84, 78, FUR, rot=-0.42)
    ellipse(338, 640, 56, 50, CREAM, rot=-0.42)
    # head straining away from the croissant
    ellipse(302, 502, 76, 68, INK)
    ellipse(302, 498, 69, 61, FUR)
    ellipse(244, 452, 28, 25, INK)
    ellipse(244, 452, 21, 18, FUR2)
    ellipse(244, 452, 12, 10, PINK)
    ellipse(356, 446, 26, 23, INK)
    ellipse(356, 446, 19, 16, FUR2)
    ellipse(356, 446, 11, 9, PINK)
    ellipse(250, 532, 36, 30, CREAM)      # puffed cheek pouches
    ellipse(356, 528, 34, 29, CREAM)
    ellipse(302, 540, 32, 26, CREAM)
    ribbon([(256, 492), (282, 505), (256, 518)], 10, 10, INK)   # squeezed eyes
    ribbon([(350, 492), (324, 505), (350, 518)], 10, 10, INK)
    ribbon([(248, 474), (286, 485)], 11, 11, INK)               # brows
    ribbon([(358, 474), (320, 485)], 11, 11, INK)
    ellipse(302, 528, 11, 8, PINK)                              # nose
    rect(282, 544, 40, 16, (255, 255, 255))                     # gritted teeth
    rect(282, 544, 40, 4, INK)
    rect(300, 544, 4, 16, INK)
    ellipse(238, 524, 18, 12, PINK)                             # blush
    ellipse(368, 520, 18, 12, PINK)
    # arms stretched up-right, paws gripping the near tip
    ribbon(bez((392, 566), (452, 516), (508, 470)), 36, 25, INK)
    ribbon(bez((392, 566), (452, 516), (508, 470)), 28, 18, FUR)
    ellipse(514, 464, 23, 18, FUR)
    for dx in (-13, 0, 13):
        ellipse(514 + dx, 446, 8, 11, FUR)
    ribbon(bez((376, 600), (440, 556), (492, 500)), 34, 24, INK)
    ribbon(bez((376, 600), (440, 556), (492, 500)), 26, 17, FUR2)
    ellipse(498, 494, 22, 17, FUR2)



def scene():
    rect(0, 0, 1024, 1024, WALL)
    for i in range(8):
        rect(i * 140, 0, 62, 730, WALL2)
    # arched window, morning light
    poly([(56, 430), (56, 190), (118, 100), (222, 100), (284, 190), (284, 430)], WOOD2)
    poly([(74, 412), (74, 198), (126, 120), (214, 120), (266, 198), (266, 412)], SKY)
    ellipse(212, 196, 58, 58, (255, 228, 150))
    ellipse(212, 196, 42, 42, SUN)
    ellipse(138, 278, 50, 23, (244, 250, 250))
    ellipse(176, 262, 38, 21, (244, 250, 250))
    rect(164, 124, 12, 288, WOOD2)
    rect(74, 272, 192, 12, WOOD2)
    rect(44, 430, 252, 18, WOOD)
    poly([(104, 430), (152, 430), (142, 386), (114, 386)], (196, 104, 72))
    for dx, dy, r in ((-16, -34, 24), (14, -44, 27), (0, -16, 22)):
        ellipse(128 + dx, 386 + dy, r, r * 0.8, LEAF)
    # shelf with jars, clear of the croissant belly
    rect(330, 150, 250, 15, WOOD2)
    for jx, jc, jh in ((352, JAM, 66), (420, (240, 176, 84), 82), (492, LEAF, 58)):
        rect(jx, 150 - jh, 52, jh, jc)
        rect(jx - 4, 142 - jh, 60, 13, WOOD3)
        rect(jx + 8, 150 - jh + 11, 11, jh - 24, (255, 244, 224))
    # the drop beyond the counter edge
    rect(884, 730, 140, 294, DROP)
    rect(916, 958, 108, 66, DROP2)
    # counter: top ends at x=884
    rect(0, 714, 884, 26, WOOD)
    rect(0, 714, 884, 9, (208, 158, 102))
    rect(0, 740, 884, 284, WOOD2)
    for i in range(4):
        rect(0, 802 + i * 58, 884, 6, WOOD3)
    rect(876, 714, 10, 310, WOOD3)
    for dx in (56, 316, 576):
        rect(dx, 782, 216, 188, WOOD3)
        rect(dx + 10, 792, 196, 168, WOOD2)
        ellipse(dx + 192, 876, 11, 11, (232, 196, 96))
    rect(84, 740, 80, 142, CREAM)          # checkered towel
    for i in range(3):
        rect(84, 756 + i * 47, 80, 9, JAM)
        rect(104 + i * 27, 740, 8, 142, JAM)
    ellipse(560, 726, 360, 20, (150, 102, 62))   # soft shadows
    ellipse(356, 728, 150, 16, (150, 102, 62))
    ellipse(716, 722, 250, 17, (150, 102, 62))   # croissant contact shadow
    # destination: empty plate with butter, far left
    ellipse(128, 728, 104, 25, INK)
    ellipse(128, 724, 104, 25, CREAM)
    ellipse(128, 724, 72, 17, (238, 222, 196))
    ellipse(128, 718, 42, 11, (250, 244, 230))
    poly([(100, 718), (156, 718), (148, 694), (108, 694)], (255, 224, 120))

    croissant()
    hamster()

    ellipse(302, 424, 17, 13, CRUMB)       # crumb perched on head
    ellipse(296, 420, 8, 6, CRUST3)
    for k in range(3):                     # skid marks trailing dug-in feet
        ribbon([(288 + k * 7, 730 - k * 8), (344 + k * 7, 730 - k * 8)], 6, 6, WOOD3)
        ribbon([(528 + k * 7, 732 - k * 8), (584 + k * 7, 732 - k * 8)], 6, 6, WOOD3)
    for r in (40, 64):                     # strain arcs at the gripping paws
        ribbon([(508 + r * math.cos(t), 472 + r * math.sin(t))
                for t in (2.5, 2.85, 3.2, 3.55)], 7, 7, (196, 120, 72))
    for cx, cy, r in ((612, 640, 10), (680, 668, 9), (760, 650, 11),
                      (838, 676, 9), (560, 690, 8)):
        ellipse(cx, cy, r, r * 0.8, CRUMB)
    for cx, cy, r in ((946, 640, 13), (966, 712, 10), (938, 786, 9),
                      (972, 856, 12), (948, 930, 9)):
        ellipse(cx, cy, r, r * 0.8, CRUMB)   # crumbs falling off the edge
    for r in (54, 86):                       # strain arcs at teetering tip
        ribbon([(936 + r * math.cos(t), 544 + r * math.sin(t))
                for t in (-1.1, -0.75, -0.4, -0.05)], 8, 8, (196, 120, 72))
    for cx, cy in ((196, 470), (160, 530), (216, 404)):   # sweat drops
        poly([(cx, cy - 24), (cx - 13, cy + 9), (cx + 13, cy + 9)], (140, 200, 232))
        ellipse(cx, cy + 9, 13, 11, (140, 200, 232))


def save(path):
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        for x in range(1024):
            acc = [0, 0, 0]
            for dy in range(S):
                base = ((y * S + dy) * W + x * S) * 3
                for dx in range(S):
                    i = base + dx * 3
                    acc[0] += px[i]
                    acc[1] += px[i + 1]
                    acc[2] += px[i + 2]
            raw += bytes(v // (S * S) for v in acc)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


if __name__ == "__main__":
    scene()
    out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    save(out)
