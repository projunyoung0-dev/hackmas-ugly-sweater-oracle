#!/usr/bin/env python3
"""The Ugly Sweater Oracle — procedural knit-sweater SVG generator.

Pure Python standard library. No model, no network: given a recipient, a
message, a tackiness level and a few GitHub numbers, it knits a one-of-a-kind,
gloriously hideous Christmas sweater out of pixel stitches.
"""
from __future__ import annotations

import hashlib
import random

# ----------------------------------------------------------------------------
# 5x7 pixel font (A-Z, 0-9, a little punctuation)
# ----------------------------------------------------------------------------
FONT = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".####"),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".##..", ".##..", "..#.."),
    "&": (".###.", "#...#", "#...#", ".##..", "#.#.#", "#..#.", ".##.#"),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    "'": ("..#..", "..#..", ".....", ".....", ".....", ".....", "....."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    "/": ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
}

# 5x5 fair-isle motifs
MOTIFS = {
    "SNOWFLAKE": ("..#..", "#.#.#", ".###.", "#.#.#", "..#.."),
    "TREE": ("..#..", ".###.", ".###.", "#####", "..#.."),
    "REINDEER": ("#...#", "#####", ".###.", "#####", "#...#"),
    "STAR": ("..#..", ".###.", "#####", ".###.", "..#.."),
    "HEART": ("#.#.#", "#####", "#####", ".###.", "..#.."),
    "DIAMOND": ("..#..", ".#.#.", "#...#", ".#.#.", "..#.."),
    "HOLLY": (".#.#.", "#####", "..#..", "#####", ".#.#."),
    "CANDY": ("#..#.", "..#.#", "#..#.", "..#.#", "#..#."),
    "SANTA": ("..#..", "#####", "#.#.#", "#####", "..#.."),
}
MOTIF_NAMES = list(MOTIFS.keys())

LEVELS = {
    1: {"label": "MILD", "emoji": "🌶", "palettes": [["#b3001b", "#1e6b3a", "#fff4d6", "#d4a017", "#ffffff"]]},
    2: {"label": "TACKY", "emoji": "🎄🎄", "palettes": [["#e01e37", "#0f8b3c", "#fff1c1", "#f6c700", "#1e88e5", "#ffffff"]]},
    3: {"label": "CRIMINALLY TACKY", "emoji": "🎄🎄🎄",
        "palettes": [["#ff1f4b", "#00b34a", "#fff200", "#00e5ff", "#ff00e5", "#ffffff", "#ff7a00"]]},
    4: {"label": "EGGNOG MODE", "emoji": "☠️", "palettes": [["#ff0080", "#ff8c00", "#ffe600", "#00d084", "#00a2ff", "#8b00ff", "#ff004c", "#ffffff"]]},
}

# ----------------------------------------------------------------------------
# grid geometry
# ----------------------------------------------------------------------------
CELL_W = 11
CELL_H = 12
COLS = 44              # body columns 0..43
LEFT_SLEEVE = 12       # columns -12..-1
RIGHT_SLEEVE = 12      # columns 44..55
TOTAL_COLS = LEFT_SLEEVE + COLS + RIGHT_SLEEVE  # 68
ROWS = 44              # rows 0..43
X0 = 26
Y0 = 80
SLEEVE_ROW_START = 3
SLEEVE_ROW_END = 16    # exclusive

CHEST_ROWS = (12, 20, 28)   # start row of each of the 3 chest text lines (7 rows each)


def _hex_to_rgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _lum(h: str) -> float:
    r, g, b = _hex_to_rgb(h)
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255.0


def _normalize_text(s: str) -> str:
    s = (s or "").upper()
    out = []
    for ch in s:
        if ch in FONT:
            out.append(ch)
        elif ch in "\n\t":
            out.append(" ")
        else:
            out.append("?")
    return "".join(out)


def _wrap_words(text: str, width: int, max_lines: int = 3):
    """Greedy word wrap into lines of `width` pixel-font characters."""
    words = text.split()
    lines, cur = [], ""
    for w in words:
        if len(w) <= width:
            if not cur:
                cur = w
            elif len(cur) + 1 + len(w) <= width:
                cur += " " + w
            else:
                lines.append(cur)
                cur = w
        else:
            if cur:
                lines.append(cur)
                cur = ""
            n = (len(w) + width - 1) // width
            chunk = (len(w) + n - 1) // n
            for i in range(0, len(w), chunk):
                lines.append(w[i:i + chunk])
    if cur:
        lines.append(cur)
    overflow = len(lines) > max_lines
    lines = lines[:max_lines]
    if overflow:
        last = lines[-1]
        lines[-1] = last[:width - 1] + "."
    while len(lines) < max_lines:
        lines.append("")
    return [l.center(width) for l in lines]


def _fit_single(text: str, width: int) -> str:
    t = text.strip()
    if len(t) > width:
        t = t[:width - 1] + "."
    return t.center(width)


class Knitter:
    """Knits one sweater as an SVG string."""

    def __init__(self, recipient: str, message: str, level: int, seed_hex: str,
                 github: dict | None = None):
        github = github or {}
        self.recipient = (recipient or "SANTA").strip()
        self.message = (message or "HO HO HO").strip()
        self.level = max(1, min(4, int(level or 2)))
        self.seed = seed_hex
        self.rng = random.Random(int(seed_hex, 16))
        self.github = github

        palettes = LEVELS[self.level]["palettes"]
        self.palette = list(self.rng.choice(palettes))
        if self.level == 4:
            self.palette += ["#%06x" % self.rng.randrange(0x333333, 0xFFFFFF)]
        self.rng.shuffle(self.palette)

        dark = sorted([c for c in self.palette if _lum(c) < 0.5], key=_lum)
        bright = sorted([c for c in self.palette if _lum(c) >= 0.55], key=lambda c: -_lum(c))
        self.dark = dark or ["#5b0f1a"]
        self.bright = bright or ["#fff4d6", "#ffe600"]

        pool = list(MOTIF_NAMES)
        self.rng.shuffle(pool)
        self.band1_motif = pool[0]   # sleeve shoulder patch
        self.band2_motif = pool[1]   # lower motif band
        self.motifs_used = [self.band1_motif, self.band2_motif]

        self.name_text = _fit_single(_normalize_text(self.recipient), 7)
        self.chest_lines = _wrap_words(_normalize_text(self.message), 7, 3)

        self.grid: dict[tuple[int, int], str] = {}
        self._stitch_count = 0

    # -- grid helpers ---------------------------------------------------------
    def put(self, r: int, c: int, color: str):
        self.grid[(r, c)] = color
        self._stitch_count += 1

    def text_cells(self, text: str, row: int, col0: int, color: str):
        for i, ch in enumerate(text):
            glyph = FONT.get(ch, FONT["?"])
            for dy, bits in enumerate(glyph):
                for dx, bit in enumerate(bits):
                    if bit == "#":
                        self.put(row + dy, col0 + i * 6 + dx, color)

    # -- pattern painting -----------------------------------------------------
    def paint(self):
        pal = self.palette
        dark, bright = self.dark, self.bright
        div_col = pal[3 % len(pal)]

        # 1. collar rib (rows 0-1)
        for r in (0, 1):
            for c in range(COLS):
                self.put(r, c, bright[0] if (c % 4 < 2) else pal[0])

        # 2. name band rows 2-8
        for r in range(2, 9):
            for c in range(COLS):
                self.put(r, c, dark[0])
        self.text_cells(self.name_text, 2, 1, bright[0])
        for r in (3, 5, 7):
            for c in (0, 43):
                self.put(r, c, bright[-1])

        # 3. row 9 divider
        for c in range(44):
            self.put(9, c, div_col)

        # 4. zigzag band rows 10-11
        for r in (10, 11):
            for c in range(COLS):
                self.put(r, c, bright[0] if ((c + r) % 4 < 2) else pal[0])

        # 5. chest text block rows 12-34 (3 lines + dividers)
        chest_bg = dark[min(1, len(dark) - 1)]
        for r in range(12, 35):
            for c in range(COLS):
                self.put(r, c, div_col if r in (19, 27) else chest_bg)
        for i, r0 in enumerate(CHEST_ROWS):
            self.text_cells(self.chest_lines[i], r0, 1, bright[0])

        # 6. row 35 divider, rows 36-37 zigzag
        for c in range(COLS):
            self.put(35, c, div_col)
        for r in (36, 37):
            for c in range(COLS):
                self.put(r, c, bright[0] if ((c + r) % 4 < 2) else pal[1 % len(pal)])

        # 7. lower motif band rows 38-42
        self._paint_motif_band(self.band2_motif, 38, 0, COLS, dark[0], bright[0], bright[-1])

        # 8. hem row 43 rib
        for c in range(COLS):
            self.put(43, c, bright[0] if (c % 4 < 2) else pal[1 % len(pal)])

        # 9. sleeves rows 3..15, cols -12..-1 and 44..55
        for side in (-1, 1):
            cols = range(-LEFT_SLEEVE, 0) if side < 0 else range(COLS, COLS + RIGHT_SLEEVE)
            for r in range(SLEEVE_ROW_START, SLEEVE_ROW_END):
                for i, c in enumerate(cols):
                    is_cuff = (side < 0 and c <= -LEFT_SLEEVE + 1) or (side > 0 and c >= COLS + RIGHT_SLEEVE - 2)
                    if is_cuff:
                        col = bright[0] if ((r + c) % 2 == 0) else pal[0]
                    elif r in (SLEEVE_ROW_START, SLEEVE_ROW_END - 1):
                        col = pal[0]
                    elif r in (8, 9, 10):
                        col = pal[2 % len(pal)] if (i % 4 < 2) else pal[1 % len(pal)]
                    else:
                        col = pal[0] if (i % 4 < 2) else bright[0]
                    self.put(r, c, col)

        # 10. motif patch on each shoulder
        for side in (-1, 1):
            cbase = -LEFT_SLEEVE + 3 if side < 0 else COLS + 2
            self._paint_motif(self.band1_motif, 5, cbase, dark[0], bright[-1])

    def _paint_motif(self, motif_name: str, r0: int, c0: int, bg: str, fg: str):
        m = MOTIFS[motif_name]
        for dy, bits in enumerate(m):
            for dx, bit in enumerate(bits):
                if bit == "#":
                    self.put(r0 + dy, c0 + dx, fg)

    def _paint_motif_band(self, motif_name: str, r0: int, c0: int, width: int, bg: str, fg: str, alt_fg: str):
        for r in range(r0, r0 + 5):
            for c in range(c0, c0 + width):
                self.put(r, c, bg)
        n = 0
        c = c0 + 2
        while c + 5 <= c0 + width:
            self._paint_motif(motif_name, r0, c, bg, fg if n % 2 == 0 else alt_fg)
            c += 6
            n += 1

    # -- SVG output -----------------------------------------------------------
    def svg(self) -> str:
        p = []
        p.append(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 750" width="100%" '
            f'role="img" aria-label="A gloriously ugly knitted Christmas sweater for {self.recipient}">'
        )
        p.append(
            "<defs>"
            '<path id="vk" d="M0.6 1 L5.2 6 L5.2 11 L0.6 6 Z M10.4 1 L5.8 6 L5.8 11 L10.4 6 Z"/>'
            '<filter id="sparkleGlow" x="-50%" y="-50%" width="200%" height="200%">'
            '<feGaussianBlur stdDeviation="2.2" result="b"/><feMerge><feMergeNode in="b"/>'
            '<feMergeNode in="SourceGraphic"/></feMerge></filter>'
            '<radialGradient id="bgGlow"><stop offset="0%" stop-color="#ffe600"/>'
            '<stop offset="100%" stop-color="#000000" stop-opacity="0"/></radialGradient>'
            "</defs>"
        )

        def cx(c):
            return X0 + (c + LEFT_SLEEVE) * CELL_W

        def cy(r):
            return Y0 + r * CELL_H

        body_x = cx(0)
        body_w = COLS * CELL_W
        body_y = cy(0)
        body_h = ROWS * CELL_H
        ls_x = cx(-LEFT_SLEEVE)
        ls_w = LEFT_SLEEVE * CELL_W
        rs_x = cx(COLS)
        rs_w = RIGHT_SLEEVE * CELL_W
        sy = cy(SLEEVE_ROW_START)
        sh = (SLEEVE_ROW_END - SLEEVE_ROW_START) * CELL_H

        # backdrop glow
        p.append('<ellipse cx="400" cy="330" rx="390" ry="320" fill="url(#bgGlow)" opacity="0.4"/>')

        # outline / silhouette
        p.append(f'<rect x="{body_x-4}" y="{body_y-4}" width="{body_w+8}" height="{body_h+8}" rx="16" fill="#1d120c"/>')
        p.append(f'<rect x="{ls_x-4}" y="{sy-4}" width="{ls_w+8}" height="{sh+8}" rx="14" fill="#1d120c"/>')
        p.append(f'<rect x="{rs_x-4}" y="{sy-4}" width="{rs_w+8}" height="{sh+8}" rx="14" fill="#1d120c"/>')

        # band background rectangles for the body
        bands = [
            (0, 2, self.palette[0]),
            (2, 9, self.dark[0]),
            (9, 12, self.bright[0]),
            (12, 19, self.dark[min(1, len(self.dark) - 1)]),
            (19, 20, self.palette[3 % len(self.palette)]),
            (20, 27, self.dark[min(1, len(self.dark) - 1)]),
            (27, 28, self.palette[3 % len(self.palette)]),
            (28, 35, self.dark[min(1, len(self.dark) - 1)]),
            (35, 38, self.bright[0]),
            (38, 43, self.dark[0]),
            (43, 44, self.bright[0]),
        ]
        for r0, r1, col in bands:
            p.append(f'<rect x="{body_x}" y="{cy(r0)}" width="{body_w}" height="{cy(r1)-cy(r0)}" fill="{col}"/>')
        p.append(f'<rect x="{ls_x}" y="{sy}" width="{ls_w}" height="{sh}" fill="{self.palette[0]}"/>')
        p.append(f'<rect x="{rs_x}" y="{sy}" width="{rs_w}" height="{sh}" fill="{self.palette[0]}"/>')

        # stitches, grouped by colour
        by_color: dict[str, list[str]] = {}
        for (r, c), col in self.grid.items():
            by_color.setdefault(col, []).append(f'<use href="#vk" x="{cx(c)}" y="{cy(r)}"/>')
        for col, uses in by_color.items():
            p.append(f'<g fill="{col}">' + "".join(uses) + "</g>")

        # jingle bells at the cuff tips
        for bx in (ls_x + 6, rs_x + rs_w - 6):
            by = sy + sh // 2
            p.append(f'<rect x="{bx-3}" y="{by-17}" width="6" height="8" fill="#c1121f"/>')
            p.append(f'<circle cx="{bx}" cy="{by}" r="11" fill="#f6c700" stroke="#7a4a00" stroke-width="3"/>')
            p.append(f'<circle cx="{bx}" cy="{by+3}" r="3.5" fill="#7a4a00"/>')

        # sparkles
        sr = random.Random(int(self.seed, 16) ^ 0x5EED)
        colors = ["#fff200", "#ff5fa2", "#00e5ff", "#ffffff", "#ff8c00"]
        for _ in range(28):
            sx = sr.randrange(20, 780)
            sy_ = sr.randrange(14, 520)
            if body_x - 12 < sx < body_x + body_w + 12 and body_y - 12 < sy_ < body_y + body_h + 12:
                continue
            s = sr.choice([5, 6, 7, 9])
            col = sr.choice(colors)
            p.append(
                f'<path d="M{sx} {sy_-s} L{sx+1.6} {sy_-1.6} L{sx+s} {sy_} L{sx+1.6} {sy_+1.6} '
                f'L{sx} {sy_+s} L{sx-1.6} {sy_+1.6} L{sx-s} {sy_} L{sx-1.6} {sy_-1.6} Z" '
                f'fill="{col}" filter="url(#sparkleGlow)"/>'
            )

        # gift tag
        repos = self.github.get("public_repos", "?")
        followers = self.github.get("followers", "?")
        stars = self.github.get("total_stars", "?")
        login = self.github.get("login", "projunyoung0-dev")
        tag_y = 630
        p.append(f'<g transform="translate(26 {tag_y}) rotate(-2.2)">')
        p.append('<path d="M340 14 Q404 64 466 6" stroke="#f5d76e" stroke-width="3" fill="none"/>')
        p.append('<rect x="0" y="0" width="400" height="116" rx="10" fill="#fff8e1" stroke="#7a1f1f" stroke-width="4"/>')
        p.append('<circle cx="16" cy="16" r="5" fill="#7a1f1f"/>')
        p.append('<text x="30" y="25" font-family="Courier New, monospace" font-size="13" font-weight="bold" fill="#7a1f1f">HAND-KNIT BY THE UGLY SWEATER ORACLE</text>')
        p.append('<text x="14" y="48" font-family="Courier New, monospace" font-size="14" font-weight="bold" fill="#0b5d2a">FOR '
                 + _xml_escape(self.recipient.upper())
                 + f' · KNIT #{self.seed[:6].upper()} · LEVEL {self.level}/4</text>')
        p.append('<text x="14" y="68" font-family="Courier New, monospace" font-size="13" font-weight="bold" fill="#8a1c1c">'
                 + _xml_escape(LEVELS[self.level]["label"])
                 + ' · GITHUB @' + _xml_escape(login) + "</text>")
        p.append(f'<text x="14" y="87" font-family="Courier New, monospace" font-size="13" fill="#1a1a1a">REPOS {repos} · FOLLOWERS {followers} · STARS {stars}</text>')
        p.append('<text x="14" y="105" font-family="Courier New, monospace" font-size="12" fill="#8a1c1c">READ THROUGH A SPRITES CONNECTOR (KEY STAYS OFF THE SPRITE)</text>')
        p.append("</g>")

        # tacky "HACK-MAS 2026" stamp bottom-right
        p.append('<g transform="translate(630 668) rotate(-7)">')
        p.append('<rect x="-2" y="-22" width="140" height="54" rx="8" fill="none" stroke="#ff3b6b" stroke-width="4" stroke-dasharray="6 3"/>')
        p.append('<text x="6" y="2" font-family="Impact, Arial Black, sans-serif" font-size="22" fill="#ff3b6b">HACK-MAS</text>')
        p.append('<text x="6" y="23" font-family="Impact, Arial Black, sans-serif" font-size="20" fill="#ff3b6b">2026 ★ UGLY</text>')
        p.append("</g>")

        p.append("</svg>")
        return "".join(p)

    def stats(self) -> dict:
        return {
            "stitches": self._stitch_count,
            "motifs": self.motifs_used,
            "level": self.level,
            "level_label": LEVELS[self.level]["label"],
            "palette": self.palette,
            "name_text": self.name_text.strip(),
            "chest_lines": [l.strip() for l in self.chest_lines],
        }


def _xml_escape(s: str) -> str:
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&apos;"))


def knit(recipient: str, message: str, level: int, github: dict | None = None) -> dict:
    """Deterministically knit a sweater. Returns dict with svg, seed, stats."""
    recipient = (recipient or "SANTA").strip()[:24]
    message = (message or "HO HO HO").strip()[:120]
    level = max(1, min(4, int(level or 2)))
    digest = hashlib.sha256(f"{recipient}|{message}|{level}".encode("utf-8")).hexdigest()
    knitter = Knitter(recipient, message, level, digest, github)
    knitter.paint()
    svg = knitter.svg()
    return {
        "seed": digest[:12].upper(),
        "knit_id": digest[:8].upper(),
        "svg": svg,
        "stats": knitter.stats(),
        "recipient": recipient,
        "message": message,
        "level": level,
        "level_label": LEVELS[level]["label"],
    }


if __name__ == "__main__":
    import sys
    rec = sys.argv[1] if len(sys.argv) > 1 else "SANTA"
    msg = sys.argv[2] if len(sys.argv) > 2 else "LOOSE SOCKS FROM MY BROTHER"
    lvl = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    out = sys.argv[4] if len(sys.argv) > 4 else "sample.svg"
    r = knit(rec, msg, lvl, {"login": "projunyoung0-dev", "public_repos": 6, "followers": 0})
    with open(out, "w", encoding="utf-8") as f:
        f.write(r["svg"])
    print(out, len(r["svg"]), "bytes | knit", r["knit_id"], "| stitches", r["stats"]["stitches"],
          "| motifs", r["stats"]["motifs"], "| chest", r["stats"]["chest_lines"])
