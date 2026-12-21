#!/usr/bin/env python3
"""One frame: rain starts the second the laundry goes out.

Pure standard library. Draws a 1024x1024 PNG with analytic shapes:
sun still shining on the left half, one sly storm cloud parked exactly
over a freshly hung line on the right, the first fat drops already
spotting the white shirt, and the owner in the foreground with a hand
still on the last clothespin, staring up in betrayal.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2                      # supersample factor, box-downsampled at the end
S = W * SS
px = bytearray(S * S * 3)

INK = (38, 32, 48)


def clamp(v):
    return 0 if v < 0 else 255 if v > 255 else int(v)


def put(x, y, c):
    if 0 <= x < S and 0 <= y < S:
        i = (y * S + x) * 3
        px[i], px[i + 1], px[i + 2] = c


def blend(x, y, c, a):
    if 0 <= x < S and 0 <= y < S:
        i = (y * S + x) * 3
        px[i] = clamp(px[i] * (1 - a) + c[0] * a)
        px[i + 1] = clamp(px[i + 1] * (1 - a) + c[1] * a)
        px[i + 2] = clamp(px[i + 2] * (1 - a) + c[2] * a)


def span(y, x0, x1, c):
    y = int(y)
    if y < 0 or y >= S:
        return
    x0 = max(0, int(x0))
    x1 = min(S - 1, int(x1))
    if x1 < x0:
        return
    i = (y * S + x0) * 3
    row = bytes(c) * (x1 - x0 + 1)
    px[i:i + len(row)] = row


def rect(x0, y0, x1, y1, c):
    for y in range(int(y0 * SS), int(y1 * SS)):
        span(y, x0 * SS, x1 * SS, c)


def ellipse(cx, cy, rx, ry, c):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) >= 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        span(y, cx - dx, cx + dx, c)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def poly(points, c):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, xs[i], xs[i + 1], c)


def line(x1, y1, x2, y2, w, c):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * SS / 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, c)


def outline_poly(points, w, c=INK):
    n = len(points)
    for i in range(n):
        x1, y1 = points[i]
        x2, y2 = points[(i + 1) % n]
        line(x1, y1, x2, y2, w, c)


def arc(cx, cy, r, a0, a1, w, c):
    steps = 60
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + r * math.cos(a), cy + r * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], w, c)
        prev = p


# ---------------------------------------------------------------- sky
for y in range(S):
    t = y / S
    left = (clamp(120 + 90 * t), clamp(205 + 35 * t), clamp(245 - 30 * t))
    span(y, 0, S - 1, left)
# storm gloom washing in from the right, hard diagonal edge of weather
for y in range(S):
    edge = int((300 + 260 * (y / S)) * SS)
    for x in range(edge, S, 4):
        a = min(0.55, (x - edge) / (420 * SS) + 0.12)
        for dx in range(4):
            blend(x + dx, y, (70, 82, 120), a)

# sun, still smugly shining on the dry half
for k in range(12):
    a = math.radians(k * 30 + 8)
    line(150 + 92 * math.cos(a), 150 + 92 * math.sin(a),
         150 + 138 * math.cos(a), 150 + 138 * math.sin(a), 13, (255, 196, 40))
circle(150, 150, 88, (255, 214, 64))
circle(150, 150, 88, (255, 214, 64))
arc(150, 150, 88, 0, 360, 5, (232, 150, 20))
circle(122, 138, 9, INK)
circle(178, 138, 9, INK)
arc(150, 152, 34, 25, 155, 7, INK)          # sun grinning, not its problem

# ---------------------------------------------------------------- ground
rect(0, 852, 1024, 1024, (86, 176, 84))
poly([(0, 852), (1024, 852), (1024, 900), (0, 930)], (104, 196, 96))
for gx in range(18, 1024, 46):              # grass tufts, dry side taller
    hgt = 26 if gx < 430 else 15
    line(gx, 1024, gx - 7, 1024 - hgt, 5, (52, 140, 62))
    line(gx + 9, 1024, gx + 16, 1024 - hgt - 6, 5, (52, 140, 62))
# fence
for fx in range(-10, 1030, 86):
    poly([(fx, 800), (fx + 34, 772), (fx + 68, 800), (fx + 68, 880), (fx, 880)],
         (196, 150, 104))
    outline_poly([(fx, 800), (fx + 34, 772), (fx + 68, 800), (fx + 68, 880),
                  (fx, 880)], 4, (140, 98, 60))
rect(0, 822, 1024, 838, (170, 122, 78))

# ---------------------------------------------------------------- cloud
# one fat storm cloud parked exactly over the line, sly face looking down
CLOUD_D = (74, 84, 122)
CLOUD = (96, 108, 150)
CLOUD_L = (128, 142, 182)
for cx, cy, r in [(560, 205, 118), (690, 150, 150), (830, 165, 138),
                   (945, 215, 105), (650, 235, 105), (790, 240, 110),
                   (905, 255, 88), (520, 260, 78)]:
    circle(cx, cy, r, CLOUD_D)
for cx, cy, r in [(575, 190, 104), (700, 138, 134), (835, 152, 122),
                   (940, 202, 92), (660, 218, 92), (795, 224, 96),
                   (900, 240, 76)]:
    circle(cx, cy, r, CLOUD)
for cx, cy, r in [(640, 120, 70), (790, 112, 62), (905, 150, 48)]:
    circle(cx, cy, r, CLOUD_L)
# sly eyes glancing down-left at the laundry, smug grin
ellipse(712, 205, 30, 34, (245, 248, 255))
ellipse(800, 205, 30, 34, (245, 248, 255))
circle(700, 222, 13, INK)
circle(788, 222, 13, INK)
circle(696, 217, 4, (255, 255, 255))
circle(784, 217, 4, (255, 255, 255))
line(676, 158, 736, 176, 11, INK)           # brows angled, it waited
line(836, 158, 776, 176, 11, INK)
arc(756, 238, 52, 18, 150, 10, INK)        # grin
line(806, 262, 824, 246, 9, INK)           # grin hook

# ---------------------------------------------------------------- line + laundry
line(58, 470, 58, 880, 16, (120, 82, 52))   # poles
line(966, 430, 966, 880, 16, (120, 82, 52))
circle(58, 462, 13, (96, 64, 40))
circle(966, 422, 13, (96, 64, 40))


def line_y(x):
    t = (x - 58) / (966 - 58)
    return 470 + (430 - 470) * t + 46 * math.sin(math.pi * t)   # sag


pts = [(58 + i * 908 / 40, line_y(58 + i * 908 / 40)) for i in range(41)]
for i in range(40):
    line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], 6, INK)


def pin(x, c=(240, 180, 60)):
    y = line_y(x)
    rect(x - 7, y - 16, x + 7, y + 22, c)
    outline_poly([(x - 7, y - 16), (x + 7, y - 16), (x + 7, y + 22),
                  (x - 7, y + 22)], 3.5)


def shirt(x, w, h, body, trim, spots=()):
    y = line_y(x + w / 2)
    p = [(x, y + 6), (x - 34, y + 62), (x - 6, y + 92), (x + 14, y + 66),
         (x + 14, y + h), (x + w - 14, y + h), (x + w - 14, y + 66),
         (x + w + 6, y + 92), (x + w + 34, y + 62), (x + w, y + 6)]
    poly(p, body)
    outline_poly(p, 6)
    arc(x + w / 2, y + 4, 30, 0, 180, 7, trim)      # collar
    line(x + 14, y + h - 16, x + w - 14, y + h - 16, 5, trim)
    for sx, sy, sr in spots:                          # first wet spots
        ellipse(x + sx, y + sy, sr, sr * 0.72, (150, 178, 205))
        ellipse(x + sx, y + sy, sr * 0.55, sr * 0.4, (118, 152, 190))
    pin(x + 16)
    pin(x + w - 16)
    return y


def dress(x, w, h, body, trim):
    y = line_y(x + w / 2)
    p = [(x + 18, y + 4), (x + w - 18, y + 4), (x + w - 34, y + 84),
         (x + w + 16, y + h), (x - 16, y + h), (x + 34, y + 84)]
    poly(p, body)
    outline_poly(p, 6)
    for i in range(5):                                # polka dots
        circle(x + 26 + i * (w - 40) / 4, y + h - 52 - (i % 2) * 58, 11, trim)
    rect(x + 30, y + 78, x + w - 30, y + 96, trim)    # sash
    pin(x + 22)
    pin(x + w - 22)


def pants(x, w, h, body, trim):
    y = line_y(x + w / 2)
    p = [(x, y + 4), (x + w, y + 4), (x + w - 8, y + h), (x + w / 2 + 12, y + h),
         (x + w / 2, y + 96), (x + w / 2 - 12, y + h), (x + 8, y + h)]
    poly(p, body)
    outline_poly(p, 6)
    rect(x, y + 4, x + w, y + 34, trim)
    pin(x + 18)
    pin(x + w - 18)


def towel(x, w, h, body, stripe):
    y = line_y(x + w / 2)
    p = [(x, y + 4), (x + w, y + 4), (x + w - 6, y + h), (x + 6, y + h)]
    poly(p, body)
    outline_poly(p, 6)
    for i, yy in enumerate(range(38, h - 20, 34)):
        rect(x + 4, y + yy, x + w - 4, y + yy + 15,
             stripe if i % 2 == 0 else body)
    pin(x + 16)
    pin(x + w - 16)


# dry sunny side first, then the doomed fresh wash under the cloud
towel(96, 118, 196, (255, 205, 66), (245, 120, 60))
pants(252, 128, 238, (58, 104, 196), (40, 76, 150))
dress(416, 138, 252, (232, 62, 84), (255, 235, 240))
shirt(592, 168, 238, (250, 250, 246), (190, 200, 215),
      spots=[(52, 78, 30), (112, 118, 24), (76, 168, 19), (128, 62, 15)])
shirt(796, 140, 212, (64, 196, 178), (36, 150, 134),
      spots=[(46, 84, 20), (96, 140, 16)])

# last sock, still being pinned by the owner (drawn after the arm below)
SOCK_X, SOCK_Y = 928, line_y(928)

# first puddle, only under the laundry (drawn before the owner)
ellipse(600, 966, 150, 24, (96, 156, 214))
ellipse(600, 962, 104, 15, (140, 190, 235))
arc(560, 962, 34, 0, 360, 4, (200, 230, 255))
arc(666, 968, 24, 0, 360, 4, (200, 230, 255))

# ---------------------------------------------------------------- owner
# foreground, big: body bottom-right, head huge, arm up to the last pin
SKIN = (246, 186, 140)
SKIN_D = (226, 158, 112)
# (her raised arm has just let go of the last pin; the sock hangs alone)
# torso: purple tee, already one dark wet spot on the shoulder
poly([(700, 1024), (716, 820), (790, 752), (900, 752), (958, 830),
      (972, 1024)], (120, 72, 200))
outline_poly([(700, 1024), (716, 820), (790, 752), (900, 752), (958, 830),
              (972, 1024)], 7)
ellipse(905, 800, 30, 20, (92, 54, 164))         # wet spot on her too
ellipse(905, 800, 16, 11, (74, 42, 138))
# other arm down, holding the now-useless empty basket handle
line(742, 800, 668, 918, 44, SKIN)
line(742, 800, 706, 862, 56, (120, 72, 200))
circle(662, 926, 27, SKIN)
arc(662, 926, 27, 0, 360, 5, INK)
# basket tipped at her feet, empty
poly([(548, 952), (668, 922), (700, 1006), (576, 1024)], (214, 164, 92))
outline_poly([(548, 952), (668, 922), (700, 1006), (576, 1024)], 6)
for i in range(4):
    line(566 + i * 34, 948 - i * 6, 592 + i * 34, 1018 - i * 4, 5, (168, 120, 62))
ellipse(608, 940, 64, 17, (236, 192, 120))
arc(608, 940, 64, 0, 360, 5, (140, 98, 52))
# neck + head
rect(812, 700, 862, 772, SKIN_D)
ellipse(838, 612, 118, 126, SKIN)
arc(838, 612, 122, 0, 360, 6, INK)
# hair: dark bob + bun, one strand already plastered by a drop
arc(838, 596, 124, 180, 392, 46, (62, 40, 34))
circle(742, 528, 40, (62, 40, 34))
circle(742, 528, 40, (62, 40, 34))
arc(742, 528, 40, 0, 360, 5, INK)
poly([(722, 560), (756, 540), (762, 700), (724, 726)], (62, 40, 34))
poly([(928, 548), (958, 584), (946, 716), (916, 700)], (62, 40, 34))
line(884, 500, 902, 596, 10, (62, 40, 34))       # wet strand on forehead
# ears + cheeks
circle(722, 634, 20, SKIN)
circle(954, 634, 20, SKIN)
ellipse(766, 676, 30, 17, (248, 150, 140))
ellipse(912, 676, 30, 17, (248, 150, 140))
# eyes rolled UP at the cloud, brows high and angled: betrayal
ellipse(792, 606, 27, 31, (255, 255, 255))
ellipse(884, 606, 27, 31, (255, 255, 255))
arc(792, 606, 27, 0, 360, 5, INK)
arc(884, 606, 27, 0, 360, 5, INK)
circle(798, 586, 12, INK)                        # pupils up-right
circle(890, 586, 12, INK)
circle(802, 581, 4, (255, 255, 255))
circle(894, 581, 4, (255, 255, 255))
line(756, 548, 820, 532, 11, INK)                # brows shot up
line(920, 548, 856, 532, 11, INK)
# nose, open grimace mouth with teeth
line(840, 622, 830, 652, 6, SKIN_D)
ellipse(838, 706, 42, 30, (122, 44, 52))
arc(838, 706, 42, 0, 360, 6, INK)
rect(802, 682, 874, 704, (255, 255, 255))        # clenched teeth
for tx in range(814, 874, 15):
    line(tx, 684, tx, 702, 4, INK)
line(800, 704, 876, 704, 5, INK)
# hand on the last clothespin + the sock itself
poly([(SOCK_X - 26, SOCK_Y + 4), (SOCK_X + 8, SOCK_Y + 4),
      (SOCK_X + 8, SOCK_Y + 74), (SOCK_X + 40, SOCK_Y + 104),
      (SOCK_X + 34, SOCK_Y + 138), (SOCK_X - 26, SOCK_Y + 112)],
     (255, 140, 40))
outline_poly([(SOCK_X - 26, SOCK_Y + 4), (SOCK_X + 8, SOCK_Y + 4),
              (SOCK_X + 8, SOCK_Y + 74), (SOCK_X + 40, SOCK_Y + 104),
              (SOCK_X + 34, SOCK_Y + 138), (SOCK_X - 26, SOCK_Y + 112)], 6)
rect(SOCK_X - 26, SOCK_Y + 4, SOCK_X + 8, SOCK_Y + 26, (255, 235, 210))
ellipse(SOCK_X - 8, SOCK_Y + 66, 15, 11, (214, 104, 28))   # already spotted
pin(SOCK_X - 9, (232, 62, 84))

# a cat on the dry side, unbothered, sunbathing through it
ellipse(300, 946, 74, 34, (250, 150, 60))
circle(238, 922, 36, (250, 150, 60))
poly([(214, 900), (222, 862), (244, 894)], (250, 150, 60))
poly([(246, 892), (268, 862), (274, 900)], (250, 150, 60))
outline_poly([(214, 900), (222, 862), (244, 894)], 5)
outline_poly([(246, 892), (268, 862), (274, 900)], 5)
arc(238, 922, 36, 0, 360, 5, INK)
arc(224, 920, 11, 15, 165, 5, INK)               # closed happy eyes
arc(256, 920, 11, 15, 165, 5, INK)
circle(240, 934, 6, (232, 100, 110))
arc(368, 946, 40, 300, 60, 13, (250, 150, 60))   # tail curl
for sx in (292, 322, 352):
    line(sx, 922, sx - 4, 946, 7, (214, 110, 36))

# ---------------------------------------------------------------- rain
# ONLY over the fresh laundry and the owner: the sky waited for this.
DROP = (70, 150, 235)
DROP_L = (165, 215, 255)


def drop(x, y, s):
    poly([(x, y - s * 1.7), (x + s * 0.72, y + s * 0.35),
          (x - s * 0.72, y + s * 0.35)], DROP)
    circle(x, y + s * 0.35, s * 0.72, DROP)
    circle(x - s * 0.26, y + s * 0.18, s * 0.2, DROP_L)


def splash(x, y, s):
    for a in (-55, -25, 0, 25, 55):
        r = math.radians(a - 90)
        line(x, y, x + s * math.cos(r), y + s * math.sin(r), 5, DROP)
        circle(x + s * 1.15 * math.cos(r), y + s * 1.15 * math.sin(r), 5, DROP)


rain = [(560, 372, 17), (636, 330, 20), (706, 392, 16), (770, 318, 21),
        (838, 378, 17), (902, 322, 19), (958, 398, 16), (596, 452, 15),
        (676, 470, 18), (748, 448, 15), (820, 472, 17), (884, 446, 15),
        (944, 486, 16), (540, 300, 14), (660, 268, 15), (800, 262, 16),
        (920, 272, 14), (612, 540, 14), (716, 556, 15), (858, 540, 14)]
for x, y, s in rain:
    line(x + 14, y - 58, x + 4, y - 26, 6, DROP_L)   # streak above drop
    drop(x, y, s)
# hero drop bursting on the white shirt + one on her forehead
splash(644, 560, 34)
drop(644, 512, 22)
splash(896, 512, 26)
drop(896, 472, 18)
splash(540, 950, 20)


# ---------------------------------------------------------------- PNG out
def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * S + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += px[i]
                    g += px[i + 1]
                    b += px[i + 2]
            o = (y * W + x) * 3
            out[o], out[o + 1], out[o + 2] = r // 4, g // 4, b // 4
    return out


def chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def main():
    img = downsample()
    raw = b"".join(b"\x00" + bytes(img[y * W * 3:(y + 1) * W * 3])
                   for y in range(H))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(png)


if __name__ == "__main__":
    main()
