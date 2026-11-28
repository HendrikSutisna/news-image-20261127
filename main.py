#!/usr/bin/env python3
"""WORLD NEWS - Friday 27 November 2026.

A broadsheet front page drawn with pure-stdlib Python: a 5x7 bitmap font,
flat-colour rectangles and a hand-rolled PNG encoder. No network, no fonts
from disk, no timestamps anywhere - two runs write byte-identical files.

Layout: masthead, dateline, one big lead story, four stories in two
two-column rows, and a dark news strip along the bottom.
"""

import hashlib
import os
import struct
import zlib

WIDTH = 1024
HEIGHT = 1024

PAPER = (247, 243, 231)   # warm newsprint
INK = (22, 22, 22)        # near-black ink
RED = (140, 28, 28)       # kicker / accent red
FAINT = (96, 90, 78)      # small-print grey-brown

# ---------------------------------------------------------------------------
# 5x7 bitmap font. Each glyph is seven rows of five bits, most-significant
# bit on the left (bit 4 = leftmost column). Written out by hand for this
# entry; every glyph below is original to this file.
# ---------------------------------------------------------------------------
FONT = {
    "A": (0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    "B": (0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E),
    "C": (0x0F, 0x10, 0x10, 0x10, 0x10, 0x10, 0x0F),
    "D": (0x1E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1E),
    "E": (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F),
    "F": (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10),
    "G": (0x0F, 0x10, 0x10, 0x13, 0x11, 0x11, 0x0E),
    "H": (0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    "I": (0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x1F),
    "J": (0x07, 0x02, 0x02, 0x02, 0x02, 0x12, 0x0C),
    "K": (0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11),
    "L": (0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F),
    "M": (0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11),
    "N": (0x11, 0x19, 0x19, 0x15, 0x13, 0x13, 0x11),
    "O": (0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    "P": (0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10),
    "Q": (0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D),
    "R": (0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11),
    "S": (0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E),
    "T": (0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04),
    "U": (0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    "V": (0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04),
    "W": (0x11, 0x11, 0x11, 0x15, 0x15, 0x1B, 0x11),
    "X": (0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11),
    "Y": (0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04),
    "Z": (0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F),
    "0": (0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E),
    "1": (0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "2": (0x0E, 0x11, 0x01, 0x02, 0x04, 0x08, 0x1F),
    "3": (0x1E, 0x01, 0x01, 0x0E, 0x01, 0x01, 0x1E),
    "4": (0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02),
    "5": (0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E),
    "6": (0x0E, 0x10, 0x10, 0x1E, 0x11, 0x11, 0x0E),
    "7": (0x1F, 0x01, 0x02, 0x02, 0x04, 0x04, 0x04),
    "8": (0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E),
    "9": (0x0E, 0x11, 0x11, 0x0F, 0x01, 0x01, 0x0E),
    "a": (0x00, 0x00, 0x0E, 0x01, 0x0F, 0x11, 0x0F),
    "b": (0x10, 0x10, 0x1E, 0x11, 0x11, 0x11, 0x1E),
    "c": (0x00, 0x00, 0x0E, 0x11, 0x10, 0x11, 0x0E),
    "d": (0x01, 0x01, 0x0F, 0x11, 0x11, 0x11, 0x0F),
    "e": (0x00, 0x00, 0x0E, 0x11, 0x1F, 0x10, 0x0E),
    "f": (0x06, 0x08, 0x1E, 0x08, 0x08, 0x08, 0x08),
    "g": (0x00, 0x00, 0x0F, 0x11, 0x11, 0x0F, 0x01),
    "h": (0x10, 0x10, 0x1E, 0x11, 0x11, 0x11, 0x11),
    "i": (0x04, 0x00, 0x0C, 0x04, 0x04, 0x04, 0x0E),
    "j": (0x02, 0x00, 0x06, 0x02, 0x02, 0x12, 0x0C),
    "k": (0x10, 0x10, 0x12, 0x14, 0x18, 0x14, 0x12),
    "l": (0x0C, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "m": (0x00, 0x00, 0x1A, 0x15, 0x15, 0x15, 0x15),
    "n": (0x00, 0x00, 0x1E, 0x11, 0x11, 0x11, 0x11),
    "o": (0x00, 0x00, 0x0E, 0x11, 0x11, 0x11, 0x0E),
    "p": (0x00, 0x00, 0x1E, 0x11, 0x11, 0x1E, 0x10),
    "q": (0x00, 0x00, 0x0F, 0x11, 0x11, 0x0F, 0x01),
    "r": (0x00, 0x00, 0x16, 0x19, 0x10, 0x10, 0x10),
    "s": (0x00, 0x00, 0x0F, 0x10, 0x0E, 0x01, 0x1E),
    "t": (0x08, 0x08, 0x1E, 0x08, 0x08, 0x09, 0x06),
    "u": (0x00, 0x00, 0x11, 0x11, 0x11, 0x13, 0x0D),
    "v": (0x00, 0x00, 0x11, 0x11, 0x11, 0x0A, 0x04),
    "w": (0x00, 0x00, 0x11, 0x11, 0x15, 0x15, 0x0A),
    "x": (0x00, 0x00, 0x11, 0x11, 0x0A, 0x11, 0x11),
    "y": (0x00, 0x00, 0x11, 0x11, 0x0A, 0x04, 0x04),
    "z": (0x00, 0x00, 0x1F, 0x02, 0x04, 0x08, 0x1F),
    " ": (0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00),
    ".": (0x00, 0x00, 0x00, 0x00, 0x00, 0x0C, 0x0C),
    ",": (0x00, 0x00, 0x00, 0x00, 0x00, 0x0C, 0x08),
    ":": (0x00, 0x0C, 0x0C, 0x00, 0x0C, 0x0C, 0x00),
    ";": (0x00, 0x0C, 0x0C, 0x00, 0x0C, 0x0C, 0x08),
    "!": (0x04, 0x04, 0x04, 0x04, 0x04, 0x00, 0x04),
    "?": (0x0E, 0x11, 0x01, 0x02, 0x04, 0x00, 0x04),
    "-": (0x00, 0x00, 0x00, 0x1F, 0x00, 0x00, 0x00),
    "(": (0x02, 0x04, 0x08, 0x08, 0x08, 0x04, 0x02),
    ")": (0x08, 0x04, 0x02, 0x02, 0x02, 0x04, 0x08),
    "/": (0x01, 0x01, 0x02, 0x04, 0x08, 0x10, 0x10),
    "%": (0x18, 0x18, 0x02, 0x04, 0x08, 0x03, 0x03),
    "$": (0x04, 0x0F, 0x14, 0x0E, 0x05, 0x1E, 0x04),
    "&": (0x0C, 0x12, 0x14, 0x08, 0x15, 0x12, 0x0D),
    "#": (0x0A, 0x0A, 0x1F, 0x0A, 0x1F, 0x0A, 0x0A),
    "+": (0x00, 0x04, 0x04, 0x1F, 0x04, 0x04, 0x00),
    "=": (0x00, 0x00, 0x1F, 0x00, 0x1F, 0x00, 0x00),
    "*": (0x00, 0x04, 0x15, 0x0E, 0x15, 0x04, 0x00),
    '"': (0x0A, 0x0A, 0x0A, 0x00, 0x00, 0x00, 0x00),
    "'": (0x04, 0x04, 0x08, 0x00, 0x00, 0x00, 0x00),
    "_": (0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x1F),
    "[": (0x0E, 0x08, 0x08, 0x08, 0x08, 0x08, 0x0E),
    "]": (0x0E, 0x02, 0x02, 0x02, 0x02, 0x02, 0x0E),
    "<": (0x02, 0x04, 0x08, 0x10, 0x08, 0x04, 0x02),
    ">": (0x08, 0x04, 0x02, 0x01, 0x02, 0x04, 0x08),
}

# Punctuation the stories may carry in curly form, mapped to plain ASCII.
_NORMALISE = {
    "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
    "\u2013": "-", "\u2014": "-", "\u2026": "...", "\u00a0": " ",
}


def normalise(text):
    """Fold curly quotes and dashes to the ASCII the font covers."""
    for src, dst in _NORMALISE.items():
        text = text.replace(src, dst)
    return text


def text_w(text, scale):
    """Pixel width of text at the given scale (no trailing gap)."""
    if not text:
        return 0
    return len(text) * 6 * scale - scale


def wrap(text, scale, max_w):
    """Greedy word wrap; returns a list of lines that fit max_w pixels."""
    words = normalise(text).split(" ")
    lines = []
    cur = ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_w(trial, scale) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------------------
# Drawing on a flat RGB buffer (one bytearray, row-major, 3 bytes per pixel).
# ---------------------------------------------------------------------------

def new_page():
    return bytearray(bytes(PAPER) * (WIDTH * HEIGHT))


def _block(buf, x, y, w, h, colour):
    """Fill an axis-aligned rectangle, clipped to the page."""
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(WIDTH, x + w)
    y1 = min(HEIGHT, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    r, g, b = colour
    row = bytes((r, g, b)) * (x1 - x0)
    for yy in range(y0, y1):
        off = (yy * WIDTH + x0) * 3
        buf[off:off + len(row)] = row


def _hline(buf, x, y, w, colour, thick=1):
    _block(buf, x, y, w, thick, colour)


def _frame(buf, x, y, w, h, colour, thick):
    _block(buf, x, y, w, thick, colour)
    _block(buf, x, y + h - thick, w, thick, colour)
    _block(buf, x, y, thick, h, colour)
    _block(buf, x + w - thick, y, thick, h, colour)


def draw_text(buf, x, y, text, scale, colour):
    """Draw text left-aligned at (x, y); returns the x of its right edge."""
    text = normalise(text)
    cx = x
    for ch in text:
        rows = FONT.get(ch)
        if rows is None:
            raise ValueError("no glyph for character %r" % ch)
        for r, bits in enumerate(rows):
            for c in range(5):
                if bits & (1 << (4 - c)):
                    _block(buf, cx + c * scale, y + r * scale,
                           scale, scale, colour)
        cx += 6 * scale
    return cx


def draw_centred(buf, cx, y, text, scale, colour):
    draw_text(buf, cx - text_w(text, scale) // 2, y, text, scale, colour)


# ---------------------------------------------------------------------------
# PNG encoding: filter 0 on every scanline, zlib level 9, no ancillary
# chunks, so the bytes depend only on the pixels.
# ---------------------------------------------------------------------------

def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def encode_png(buf):
    raw = bytearray()
    for y in range(HEIGHT):
        raw.append(0)
        raw += buf[y * WIDTH * 3:(y + 1) * WIDTH * 3]
    ihdr = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    return png


# ---------------------------------------------------------------------------
# The five stories of Friday 27 November 2026, plus the bottom strip.
# ---------------------------------------------------------------------------

LEAD = {
    "kicker": "HORMUZ / OIL CRISIS",
    "headline": ["IRAN SAYS TANKERS HIT MINES",
                 "IN HORMUZ AS BRENT NEARS $96"],
    "summary": ("Tehran says two tankers, one a supertanker carrying 2m "
                "barrels, hit sea mines near Oman. A Houthi projectile "
                "struck Aramco's Jazan refinery, killing one worker. The "
                "US says it disabled a ship trying to run its Iran "
                "blockade."),
}

STORIES = [
    {
        "kicker": "AVIATION",
        "headline": ["NORSE ATLANTIC GOES BUST",
                     "ALL FLIGHTS CANCELLED"],
        "summary": ("The operating unit filed for bankruptcy, cancelling "
                    "all flights and stranding hundreds over Thanksgiving. "
                    "Soaring jet-fuel costs from the Iran war are blamed."),
    },
    {
        "kicker": "DIPLOMACY",
        "headline": ["TRUMP: I ASKED PUTIN",
                     "TO HALT EUROPE ATTACKS"],
        "summary": ("Trump says he pressed Putin to pull back all "
                    "aggression against Europe at their meeting in China, "
                    "and would welcome him at next month's G20 in Florida."),
    },
    {
        "kicker": "AFRICA",
        "headline": ["UGANDA TO PULL TROOPS",
                     "OUT OF CONGO TOWN"],
        "summary": ("Kampala says its forces will leave Lubero in North "
                    "Kivu within a fortnight, even as its army helps Congo "
                    "fight Islamist militants."),
    },
    {
        "kicker": "ISRAEL",
        "headline": ["EISENKOT SEALS DEAL",
                     "TO FORM GOVERNMENT"],
        "summary": ("Eisenkot's centrist party struck a deal with Yair "
                    "Golan's left-wing Democrats as he tries to form "
                    "Israel's next government."),
    },
]

STRIP = [
    "KENYA: Cult leader Paul Mackenzie convicted over 123 deaths",
    "NEW ZEALAND: Ruling coalition falls one seat short of a majority",
    "TAIWAN: Local elections take place on Saturday",
]


# ---------------------------------------------------------------------------
# Page layout. Content lives inside x 34..990; the strip band sits at the
# bottom. Returns a dict of measured positions for the build log.
# ---------------------------------------------------------------------------

def draw_page():
    buf = new_page()
    metrics = {}

    _frame(buf, 12, 12, 1000, 1000, INK, 3)
    _frame(buf, 20, 20, 984, 984, INK, 1)

    # Masthead.
    draw_centred(buf, WIDTH // 2, 40, "WORLD NEWS", 8, INK)
    draw_text(buf, 34, 64, "EST. 2026", 2, FAINT)
    right = "NO. 331"
    draw_text(buf, 990 - text_w(right, 2), 64, right, 2, FAINT)
    _hline(buf, 34, 108, 956, INK, 2)

    # Dateline.
    draw_centred(buf, WIDTH // 2, 120, "FRIDAY 27 NOVEMBER 2026", 3, INK)
    _hline(buf, 34, 150, 956, INK, 1)

    # Lead story, full width.
    y = 164
    draw_text(buf, 34, y, LEAD["kicker"], 2, RED)
    y = 184
    for line in LEAD["headline"]:
        draw_text(buf, 34, y, line, 4, INK)
        y += 32
    y = 254
    lead_lines = wrap(LEAD["summary"], 3, 956)
    for line in lead_lines:
        draw_text(buf, 34, y, line, 3, INK)
        y += 24
    metrics["lead_lines"] = len(lead_lines)
    _hline(buf, 34, 398, 956, INK, 2)

    # Two rows of two stories each.
    col_x = (34, 524)
    col_w = 466
    row_y = 412
    for row in range(2):
        row_top = row_y
        row_bottom = row_top
        for col in range(2):
            story = STORIES[row * 2 + col]
            x = col_x[col]
            yy = row_top
            draw_text(buf, x, yy, story["kicker"], 2, RED)
            yy += 22
            for line in story["headline"]:
                draw_text(buf, x, yy, line, 3, INK)
                yy += 25
            yy += 8
            lines = wrap(story["summary"], 3, col_w)
            for line in lines:
                draw_text(buf, x, yy, line, 3, INK)
                yy += 23
            metrics["story_%d_lines" % (row * 2 + col + 2)] = len(lines)
            row_bottom = max(row_bottom, yy)
        # Thin vertical divider between the two columns.
        _block(buf, 511, row_top, 1, row_bottom - row_top, INK)
        row_y = row_bottom + 12
        if row == 0:
            _hline(buf, 34, row_y, 956, INK, 1)
            row_y += 12
    metrics["rows_end"] = row_y

    # Bottom strip: dark band with three short items.
    strip_top = 920
    _hline(buf, 34, strip_top - 4, 956, RED, 2)
    _block(buf, 34, strip_top, 956, 84, INK)
    sy = strip_top + 11
    for item in STRIP:
        _block(buf, 48, sy + 3, 8, 8, RED)
        draw_text(buf, 66, sy, item, 2, PAPER)
        sy += 20
    metrics["strip_end"] = strip_top + 84
    return buf, metrics


def main():
    buf, metrics = draw_page()
    data = encode_png(buf)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(data)
    digest = hashlib.sha256(data).hexdigest()
    print("wrote %s (%d bytes) sha256=%s" % (path, len(data), digest))
    print("layout: %s" % (metrics,))


if __name__ == "__main__":
    main()
