#!/usr/bin/env python3
"""news-image-20261204 variant 3: one image summing up Friday 4 December 2026.

Draws a dense front-page style image in code: masthead, dotted globe,
a 24-hour timeline of the day, six story cards and an also-today band.
Standard library only, deterministic, no network.
"""
import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- PNG encoder
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(path, px, w, h):
    raw = bytearray()
    for y in range(h):
        raw.append(0)  # filter: none
        raw += px[y * w * 3:(y + 1) * w * 3]
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    data = b"\x89PNG\r\n\x1a\n"
    data += _chunk(b"IHDR", ihdr)
    data += _chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    data += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(data)


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)
        self.fill_rect(0, 0, w, h, bg)

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(c)

    def fill_rect(self, x0, y0, x1, y1, c):
        x0 = max(0, x0); y0 = max(0, y0)
        x1 = min(self.w, x1); y1 = min(self.h, y1)
        for y in range(y0, y1):
            i = (y * self.w + x0) * 3
            self.px[i:(y * self.w + x1) * 3] = bytes(c) * (x1 - x0)

    def hline(self, x0, x1, y, c, t=1):
        for yy in range(y, y + t):
            self.fill_rect(x0, yy, x1, yy + 1, c)

    def vline(self, x, y0, y1, c, t=1):
        for xx in range(x, x + t):
            self.fill_rect(xx, y0, xx + 1, y1, c)

    def line(self, x0, y0, x1, y1, c):
        dx = abs(x1 - x0); dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy; x0 += sx
            if e2 <= dx:
                err += dx; y0 += sy

    def circle(self, cx, cy, r, c, fill=False):
        for y in range(cy - r, cy + r + 1):
            for x in range(cx - r, cx + r + 1):
                d2 = (x - cx) ** 2 + (y - cy) ** 2
                if fill:
                    if d2 <= r * r:
                        self.set(x, y, c)
                else:
                    if abs(d2 - r * r) <= r:
                        self.set(x, y, c)

    def ellipse(self, cx, cy, rx, ry, c, fill=True):
        for y in range(cy - ry, cy + ry + 1):
            for x in range(cx - rx, cx + rx + 1):
                v = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
                if fill and v <= 1.0:
                    self.set(x, y, c)


# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 bits, '#' = on.
_FONT = {
    'A': (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'B': ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    'C': (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    'D': ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    'E': ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    'F': ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    'G': (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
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
    'X': ("#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"),
    'Y': ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    'Z': ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    '0': (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    '1': ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    '2': (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    '3': ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    '4': ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    '5': ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    '6': (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    '7': ("#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."),
    '8': (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    '9': (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    '.': (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ',': (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    ':': (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ';': (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    '!': ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    '?': (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".....", ".....", ".....", ".....", "....."),
    '(': ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ')': (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    '-': (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    '_': (".....", ".....", ".....", ".....", ".....", ".....", "#####"),
    '/': ("....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."),
    '%': ("#...#", "#..#.", "...#.", "..#..", ".#...", "#..#.", "#...#"),
    '$': ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    '&': (".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
    '+': (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    '=': (".....", ".....", "#####", ".....", "#####", ".....", "....."),
    '*': (".....", ".#.#.", "..#..", "#####", "..#..", ".#.#.", "....."),
    ' ': (".....", ".....", ".....", ".....", ".....", ".....", "....."),
}
_FONT['\u00b7'] = _FONT['.']  # middle dot renders as a period


def text_w(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(cv, x, y, s, c, scale=1):
    s = s.upper()
    cx = x
    for ch in s:
        g = _FONT.get(ch, _FONT[' '])
        for r in range(7):
            row = g[r]
            for col in range(5):
                if row[col] == '#':
                    cv.fill_rect(cx + col * scale, y + r * scale,
                                 cx + col * scale + scale,
                                 y + r * scale + scale, c)
        cx += 6 * scale
    return cx


def draw_text_centered(cv, cx, y, s, c, scale=1):
    draw_text(cv, cx - text_w(s, scale) // 2, y, s, c, scale)


def wrap(s, max_chars):
    words = s.split()
    lines, cur = [], ""
    for w in words:
        nxt = (cur + " " + w).strip()
        if len(nxt) <= max_chars:
            cur = nxt
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- palette
PAPER = (247, 243, 234)
INK = (24, 28, 38)
NAVY = (23, 42, 74)
RED = (178, 34, 34)
BLUE = (38, 84, 138)
GREEN = (74, 110, 68)
GOLD = (176, 132, 40)
GREY = (110, 108, 100)
LIGHT = (232, 226, 212)
CARD = (255, 252, 245)
SEA = (214, 230, 240)
LAND = (122, 155, 90)
PIN = (200, 40, 40)


def grain(cv):
    """Deterministic light paper grain: fixed-seed LCG, +/-8 brightness."""
    seed = 123456789
    for i in range(0, W * H, 2):
        seed = (1103515245 * seed + 12345) & 0x7FFFFFFF
        d = (seed % 17) - 8
        if d:
            j = i * 3
            for k in range(3):
                v = cv.px[j + k] + d
                cv.px[j + k] = 0 if v < 0 else (255 if v > 255 else v)


# ---------------------------------------------------------------- globe
def draw_globe(cv, cx, cy, r):
    cv.circle(cx, cy, r, NAVY, fill=True)
    cv.circle(cx, cy, r - 2, SEA, fill=True)
    # graticule: parallels and meridians clipped to the disc
    for k in range(1, 4):
        yy = cy - r + (2 * r * k) // 4
        half = int((r * r - (yy - cy) ** 2) ** 0.5)
        cv.hline(cx - half, cx + half, yy, (170, 196, 214))
    for k in range(1, 4):
        xx = cx - r + (2 * r * k) // 4
        half = int((r * r - (xx - cx) ** 2) ** 0.5)
        cv.vline(xx, cy - half, cy + half, (170, 196, 214))
    # stylised continents as blobs
    blobs = [
        (cx - 52, cy - 30, 26, 16), (cx - 28, cy - 8, 16, 12),
        (cx - 34, cy + 34, 14, 20), (cx + 8, cy - 22, 12, 10),
        (cx + 30, cy - 6, 26, 16), (cx + 52, cy + 22, 12, 8),
        (cx + 4, cy + 30, 10, 8),
    ]
    for bx, by, rx, ry in blobs:
        cv.ellipse(bx, by, rx, ry, LAND)
    cv.circle(cx, cy, r, NAVY)
    # pins: (dx, dy, label, side) relative to globe centre
    pins = [
        (-58, -14, "USA", -1), (-26, 8, "SYRIA", -1),
        (-12, 26, "LEBANON", 1), (28, -26, "RUSSIA", 1),
        (46, 2, "CHINA", 1), (36, 22, "INDIA", 1),
        (10, 38, "SOMALIA", 1), (-8, -36, "EUROPE", -1),
    ]
    for dx, dy, lab, side in pins:
        px, py = cx + dx, cy + dy
        cv.circle(px, py, 4, PIN, fill=True)
        cv.circle(px, py, 2, (255, 255, 255), fill=True)
        lx = px + 8 if side > 0 else px - 8 - text_w(lab, 1)
        ly = py - 3
        draw_text(cv, lx, ly, lab, INK, 1)


# ---------------------------------------------------------------- story data
# All facts verified by web search (Reuters / BBC / AP-level reporting)
# for Friday 4 December 2026.
STORIES = [
    ("MARKETS", RED, "BITCOIN SINKS BELOW $50,000",
     "Lowest in over two years as AI fears over encryption spark a rout. "
     "Down about 15% in two days."),
    ("USA", NAVY, "US JOBS FALL, FED MATH HARDENS",
     "The economy unexpectedly lost jobs in November, yet jobless rate "
     "fell to 4%."),
    ("EUROPE", BLUE, "LAGARDE TO LEAD WORLD FORUM",
     "The outgoing ECB chief is elected next chair of the World Economic "
     "Forum, succeeding Klaus Schwab."),
    ("RUSSIA", RED, "FIVE DEAD AT NUCLEAR CENTRE",
     "An explosion at the research facility in Sarov kills five people, "
     "officials say."),
    ("MID EAST", GOLD, "LEBANON PROTESTS, SYRIA STRIKE",
     "Hezbollah's nationwide 'day of rage' fills the streets. Israel says "
     "it struck six suspects in Syria."),
    ("ASIA", GREEN, "INDIA HIKES TO 6%; KIM IN CHINA",
     "India lifts its repo rate to 6% as inflation tops 6%. Kim ends his "
     "first state visit to China."),
]

NUMBERS = [
    ("$50,586", "BITCOIN, LOWEST SINCE AUG 2024"),
    ("4.0%", "US JOBLESS RATE IN NOVEMBER"),
    ("2,500+", "SOMALIA CHOLERA CASES IN A WEEK"),
    ("5", "KILLED IN SAROV NUCLEAR BLAST"),
    ("100,000", "UK-EU YOUTH TRAVEL PLACES"),
    ("6%", "INDIA REPO RATE AFTER HIKE"),
]

TIMELINE = [
    # (time GMT, label, above?, anchor: -1 left-anchored at dot, 0 centred, 1 right-anchored)
    ("06:41", "BITCOIN NEAR $50,600", True, -1),
    ("12:50", "EU DUTIES ON CHINA TYRES", False, 0),
    ("14:18", "INDIA IPO 66% SUBSCRIBED", True, 1),
    ("15:18", "CANADA PMI AT 55.8", False, -1),
    ("17:39", "LAGARDE ELECTED WEF CHAIR", True, 0),
]


def draw_card(cv, x, y, w, h, tag, color, head, body):
    cv.fill_rect(x, y, x + w, y + h, CARD)
    cv.fill_rect(x, y, x + w, y + 5, color)
    cv.hline(x, x + w, y + h - 1, GREY)
    cv.vline(x, y, y + h, GREY)
    cv.vline(x + w - 1, y, y + h, GREY)
    # tag chip
    tw = text_w(tag, 1) + 12
    cv.fill_rect(x + 12, y + 16, x + 12 + tw, y + 32, color)
    draw_text(cv, x + 18, y + 20, tag, (255, 255, 255), 1)
    # headline, two lines
    hl = wrap(head, 26)
    yy = y + 42
    for ln in hl[:2]:
        draw_text(cv, x + 12, yy, ln, INK, 2)
        yy += 20
    # body, wrapped at 36 chars, scale 2 so it stays legible at 300 px
    yy = y + 92
    for ln in wrap(body, 36)[:3]:
        draw_text(cv, x + 12, yy, ln, (58, 58, 52), 2)
        yy += 20
    # halftone dots along the bottom edge for density
    for dx in range(12, w - 12, 8):
        cv.circle(x + dx, y + h - 12, 1, LIGHT, fill=True)


def build():
    cv = Canvas(W, H, PAPER)
    grain(cv)

    # ---- masthead
    cv.fill_rect(0, 0, W, 10, RED)
    draw_text_centered(cv, W // 2, 30, "THE WORLD IN ONE DAY", INK, 5)
    cv.hline(40, W - 40, 92, INK, 2)
    draw_text_centered(cv, W // 2, 104,
                       "FRIDAY, 4 DECEMBER 2026", NAVY, 2)
    draw_text_centered(cv, W // 2, 126,
                       "12 STORIES . 6 REGIONS . 1 DAY", RED, 1)
    cv.hline(40, W - 40, 146, INK, 2)

    # ---- globe + numbers strip
    draw_text(cv, 40, 158, "THE WORLD AT A GLANCE", NAVY, 1)
    draw_globe(cv, 200, 252, 78)
    draw_text(cv, 400, 158, "THE DAY IN NUMBERS", NAVY, 1)
    cv.fill_rect(392, 176, 984, 322, CARD)
    cv.hline(392, 984, 176, GREY)
    cv.hline(392, 984, 321, GREY)
    cv.vline(392, 176, 322, GREY)
    cv.vline(983, 176, 322, GREY)
    for i, (num, lab) in enumerate(NUMBERS):
        col, row = i % 2, i // 2
        nx = 412 + col * 292
        ny = 190 + row * 44
        draw_text(cv, nx, ny, num, RED, 2)
        draw_text(cv, nx, ny + 22, lab, (58, 58, 52), 1)

    # ---- 24-hour timeline (GMT)
    ty = 344
    draw_text(cv, 40, ty, "THE DAY, HOUR BY HOUR  (GMT)", NAVY, 1)
    ty += 18
    cv.hline(40, 984, ty + 8, INK, 2)
    for k in range(0, 25, 4):
        tx = 40 + (944 * k) // 24
        cv.vline(tx, ty + 2, ty + 14, INK, 2)
        draw_text(cv, tx - 6, ty + 18, "%02d:00" % k, GREY, 1)
    for tm, lab, above, anchor in TIMELINE:
        hh, mm = int(tm[:2]), int(tm[3:])
        tx = 40 + (944 * (hh * 60 + mm)) // 1440
        cv.circle(tx, ty + 8, 5, RED, fill=True)
        cv.circle(tx, ty + 8, 2, (255, 255, 255), fill=True)
        lw = text_w(lab, 1)
        if anchor == 0:
            lx = min(max(tx - lw // 2, 40), 984 - lw)
        elif anchor < 0:
            lx = min(tx + 8, 984 - lw)
        else:
            lx = max(tx - 8 - lw, 40)
        ly = ty - 12 if above else ty + 34
        draw_text(cv, lx, ly, lab, INK, 1)

    # ---- story cards: 2 columns x 3 rows
    cw, ch, gap = 464, 172, 16
    cx0, cy0 = 40, 404
    for i, (tag, color, head, body) in enumerate(STORIES):
        x = cx0 + (i % 2) * (cw + gap)
        y = cy0 + (i // 2) * (ch + gap)
        draw_card(cv, x, y, cw, ch, tag, color, head, body)

    # ---- also today band
    ay = 952
    cv.fill_rect(40, ay, 984, ay + 44, NAVY)
    draw_text(cv, 56, ay + 6,
              "ALSO: EU DUTIES ON CHINA TYRES . UK-EU YOUTH TRAVEL: 100,000 PLACES",
              (255, 255, 255), 1)
    draw_text(cv, 56, ay + 24,
              "NORRIS FASTEST IN ABU DHABI PRACTICE . CELINE DION: FIRST UK SHOWS IN 8 YEARS",
              (255, 255, 255), 1)
    draw_text_centered(cv, W // 2, 1006,
                       "SOURCES: REUTERS, BBC, AP", GREY, 1)
    return cv


def main():
    out = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.environ.get("OUTPUT_DIR")
    if not out:
        out = "out"
    os.makedirs(out, exist_ok=True)
    cv = build()
    write_png(os.path.join(out, "entry.png"), cv.px, W, H)


if __name__ == "__main__":
    main()
