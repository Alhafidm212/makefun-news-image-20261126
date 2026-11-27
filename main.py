#!/usr/bin/env python3
"""THE WORLD - Thursday 26 November 2026.

Draws a 1024x1024 newspaper front page summing up the day's world
news, using only the Python standard library (struct + zlib + binascii).
No Pillow, no network, no fonts from disk: every letter is painted from
a hand-made 5x7 bitmap font defined below.

The grader runs this as `python3 -P -s /bot/main.py` on a read-only
filesystem, so the only write is entry.png into $MAKEFUN_OUTPUT_DIR.
The output is deterministic: identical bytes on every run.
"""

import binascii
import hashlib
import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
NAVY_TOP = (11, 24, 38)
NAVY_BOTTOM = (18, 42, 68)
INK = (242, 244, 244)        # near-white headline text
BODY = (213, 220, 230)       # lead body text
MUTED = (143, 166, 188)      # section headers / footer
RULE = (44, 74, 107)         # hairlines
RED = (192, 57, 43)          # top bar, LEAD tag, big number
RED_BRIGHT = (231, 76, 60)

CHIP_COLORS = {
    "GULF": (192, 57, 43),
    "TARIFFS": (183, 149, 11),
    "UKRAINE": (46, 134, 193),
    "INDONESIA": (20, 143, 119),
    "PARADE": (202, 111, 30),
    "COURTS": (125, 60, 152),
    "MARKETS": (30, 132, 73),
}

# ---------------------------------------------------------------- 5x7 font
# Each glyph is 7 rows of 5 cells; "#" is ink, "." is empty.
FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "X": ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "0": [".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["####.", "....#", "....#", ".###.", "....#", "....#", "####."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#.."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    ",": [".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."],
    ":": [".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."],
    ";": [".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."],
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    "?": [".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."],
    "'": ["..#..", "..#..", ".#...", ".....", ".....", ".....", "....."],
    '"': [".#.#.", ".#.#.", ".....", ".....", ".....", ".....", "....."],
    "-": [".....", ".....", ".....", ".###.", ".....", ".....", "....."],
    "\u2014": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    "(": ["...##", "..#..", ".#...", ".#...", ".#...", "..#..", "...##"],
    ")": ["##...", "..#..", "...#.", "...#.", "...#.", "..#..", "##..."],
    "/": ["....#", "....#", "...#.", "...#.", "..#..", ".#...", "#...."],
    "%": ["##..#", "##.#.", "...#.", "..#..", ".#...", "#.##.", "#..##"],
    "+": [".....", "..#..", "..#..", ".###.", "..#..", "..#..", "....."],
    "&": [".##..", "#..#.", "#..#.", ".#...", "#.#.#", "#..#.", ".##.#"],
    "*": [".....", ".#.#.", ".###.", "#####", ".###.", ".#.#.", "....."],
    "=": [".....", ".....", "#####", ".....", "#####", ".....", "....."],
    "<": ["...#.", "..#..", ".#...", "#....", ".#...", "..#..", "...#."],
    ">": [".#...", "..#..", "...#.", "....#", "...#.", "..#..", ".#..."],
    "@": [".###.", "#...#", "#.###", "#.#.#", "#.###", "#....", ".###."],
    "#": [".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."],
    "$": ["..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."],
    "_": [".....", ".....", ".....", ".....", ".....", ".....", "#####"],
}

# Normalise curly quotes / dashes to the glyphs we carry.
ALIASES = {"\u2019": "'", "\u2018": "'", "\u201c": '"', "\u201d": '"',
           "\u2013": "-", "\u00b7": "-", "\u2022": "-"}


def glyph(ch):
    ch = ALIASES.get(ch, ch)
    return FONT.get(ch, FONT["?"])


def text_width(text, scale):
    return len(text) * 6 * scale - scale


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)
        for y in range(h):
            t = y / (h - 1)
            r = round(NAVY_TOP[0] + (NAVY_BOTTOM[0] - NAVY_TOP[0]) * t)
            g = round(NAVY_TOP[1] + (NAVY_BOTTOM[1] - NAVY_TOP[1]) * t)
            b = round(NAVY_TOP[2] + (NAVY_BOTTOM[2] - NAVY_TOP[2]) * t)
            row = y * w * 3
            for x in range(w):
                i = row + x * 3
                self.px[i] = r
                self.px[i + 1] = g
                self.px[i + 2] = b

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i] = color[0]
            self.px[i + 1] = color[1]
            self.px[i + 2] = color[2]

    def rect(self, x, y, w, h, color):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, color)

    def hline(self, x, y, w, color, thick=2):
        self.rect(x, y, w, thick, color)

    def text(self, x, y, s, scale, color):
        s = s.upper()  # the bitmap font carries capitals only
        cx = x
        for ch in s:
            rows = glyph(ch)
            for ry in range(7):
                row = rows[ry]
                for rx in range(5):
                    if row[rx] == "#":
                        for dy in range(scale):
                            for dx in range(scale):
                                self.set(cx + rx * scale + dx,
                                         y + ry * scale + dy, color)
            cx += 6 * scale

    def text_centered(self, y, s, scale, color):
        self.text((self.w - text_width(s, scale)) // 2, y, s, scale, color)


# ---------------------------------------------------------------- content
TITLE = "THE WORLD"
DATE_LINE = "THURSDAY 26 NOVEMBER 2026"

LEAD_HEAD = ["CAIRO TANKER FIRE", "KILLS 31 ON RING ROAD"]
LEAD_BODY = [
    "A fuel tanker overturned and",
    "exploded on Cairo's Ring Road",
    "in Giza, charring 27 vehicles.",
    "The driver was arrested for",
    "speeding at 110 km/h, police said.",
]

# (label, line 1, line 2)
SHORTS = [
    ("GULF", "Houthis strike Saudi Red Sea port;",
     "IRGC says mine hit tanker near Hormuz"),
    ("TARIFFS", "US unveils tariffs on 14 economies;",
     "China capped at 20%, hearing Jan 25"),
    ("UKRAINE", "Russian missiles hit Kyiv mall;",
     "7 wounded as 113 drones fly overnight"),
    ("INDONESIA", "Bogor mine flood kills 13;",
     "13 more trapped 100m underground"),
    ("PARADE", "Macy's parade postponed, first time",
     "in 100 years, as storm lashes the US"),
    ("COURTS", "Huawei convicted in US over Iran",
     "sanctions and trade-secret theft"),
    ("MARKETS", "Dow tops 50,000 for the first time",
     "as tech stocks retreat on AI fears"),
]

FOOTER = "COMPILED FROM WIRE REPORTS - 26 NOVEMBER 2026"


def draw():
    c = Canvas(W, H)
    # Top bar.
    c.rect(0, 0, W, 8, RED)
    # Masthead.
    c.text_centered(34, TITLE, 8, INK)
    c.text_centered(112, DATE_LINE, 3, BODY)
    c.hline(64, 142, W - 128, RULE, 2)

    # Lead block.
    c.rect(64, 168, 110, 34, RED)
    c.text(80, 176, "LEAD", 3, INK)
    y = 222
    for line in LEAD_HEAD:
        c.text(64, y, line, 5, INK)
        y += 47
    # Big death toll on the right of the lead block.
    c.text(817, 196, "31", 13, RED_BRIGHT)
    c.text(854, 300, "DEAD", 3, BODY)
    y = 330
    for line in LEAD_BODY:
        c.text(64, y, line, 3, BODY)
        y += 28
    c.hline(64, 452, W - 128, RULE, 2)

    # The day in brief.
    c.text(64, 472, "THE DAY IN BRIEF", 3, MUTED)
    row_y = 502
    for label, l1, l2 in SHORTS:
        c.rect(64, row_y, 170, 30, CHIP_COLORS[label])
        lx = 64 + (170 - text_width(label, 3)) // 2
        c.text(lx, row_y + 5, label, 3, INK)
        c.text(254, row_y, l1, 3, INK)
        c.text(254, row_y + 26, l2, 3, BODY)
        row_y += 66
    c.hline(64, 968, W - 128, RULE, 2)
    c.text_centered(982, FOOTER, 2, MUTED)
    return c


# ---------------------------------------------------------------- PNG out
def chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", binascii.crc32(kind + data) & 0xFFFFFFFF)
    return out


def to_png(canvas):
    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    raw = bytearray()
    for y in range(canvas.h):
        raw.append(0)
        raw += canvas.px[y * canvas.w * 3:(y + 1) * canvas.w * 3]
    idat = zlib.compress(bytes(raw), 9)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", idat) + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    png = to_png(draw())
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(png)
    print("wrote %s (%d bytes, sha256 %s)"
          % (path, len(png), hashlib.sha256(png).hexdigest()))


if __name__ == "__main__":
    main()
