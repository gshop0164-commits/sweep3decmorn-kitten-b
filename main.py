#!/usr/bin/env python3
"""Kitty Talent Show -- Cutest Kitten Picture Showdown (variant B).

A program that draws one 1024x1024 picture of a kitten talent show and
writes it to /output/entry.png. Everything is drawn from scratch with a
tiny software rasterizer (circles, ellipses, triangles, polygons, a 5x7
bitmap font) using only the Python standard library -- no external
images, no network, no third-party packages.

The scene: a warm little stage with three kittens, each showing one
talent for the judges:
  * MILO  -- deepest sleeper (eyes closed, "Z z z" floating above)
  * LUNA  -- fastest yarn chaser (paw up, reaching for a yarn ball)
  * BOBO  -- sweetest stare (huge round eyes, looking right at you)
Each kitten gets a name plate with its talent and a judge score.
"""

import math
import os
import struct
import zlib
from pathlib import Path

W = 1024
H = 1024

# ---------------------------------------------------------------- canvas
buf = bytearray(W * H * 3)


def px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i] = c[0]
        buf[i + 1] = c[1]
        buf[i + 2] = c[2]


def fill_rect(x0, y0, x1, y1, c):
    x0 = max(0, int(x0))
    y0 = max(0, int(y0))
    x1 = min(W, int(x1))
    y1 = min(H, int(y1))
    for y in range(y0, y1):
        base = y * W * 3
        for x in range(x0, x1):
            i = base + x * 3
            buf[i] = c[0]
            buf[i + 1] = c[1]
            buf[i + 2] = c[2]


def fill_ellipse(cx, cy, rx, ry, c):
    cx = int(cx)
    cy = int(cy)
    rx = max(1, int(rx))
    ry = max(1, int(ry))
    for y in range(cy - ry, cy + ry + 1):
        if y < 0 or y >= H:
            continue
        dy = (y - cy) / ry
        dx = int(rx * math.sqrt(max(0.0, 1.0 - dy * dy)))
        x0 = max(0, cx - dx)
        x1 = min(W - 1, cx + dx)
        base = y * W * 3
        for x in range(x0, x1 + 1):
            i = base + x * 3
            buf[i] = c[0]
            buf[i + 1] = c[1]
            buf[i + 2] = c[2]


def fill_circle(cx, cy, r, c):
    fill_ellipse(cx, cy, r, r, c)


def fill_poly(points, c):
    """Scanline fill of a simple polygon (list of (x, y))."""
    if len(points) < 3:
        return
    ys = [p[1] for p in points]
    y0 = max(0, int(min(ys)))
    y1 = min(H - 1, int(max(ys)))
    n = len(points)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x0, yy0 = points[i]
            x1, yy1 = points[(i + 1) % n]
            if yy0 == yy1:
                continue
            if (yy0 <= y < yy1) or (yy1 <= y < yy0):
                xs.append(x0 + (y - yy0) * (x1 - x0) / (yy1 - yy0))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            xa = max(0, int(math.ceil(xs[k])))
            xb = min(W - 1, int(math.floor(xs[k + 1])))
            base = y * W * 3
            for x in range(xa, xb + 1):
                i = base + x * 3
                buf[i] = c[0]
                buf[i + 1] = c[1]
                buf[i + 2] = c[2]


def round_rect(x0, y0, x1, y1, r, c):
    fill_rect(x0 + r, y0, x1 - r, y1, c)
    fill_rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        fill_circle(cx, cy, r, c)


def thick_line(x0, y0, x1, y1, w, c):
    dist = math.hypot(x1 - x0, y1 - y0)
    steps = max(1, int(dist))
    r = max(1, w // 2)
    for k in range(steps + 1):
        t = k / steps
        fill_circle(int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t), r, c)


def quad_bezier(p0, p1, p2, w, c):
    steps = 48
    prev = None
    for k in range(steps + 1):
        t = k / steps
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        if prev is not None:
            thick_line(int(prev[0]), int(prev[1]), int(x), int(y), w, c)
        prev = (x, y)


def circle_outline(cx, cy, r, c, w=3):
    steps = max(24, int(2 * math.pi * r / 3))
    for k in range(steps):
        a = 2 * math.pi * k / steps
        fill_circle(int(cx + r * math.cos(a)), int(cy + r * math.sin(a)), w, c)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ------------------------------------------------------------------- font
# 5x7 bitmap font, uppercase + digits + a few marks. "#" = pixel on.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00010", "00100", "01000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def text_width(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(x, y, s, scale, c):
    for ci, ch in enumerate(s):
        glyph = FONT.get(ch.upper(), FONT[" "])
        ox = x + ci * 6 * scale
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == "1":
                    fill_rect(ox + col * scale, y + row * scale,
                              ox + (col + 1) * scale, y + (row + 1) * scale, c)


def draw_text_centered(cx, y, s, scale, c):
    draw_text(cx - text_width(s, scale) // 2, y, s, scale, c)


# ----------------------------------------------------------------- palette
CREAM_TOP = (255, 243, 224)
CREAM_BOT = (255, 222, 173)
ROSE = (198, 72, 84)
ROSE_DARK = (150, 40, 55)
ROSE_DEEP = (176, 58, 72)
WOOD = (233, 178, 108)
WOOD_DARK = (211, 146, 76)
WOOD_LINE = (196, 128, 62)
SHADOW = (203, 134, 66)
INK = (74, 52, 44)
PINK = (244, 143, 177)
PINK_SOFT = (248, 187, 200)
NOSE = (233, 90, 120)
GOLD = (255, 196, 66)
WHITE = (255, 255, 255)


def draw_star(cx, cy, r, c):
    pts = []
    for k in range(10):
        ang = -math.pi / 2 + k * math.pi / 5
        rr = r if k % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    fill_poly([(int(x), int(y)) for x, y in pts], c)


def draw_heart(cx, cy, s, c):
    fill_circle(cx - s // 2, cy - s // 4, s // 2, c)
    fill_circle(cx + s // 2, cy - s // 4, s // 2, c)
    fill_poly([(cx - s, cy), (cx + s, cy), (cx, cy + s)], c)


# ----------------------------------------------------------------- kitten
def draw_kitten(cx, floor_y, s, fur, belly, stripe, pose):
    """Draw one sitting kitten. floor_y = y of its paws."""
    dark = INK
    # tail: curls up behind the body on the left side
    quad_bezier((cx - 88 * s, floor_y - 30 * s),
                (cx - 165 * s, floor_y - 60 * s),
                (cx - 150 * s, floor_y - 165 * s), int(26 * s), fur)
    fill_circle(int(cx - 150 * s), int(floor_y - 165 * s), int(13 * s), fur)
    # soft shadow on the floor
    fill_ellipse(cx, floor_y + 4, int(135 * s), int(20 * s), SHADOW)
    # body
    fill_ellipse(cx, floor_y - 100 * s, int(102 * s), int(92 * s), fur)
    # belly patch
    fill_ellipse(cx, floor_y - 82 * s, int(58 * s), int(62 * s), belly)
    # back stripes
    for dx, dy in ((-58, -150), (-30, -178), (4, -188)):
        fill_poly([(cx + dx * s, floor_y + dy * s),
                   (cx + (dx + 26) * s, floor_y + dy * s),
                   (cx + (dx + 13) * s, floor_y + (dy + 26) * s)], stripe)
    # head
    hx, hy, hr = cx, floor_y - 262 * s, int(82 * s)
    # ears
    fill_poly([(hx - 62 * s, hy - 48 * s), (hx - 88 * s, hy - 118 * s),
               (hx - 12 * s, hy - 78 * s)], fur)
    fill_poly([(hx + 62 * s, hy - 48 * s), (hx + 88 * s, hy - 118 * s),
               (hx + 12 * s, hy - 78 * s)], fur)
    fill_poly([(hx - 58 * s, hy - 58 * s), (hx - 74 * s, hy - 100 * s),
               (hx - 28 * s, hy - 72 * s)], PINK)
    fill_poly([(hx + 58 * s, hy - 58 * s), (hx + 74 * s, hy - 100 * s),
               (hx + 28 * s, hy - 72 * s)], PINK)
    fill_circle(hx, hy, hr, fur)
    # forehead stripes
    for dx in (-30, 0, 30):
        fill_poly([(hx + (dx - 9) * s, hy - 78 * s),
                   (hx + (dx + 9) * s, hy - 78 * s),
                   (hx + dx * s, hy - 48 * s)], stripe)
    # cheeks / blush
    fill_circle(hx - 52 * s, hy + 22 * s, int(13 * s), PINK_SOFT)
    fill_circle(hx + 52 * s, hy + 22 * s, int(13 * s), PINK_SOFT)
    # nose + mouth
    fill_poly([(hx - 11 * s, hy + 18 * s), (hx + 11 * s, hy + 18 * s),
               (hx, hy + 32 * s)], NOSE)
    thick_line(hx, hy + 32 * s, hx, hy + 44 * s, 3, dark)
    thick_line(hx, hy + 44 * s, hx - 14 * s, hy + 52 * s, 3, dark)
    thick_line(hx, hy + 44 * s, hx + 14 * s, hy + 52 * s, 3, dark)
    # whiskers
    for side in (-1, 1):
        thick_line(hx + side * 30 * s, hy + 26 * s,
                   hx + side * 92 * s, hy + 12 * s, 2, dark)
        thick_line(hx + side * 30 * s, hy + 34 * s,
                   hx + side * 94 * s, hy + 36 * s, 2, dark)
        thick_line(hx + side * 30 * s, hy + 42 * s,
                   hx + side * 90 * s, hy + 58 * s, 2, dark)
    # eyes by pose
    if pose == "sleep":
        # closed, contented eyes: gentle downward curves
        quad_bezier((hx - 46 * s, hy - 18 * s), (hx - 30 * s, hy - 4 * s),
                    (hx - 14 * s, hy - 18 * s), 5, dark)
        quad_bezier((hx + 14 * s, hy - 18 * s), (hx + 30 * s, hy - 4 * s),
                    (hx + 46 * s, hy - 18 * s), 5, dark)
        # floating Z's
        draw_text(hx + 62 * s, hy - 128 * s, "Z", 3, ROSE_DARK)
        draw_text(hx + 92 * s, hy - 158 * s, "Z", 2, ROSE)
        draw_text(hx + 116 * s, hy - 182 * s, "Z", 2, ROSE)
    elif pose == "yarn":
        # wide eyes looking up-right toward the yarn
        for ex in (-32, 32):
            fill_circle(hx + ex * s, hy - 12 * s, int(17 * s), WHITE)
            fill_circle(hx + (ex + 6) * s, hy - 18 * s, int(9 * s), dark)
            fill_circle(hx + (ex + 9) * s, hy - 22 * s, int(3 * s), WHITE)
        # raised paw reaching for the yarn ball
        fill_ellipse(hx + 96 * s, hy + 118 * s, int(26 * s), int(20 * s), fur)
        fill_ellipse(hx + 96 * s, hy + 118 * s, int(13 * s), int(10 * s), belly)
        # yarn ball + string
        bx, by = hx + 168 * s, floor_y - 88 * s
        fill_circle(bx, by, int(34 * s), GOLD)
        circle_outline(bx, by, int(22 * s), (214, 148, 30), 3)
        circle_outline(bx, by, int(11 * s), (214, 148, 30), 3)
        # sparkle star beside the yarn ball, mid-chase
        draw_star(bx + 46 * s, by - 42 * s, 11, GOLD)
        quad_bezier((bx - 20 * s, by + 22 * s),
                    (hx + 130 * s, floor_y - 30 * s),
                    (hx + 100 * s, hy + 104 * s), 4, (214, 148, 30))
    else:  # "stare"
        # huge round eyes, straight at the viewer
        for ex in (-32, 32):
            fill_circle(hx + ex * s, hy - 12 * s, int(23 * s), WHITE)
            fill_circle(hx + ex * s, hy - 12 * s, int(12 * s), dark)
            fill_circle(hx + (ex - 4) * s, hy - 17 * s, int(4 * s), WHITE)
        draw_heart(hx + 96 * s, hy - 118 * s, 14, NOSE)
        draw_heart(hx - 104 * s, hy - 96 * s, 9, PINK)
    # front paws
    fill_ellipse(cx - 42 * s, floor_y - 14 * s, int(26 * s), int(16 * s), fur)
    fill_ellipse(cx + 42 * s, floor_y - 14 * s, int(26 * s), int(16 * s), fur)


# ------------------------------------------------------------------- scene
def draw_scene():
    # warm vertical gradient background
    for y in range(H):
        fill_rect(0, y, W, y + 1, lerp(CREAM_TOP, CREAM_BOT, y / (H - 1)))
    # stage floor
    fill_rect(0, 780, W, H, WOOD)
    fill_rect(0, 780, W, 788, WOOD_DARK)
    for yy in (852, 924, 992):
        fill_rect(0, yy, W, yy + 4, WOOD_LINE)
    # scalloped curtain valance across the top
    fill_rect(0, 0, W, 56, ROSE)
    for cx in range(0, W + 64, 64):
        fill_circle(cx, 56, 32, CREAM_TOP)
    fill_rect(0, 0, W, 10, ROSE_DARK)
    # side curtains
    fill_ellipse(30, 120, 120, 260, ROSE_DEEP)
    fill_ellipse(994, 120, 120, 260, ROSE_DEEP)
    fill_ellipse(60, 150, 70, 200, ROSE)
    fill_ellipse(964, 150, 70, 200, ROSE)
    # string lights sagging across the stage
    quad_bezier((90, 190), (512, 300), (934, 190), 3, INK)
    for k in range(13):
        t = k / 12
        x = int((1 - t) ** 2 * 90 + 2 * (1 - t) * t * 512 + t * t * 934)
        y = int((1 - t) ** 2 * 190 + 2 * (1 - t) * t * 300 + t * t * 190)
        fill_circle(x, y + 14, 12, (255, 214, 120))
        fill_circle(x, y + 14, 7, GOLD)
    # title + subtitle
    draw_text_centered(512, 92, "KITTY TALENT SHOW", 5, ROSE_DARK)
    draw_text_centered(512, 148, "THREE KITTENS ONE STAGE", 2, (140, 90, 60))
    draw_star(512 - 300, 108, 12, GOLD)
    draw_star(512 + 300, 108, 12, GOLD)

    # the three contestants
    draw_kitten(190, 820, 1.0, (245, 166, 35), (255, 236, 200),
                (214, 120, 20), "sleep")
    draw_kitten(512, 820, 1.0, (154, 165, 177), (245, 245, 245),
                (118, 128, 143), "yarn")
    draw_kitten(834, 820, 1.0, (247, 220, 176), (255, 248, 230),
                (232, 170, 110), "stare")

    # name plates with talent + judge score
    plates = [
        (190, "MILO", "DEEPEST SLEEPER", "9.8"),
        (512, "LUNA", "FASTEST YARN CHASER", "9.7"),
        (834, "BOBO", "SWEETEST STARE", "9.9"),
    ]
    for cx, name, talent, score in plates:
        x0, y0, x1, y1 = cx - 150, 862, cx + 150, 980
        round_rect(x0, y0, x1, y1, 18, WHITE)
        # thin rose border
        round_rect(x0, y0, x1, y0 + 4, 2, ROSE)
        round_rect(x0, y1 - 4, x1, y1, 2, ROSE)
        draw_text_centered(cx, y0 + 12, name, 3, ROSE_DARK)
        draw_text_centered(cx, y0 + 44, talent, 2, INK)
        draw_star(cx - 42, y0 + 92, 13, GOLD)
        draw_text(cx - 20, y0 + 76, score, 3, ROSE_DARK)


# --------------------------------------------------------------------- png
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(path):
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter: none
        raw += buf[y * W * 3:(y + 1) * W * 3]
    png = (b"\x89PNG\r\n\x1a\n"
           + _chunk(b"IHDR", ihdr)
           + _chunk(b"IDAT", zlib.compress(bytes(raw), 6))
           + _chunk(b"IEND", b""))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(png)
    return len(png)


def main():
    draw_scene()
    target = os.environ.get("OUTPUT_PATH", "/output/entry.png")
    try:
        size = write_png(target)
    except OSError:
        target = "output/entry.png"
        size = write_png(target)
    print(f"wrote {target} {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
