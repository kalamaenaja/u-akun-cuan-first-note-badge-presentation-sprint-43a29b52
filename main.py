#!/usr/bin/env python3
"""FIRST NOTE — Badge Presentation Sprint (rewritten renderer).

Renders the entrant's Detail Passport card as a single 1024x1024 PNG:
a gold FIRST NOTE stamp, the name, the Prelude Pass number and the
personal eight-note melody, framed like a profile page section.

The program is fully deterministic (no network, no clock, no random
numbers) and writes /output/entry.png, or $MAKEFUN_OUTPUT_DIR/entry.png
when that variable is set.

Structure: a palette + font registry up top, small geometry helpers in
the middle, and a PassportCard class that paints the card one section
at a time — frame, header, profile row, seal, melody staff, footer —
in that fixed order.
"""

import math
import os

from PIL import Image, ImageDraw, ImageFont

SIDE = 1024

PALETTE = {
    "navy": (12, 27, 46),
    "panel": (18, 38, 63),
    "panel_line": (38, 66, 100),
    "gold": (212, 175, 55),
    "gold_bright": (232, 199, 102),
    "gold_dim": (160, 128, 54),
    "white": (245, 241, 230),
    "muted": (143, 163, 184),
    "ink": (10, 20, 34),
}

FONT_FILES = {
    "bold": "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "regular": "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "serif": "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
}

MELODY = (("C", 0), ("E", 2), ("G", 4), ("A", 5),
          ("G", 4), ("E", 2), ("D", 1), ("C", 0))

_font_cache = {}


def load_font(kind, size):
    """Cached truetype lookup; falls back to Pillow's default bitmap font."""
    key = (kind, size)
    if key not in _font_cache:
        try:
            _font_cache[key] = ImageFont.truetype(FONT_FILES[kind], size)
        except Exception:
            _font_cache[key] = ImageFont.load_default()
    return _font_cache[key]


def measure(draw, text, fnt):
    """Width/height of text as Pillow's textbbox reports it."""
    box = draw.textbbox((0, 0), text, font=fnt)
    return box[2] - box[0], box[3] - box[1]


def polar(cx, cy, radius, angle_deg):
    """Point on a circle at the given angle (degrees, 0 = east)."""
    ang = math.radians(angle_deg)
    return cx + radius * math.cos(ang), cy + radius * math.sin(ang)


def draw_spaced_text(draw, cx, y, text, fnt, fill, spacing=6):
    """Text centred on cx with fixed extra space between letters."""
    widths = [measure(draw, ch, fnt)[0] for ch in text]
    total = sum(widths) + spacing * (len(text) - 1)
    x = cx - total / 2
    for ch, w in zip(text, widths):
        draw.text((x, y), ch, font=fnt, fill=fill)
        x += w + spacing
    return total


def draw_circular_text(layer, cx, cy, radius, text, fnt, fill):
    """Characters along one full circle, each rotated tangentially."""
    count = len(text)
    step = 360.0 / count
    angles = [-90 + k * step for k in range(count)]
    for ch, deg in zip(text, angles):
        x, y = polar(cx, cy, radius, deg)
        tile = Image.new("RGBA", (120, 120), (0, 0, 0, 0))
        td = ImageDraw.Draw(tile)
        w, h = measure(td, ch, fnt)
        td.text(((120 - w) / 2, (120 - h) / 2), ch, font=fnt, fill=fill)
        tile = tile.rotate(-(deg + 90), resample=Image.BICUBIC,
                           center=(60, 60))
        layer.alpha_composite(tile, (int(x - 60), int(y - 60)))


class PassportCard:
    """Paints the Detail Passport card onto an RGBA canvas."""

    def __init__(self):
        img = Image.new("RGB", (SIDE, SIDE), PALETTE["navy"])
        self.base = img.convert("RGBA")
        self.draw = ImageDraw.Draw(self.base)

    def frame(self):
        d = self.draw
        d.rectangle([26, 26, SIDE - 26, SIDE - 26],
                    outline=PALETTE["gold"], width=4)
        d.rectangle([38, 38, SIDE - 38, SIDE - 38],
                    outline=PALETTE["gold_dim"], width=1)

    def header(self):
        d = self.draw
        draw_spaced_text(d, SIDE / 2, 62, "SYMPHONY  ·  PRELUDE",
                         load_font("bold", 26), PALETTE["gold"], spacing=8)
        title_font = load_font("serif", 58)
        tw, _ = measure(d, "DETAIL PASSPORT", title_font)
        d.text(((SIDE - tw) / 2, 100), "DETAIL PASSPORT",
               font=title_font, fill=PALETTE["white"])
        d.line([90, 178, SIDE - 90, 178], fill=PALETTE["gold_dim"], width=2)

    def profile(self):
        d = self.draw
        ax, ay, ar = 150, 246, 52
        d.ellipse([ax - ar, ay - ar, ax + ar, ay + ar],
                  fill=PALETTE["panel"], outline=PALETTE["gold"], width=4)
        initial_font = load_font("serif", 62)
        iw, ih = measure(d, "K", initial_font)
        d.text((ax - iw / 2, ay - ih / 2 - 6), "K",
               font=initial_font, fill=PALETTE["gold_bright"])
        label_font = load_font("bold", 20)
        d.text((228, 202), "NAME", font=label_font, fill=PALETTE["gold"])
        d.text((228, 226), "kalamaenaja", font=load_font("bold", 58),
               fill=PALETTE["white"])
        d.text((228, 292), "PASS", font=label_font, fill=PALETTE["gold"])
        d.text((228, 314), "Prelude Pass  № 042",
               font=load_font("bold", 34), fill=PALETTE["gold_bright"])

    def seal(self):
        """The FIRST NOTE stamp, painted on its own layer, tilted -8°."""
        layer = Image.new("RGBA", (440, 440), (0, 0, 0, 0))
        sd = ImageDraw.Draw(layer)
        cx = cy = 220
        r = 200
        sd.ellipse([cx - r, cy - r, cx + r, cy + r],
                   outline=PALETTE["gold"], width=7)
        sd.ellipse([cx - r + 16, cy - r + 16, cx + r - 16, cy + r - 16],
                   outline=PALETTE["gold_dim"], width=2)
        draw_circular_text(layer, cx, cy, r - 34,
                           "★ FIRST NOTE ★ SOUNDCHECK ★",
                           load_font("bold", 26), PALETTE["gold_bright"])
        note_font = load_font("bold", 150)
        nw, _ = measure(sd, "♪", note_font)
        sd.text((cx - nw / 2, cy - 118), "♪", font=note_font,
                fill=PALETTE["gold"])
        word_font = load_font("serif", 40)
        ww, _ = measure(sd, "FIRST NOTE", word_font)
        sd.text((cx - ww / 2, cy + 28), "FIRST NOTE", font=word_font,
                fill=PALETTE["gold_bright"])
        draw_spaced_text(sd, cx, cy + 96, "PRELUDE",
                         load_font("bold", 24), PALETTE["muted"], spacing=10)
        layer = layer.rotate(-8, resample=Image.BICUBIC, expand=False)
        self.base.alpha_composite(layer, (292, 340))

    def melody(self):
        d = self.draw
        d.text((90, 796), "MELODY", font=load_font("bold", 20),
               fill=PALETTE["gold"])
        d.text((190, 792), "My 8-note melody", font=load_font("bold", 26),
               fill=PALETTE["white"])
        x0, x1, y_top = 90, SIDE - 90, 836
        gap = 13
        for i in range(5):
            y = y_top + i * gap
            d.line([x0, y, x1, y], fill=PALETTE["muted"], width=2)
        slot = (x1 - x0) / len(MELODY)
        positions = []
        for i, (name, step) in enumerate(MELODY):
            nx = x0 + slot * i + slot / 2
            ny = y_top + 4 * gap - step * (gap / 2)
            positions.append((nx, ny))
        name_font = load_font("bold", 22)
        for i, ((name, _step), (nx, ny)) in enumerate(
                zip(MELODY, positions)):
            d.ellipse([nx - 11, ny - 8, nx + 11, ny + 8],
                      fill=PALETTE["gold_bright"])
            d.line([nx + 10, ny - 4, nx + 10, ny - 58],
                   fill=PALETTE["gold_bright"], width=4)
            if i % 2 == 0 and i + 1 < len(MELODY):
                nx2, ny2 = positions[i + 1]
                d.line([nx + 10, ny - 58, nx2 + 10, ny2 - 58],
                       fill=PALETTE["gold_bright"], width=7)
            nw, _ = measure(d, name, name_font)
            d.text((nx - nw / 2, y_top + 4 * gap + 18), name,
                   font=name_font, fill=PALETTE["white"])

    def footer(self):
        d = self.draw
        d.line([90, 946, SIDE - 90, 946], fill=PALETTE["gold_dim"], width=2)
        draw_spaced_text(d, SIDE / 2, 962, "FIRST NOTE  ·  DETAIL PASSPORT",
                         load_font("bold", 22), PALETTE["muted"], spacing=5)

    def render(self):
        self.frame()
        self.header()
        self.profile()
        self.seal()
        self.melody()
        self.footer()
        return self.base.convert("RGB")


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    img = PassportCard().render()
    img.save(path, format="PNG", optimize=True)
    size = os.path.getsize(path)
    print(f"wrote {path} {img.size[0]}x{img.size[1]} {size} bytes")
    assert img.size[0] <= 1024 and img.size[1] <= 1024
    assert size <= 1048576, "entry.png exceeds the 1 MiB gate"


if __name__ == "__main__":
    main()
