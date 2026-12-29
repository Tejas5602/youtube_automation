"""
Brand Assets — Channel ka avatar + banner + watermark banao.
YouTube ke exact sizes mein, safe area ke saath.

Usage:
  python3 automation/brand_assets.py
  python3 automation/brand_assets.py --handle "@kahanikapitara-bytejas"

Output (branding/ folder):
  avatar.png      800x800   — profile picture (mobile + desktop)
  banner.jpg      2048x1152 — channel banner (TV, desktop, mobile safe area)
  watermark.png   150x150   — video watermark (subscribe button)
"""
import argparse
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import CHANNEL_NAME  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "branding")

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FALLBACK_FONTS = [
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "C:/Windows/Fonts/arial.ttf",
]

# Brand palette — horror/mystery mood, high contrast
NIGHT_TOP = (16, 10, 32)
NIGHT_BOT = (48, 20, 60)
GOLD = (255, 198, 74)
CREAM = (255, 245, 225)
RED = (220, 60, 60)
PURPLE = (140, 90, 220)


def load_font(size: int, bold: bool = True):
    candidates = ([FONT_BOLD, FONT_REG] if bold else [FONT_REG, FONT_BOLD]) + FALLBACK_FONTS
    for path in candidates:
        if path and os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default()


def gradient(size, top, bottom):
    """Vertical gradient."""
    w, h = size
    img = Image.new("RGB", (1, h))
    px = img.load()
    for y in range(h):
        t = y / max(1, h - 1)
        px[0, y] = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
    return img.resize((w, h), Image.BILINEAR)


def add_glow(base, center, radius, color, strength=90):
    """Soft radial glow — moon / lantern light."""
    glow = Image.new("RGB", base.size, (0, 0, 0))
    d = ImageDraw.Draw(glow)
    cx, cy = center
    steps = 18
    for i in range(steps, 0, -1):
        r = radius * i / steps
        a = int(strength * (1 - i / steps) ** 1.6)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=tuple(int(c * a / 255) for c in color))
    glow = glow.filter(ImageFilter.GaussianBlur(radius * 0.18))
    return Image.blend(base, Image.blend(base, glow, 0.0), 0.0) if False else Image.composite(
        Image.blend(base, glow, 0.0), base, Image.new("L", base.size, 0)
    ) if False else _screen_add(base, glow)


def _screen_add(base, glow):
    return Image.fromarray(
        __import__("numpy").clip(
            __import__("numpy").asarray(base, dtype=int) + __import__("numpy").asarray(glow, dtype=int), 0, 255
        ).astype("uint8")
    )


def screen_add(base, glow):
    """Additive light using PIL only (no numpy dependency)."""
    b = base.split()
    g = glow.split()
    out = []
    for i in range(3):
        out.append(Image.eval(Image.merge("L", (b[i], g[i], g[i])), lambda v: v))  # placeholder
    # pure-python add via point
    res = Image.new("RGB", base.size)
    bp, gp, rp = base.load(), glow.load(), res.load()
    w, h = base.size
    for y in range(h):
        for x in range(w):
            r0, g0, b0 = bp[x, y]
            r1, g1, b1 = gp[x, y]
            rp[x, y] = (min(255, r0 + r1), min(255, g0 + g1), min(255, b0 + b1))
    return res


def draw_hills(draw, w, h, baseline, color, amp=40, seed=7):
    """Dark hill silhouettes at the bottom."""
    rnd = random.Random(seed)
    points = [(0, h)]
    x = 0
    y = baseline
    while x <= w:
        y = baseline + rnd.randint(-amp, amp)
        points.append((x, y))
        x += max(20, w // 14)
    points.append((w, h))
    draw.polygon(points, fill=color)


def draw_stars(draw, w, h, count, seed=3, max_y=None):
    rnd = random.Random(seed)
    max_y = max_y or h // 2
    for _ in range(count):
        x = rnd.randint(0, w)
        y = rnd.randint(0, max_y)
        r = rnd.choice([1, 1, 1, 2])
        a = rnd.randint(90, 230)
        draw.ellipse([x - r, y - r, x + r, y + r], fill=(a, a, min(255, a + 20)))


def draw_moon(img, center, radius, glow_color=(255, 235, 180)):
    """Moon with halo."""
    glow = Image.new("RGB", img.size, (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for i in range(24, 0, -1):
        r = radius * (1 + i * 0.16)
        alpha = int(60 * (1 - i / 24) ** 2)
        gd.ellipse([center[0] - r, center[1] - r, center[0] + r, center[1] + r],
                   fill=tuple(int(c * alpha / 255) for c in glow_color))
    glow = glow.filter(ImageFilter.GaussianBlur(radius * 0.45))
    img = Image.fromarray(
        _add_arrays(img, glow)
    )
    d = ImageDraw.Draw(img)
    cx, cy = center
    d.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], fill=(255, 238, 190))
    d.ellipse([cx - radius * 0.75, cy - radius * 0.75, cx + radius * 0.55, cy + radius * 0.45],
              fill=(250, 228, 170))
    return img


def _add_arrays(a, b):
    import numpy as np
    return np.clip(np.asarray(a, dtype=int) + np.asarray(b, dtype=int), 0, 255).astype("uint8")


def draw_lantern(draw, x, y, size, body=(240, 150, 60), glow=(255, 190, 90)):
    """Small hanging lantern — story/lamp motif."""
    w = size
    h = int(size * 1.35)
    draw.line([(x, y - size * 0.9), (x, y)], fill=(90, 70, 40), width=max(2, size // 12))
    draw.rounded_rectangle([x - w // 2, y, x + w // 2, y + h], radius=size // 3,
                           fill=body, outline=(120, 80, 30), width=max(2, size // 12))
    draw.rectangle([x - w // 2, y + h // 2 - size // 8, x + w // 2, y + h // 2 + size // 8],
                   fill=(255, 220, 140))
    draw.line([(x - w // 2, y + h), (x + w // 2, y + h)], fill=(90, 70, 40), width=max(2, size // 10))


def fit_text(draw, text, font_path_bold, max_width, start_size, min_size=20):
    """Text ko width mein fit karo."""
    size = start_size
    while size > min_size:
        font = ImageFont.truetype(font_path_bold, size) if os.path.exists(font_path_bold) else load_font(size)
        box = draw.textbbox((0, 0), text, font=font)
        if box[2] - box[0] <= max_width:
            return font, box[2] - box[0]
        size -= 4
    font = load_font(min_size)
    box = draw.textbbox((0, 0), text, font=font)
    return font, box[2] - box[0]


def text_with_shadow(draw, xy, text, font, fill, shadow=(0, 0, 0), offset=3):
    x, y = xy
    draw.text((x + offset, y + offset), text, font=font, fill=shadow)
    draw.text((x, y), text, font=font, fill=fill)


def make_avatar(handle: str) -> str:
    """
    800x800 profile picture.
    YouTube avatar circle mein crop hota hai — isliye saara important content
    center circle (diameter ~76% of side) ke andar rakha hai.
    """
    S = 800
    img = gradient((S, S), NIGHT_TOP, (72, 26, 84))

    # starfield
    d = ImageDraw.Draw(img)
    draw_stars(d, S, S, 90, seed=11, max_y=int(S * 0.66))

    # moon — top-left, ring ke bahar (corner), text se door
    img = draw_moon(img, (int(S * 0.245), int(S * 0.205)), int(S * 0.062))
    d = ImageDraw.Draw(img)

    # hills bottom
    draw_hills(d, S, S, int(S * 0.79), (26, 15, 36), amp=24, seed=5)
    draw_hills(d, S, S, int(S * 0.90), (14, 8, 22), amp=16, seed=9)

    # --- gold ring (safe: 12% pad) ---
    pad = int(S * 0.115)
    d.ellipse([pad, pad, S - pad, S - pad], outline=GOLD, width=max(4, S // 150))
    # inner thin ring for depth
    pad2 = pad + int(S * 0.022)
    d.ellipse([pad2, pad2, S - pad2, S - pad2], outline=(190, 145, 55), width=2)

    # --- center monogram "K" ---
    font_path = FONT_BOLD if os.path.exists(FONT_BOLD) else FALLBACK_FONTS[0]
    f_k = ImageFont.truetype(font_path, int(S * 0.33)) if os.path.exists(font_path) else load_font(int(S * 0.33))
    txt = "K"
    box = d.textbbox((0, 0), txt, font=f_k)
    tw, th = box[2] - box[0], box[3] - box[1]
    # K ko ring ke center se thoda upar rakho (below me PITARA aayega)
    k_center_y = S * 0.435
    text_with_shadow(d, ((S - tw) / 2 - box[0], k_center_y - th / 2 - box[1]),
                     txt, f_k, GOLD, offset=7)

    # --- thin divider ---
    div_y = int(S * 0.605)
    div_w = int(S * 0.20)
    d.line([(S / 2 - div_w / 2, div_y), (S / 2 + div_w / 2, div_y)], fill=(200, 160, 70), width=3)

    # --- "PITARA" wordmark (letter-spaced, properly centered) ---
    f_w = load_font(int(S * 0.072), bold=True)
    word = "PITARA"
    tracking = int(S * 0.008)
    char_boxes = [d.textbbox((0, 0), ch, font=f_w) for ch in word]
    char_widths = [b[2] - b[0] for b in char_boxes]
    total_w = sum(char_widths) + tracking * (len(word) - 1)
    x = (S - total_w) / 2
    for ch, cb, cw in zip(word, char_boxes, char_widths):
        text_with_shadow(d, (x - cb[0], S * 0.645), ch, f_w, CREAM, offset=2)
        x += cw + tracking

    # --- bottom small "HINDI KAHANIYA" — ring ke andar fit ---
    f_tag = load_font(int(S * 0.042), bold=True)
    tag = "HINDI KAHANIYA"
    tb = d.textbbox((0, 0), tag, font=f_tag)
    ttw = tb[2] - tb[0]
    text_with_shadow(d, ((S - ttw) / 2 - tb[0], S * 0.735), tag, f_tag, (185, 175, 215), offset=2)

    path = os.path.join(OUT_DIR, "avatar.png")
    img.save(path, "PNG")
    print(f"  ✅ Avatar: {path} (800x800)")
    return path


def make_banner(handle: str) -> str:
    """2048x1152 banner — safe area center 1235x338 mein saara important text."""
    W, H = 2048, 1152
    img = gradient((W, H), NIGHT_TOP, (60, 22, 72))

    d = ImageDraw.Draw(img)
    draw_stars(d, W, H, 220, seed=21, max_y=int(H * 0.60))
    img = draw_moon(img, (int(W * 0.84), int(H * 0.22)), int(W * 0.055))

    d = ImageDraw.Draw(img)
    draw_hills(d, W, H, int(H * 0.78), (26, 15, 38), amp=46, seed=4)
    draw_hills(d, W, H, int(H * 0.88), (15, 9, 24), amp=30, seed=8)

    # lanterns
    for lx, ly, ls in [(int(W * 0.10), int(H * 0.30), int(W * 0.016)),
                       (int(W * 0.16), int(H * 0.22), int(W * 0.013)),
                       (int(W * 0.93), int(H * 0.42), int(W * 0.014))]:
        draw_lantern(d, lx, ly, ls)

    # --- safe area (mobile): center 1235 x 338 ---
    sa_w, sa_h = 1235, 338
    sa_x0 = (W - sa_w) // 2
    sa_y0 = (H - sa_h) // 2

    font_path = FONT_BOLD if os.path.exists(FONT_BOLD) else FALLBACK_FONTS[0]
    d = ImageDraw.Draw(img)

    title = CHANNEL_NAME.upper()
    sub = "Har Raat Ek Nayi Kahani  •  Horror  •  Moral  •  Mythology"
    line3 = f"{handle}   •   Naya Video Roz 8:00 PM"

    # Fonts
    f_title, tw = fit_text(d, title, font_path, int(sa_w * 0.90), int(sa_h * 0.30))
    f_sub = load_font(int(sa_h * 0.092), bold=True)
    while d.textbbox((0, 0), sub, font=f_sub)[2] > sa_w * 0.90:
        f_sub = load_font(int(f_sub.size * 0.94))
    f_l3 = load_font(int(sa_h * 0.072), bold=False)
    while d.textbbox((0, 0), line3, font=f_l3)[2] > sa_w * 0.88:
        f_l3 = load_font(int(f_l3.size * 0.94))

    # Individual heights
    def th_of(text, font):
        b = d.textbbox((0, 0), text, font=font)
        return b[3] - b[1], b

    h1, b1 = th_of(title, f_title)
    h2, b2 = th_of(sub, f_sub)
    h3, b3 = th_of(line3, f_l3)

    gap1 = int(sa_h * 0.055)
    gap2 = int(sa_h * 0.045)
    block_h = h1 + gap1 + h2 + gap2 + h3

    # Poora block safe area ke andar vertically center
    y = sa_y0 + (sa_h - block_h) / 2

    text_with_shadow(d, ((W - tw) / 2 - b1[0], y - b1[1]), title, f_title, GOLD, offset=7)
    y += h1 + gap1
    text_with_shadow(d, ((W - (b2[2] - b2[0])) / 2 - b2[0], y - b2[1]), sub, f_sub, CREAM, offset=3)
    y += h2 + gap2
    text_with_shadow(d, ((W - (b3[2] - b3[0])) / 2 - b3[0], y - b3[1]), line3, f_l3,
                     (208, 198, 235), offset=2)

    # subtle vignette
    vig = Image.new("L", (W, H), 0)
    vd = ImageDraw.Draw(vig)
    vd.ellipse([-W * 0.25, -H * 0.35, W * 1.25, H * 1.35], fill=90)
    vig = vig.filter(ImageFilter.GaussianBlur(160))
    dark = Image.new("RGB", (W, H), (0, 0, 0))
    img = Image.composite(img, Image.blend(img, dark, 0.35), vig)

    # save with safe-area guide? No — clean banner
    path = os.path.join(OUT_DIR, "banner.jpg")
    img.save(path, "JPEG", quality=92)
    print(f"  ✅ Banner: {path} (2048x1152, safe area {sa_w}x{sa_h} respected)")
    return path


def make_banner_preview():
    """Banner ke saath safe-area guide (sirf check karne ke liye)."""
    src = os.path.join(OUT_DIR, "banner.jpg")
    if not os.path.exists(src):
        return ""
    img = Image.open(src).convert("RGB")
    d = ImageDraw.Draw(img)
    W, H = img.size
    sa_w, sa_h = 1235, 338
    x0, y0 = (W - sa_w) // 2, (H - sa_h) // 2
    d.rectangle([x0, y0, x0 + sa_w, y0 + sa_h], outline=(0, 255, 120), width=6)
    d.text((x0 + 14, y0 + 12), "MOBILE SAFE AREA", font=load_font(30), fill=(0, 255, 120))
    path = os.path.join(OUT_DIR, "_banner_safearea_preview.jpg")
    img.save(path, "JPEG", quality=90)
    print(f"  ✅ Preview (safe area guide): {path}")
    return path


def make_watermark() -> str:
    """150x150 video watermark — subscribe button ke liye."""
    S = 150
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([2, 2, S - 3, S - 3], fill=(20, 12, 34, 235), outline=(255, 198, 74, 255), width=5)
    f = load_font(58, bold=True)
    txt = "K"
    box = d.textbbox((0, 0), txt, font=f)
    d.text(((S - (box[2] - box[0])) / 2 - box[0], (S - (box[3] - box[1])) / 2 - box[1] - 2),
           txt, font=f, fill=(255, 198, 74, 255))
    path = os.path.join(OUT_DIR, "watermark.png")
    img.save(path, "PNG")
    print(f"  ✅ Watermark: {path} (150x150, transparent)")
    return path


def main():
    parser = argparse.ArgumentParser(description="Channel brand assets")
    parser.add_argument("--handle", default="@kahanikapitara-bytejas")
    args = parser.parse_args()

    os.makedirs(OUT_DIR, exist_ok=True)
    print("🎨 Brand assets bana raha hoon...\n")
    make_avatar(args.handle)
    make_banner(args.handle)
    make_banner_preview()
    make_watermark()
    print(f"\n📁 Sab files: {OUT_DIR}")
    print("   YouTube Studio → Customization → Branding mein upload karo")


if __name__ == "__main__":
    main()
