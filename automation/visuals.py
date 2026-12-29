# -*- coding: utf-8 -*-
"""
Visuals — har scene ke liye image.

1. Pollinations AI (free, koi API key nahi) se cinematic AI art
2. Fail ho to PIL se moody procedural art (kahani kabhi rukti nahi)

Dono ka size video ke hisaab se (1920x1080 ya 1080x1920).
"""
import hashlib
import math
import os
import random
import time
import urllib.parse
import urllib.request

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "assets", "fonts")

STYLE_SUFFIX = ("cinematic still, Indian village horror story, night, deep shadows, "
                "volumetric fog, moody teal and amber lighting, film grain, "
                "dramatic, highly detailed, no text")

PALETTES = [
    ((10, 12, 26), (34, 30, 60), (255, 236, 190)),   # raat / neela
    ((14, 10, 20), (58, 26, 48), (255, 214, 150)),   # jamuni
    ((8, 14, 16), (26, 52, 46), (210, 240, 220)),    # hara-neela
    ((16, 10, 10), (62, 28, 22), (255, 200, 140)),   # laal
]


def _font(size, bold=True):
    name = "NotoSansDevanagari-Bold.ttf" if bold else "NotoSansDevanagari-Regular.ttf"
    path = os.path.join(FONT_DIR, name)
    if os.path.exists(path):
        return ImageFont.truetype(path, size)
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


# ---------------------------------------------------------------------------
# AI image (Pollinations — free, no key)
# ---------------------------------------------------------------------------

def _pollinations(prompt: str, out_path: str, w: int, h: int, seed: int,
                  attempts: int = 3) -> bool:
    """
    Pollinations free CDN se AI image.
    Free tier ~1 request / 5 second deta hai, isliye backoff zaroori hai.
    """
    endpoints = [
        ("https://image.pollinations.ai/prompt/", "flux"),
        ("https://image.pollinations.ai/prompt/", "turbo"),
    ]
    q = urllib.parse.quote(prompt[:900])

    for attempt in range(attempts):
        for base, model in endpoints:
            url = (f"{base}{q}?width={w}&height={h}&seed={seed}"
                   f"&nologo=true&model={model}&enhance=true")
            try:
                req = urllib.request.Request(url, headers={
                    "User-Agent": "kahani-bot/1.0 (+https://github.com/Tejas5602/youtube_automation)",
                    "Accept": "image/*",
                })
                with urllib.request.urlopen(req, timeout=120) as r:
                    data = r.read()
                if len(data) > 15000:
                    with open(out_path, "wb") as f:
                        f.write(data)
                    im = Image.open(out_path)
                    im.verify()
                    return True
                print(f"    ⚠️  {model}: chhota response ({len(data)} B)")
            except Exception as e:
                print(f"    ⚠️  {model} try {attempt+1}: {str(e)[:70]}")

        # backoff — free tier ko saans lene do
        time.sleep(min(12, 4 * (attempt + 1)))

    return False


# ---------------------------------------------------------------------------
# Procedural fallback art
# ---------------------------------------------------------------------------

def _gradient(w, h, top, bottom):
    img = Image.new("RGB", (1, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = (y / max(1, h - 1)) ** 0.85
        d.point((0, y), tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    return img.resize((w, h), Image.BILINEAR)


def _moon_layer(size, rng):
    w, h = size
    mask = Image.new("L", size, 0)
    d = ImageDraw.Draw(mask)
    r = int(min(w, h) * rng.uniform(0.045, 0.085))
    cx = int(w * rng.uniform(0.12, 0.88))
    cy = int(h * rng.uniform(0.10, 0.32))
    for i in range(16, 0, -1):
        rr = r * (1 + i * 0.28)
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=int(150 / (i * 0.9 + 1)))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(r * 0.25))
    glow = Image.new("RGB", size, (250, 244, 220))
    return mask, (cx, cy, r), glow


def _silhouette(size, rng, kind):
    """Mask banao — hills ya trees."""
    w, h = size
    mask = Image.new("L", size, 0)
    d = ImageDraw.Draw(mask)
    if kind == "hills":
        base = int(h * rng.uniform(0.60, 0.74))
        pts = [(0, h), (0, base)]
        x = 0
        while x < w:
            x += int(w * rng.uniform(0.10, 0.24))
            pts.append((min(x, w), base + int(rng.uniform(-h * 0.07, h * 0.04))))
        pts += [(w, base), (w, h)]
        d.polygon(pts, fill=255)
        return mask.filter(ImageFilter.GaussianBlur(1.5))
    # trees
    for _ in range(rng.randint(2, 5)):
        tx = int(w * rng.uniform(0.0, 1.0))
        th = int(h * rng.uniform(0.30, 0.58))
        ty = h - int(h * rng.uniform(0.0, 0.06))
        tw = max(7, int(th * 0.045))
        d.rectangle([tx - tw // 2, ty - th, tx + tw // 2, ty], fill=255)
        for _ in range(rng.randint(10, 18)):
            cx = tx + int(rng.gauss(0, th * 0.20))
            cy = ty - th + int(rng.gauss(0, th * 0.22))
            rr = int(th * rng.uniform(0.06, 0.17))
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=255)
    return mask.filter(ImageFilter.GaussianBlur(1.2))


def _fog_layer(size, rng):
    w, h = size
    layer = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(layer)
    for _ in range(rng.randint(4, 9)):
        cy = int(h * rng.uniform(0.42, 0.96))
        hh = int(h * rng.uniform(0.02, 0.09))
        d.ellipse([-w * 0.3, cy - hh, w * 1.3, cy + hh], fill=rng.randint(60, 130))
    return layer.filter(ImageFilter.GaussianBlur(int(h * 0.025)))


def _vignette(size):
    w, h = size
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(mask)
    d.ellipse([-w * 0.22, -h * 0.30, w * 1.22, h * 1.30], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(int(min(w, h) * 0.10)))
    return Image.eval(mask, lambda v: 255 - v)


def procedural(out_path: str, w: int, h: int, seed: int) -> str:
    from PIL import ImageChops

    rng = random.Random(seed)
    top, bottom, warm = PALETTES[rng.randrange(len(PALETTES))]

    # 1. sky
    base = _gradient(w, h, top, tuple(int(c * 2.2) + 12 for c in bottom))

    # 2. horizon glow
    glow_band = Image.new("RGB", (w, h), (0, 0, 0))
    gd = ImageDraw.Draw(glow_band)
    gy = int(h * rng.uniform(0.55, 0.70))
    gd.ellipse([-w * 0.4, gy - int(h * 0.16), w * 1.4, gy + int(h * 0.14)],
               fill=tuple(int(c * 0.55) for c in warm))
    glow_band = glow_band.filter(ImageFilter.GaussianBlur(int(h * 0.09)))
    base = ImageChops.add(base, glow_band, scale=1.0)

    # 3. moon
    mask, (cx, cy, r), glow_img = _moon_layer((w, h), rng)
    base = Image.composite(ImageChops.add(base, glow_img), base, mask)

    # 4. hills
    hills = _silhouette((w, h), rng, "hills")
    base = Image.composite(Image.new("RGB", (w, h), tuple(int(c * 0.30) for c in top)), base, hills)

    # 5. trees (sabse aage, sabse kala)
    trees = _silhouette((w, h), rng, "trees")
    base = Image.composite(Image.new("RGB", (w, h), (6, 5, 10)), base, trees)

    # 6. fog
    fog = _fog_layer((w, h), rng)
    base = Image.composite(Image.new("RGB", (w, h), (188, 196, 214)), base,
                           fog.point(lambda v: int(v * 0.5)))

    # 7. vignette + grain
    vig = _vignette((w, h))
    base = Image.composite(Image.new("RGB", (w, h), (0, 0, 0)), base, vig)
    noise = Image.effect_noise((w, h), 20).convert("L")
    base = Image.blend(base, base.copy().point(lambda v: min(255, int(v * 1.0 + 12))), 0.35)
    base = Image.blend(base, Image.merge("RGB", (noise, noise, noise)), 0.035)
    base = base.filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=3))

    base.save(out_path, "JPEG", quality=92)
    return out_path


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def scene_image(prompt: str, out_path: str, w: int, h: int, seed: int,
                use_ai: bool = True) -> str:
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    if use_ai:
        full = f"{prompt}, {STYLE_SUFFIX}"
        if _pollinations(full, out_path, w, h, seed):
            return "ai"
    procedural(out_path, w, h, seed)
    return "procedural"


def make_scene_set(visuals, out_dir: str, w: int, h: int, seed: int,
                   use_ai: bool = True):
    """
    Saare scenes ke images banao.
    AI image na bane to procedural — video kabhi nahi rukti.
    Returns (paths, stats)
    """
    os.makedirs(out_dir, exist_ok=True)
    paths = []
    total = len(visuals)
    ai_count, proc_count = 0, 0
    streak_fail = 0
    ai_off = not use_ai

    for i, prompt in enumerate(visuals):
        p = os.path.join(out_dir, f"scene_{i:03d}.jpg")
        if os.path.exists(p) and os.path.getsize(p) > 10000:
            paths.append(p)
            continue

        print(f"  🖼️  Scene {i+1}/{total} ...")
        ok = "procedural"
        if not ai_off:
            # har request ke beech gap (free tier rate limit)
            if i:
                time.sleep(2.0)
            ok = scene_image(prompt, p, w, h, seed + i * 977, use_ai=True)

        if ok == "ai":
            ai_count += 1
            streak_fail = 0
        else:
            proc_count += 1
            streak_fail += 1
            if not os.path.exists(p):
                scene_image(prompt, p, w, h, seed + i * 977, use_ai=False)
            if streak_fail >= 8 and not ai_off:
                ai_off = True
                print("   ⚠️  AI image service lagatar fail — baaki procedural se banayenge")

        paths.append(p)

    print(f"   images: {ai_count} AI, {proc_count} procedural")
    return paths, {"ai_images": ai_count, "procedural_images": proc_count}


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt", default="old Indian haveli at night, fog")
    ap.add_argument("--out", default="/tmp/scene.jpg")
    ap.add_argument("--w", type=int, default=1280)
    ap.add_argument("--h", type=int, default=720)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--no-ai", action="store_true")
    a = ap.parse_args()
    print(scene_image(a.prompt, a.out, a.w, a.h, a.seed, use_ai=not a.no_ai))
