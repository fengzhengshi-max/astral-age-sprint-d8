#!/usr/bin/env python3
"""Astral Age Sprint: procedural frame renderer.

Renders 8 vertical (720x1280) stills for a 60-second 80s New Age space-magic
fantasy pilot. Everything is drawn from scratch with PIL + numpy: nebula
skies, chrome geometry, glowing rune circles and one hooded traveller who
appears in the first frame and returns, recognisably the same figure, in
the last. No borrowed art, no photos, no stock.

Usage: python3 generate_frames.py   (writes frames/shot-0.png .. shot-7.png)
"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 720, 1280
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frames")

# ---------------------------------------------------------------- helpers

def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def nebula_base(seed, top, mid, bot, blobs):
    """Soft cloudy nebula: low-res coloured noise blobs, upscaled + blurred."""
    rng = np.random.default_rng(seed)
    small_w, small_h = 90, 160
    field = np.zeros((small_h, small_w, 3), dtype=np.float32)
    for (bx, by, br, col, amp) in blobs:
        yy, xx = np.mgrid[0:small_h, 0:small_w]
        d2 = ((xx - bx) ** 2 + (yy - by) ** 2) / (br * br)
        g = np.exp(-d2) * amp
        for c in range(3):
            field[:, :, c] += g * col[c]
    field += rng.normal(0, 6, field.shape)
    field *= 0.7
    img = Image.fromarray(np.clip(field, 0, 255).astype(np.uint8)).resize(
        (W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(6))
    # smooth 3-stop vertical gradient via a small strip (bicubic = no seams)
    strip = Image.new("RGB", (1, 256))
    sd = ImageDraw.Draw(strip)
    for y in range(256):
        t = y / 255
        c = lerp(top, mid, t / 0.55) if t < 0.55 else lerp(mid, bot, (t - 0.55) / 0.45)
        sd.point((0, y), fill=c)
    grad = strip.resize((W, H), Image.BICUBIC)
    img = Image.blend(grad, img, 0.55)
    # darken + vignette so the night sky reads as night
    from PIL import ImageEnhance
    img = ImageEnhance.Brightness(img).enhance(0.52)
    img = ImageEnhance.Contrast(img).enhance(1.25)
    vig = Image.new("L", (W, H), 0)
    vd = ImageDraw.Draw(vig)
    vd.ellipse([-W * 0.25, -H * 0.2, W * 1.25, H * 1.2], fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(120))
    black = Image.new("RGB", (W, H), (0, 0, 0))
    img = Image.composite(img, black, vig)
    return img


def add_stars(img, seed, count, ymax=0.95):
    rng = random.Random(seed)
    layer = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(count):
        x = rng.uniform(0, W)
        y = rng.uniform(0, H * ymax)
        r = rng.choice([1, 1, 1, 2, 2, 3])
        b = rng.randint(140, 255)
        col = (b, b, min(255, b + 20)) if rng.random() < 0.7 else (255, 220, 180)
        d.ellipse([x - r, y - r, x + r, y + r], fill=col)
        if r >= 2 and rng.random() < 0.35:  # sparkle cross
            d.line([x - 6, y, x + 6, y], fill=(b // 2, b // 2, b // 2), width=1)
            d.line([x, y - 6, x, y + 6], fill=(b // 2, b // 2, b // 2), width=1)
    layer = layer.filter(ImageFilter.GaussianBlur(0.6))
    return Image.fromarray(np.clip(
        np.asarray(img, dtype=np.int32) + np.asarray(layer, dtype=np.int32),
        0, 255).astype(np.uint8))


def glow_layer(draw_fn, blur=8):
    """Draw on a black layer, blur it, return the glow (additive) layer."""
    layer = Image.new("RGB", (W, H), (0, 0, 0))
    draw_fn(ImageDraw.Draw(layer))
    return layer.filter(ImageFilter.GaussianBlur(blur))


def add_glow(img, layer, strength=1.0):
    a = np.asarray(img, dtype=np.float32)
    b = np.asarray(layer, dtype=np.float32) * strength
    return Image.fromarray(np.clip(a + b, 0, 255).astype(np.uint8))


def moons(img, specs):
    d = ImageDraw.Draw(img, "RGBA")
    for (x, y, r, col) in specs:
        d.ellipse([x - r, y - r, x + r, y + r], fill=col + (255,))
        d.ellipse([x - r * 0.75, y - r * 0.75, x + r * 0.75, y + r * 0.75],
                  fill=(255, 255, 255, 26))


def chrome_poly(img, pts, tint=(150, 200, 255)):
    """A faceted chrome polygon: vertical metal gradient + bright edge."""
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    grad = Image.new("RGB", (W, H))
    gd = ImageDraw.Draw(grad)
    stops = [(0.0, (235, 240, 250)), (0.35, (90, 100, 120)),
             (0.55, (210, 220, 235)), (0.8, (40, 45, 60)),
             (1.0, (180, 190, 210))]
    y0, y1 = min(ys), max(ys)
    for y in range(y0, y1 + 1):
        t = (y - y0) / max(1, y1 - y0)
        for i in range(len(stops) - 1):
            if stops[i][0] <= t <= stops[i + 1][0]:
                f = (t - stops[i][0]) / (stops[i + 1][0] - stops[i][0])
                c = lerp(stops[i][1], stops[i + 1][1], f)
                break
        else:
            c = stops[-1][1]
        c = tuple(min(255, int(c[i] * 0.7 + tint[i] * 0.3)) for i in range(3))
        gd.line([(0, y), (W, y)], fill=c)
    img.paste(grad, (0, 0), mask)
    d = ImageDraw.Draw(img)
    d.line(pts + [pts[0]], fill=(255, 255, 255), width=3)
    # facet lines from centroid
    cx = sum(xs) / len(xs)
    cy = sum(ys) / len(ys)
    for p in pts:
        d.line([(cx, cy), p], fill=(120, 130, 150), width=1)


def rune_glyph(d, cx, cy, s, col, angle=0):
    """One invented rune: strokes inside a small box, rotated by angle."""
    ca, sa = math.cos(angle), math.sin(angle)

    def pt(x, y):
        return (cx + x * ca - y * sa, cy + x * sa + y * ca)

    kind = int(abs(hash((round(cx), round(cy)))) % 5)
    w = 2
    if kind == 0:
        d.line([pt(0, -s), pt(0, s)], fill=col, width=w)
        d.line([pt(0, 0), pt(s * 0.7, -s * 0.6)], fill=col, width=w)
        d.line([pt(0, 0), pt(-s * 0.7, -s * 0.6)], fill=col, width=w)
    elif kind == 1:
        d.line([pt(-s * 0.6, -s), pt(s * 0.6, -s)], fill=col, width=w)
        d.line([pt(0, -s), pt(0, s)], fill=col, width=w)
        d.line([pt(-s * 0.6, s), pt(s * 0.6, s)], fill=col, width=w)
    elif kind == 2:
        d.polygon([pt(0, -s), pt(s * 0.8, s * 0.7), pt(-s * 0.8, s * 0.7)],
                  outline=col, width=w)
        p1, p2 = pt(-2, -2), pt(2, 2)
        d.ellipse([min(p1[0], p2[0]), min(p1[1], p2[1]),
                   max(p1[0], p2[0]), max(p1[1], p2[1])], fill=col)
    elif kind == 3:
        d.line([pt(-s * 0.7, -s * 0.7), pt(s * 0.7, s * 0.7)], fill=col, width=w)
        d.line([pt(s * 0.7, -s * 0.7), pt(-s * 0.7, s * 0.7)], fill=col, width=w)
    else:
        d.arc([cx - s, cy - s, cx + s, cy + s], 200, 340, fill=col, width=w)
        d.line([pt(0, -s), pt(0, s)], fill=col, width=w)


def rune_circle(img, cx, cy, r, col, n=12, glow=10):
    def draw_all(d):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=4)
        d.ellipse([cx - r * 0.82, cy - r * 0.82, cx + r * 0.82, cy + r * 0.82],
                  outline=col, width=2)
        for i in range(n):
            a = 2 * math.pi * i / n
            gx = cx + math.cos(a) * r * 0.91
            gy = cy + math.sin(a) * r * 0.91
            rune_glyph(d, gx, gy, 16, col, a + math.pi / 2)
            tx = cx + math.cos(a) * r
            ty = cy + math.sin(a) * r
            d.line([cx + math.cos(a) * (r - 8), cy + math.sin(a) * (r - 8),
                    tx, ty], fill=col, width=2)
    img2 = add_glow(img, glow_layer(draw_all, blur=glow), 0.9)
    d = ImageDraw.Draw(img2)
    draw_all(d)
    return img2


def traveller_points(cx, base_y, h):
    """Hooded traveller silhouette, same pose every time (shots 1 & 8 match)."""
    return [
        (cx - 0.028 * h, base_y - 0.985 * h),
        (cx, base_y - h),
        (cx + 0.028 * h, base_y - 0.985 * h),
        (cx + 0.062 * h, base_y - 0.88 * h),
        (cx + 0.10 * h, base_y - 0.70 * h),
        (cx + 0.125 * h, base_y - 0.62 * h),
        (cx + 0.135 * h, base_y - 0.38 * h),
        (cx + 0.155 * h, base_y - 0.12 * h),
        (cx + 0.17 * h, base_y),
        (cx - 0.17 * h, base_y),
        (cx - 0.155 * h, base_y - 0.12 * h),
        (cx - 0.135 * h, base_y - 0.38 * h),
        (cx - 0.125 * h, base_y - 0.62 * h),
        (cx - 0.10 * h, base_y - 0.70 * h),
        (cx - 0.062 * h, base_y - 0.88 * h),
        (cx - 0.028 * h, base_y - 0.985 * h),
    ]


def draw_traveller(img, cx, base_y, h, rim=(120, 220, 255), staff=True):
    pts = traveller_points(cx, base_y, h)
    # rim light: slightly larger copy behind, offset toward the light
    big = [(x + (cx - x) * -0.03 - 4, y - 3) for (x, y) in pts]
    d = ImageDraw.Draw(img, "RGBA")
    d.polygon(big, fill=rim + (255,))
    d.polygon(pts, fill=(4, 5, 10, 255))
    # face shadow with two faint glowing eyes
    ey = base_y - 0.86 * h
    d.ellipse([cx - 0.035 * h, ey - 0.012 * h, cx + 0.035 * h, ey + 0.03 * h],
              fill=(0, 0, 0, 255))
    for dx in (-0.016 * h, 0.016 * h):
        d.ellipse([cx + dx - 2, ey - 2, cx + dx + 2, ey + 2],
                  fill=(150, 235, 255, 255))
    if staff:
        sx = cx + 0.21 * h
        d.line([(sx, base_y - 0.72 * h), (sx, base_y)], fill=(8, 10, 16, 255),
               width=6)
        d.ellipse([sx - 9, base_y - 0.72 * h - 12, sx + 9,
                   base_y - 0.72 * h + 6], fill=(140, 230, 255, 255))
    return img


def ridge(img, y, col=(10, 8, 22)):
    d = ImageDraw.Draw(img)
    pts = [(0, H), (0, y + 40), (120, y + 10), (300, y + 34), (470, y),
           (620, y + 22), (W, y + 8), (W, H)]
    d.polygon(pts, fill=col)
    d.line(pts[1:-1], fill=(90, 70, 140), width=2)


def ground_line(img, y):
    # dark reflective plain: gradient band, horizon glow, faint star glints
    d = ImageDraw.Draw(img, "RGBA")
    for yy in range(y, H):
        t = (yy - y) / max(1, H - y)
        c = lerp((26, 16, 46), (6, 4, 14), t)
        d.line([(0, yy), (W, yy)], fill=c + (255,))
    d.line([(0, y), (W, y)], fill=(170, 140, 220, 255), width=2)
    rng = random.Random(7)
    for _ in range(40):
        x = rng.uniform(0, W)
        yy = rng.uniform(y + 8, H - 20)
        b = rng.randint(60, 140)
        d.ellipse([x - 1, yy - 1, x + 1, yy + 1], fill=(b, b, b + 20, 255))


# ---------------------------------------------------------------- shots

def shot_0():
    img = nebula_base(11, (28, 8, 58), (88, 30, 120), (16, 6, 40),
                      [(30, 40, 42, (150, 60, 200), 90),
                       (65, 90, 50, (60, 40, 160), 80),
                       (20, 120, 34, (200, 80, 140), 55)])
    img = add_stars(img, 11, 260)
    moons(img, [(560, 180, 46, (235, 225, 255)), (150, 300, 22, (255, 220, 200))])
    img = rune_circle(img, 540, 330, 120, (90, 200, 255), n=8, glow=12)
    ridge(img, 980)
    draw_traveller(img, 360, 1000, 560)
    return img


def shot_1():
    img = nebula_base(23, (40, 6, 66), (150, 40, 110), (20, 8, 44),
                      [(45, 60, 46, (220, 60, 150), 95),
                       (25, 130, 40, (80, 200, 220), 60),
                       (70, 30, 30, (160, 60, 220), 60)])
    img = add_stars(img, 23, 300)
    ground_line(img, 900)
    chrome_poly(img, [(360, 300), (560, 560), (360, 820), (160, 560)])
    chrome_poly(img, [(150, 700), (250, 800), (150, 900), (60, 800)],
                tint=(255, 150, 200))
    chrome_poly(img, [(580, 720), (660, 800), (580, 880), (500, 800)],
                tint=(150, 255, 220))
    # reflection shimmer under the octahedron
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(5):
        d.line([(360 - 90 + i * 45, 920 + i * 14), (360 + 90 - i * 45, 920 + i * 14)],
               fill=(200, 120, 220, 120 - i * 20), width=3)
    return img


def shot_2():
    img = nebula_base(37, (8, 26, 60), (20, 90, 120), (10, 10, 40),
                      [(45, 50, 48, (40, 160, 190), 90),
                       (70, 110, 40, (120, 60, 200), 70),
                       (15, 90, 36, (30, 200, 160), 55)])
    img = add_stars(img, 37, 320)
    img = rune_circle(img, 360, 520, 300, (80, 230, 255), n=16, glow=14)
    img = rune_circle(img, 360, 520, 170, (255, 190, 120), n=10, glow=10)
    d = ImageDraw.Draw(img)
    d.ellipse([330, 490, 390, 550], fill=(200, 245, 255))
    ridge(img, 1010)
    draw_traveller(img, 360, 1030, 300, rim=(90, 210, 255), staff=False)
    return img


def shot_3():
    img = nebula_base(51, (30, 10, 60), (120, 50, 140), (14, 8, 38),
                      [(40, 70, 50, (180, 80, 220), 90),
                       (65, 40, 36, (60, 120, 220), 70)])
    img = add_stars(img, 51, 280)
    # portal ring with light rays
    def rays(d):
        for i in range(24):
            a = 2 * math.pi * i / 24
            x0 = 360 + math.cos(a) * 210
            y0 = 560 + math.sin(a) * 210
            x1 = 360 + math.cos(a) * 330
            y1 = 560 + math.sin(a) * 330
            d.line([(x0, y0), (x1, y1)], fill=(120, 200, 255), width=5)
    img = add_glow(img, glow_layer(rays, blur=10), 0.8)
    img = rune_circle(img, 360, 560, 210, (140, 225, 255), n=14, glow=12)
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([160, 360, 560, 760], fill=(10, 16, 40, 255))
    d.ellipse([200, 400, 520, 720], fill=(60, 90, 180, 255))
    ridge(img, 1000)
    draw_traveller(img, 360, 1020, 380, rim=(160, 220, 255))
    return img


def shot_4():
    img = nebula_base(67, (34, 12, 64), (110, 40, 130), (18, 8, 42),
                      [(30, 50, 44, (170, 70, 210), 90),
                       (60, 120, 42, (70, 60, 180), 70)])
    img = add_stars(img, 67, 300)
    moons(img, [(120, 200, 34, (240, 230, 255)), (600, 150, 24, (255, 210, 190))])
    ground_line(img, 920)
    chrome_poly(img, [(200, 420), (330, 900), (70, 900)], tint=(200, 170, 255))
    chrome_poly(img, [(360, 300), (520, 900), (200, 900)], tint=(150, 200, 255))
    chrome_poly(img, [(540, 480), (650, 900), (430, 900)], tint=(255, 160, 210))
    return img


def shot_5():
    img = nebula_base(83, (20, 8, 50), (70, 30, 110), (40, 10, 60),
                      [(45, 60, 48, (140, 60, 190), 85),
                       (25, 110, 40, (200, 90, 130), 60),
                       (70, 90, 34, (60, 140, 200), 55)])
    img = add_stars(img, 83, 240)
    # bokeh orbs
    rng = random.Random(83)
    d = ImageDraw.Draw(img, "RGBA")
    for _ in range(14):
        x = rng.uniform(40, W - 40)
        y = rng.uniform(80, 700)
        r = rng.uniform(12, 42)
        c = rng.choice([(150, 90, 220), (90, 160, 230), (230, 120, 180)])
        d.ellipse([x - r, y - r, x + r, y + r], fill=c + (36,))
    draw_traveller(img, 360, 1080, 760, rim=(140, 225, 255), staff=False)
    # glowing amulet rune on the chest
    img = rune_circle(img, 360, 1080 - 470, 46, (120, 235, 255), n=6, glow=8)
    return img


def shot_6():
    img = nebula_base(97, (26, 8, 56), (100, 40, 140), (16, 6, 40),
                      [(45, 70, 52, (160, 70, 210), 95),
                       (20, 40, 36, (70, 150, 220), 65)])
    img = add_stars(img, 97, 300)
    # spiral vortex: dotted arms winding into a bright core
    def spiral(d):
        for arm in range(3):
            for t in range(0, 620):
                a = t / 90.0 + arm * 2.094
                r = 12 + t * 0.55
                x = 360 + math.cos(a) * r
                y = 560 + math.sin(a) * r * 0.92
                s = max(1, 7 - t / 110)
                col = (200, 160, 255) if arm == 0 else (
                    (120, 210, 255) if arm == 1 else (255, 150, 210))
                d.ellipse([x - s, y - s, x + s, y + s], fill=col)
    img = add_glow(img, glow_layer(spiral, blur=6), 0.85)
    d = ImageDraw.Draw(img)
    d.ellipse([320, 520, 400, 600], fill=(240, 245, 255))
    ridge(img, 1010)
    # traveller reaching toward the vortex
    draw_traveller(img, 300, 1030, 330, rim=(170, 210, 255), staff=False)
    d2 = ImageDraw.Draw(img, "RGBA")
    d2.line([(300 + 55, 1030 - 230), (360, 560)], fill=(180, 225, 255, 220), width=4)
    return img


def shot_7():
    """Bookend of shot 0: same ridge, same traveller, same pose — now the
    rune ring above burns gold and a starburst crowns the traveller."""
    img = nebula_base(11, (40, 14, 66), (120, 50, 130), (22, 10, 46),
                      [(30, 40, 42, (200, 110, 220), 95),
                       (65, 90, 50, (90, 70, 190), 85),
                       (20, 120, 34, (240, 140, 160), 60)])
    img = add_stars(img, 11, 260)
    moons(img, [(560, 180, 46, (235, 225, 255)), (150, 300, 22, (255, 220, 200))])
    img = rune_circle(img, 360, 330, 150, (255, 200, 110), n=12, glow=14)
    # starburst above the traveller
    def burst(d):
        for i in range(16):
            a = 2 * math.pi * i / 16
            x0 = 360 + math.cos(a) * 18
            y0 = 330 + math.sin(a) * 18
            x1 = 360 + math.cos(a) * (60 if i % 2 == 0 else 34)
            y1 = 330 + math.sin(a) * (60 if i % 2 == 0 else 34)
            d.line([(x0, y0), (x1, y1)], fill=(255, 230, 160), width=4)
    img = add_glow(img, glow_layer(burst, blur=6), 0.9)
    ridge(img, 980)
    draw_traveller(img, 360, 1000, 560)
    return img


SHOTS = [shot_0, shot_1, shot_2, shot_3, shot_4, shot_5, shot_6, shot_7]

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for i, fn in enumerate(SHOTS):
        img = fn()
        img.save(os.path.join(OUT, "shot-%d.png" % i))
        print("shot-%d.png" % i, img.size)
    print("done")
