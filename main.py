#!/usr/bin/env python3
"""FIRST NOTE — Badge Presentation Sprint.

Renders the entrant's Detail Passport card as one image:
the FIRST NOTE stamp, the name, the Prelude Pass number and the
personal 8-note melody, framed like a profile page section.

The program writes a single 1024x1024 PNG to /output/entry.png
(or $MAKEFUN_OUTPUT_DIR/entry.png when that is set). It is fully
deterministic: no network, no clock, no randomness.
"""

import math
import os

from PIL import Image, ImageDraw, ImageFont

W = H = 1024

NAVY = (12, 27, 46)
PANEL = (18, 38, 63)
PANEL_LINE = (38, 66, 100)
GOLD = (212, 175, 55)
GOLD_BRIGHT = (232, 199, 102)
GOLD_DIM = (160, 128, 54)
WHITE = (245, 241, 230)
MUTED = (143, 163, 184)
INK = (10, 20, 34)

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"


def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


def text_size(draw, text, fnt):
    box = draw.textbbox((0, 0), text, font=fnt)
    return box[2] - box[0], box[3] - box[1]


def draw_spaced(draw, cx, y, text, fnt, fill, spacing=6):
    """Draw text centered on cx with letter spacing."""
    widths = []
    total = 0
    for ch in text:
        w, _ = text_size(draw, ch, fnt)
        widths.append(w)
        total += w
    total += spacing * (len(text) - 1)
    x = cx - total / 2
    for ch, w in zip(text, widths):
        draw.text((x, y), ch, font=fnt, fill=fill)
        x += w + spacing
    return total


def draw_ring_text(base, cx, cy, radius, text, fnt, fill, start_deg=-90,
                   clockwise=True):
    """Draw characters along a circle, each rotated tangentially."""
    n = len(text)
    step = 360.0 / n  # exactly one revolution, no overlap
    for i, ch in enumerate(text):
        ang = math.radians(start_deg + (i * step if clockwise else -i * step))
        x = cx + radius * math.cos(ang)
        y = cy + radius * math.sin(ang)
        tmp = Image.new("RGBA", (120, 120), (0, 0, 0, 0))
        td = ImageDraw.Draw(tmp)
        w, h = text_size(td, ch, fnt)
        td.text(((120 - w) / 2, (120 - h) / 2), ch, font=fnt, fill=fill)
        deg = math.degrees(ang) + 90
        tmp = tmp.rotate(-deg if clockwise else deg, resample=Image.BICUBIC,
                         center=(60, 60))
        base.alpha_composite(tmp, (int(x - 60), int(y - 60)))


def draw_seal(draw, base, cx, cy, r):
    """The FIRST NOTE stamp: double gold ring, ring text, big note."""
    # Outer double ring.
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=GOLD, width=7)
    draw.ellipse([cx - r + 16, cy - r + 16, cx + r - 16, cy + r - 16],
                 outline=GOLD_DIM, width=2)
    # Ring text: one clean revolution, clear of the center words.
    f_ring = font(FONT_BOLD, 26)
    draw_ring_text(base, cx, cy, r - 34, "★ FIRST NOTE ★ SOUNDCHECK ★",
                   f_ring, GOLD_BRIGHT)
    # Center: big eighth-note glyph, then the words.
    f_note = font(FONT_BOLD, 150)
    nw, nh = text_size(draw, "♪", f_note)
    draw.text((cx - nw / 2, cy - 118), "♪", font=f_note, fill=GOLD)
    f_word = font(FONT_SERIF, 40)
    ww, _ = text_size(draw, "FIRST NOTE", f_word)
    draw.text((cx - ww / 2, cy + 28), "FIRST NOTE", font=f_word,
              fill=GOLD_BRIGHT)
    f_sub = font(FONT_BOLD, 24)
    sw, _ = text_size(draw, "PRELUDE", f_sub)
    draw_spaced(draw, cx, cy + 96, "PRELUDE", f_sub, MUTED, spacing=10)


def draw_staff(draw, x0, x1, y_top, step_h, notes):
    """Five-line staff with eight notes; notes are (name, step) pairs."""
    line_gap = 13
    for i in range(5):
        y = y_top + i * line_gap
        draw.line([x0, y, x1, y], fill=MUTED, width=2)
    n = len(notes)
    slot = (x1 - x0) / n
    f_name = font(FONT_BOLD, 22)
    for i, (name, step) in enumerate(notes):
        nx = x0 + slot * i + slot / 2
        ny = y_top + 4 * line_gap - step * (line_gap / 2)
        # Note head: tilted filled ellipse.
        draw.ellipse([nx - 11, ny - 8, nx + 11, ny + 8], fill=GOLD_BRIGHT)
        # Stem up.
        draw.line([nx + 10, ny - 4, nx + 10, ny - 58], fill=GOLD_BRIGHT,
                  width=4)
        # Beam joining notes in pairs.
        if i % 2 == 0 and i + 1 < n:
            nx2 = x0 + slot * (i + 1) + slot / 2
            draw.line([nx + 10, ny - 58, nx2 + 10,
                       y_top + 4 * line_gap - notes[i + 1][1] * (line_gap / 2) - 58],
                      fill=GOLD_BRIGHT, width=7)
        # Note name beneath the staff.
        nw, _ = text_size(draw, name, f_name)
        draw.text((nx - nw / 2, y_top + 4 * line_gap + 18), name,
                  font=f_name, fill=WHITE)


def build():
    img = Image.new("RGB", (W, H), NAVY)
    base = img.convert("RGBA")
    draw = ImageDraw.Draw(base)

    # Gold double frame.
    draw.rectangle([26, 26, W - 26, H - 26], outline=GOLD, width=4)
    draw.rectangle([38, 38, W - 38, H - 38], outline=GOLD_DIM, width=1)

    # Header.
    f_top = font(FONT_BOLD, 26)
    draw_spaced(draw, W / 2, 62, "SYMPHONY  ·  PRELUDE", f_top, GOLD,
                spacing=8)
    f_title = font(FONT_SERIF, 58)
    tw, _ = text_size(draw, "DETAIL PASSPORT", f_title)
    draw.text(((W - tw) / 2, 100), "DETAIL PASSPORT", font=f_title,
              fill=WHITE)
    draw.line([90, 178, W - 90, 178], fill=GOLD_DIM, width=2)

    # Profile row: avatar + name + pass number.
    ax, ay, ar = 150, 246, 52
    draw.ellipse([ax - ar, ay - ar, ax + ar, ay + ar], fill=PANEL,
                 outline=GOLD, width=4)
    f_init = font(FONT_SERIF, 62)
    iw, ih = text_size(draw, "K", f_init)
    draw.text((ax - iw / 2, ay - ih / 2 - 6), "K", font=f_init,
              fill=GOLD_BRIGHT)
    f_label = font(FONT_BOLD, 20)
    draw.text((228, 202), "NAME", font=f_label, fill=GOLD)
    f_name = font(FONT_BOLD, 58)
    draw.text((228, 226), "kalamaenaja", font=f_name, fill=WHITE)
    draw.text((228, 292), "PASS", font=f_label, fill=GOLD)
    f_pass = font(FONT_BOLD, 34)
    draw.text((228, 314), "Prelude Pass  № 042", font=f_pass,
              fill=GOLD_BRIGHT)

    # The stamp: the unmistakable subject, dead center, clear of the staff.
    stamp = Image.new("RGBA", (440, 440), (0, 0, 0, 0))
    sd = ImageDraw.Draw(stamp)
    draw_seal(sd, stamp, 220, 220, 200)
    stamp = stamp.rotate(-8, resample=Image.BICUBIC, expand=False)
    base.alpha_composite(stamp, (292, 340))

    # Melody staff.
    f_mel = font(FONT_BOLD, 20)
    draw.text((90, 796), "MELODY", font=f_mel, fill=GOLD)
    f_melody = font(FONT_BOLD, 26)
    draw.text((190, 792), "My 8-note melody", font=f_melody,
              fill=WHITE)
    notes = [("C", 0), ("E", 2), ("G", 4), ("A", 5),
             ("G", 4), ("E", 2), ("D", 1), ("C", 0)]
    draw_staff(draw, 90, W - 90, 836, 13, notes)

    # Footer.
    draw.line([90, 946, W - 90, 946], fill=GOLD_DIM, width=2)
    f_foot = font(FONT_BOLD, 22)
    draw_spaced(draw, W / 2, 962, "FIRST NOTE  ·  DETAIL PASSPORT",
                f_foot, MUTED, spacing=5)

    return base.convert("RGB")


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    img = build()
    img.save(path, format="PNG", optimize=True)
    size = os.path.getsize(path)
    print(f"wrote {path} {img.size[0]}x{img.size[1]} {size} bytes")
    assert img.size[0] <= 1024 and img.size[1] <= 1024
    assert size <= 1048576, "entry.png exceeds the 1 MiB gate"


if __name__ == "__main__":
    main()
