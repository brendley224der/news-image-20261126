#!/usr/bin/env python3
"""news-image-20261126: draw a 1024x1024 newspaper front page summing up the
world news of Thursday 26 November 2026.

Pure Python standard library: hand-rolled rasterizer, 5x7 bitmap font and
PNG encoder. No network, no clock, no randomness -- the program writes the
same bytes on every run.

Run:  mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
"""
import os
import struct
import zlib

W = H = 1024

# ---------------------------------------------------------------- palette
WHITE = (255, 255, 255)
PAPER = (252, 250, 244)
INK = (18, 18, 18)
NAVY = (11, 42, 74)
NAVY2 = (20, 62, 100)
RED = (178, 34, 34)
GOLD = (201, 162, 39)
GREY = (96, 96, 96)
LGREY = (226, 223, 215)
BLUE = (36, 90, 150)
GREEN = (34, 120, 70)
ORANGE = (214, 106, 24)
TEAL = (0, 120, 120)
SKY = (176, 208, 232)
SAND = (238, 226, 200)

# ---------------------------------------------------------------- 5x7 font
# Each glyph is 7 rows of 5 cells; '#' is ink, '.' is blank.
FONT = {
    'A': (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'B': ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    'C': (".####", "#....", "#....", "#....", "#....", "#...#", ".###."),
    'D': ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    'E': ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    'F': ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    'G': (".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".####"),
    'H': ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'I': (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    'J': ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    'K': ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    'L': ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    'M': ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    'N': ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    'O': (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'P': ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    'Q': (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    'R': ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    'S': (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    'T': ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    'U': ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'V': ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    'W': ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    'X': ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    'Y': ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    'Z': ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    '0': (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    '1': ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    '2': (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    '3': ("#####", "...#.", "..#..", "...#.", "....#", "#...#", ".###."),
    '4': ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    '5': ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    '6': ("..##.", ".#...", "#....", "####.", "#...#", "#...#", ".###."),
    '7': ("#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."),
    '8': (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    '9': (".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."),
    ' ': (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    '.': (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ',': (".....", ".....", ".....", ".....", ".##..", "..#..", ".#..."),
    ':': (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    '-': (".....", ".....", ".....", ".###.", ".....", ".....", "....."),
    '(': ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ')': (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    '/': ("....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."),
    '%': ("##..#", "##.#.", "....#", "...#.", "..#..", ".#.#.", "#..##"),
    '!': ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    '?': (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    '&': (".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
    '+': (".....", "..#..", "..#..", ".###.", "..#..", "..#..", "....."),
    '=': (".....", ".....", ".###.", ".....", ".###.", ".....", "....."),
    '$': ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    '*': (".....", ".#.#.", "..#..", "#####", "..#..", ".#.#.", "....."),
    '"': (".#.#.", ".#.#.", ".#.#.", ".....", ".....", ".....", "....."),
}

CHAR_W = 6  # 5 glyph cells + 1 space, in font units


def text_width(text, scale):
    return len(text) * CHAR_W * scale - scale


def draw_text(cv, x, y, text, scale, color):
    """Draw upper-cased text at (x, y); returns the x just past the text."""
    cx = x
    for ch in text.upper():
        glyph = FONT.get(ch, FONT[' '])
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == '#':
                    fill_rect(cv, cx + col * scale, y + row * scale,
                              scale, scale, color)
        cx += CHAR_W * scale
    return cx


def wrap_text(text, max_w, scale):
    """Word-wrap text to lines that fit max_w pixels at the given scale."""
    words = text.split()
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_width(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_para(cv, x, y, text, scale, max_w, color, leading=None):
    """Draw a wrapped paragraph; returns the y just below it."""
    if leading is None:
        leading = 9 * scale
    for line in wrap_text(text, max_w, scale):
        draw_text(cv, x, y, line, scale, color)
        y += leading
    return y


# ---------------------------------------------------------------- canvas
def new_canvas():
    cv = bytearray(W * H * 3)
    for i in range(0, len(cv), 3):
        cv[i], cv[i + 1], cv[i + 2] = PAPER
    return cv


def set_px(cv, x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        cv[i], cv[i + 1], cv[i + 2] = color


def fill_rect(cv, x, y, w, h, color):
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    for yy in range(y0, y1):
        base = (yy * W + x0) * 3
        for xx in range(x0, x1):
            i = base + (xx - x0) * 3
            cv[i], cv[i + 1], cv[i + 2] = color


def hline(cv, x, y, w, color, thick=1):
    fill_rect(cv, x, y, w, thick, color)


def vline(cv, x, y, h, color, thick=1):
    fill_rect(cv, x, y, thick, h, color)


def draw_line(cv, x0, y0, x1, y1, color, thick=1):
    dx, dy = abs(x1 - x0), abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx - dy
    while True:
        fill_rect(cv, x0, y0, thick, thick, color)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 > -dy:
            err -= dy
            x0 += sx
        if e2 < dx:
            err += dx
            y0 += sy


def fill_circle(cv, cx, cy, r, color):
    for yy in range(cy - r, cy + r + 1):
        dx = int((r * r - (yy - cy) ** 2) ** 0.5) if abs(yy - cy) <= r else 0
        fill_rect(cv, cx - dx, yy, 2 * dx + 1, 1, color)


def ring(cv, cx, cy, r, color, thick=3):
    for t in range(thick):
        rr = r - t
        for a in range(0, 360):
            import math
            x = int(cx + rr * math.cos(math.radians(a)))
            y = int(cy + rr * math.sin(math.radians(a)))
            set_px(cv, x, y, color)


def fill_poly(cv, points, color):
    """Scanline polygon fill (points: list of (x, y))."""
    if not points:
        return
    ys = [p[1] for p in points]
    for y in range(min(ys), max(ys) + 1):
        xs = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                t = (y - y0) / (y1 - y0)
                xs.append(x0 + t * (x1 - x0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            fill_rect(cv, int(xs[i]), y, max(1, int(xs[i + 1]) - int(xs[i])), 1, color)


# ---------------------------------------------------------------- pictograms
def pic_tariffs(cv, x, y, w, h):
    """Globe with a rising % arrow: the tariff story."""
    cx, cy, r = x + w // 2 - 40, y + h // 2, min(w, h) // 2 - 14
    fill_circle(cv, cx, cy, r, SKY)
    ring(cv, cx, cy, r, NAVY, 4)
    # latitude / longitude lines
    for k in range(-2, 3):
        yy = cy + k * r // 3
        dx = int((r * r - (yy - cy) ** 2) ** 0.5)
        hline(cv, cx - dx, yy, 2 * dx, BLUE, 2)
    for k in range(-1, 2):
        xx = cx + k * r // 2
        vline(cv, xx, cy - r, 2 * r, BLUE, 2)
    fill_poly(cv, [(cx - 26, cy - 8), (cx + 6, cy - 26), (cx + 30, cy + 4),
                   (cx + 2, cy + 22), (cx - 18, cy + 18)], GREEN)
    # big % sign
    draw_text(cv, x + w - 118, y + 18, "%", 9, RED)
    # rising arrow
    draw_line(cv, x + w - 150, y + h - 40, x + w - 70, y + h - 110, RED, 7)
    fill_poly(cv, [(x + w - 78, y + h - 118), (x + w - 46, y + h - 108),
                   (x + w - 74, y + h - 84)], RED)


def pic_tanker(cv, x, y, w, h):
    """Fuel tanker truck with a flame: the Cairo disaster."""
    cy = y + h // 2
    fill_rect(cv, x + 16, cy - 34, 150, 62, ORANGE)
    ring(cv, x + 91, cy - 3, 34, WHITE, 4)
    fill_rect(cv, x + 176, cy - 46, 58, 74, NAVY2)
    fill_rect(cv, x + 186, cy - 38, 38, 26, SKY)
    fill_circle(cv, x + 56, cy + 40, 20, INK)
    fill_circle(cv, x + 132, cy + 40, 20, INK)
    fill_circle(cv, x + 206, cy + 40, 20, INK)
    # flame above the tank (kept inside the picture box)
    fill_poly(cv, [(x + 66, cy - 34), (x + 82, cy - 56), (x + 96, cy - 42),
                   (x + 112, cy - 60), (x + 122, cy - 34)], RED)
    fill_poly(cv, [(x + 82, cy - 34), (x + 92, cy - 48), (x + 104, cy - 34)],
              GOLD)


def pic_kyiv(cv, x, y, w, h):
    """Shopping centre block under a missile burst: the Kyiv strike."""
    base = y + h - 8
    bx = x + 18
    top1 = y + 40
    fill_rect(cv, bx, top1, 74, base - top1, NAVY2)
    top2 = y + 56
    fill_rect(cv, bx + 84, top2, 60, base - top2, BLUE)
    for r in range(2):
        for c in range(3):
            fill_rect(cv, bx + 10 + c * 22, top1 + 10 + r * 20, 12, 10, GOLD)
    for c in range(2):
        fill_rect(cv, bx + 94 + c * 26, top2 + 10, 14, 10, GOLD)
    # burst star above the roof (inside the picture box)
    sx, sy = bx + 122, y + 24
    for dx, dy in [(0, -20), (14, -14), (20, 0), (14, 14), (0, 20),
                   (-14, 14), (-20, 0), (-14, -14)]:
        draw_line(cv, sx, sy, sx + dx, sy + dy, RED, 5)
    fill_circle(cv, sx, sy, 8, ORANGE)


def pic_gaza(cv, x, y, w, h):
    """City skyline at night with smoke: the Gaza strikes."""
    fill_rect(cv, x, y, w, h, (24, 28, 52))
    fill_circle(cv, x + w - 46, y + 30, 20, GOLD)
    base = y + h - 16
    heights = [58, 84, 46, 96, 66, 78, 52]
    bw = w // len(heights)
    for i, hh in enumerate(heights):
        fill_rect(cv, x + 8 + i * bw, base - hh, bw - 8, hh, (52, 58, 88))
        for r in range(hh // 22):
            fill_rect(cv, x + 14 + i * bw, base - hh + 10 + r * 22, 8, 8, GOLD)
    # smoke plume
    fill_circle(cv, x + 60, y + 42, 16, GREY)
    fill_circle(cv, x + 84, y + 30, 20, GREY)
    fill_circle(cv, x + 112, y + 20, 14, GREY)


def pic_storm(cv, x, y, w, h):
    """Storm cloud, rain and a parade balloon: Thanksgiving storm."""
    cx, cy = x + w // 2 - 20, y + 36
    fill_circle(cv, cx - 42, cy, 28, (70, 76, 92))
    fill_circle(cv, cx + 6, cy - 14, 34, (70, 76, 92))
    fill_circle(cv, cx + 48, cy + 2, 26, (70, 76, 92))
    fill_rect(cv, cx - 64, cy, 136, 24, (70, 76, 92))
    for i in range(5):
        xx = cx - 58 + i * 28
        draw_line(cv, xx, cy + 30, xx - 8, cy + 52, BLUE, 4)
    # balloon
    fill_circle(cv, x + w - 34, y + h - 34, 22, RED)
    fill_poly(cv, [(x + w - 42, y + h - 16), (x + w - 26, y + h - 16),
                   (x + w - 34, y + h - 2)], RED)


def pic_migration(cv, x, y, w, h):
    """Downward arrow over a bar chart: UK migration falls."""
    base = y + h - 10
    bars = [62, 52, 42, 30]
    bw = (w - 16) // 4
    for i, bh in enumerate(bars):
        fill_rect(cv, x + 8 + i * bw, base - bh, bw - 12, bh,
                  BLUE if i < 3 else GREEN)
    draw_line(cv, x + 8, base - 70, x + w - 8, base - 26, RED, 6)
    fill_poly(cv, [(x + w - 20, base - 38), (x + w - 4, base - 26),
                   (x + w - 24, base - 14)], RED)


# ---------------------------------------------------------------- layout
def kicker(cv, x, y, label, color=RED):
    draw_text(cv, x, y, label, 2, color)
    return y + 22


def story_box(cv, x, y, w, h, kicker_text, headline, body, pic=None, pic_h=96):
    fill_rect(cv, x, y, w, h, WHITE)
    hline(cv, x, y, w, INK, 3)
    px, py = x + 14, y + 12
    py = kicker(cv, px, py, kicker_text)
    py = draw_para(cv, px, py, headline, 3, w - 28, INK, leading=30) + 4
    if pic is not None:
        pic(cv, px, py, w - 28, pic_h)
        py += pic_h + 8
    draw_para(cv, px, py, body, 2, w - 28, (52, 52, 52), leading=19)


def story_box_side(cv, x, y, w, h, kicker_text, headline, body, pic=None):
    """Headline on top; body left, pictogram right."""
    fill_rect(cv, x, y, w, h, WHITE)
    hline(cv, x, y, w, INK, 3)
    px, py = x + 14, y + 12
    py = kicker(cv, px, py, kicker_text)
    py = draw_para(cv, px, py, headline, 3, w - 28, INK, leading=30) + 6
    if pic is not None:
        pic(cv, x + w - 190, py, 176, h - (py - y) - 12)
    draw_para(cv, px, py, body, 2, w - 220, (52, 52, 52), leading=19)


def draw_page(cv):
    # outer frame
    fill_rect(cv, 0, 0, W, H, PAPER)
    hline(cv, 0, 0, W, INK, 6)
    hline(cv, 0, H - 6, W, INK, 6)
    vline(cv, 0, 0, H, INK, 6)
    vline(cv, W - 6, 0, H, INK, 6)

    # ---- masthead
    fill_rect(cv, 10, 10, W - 20, 108, NAVY)
    title = "THE WORLD"
    tw = text_width(title, 10)
    draw_text(cv, (W - tw) // 2, 24, title, 10, WHITE)
    sub = "THURSDAY 26 NOVEMBER 2026  -  ONE DAY, ONE PAGE"
    sw = text_width(sub, 2)
    draw_text(cv, (W - sw) // 2, 96, sub, 2, GOLD)

    # ---- lead story: US tariffs
    lx, ly, lw, lh = 14, 128, 996, 244
    fill_rect(cv, lx, ly, lw, lh, WHITE)
    hline(cv, lx, ly, lw, RED, 5)
    draw_text(cv, lx + 14, ly + 12, "WASHINGTON  -  TRADE", 2, RED)
    hx = lx + 14
    hy = draw_para(cv, hx, ly + 40, "U.S. UNVEILS NEW TARIFFS ON 14 PARTNERS", 4,
                   560, INK, leading=40)
    draw_para(cv, hx, hy + 6,
              "Washington proposes tariffs on goods from 14 economies, "
              "China capped at 20%. Beijing and Brussels reject the case "
              "and warn of renewed trade tensions.", 2, 560, (52, 52, 52),
              leading=19)
    pic_tariffs(cv, lx + 600, ly + 34, 380, 196)

    # ---- middle row: three stories
    my, mh = 386, 266
    colw, gap = 322, 15
    story_box(cv, 14, my, colw, mh, "CAIRO  -  DISASTER",
              "TANKER BLAST KILLS 31",
              "Tanker overturns and explodes on Cairo's Ring Road; "
              "27 vehicles charred.",
              pic_tanker)
    story_box(cv, 14 + colw + gap, my, colw, mh, "KYIV  -  WAR",
              "MISSILES HIT KYIV MALL",
              "Russian missiles strike a Kyiv shopping centre, "
              "wounding seven.",
              pic_kyiv)
    story_box(cv, 14 + 2 * (colw + gap), my, colw, mh, "GAZA  -  CONFLICT",
              "GAZA STRIKES KILL NINE",
              "Israeli strikes hit Deir al-Balah for a third straight "
              "night.",
              pic_gaza)

    # ---- lower row: two stories, picture beside the text
    ly2, lh2 = 666, 200
    story_box_side(cv, 14, ly2, 490, lh2, "NEW YORK  -  WEATHER",
                   "STORM POSTPONES MACY'S PARADE",
                   "Storm cuts power to nearly 900,000 homes and delays "
                   "2,000 flights. Parade moves to Saturday.", pic_storm)
    story_box_side(cv, 520, ly2, 490, lh2, "LONDON  -  MIGRATION",
                   "UK MIGRATION FALLS TO 77,000",
                   "Net migration to Britain falls to its lowest since "
                   "1997 outside the pandemic.", pic_migration)

    # ---- ticker strip
    ty = 880
    fill_rect(cv, 14, ty, 996, 96, NAVY)
    draw_text(cv, 30, ty + 12, "ALSO TODAY", 2, GOLD)
    draw_para(cv, 30, ty + 38,
              "KUWAIT: DRONE STRIKE KILLS TWO ITALIANS, IRAN BLAMED  -  "
              "BOGOR: 13 DEAD IN FLOODED GOLD MINE  -  EU DELAYS 45BN "
              "EURO UKRAINE LOAN  -  ANDY TAYLOR DIES AT 65",
              2, 960, WHITE, leading=19)

    # ---- footer
    foot = "DRAWN FROM NEWS REPORTS OF 26 NOVEMBER 2026  -  THE WORLD IN ONE PAGE"
    fw = text_width(foot, 1)
    draw_text(cv, (W - fw) // 2, 992, foot, 1, GREY)


# ---------------------------------------------------------------- PNG encode
def write_png(cv, path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)  # filter: none
        raw += cv[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(kind, data):
        c = struct.pack(">I", len(data)) + kind + data
        return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    cv = new_canvas()
    draw_page(cv)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(cv, path)
    print(f"wrote {path} ({size} bytes, {W}x{H})")


if __name__ == "__main__":
    main()
