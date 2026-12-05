#!/usr/bin/env python3
"""news-image-20261204: sum up 4 December 2026 world news in one image.

A deterministic, offline program. Draws a newspaper front page (1024x1024 PNG)
with PIL only: masthead, one lead story with a large illustration, four story
panels with small drawn illustrations, and a bottom briefs strip.

Usage:  python3 main.py
Writes /output/entry.png (creates /output if needed; falls back to ./entry.png
next to this script when /output is not writable, for local testing).

No network access, no randomness, no timestamps in the output: running the
program twice produces byte-identical PNGs.
"""

import hashlib
import math
import os
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024

# ---- palette ---------------------------------------------------------------
PAPER = (247, 243, 233)
INK = (18, 18, 18)
NAVY = (16, 32, 64)
RED = (178, 34, 34)
STEEL = (70, 90, 120)
LIGHT = (214, 222, 232)
GOLD = (201, 162, 39)
ORANGE = (224, 122, 26)
SKY = (135, 180, 214)
SEA = (28, 84, 120)

SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


def wrap(draw, text, fnt, width):
    """Greedy word wrap; returns list of lines fitting `width` px."""
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=fnt) <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def rule(draw, x0, y0, x1, y1, fill=INK, width=1):
    draw.line([(x0, y0), (x1, y1)], fill=fill, width=width)


# ---- illustration helpers (all vector-drawn, no assets) --------------------

def draw_blast(d, box):
    """Lead illustration: nuclear research facility, blast burst, smoke."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(24, 30, 46))
    for sx, sy in [(40, 22), (150, 14), (260, 30), (330, 16), (90, 44), (300, 50)]:
        d.ellipse([x0 + sx - 2, y0 + sy - 2, x0 + sx + 2, y0 + sy + 2], fill=(255, 255, 255))
    d.rectangle([x0, y1 - 30, x1, y1], fill=(52, 48, 44))
    d.rectangle([x0 + 30, y1 - 96, x0 + 150, y1 - 30], fill=(96, 104, 116))
    d.rectangle([x0 + 170, y1 - 78, x0 + 300, y1 - 30], fill=(80, 88, 100))
    for bx in range(45, 145, 22):
        d.rectangle([x0 + bx, y1 - 88, x0 + bx + 12, y1 - 74], fill=GOLD)
    d.polygon([(x0 + 330, y1 - 30), (x0 + 345, y1 - 112), (x0 + 385, y1 - 112),
               (x0 + 400, y1 - 30)], fill=(110, 118, 130))
    d.rectangle([x0 + 343, y1 - 116, x0 + 387, y1 - 110], fill=(140, 148, 160))
    cx, cy = x0 + 430, y0 + 72
    for r, col in [(62, ORANGE), (47, (240, 170, 40)), (31, (255, 230, 120))]:
        pts = []
        for i in range(16):
            ang = math.pi * i / 8
            rr = r if i % 2 == 0 else r * 0.55
            pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
        d.polygon(pts, fill=col)
    for px, py, pr in [(cx - 58, cy - 46, 17), (cx - 26, cy - 62, 21),
                       (cx + 20, cy - 58, 18), (cx + 55, cy - 40, 14)]:
        d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=(120, 120, 124))
    d.text((x0 + 18, y1 - 26), "SAROV, RUSSIA", font=font(SANS_B, 18), fill=(255, 255, 255))


def draw_transcript(d, box):
    """Fake transcript: a document stamped FAKE, two flags behind."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=LIGHT)
    d.rectangle([x0 + 18, y0 + 10, x0 + 128, y0 + 38], fill=(28, 48, 110))
    d.line([x0 + 18, y0 + 10, x0 + 128, y0 + 38], fill=(255, 255, 255), width=4)
    d.line([x0 + 128, y0 + 10, x0 + 18, y0 + 38], fill=(255, 255, 255), width=4)
    d.rectangle([x0 + 142, y0 + 10, x0 + 182, y0 + 38], fill=(0, 85, 164))
    d.rectangle([x0 + 182, y0 + 10, x0 + 222, y0 + 38], fill=(255, 255, 255))
    d.rectangle([x0 + 222, y0 + 10, x0 + 262, y0 + 38], fill=(239, 65, 53))
    d.rectangle([x0 + 30, y0 + 48, x0 + 250, y1 - 8], fill=(255, 255, 255),
                outline=INK, width=2)
    for i in range(3):
        yy = y0 + 60 + i * 11
        d.line([x0 + 46, yy, x0 + 234, yy], fill=(150, 150, 150), width=2)
    d.rectangle([x0 + 96, y0 + 76, x0 + 214, y0 + 102], outline=RED, width=4)
    d.text((x0 + 116, y0 + 79), "FAKE", font=font(SANS_B, 20), fill=RED)


def draw_jet(d, box):
    """F-16 down over the Strait of Hormuz: jet, sea, rescue boat."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=SKY)
    d.ellipse([x0 + 210, y0 + 8, x0 + 246, y0 + 44], fill=(255, 214, 90))
    for cx, cy in [(40, 16), (130, 30)]:
        d.ellipse([x0 + cx, y0 + cy, x0 + cx + 56, y0 + cy + 16], fill=(255, 255, 255))
    jx, jy = x0 + 50, y0 + 52
    d.polygon([(jx, jy), (jx + 130, jy - 12), (jx + 160, jy + 2), (jx + 120, jy + 10),
               (jx + 30, jy + 16)], fill=(60, 68, 80))
    d.polygon([(jx + 70, jy - 4), (jx + 96, jy - 30), (jx + 104, jy - 4)], fill=(60, 68, 80))
    d.polygon([(jx + 84, jy + 10), (jx + 100, jy + 30), (jx + 110, jy + 10)], fill=(60, 68, 80))
    for i in range(4):
        d.ellipse([jx - 12 - i * 11, jy - 4 + i * 2, jx + 6 - i * 11, jy + 12 + i * 2],
                  fill=(200, 200, 200))
    d.rectangle([x0, y1 - 34, x1, y1], fill=SEA)
    for wx in range(10, 270, 46):
        d.arc([x0 + wx, y1 - 28, x0 + wx + 34, y1 - 12], 0, 180, fill=(255, 255, 255), width=2)
    d.polygon([(x0 + 190, y1 - 26), (x0 + 262, y1 - 26), (x0 + 248, y1 - 8),
               (x0 + 204, y1 - 8)], fill=(255, 120, 40))
    d.rectangle([x0 + 216, y1 - 38, x0 + 236, y1 - 26], fill=(255, 255, 255))


def draw_beijing(d, box):
    """Kim Jong-un in Beijing: Great Hall silhouette, flags, red carpet."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(214, 200, 170))
    d.rectangle([x0, y0, x1, y0 + 52], fill=(150, 178, 205))
    d.rectangle([x0 + 30, y0 + 52, x0 + 250, y1 - 22], fill=(120, 30, 30))
    d.polygon([(x0 + 18, y0 + 54), (x0 + 140, y0 + 26), (x0 + 262, y0 + 54)],
              fill=(150, 40, 40))
    for cx in range(48, 240, 24):
        d.rectangle([x0 + cx, y0 + 66, x0 + cx + 10, y1 - 22], fill=(232, 200, 120))
    d.rectangle([x0 + 26, y0 + 6, x0 + 66, y0 + 32], fill=(222, 41, 16))
    d.ellipse([x0 + 32, y0 + 11, x0 + 44, y0 + 23], fill=GOLD)
    d.rectangle([x0 + 214, y0 + 6, x0 + 254, y0 + 32], fill=(255, 255, 255))
    d.rectangle([x0 + 214, y0 + 12, x0 + 254, y0 + 26], fill=(222, 41, 16))
    d.rectangle([x0 + 214, y0 + 17, x0 + 254, y0 + 21], fill=(0, 60, 160))
    d.polygon([(x0 + 100, y1 - 22), (x0 + 180, y1 - 22), (x0 + 210, y1), (x0 + 70, y1)],
              fill=(178, 34, 34))


def draw_caracas(d, box):
    """Gonzalez returns to Venezuela: plane landing, crowd, flag colours."""
    x0, y0, x1, y1 = box
    d.rectangle(box, fill=(178, 205, 226))
    px, py = x0 + 40, y0 + 18
    d.ellipse([px, py, px + 180, py + 30], fill=(255, 255, 255))
    d.polygon([(px + 168, py + 6), (px + 212, py + 14), (px + 168, py + 24)], fill=(255, 255, 255))
    d.polygon([(px + 60, py), (px + 84, py - 20), (px + 96, py)], fill=(220, 226, 232))
    for wx in range(20, 150, 18):
        d.rectangle([px + wx, py + 10, px + wx + 9, py + 17], fill=STEEL)
    d.rectangle([x0, y1 - 44, x1, y1 - 26], fill=(70, 70, 74))
    for wx in range(12, 270, 44):
        d.rectangle([x0 + wx, y1 - 38, x0 + wx + 22, y1 - 33], fill=(255, 255, 255))
    for i, cx in enumerate(range(24, 268, 26)):
        col = [(222, 41, 16), (0, 60, 160), GOLD][i % 3]
        d.ellipse([x0 + cx, y1 - 24, x0 + cx + 16, y1 - 10], fill=(232, 190, 150))
        d.rectangle([x0 + cx - 2, y1 - 12, x0 + cx + 18, y1], fill=col)
    d.rectangle([x0, y0, x0 + 8, y1], fill=(222, 41, 16))
    d.rectangle([x0 + 8, y0, x0 + 16, y1], fill=(0, 60, 160))
    d.rectangle([x0 + 16, y0, x0 + 24, y1], fill=GOLD)


# ---- page ------------------------------------------------------------------

def build():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)

    # masthead
    d.rectangle([0, 0, W, 108], fill=NAVY)
    d.text((32, 10), "THE WORLD IN ONE PAGE", font=font(SERIF_B, 50), fill=(255, 255, 255))
    d.text((32, 70), "FRIDAY, 4 DECEMBER 2026  |  WORLD NEWS, SUMMED UP",
           font=font(SANS_B, 21), fill=GOLD)
    d.text((W - 32 - d.textlength("No. 338", font=font(SANS, 20)), 74), "No. 338",
           font=font(SANS, 20), fill=(200, 210, 225))

    # ---- lead story ----
    y = 118
    d.text((32, y), "LEAD STORY", font=font(SANS_B, 19), fill=RED)
    y += 26
    f_lead = font(SERIF_B, 36)
    for ln in wrap(d, "BLAST AT RUSSIA'S NUCLEAR CENTRE KILLS FIVE", f_lead, W - 64):
        d.text((32, y), ln, font=f_lead, fill=INK)
        y += 44
    y += 2
    d.text((32, y), "Fire at the Sarov weapons research site; officials say no radiation leaked.",
           font=font(SANS, 21), fill=(60, 60, 60))
    y += 30
    draw_blast(d, (32, y, W - 32, y + 160))
    y += 160 + 8
    for ln in wrap(d, "Five staff died in the fire at the Russian Federal Nuclear Center in Sarov. "
                       "Moscow says radiation levels are normal.",
                   font(SANS, 19), W - 64):
        d.text((32, y), ln, font=font(SANS, 19), fill=(40, 40, 40))
        y += 24
    y += 8
    rule(d, 32, y, W - 32, y, width=3)
    y += 12

    # ---- four story panels, 2 x 2 ----
    panels = [
        ("EUROPE", "KREMLIN'S 'FAKE' TRANSCRIPT",
         "Moscow circulates a bogus Macron\u2013Burnham call; London and Paris call it a fake.",
         draw_transcript),
        ("MIDDLE EAST", "F-16 DOWN OVER HORMUZ",
         "US jet crashes into the strait; the pilot is rescued by drone boat, Trump says.",
         draw_jet),
        ("ASIA", "KIM JONG-UN IN BEIJING",
         "North Korea's leader makes a state visit to China, the week's top diplomatic set-piece.",
         draw_beijing),
        ("AMERICAS", "GONZALEZ BACK IN CARACAS",
         "Opposition figure Edmundo Gonzalez lands in Caracas after two years in exile.",
         draw_caracas),
    ]
    px0, pw, gap = 32, 464, 32
    panel_h = 216
    for i, (kicker, head, cap, art) in enumerate(panels):
        col, row = i % 2, i // 2
        x = px0 + col * (pw + gap)
        yy = y + row * (panel_h + 12)
        d.text((x, yy), kicker, font=font(SANS_B, 17), fill=RED)
        hy = yy + 23
        f_h = font(SERIF_B, 24)
        for ln in wrap(d, head, f_h, pw):
            d.text((x, hy), ln, font=f_h, fill=INK)
            hy += 30
        art(d, (x, hy, x + pw, hy + 110))
        cy = hy + 110 + 6
        for ln in wrap(d, cap, font(SANS, 18), pw):
            d.text((x, cy), ln, font=font(SANS, 18), fill=(50, 50, 50))
            cy += 22
    y = y + 2 * (panel_h + 12) - 12

    # ---- bottom briefs strip (single ticker line) ----
    rule(d, 32, y, W - 32, y, width=3)
    y += 10
    d.text((32, y), "IN BRIEF:  ", font=font(SANS_B, 19), fill=NAVY)
    bx = 32 + d.textlength("IN BRIEF:  ", font=font(SANS_B, 19))
    d.text((bx, y), "US jobs -6,000 in Nov.  \u2022  Bitcoin -10% to a 2-year low.  "
                     "\u2022  Huang grilled by senators.",
           font=font(SANS, 18), fill=(40, 40, 40))
    y += 30
    rule(d, 32, y, W - 32, y, width=2)
    d.text((32, y + 8), "Sources: SCMP, Just Security, The Hindu, AP, Akashvani  |  Drawn with PIL, no photos.",
           font=font(SANS, 16), fill=(90, 90, 90))
    assert y + 30 <= H, f"layout overflow: footer at y={y}"
    return img


def main():
    img = build()
    outdir = Path("/output")
    try:
        outdir.mkdir(parents=True, exist_ok=True)
        out = outdir / "entry.png"
        img.save(out, format="PNG", optimize=True)
    except OSError:
        out = Path(__file__).resolve().parent / "entry.png"
        img.save(out, format="PNG", optimize=True)
    print(f"wrote {out} ({img.size[0]}x{img.size[1]})")
    print("sha256:", hashlib.sha256(out.read_bytes()).hexdigest())
    print("bytes:", out.stat().st_size)


if __name__ == "__main__":
    main()
