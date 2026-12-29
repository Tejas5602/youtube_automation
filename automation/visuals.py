# -*- coding: utf-8 -*-
"""
Visuals — har scene ke liye image.

1. Pollinations AI (free, koi API key nahi) se cinematic AI art
2. Fail ho to PIL se moody procedural art (kahani kabhi rukti nahi)

Dono ka size video ke hisaab se (1920x1080 ya 1080x1920).
"""
import hashlib
import json
import math
import os
import random
import time
import urllib.parse
import urllib.request

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "assets", "fonts")

STYLE_SUFFIX = ("cinematic film still, Indian horror story, night, deep shadows, "
                "thick fog, moody teal and amber lighting, photorealistic, "
                "sharp focus, fine detail, 35mm")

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

MODEL_CACHE = None


def _pollinations_models():
    """Pollinations ne flux/turbo hata diye (Dec 2026) — jo hai wahi use karo."""
    global MODEL_CACHE
    if MODEL_CACHE is not None:
        return MODEL_CACHE
    models = []
    try:
        req = urllib.request.Request("https://image.pollinations.ai/models",
                                     headers={"User-Agent": "kahani-bot/1.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            models = json.loads(r.read().decode("utf-8"))
    except Exception as e:
        print(f"    ⚠️  model list nahi mili: {str(e)[:60]}")
    if not isinstance(models, list) or not models:
        models = ["sana"]
    # jo better lagta hai use pehle
    models.sort(key=lambda m: (0 if "flux" in m or "sana" in m else 1))
    MODEL_CACHE = models
    print(f"    🎨 Pollinations models: {models}")
    return models


def _pollinations(prompt: str, out_path: str, w: int, h: int, seed: int,
                  attempts: int = 3) -> bool:
    """
    Pollinations free CDN se AI image.
    Free tier dheema hai (~1 request / 5 s), isliye backoff zaroori hai.
    """
    q = urllib.parse.quote(prompt[:900])

    for attempt in range(attempts):
        for model in _pollinations_models():
            url = (f"https://image.pollinations.ai/prompt/{q}"
                   f"?width={w}&height={h}&seed={seed}&nologo=true&model={model}")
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
                    Image.open(out_path).verify()
                    return True
                print(f"    ⚠️  {model}: chhota response ({len(data)} B)")
            except Exception as e:
                print(f"    ⚠️  {model} try {attempt+1}: {str(e)[:70]}")

        time.sleep(min(12, 4 * (attempt + 1)))   # backoff

    return False


# ---------------------------------------------------------------------------
# Procedural fallback art — har beat ke liye alag composition
# (AI image na mile to bhi scene kahani jaisa lage, generic wallpaper nahi)
# ---------------------------------------------------------------------------

def _gradient(w, h, top, bottom):
    img = Image.new("RGB", (1, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = (y / max(1, h - 1)) ** 0.85
        d.point((0, y), tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    return img.resize((w, h), Image.BILINEAR)


def _scene_kind(prompt):
    """Prompt ke shabdon se composition chuno."""
    p = (prompt or "").lower()
    rules = [
        (("temple",), "temple"),
        (("crowd", "villagers", "police"), "crowd"),
        (("mirror",), "mirror"),
        (("registers", "letters", "table"), "table"),
        (("chest", "object on the floor", "old object"), "object"),
        (("haveli", "mansion", "gate"), "haveli"),
        (("room", "bed", "ceiling", "door"), "interior"),
        (("wall", "shadow on a wall"), "wall_shadow"),
        (("torch", "walking", "young man", "woman in the shadows"), "figure"),
        (("village street", "village house", "courtyard", "lit window"), "village"),
        (("path", "road", "moonlit"), "path"),
    ]
    for keys, kind in rules:
        if any(k in p for k in keys):
            return kind
    return "path"


def _person(d, cx, base_y, height, colour=255):
    """Ek insaan ka silhouette."""
    hh = height
    head_r = max(3, int(hh * 0.11))
    d.ellipse([cx - head_r, base_y - hh, cx + head_r, base_y - hh + 2 * head_r], fill=colour)
    shoulder_y = base_y - hh + int(2.2 * head_r)
    d.polygon([(cx - int(hh * 0.16), shoulder_y),
               (cx + int(hh * 0.16), shoulder_y),
               (cx + int(hh * 0.11), base_y - int(hh * 0.30)),
               (cx - int(hh * 0.11), base_y - int(hh * 0.30))], fill=colour)
    leg_w = max(2, int(hh * 0.05))
    d.rectangle([cx - int(hh * 0.10), base_y - int(hh * 0.32),
                 cx - int(hh * 0.10) + leg_w, base_y], fill=colour)
    d.rectangle([cx + int(hh * 0.10) - leg_w, base_y - int(hh * 0.32),
                 cx + int(hh * 0.10), base_y], fill=colour)


def _compose(kind, w, h, rng):
    """(silhouette_mask, light_mask) banao."""
    sil = Image.new("L", (w, h), 0)
    light = Image.new("L", (w, h), 0)
    ds, dl = ImageDraw.Draw(sil), ImageDraw.Draw(light)
    horizon = int(h * rng.uniform(0.62, 0.74))

    if kind == "haveli":
        bw = int(w * rng.uniform(0.52, 0.70))
        bx = (w - bw) // 2
        bh = int(h * rng.uniform(0.34, 0.44))
        top = horizon - bh
        ds.rectangle([bx, top, bx + bw, horizon], fill=255)
        for i in range(2):
            dx = bx + int(bw * (0.18 + 0.52 * i))
            dr = int(bw * 0.13)
            ds.ellipse([dx - dr, top - dr, dx + dr, top + dr], fill=255)
            ds.rectangle([dx - 4, top - dr - int(h * 0.05), dx + 4, top], fill=255)
        for i in range(6):
            wx = bx + int(bw * (0.12 + 0.13 * i))
            d = rng.random()
            if d < 0.45:
                dl.rectangle([wx, top + int(bh * 0.35), wx + int(bw * 0.05),
                              top + int(bh * 0.55)], fill=rng.randint(150, 255))
        dl.rectangle([bx + int(bw * 0.44), horizon - int(bh * 0.32),
                      bx + int(bw * 0.56), horizon], fill=180)   # khula darwaza
        ds.rectangle([0, horizon, w, h], fill=255)

    elif kind == "village":
        ds.rectangle([0, horizon, w, h], fill=255)
        for i in range(4):
            hw = int(w * rng.uniform(0.13, 0.22))
            hx = int(w * rng.uniform(0.0, 0.95)) - hw // 2
            hh = int(h * rng.uniform(0.12, 0.22))
            ds.rectangle([hx, horizon - hh, hx + hw, horizon], fill=255)
            ds.polygon([(hx - 6, horizon - hh), (hx + hw + 6, horizon - hh),
                        (hx + hw // 2, horizon - hh - int(hh * 0.45))], fill=255)
            if rng.random() < 0.6:
                dl.rectangle([hx + hw // 2 - 5, horizon - int(hh * 0.62),
                              hx + hw // 2 + 5, horizon - int(hh * 0.40)], fill=220)

    elif kind == "interior":
        ds.rectangle([0, 0, w, h], fill=110)
        inset_x, inset_y = int(w * 0.12), int(h * 0.10)
        dl.rectangle([inset_x, inset_y, w - inset_x, h], fill=45)     # kamra thoda roshan
        door_w = int(w * 0.20)
        door_x = int(w * rng.uniform(0.18, 0.62))
        ds.rectangle([door_x, int(h * 0.30), door_x + door_w, h], fill=255)
        dl.rectangle([door_x + 6, int(h * 0.30) + 6, door_x + door_w - 6, h], fill=0)
        # darwaze ki darar se roshni
        dl.polygon([(door_x + door_w - 4, int(h * 0.32)), (door_x + door_w + int(w * 0.10), h),
                    (door_x + door_w + int(w * 0.02), h)], fill=200)
        ds.rectangle([0, 0, w, int(h * 0.06)], fill=255)

    elif kind == "wall_shadow":
        ds.rectangle([0, 0, w, h], fill=90)
        cx, cy = int(w * rng.uniform(0.35, 0.65)), int(h * rng.uniform(0.35, 0.52))
        bh = int(h * 0.52)
        ds.ellipse([cx - int(bh * 0.16), cy - int(bh * 0.30),
                    cx + int(bh * 0.16), cy + int(bh * 0.02)], fill=255)
        ds.polygon([(cx - int(bh * 0.26), cy + int(bh * 0.04)),
                    (cx + int(bh * 0.26), cy + int(bh * 0.04)),
                    (cx + int(bh * 0.34), h), (cx - int(bh * 0.34), h)], fill=255)
        for ex in (-int(bh * 0.07), int(bh * 0.05)):
            dl.ellipse([cx + ex, cy - int(bh * 0.10),
                        cx + ex + int(bh * 0.045), cy - int(bh * 0.06)], fill=230)

    elif kind == "figure":
        ds.rectangle([0, horizon, w, h], fill=255)
        cx = int(w * rng.uniform(0.30, 0.70))
        _person(ds, cx, horizon, int(h * rng.uniform(0.30, 0.40)))
        # torch ki roshni
        dl.polygon([(cx + 8, horizon - int(h * 0.26)),
                    (cx + int(w * 0.42), horizon - int(h * 0.05)),
                    (cx + int(w * 0.42), horizon + int(h * 0.06)),
                    (cx + 8, horizon - int(h * 0.18))], fill=rng.randint(150, 210))
        for _ in range(3):
            tx = int(w * rng.uniform(0, 1))
            th = int(h * rng.uniform(0.20, 0.42))
            ds.rectangle([tx - 6, horizon - th, tx + 6, horizon], fill=255)

    elif kind == "crowd":
        ds.rectangle([0, horizon, w, h], fill=255)
        bw = int(w * 0.8)
        ds.rectangle([(w - bw) // 2, horizon - int(h * 0.22),
                      (w + bw) // 2, horizon], fill=255)
        n = rng.randint(4, 6)
        for i in range(n):
            cx = int(w * (0.12 + 0.76 * i / max(1, n - 1)) + rng.uniform(-14, 14))
            _person(ds, cx, horizon + int(h * 0.02), int(h * rng.uniform(0.20, 0.28)))

    elif kind == "temple":
        ds.rectangle([0, horizon, w, h], fill=255)
        bw = int(w * 0.34)
        bx = (w - bw) // 2
        ds.rectangle([bx, horizon - int(h * 0.10), bx + bw, horizon], fill=255)
        cx = w // 2
        for i in range(4):
            hh = int(h * (0.10 - 0.018 * i))
            half = int(bw * (0.42 - 0.08 * i))
            y2 = horizon - int(h * 0.10) - int(h * 0.09 * i)
            ds.polygon([(cx - half, y2), (cx + half, y2), (cx, y2 - hh)], fill=255)
        dl.ellipse([cx - 22, horizon - int(h * 0.09), cx + 22, horizon - int(h * 0.02)], fill=240)
        dl.ellipse([cx - int(w * 0.28), horizon - int(h * 0.30),
                    cx + int(w * 0.28), horizon + int(h * 0.10)], fill=70)

    elif kind == "mirror":
        ds.rectangle([0, 0, w, h], fill=100)
        mw = int(w * rng.uniform(0.26, 0.36))
        mh = int(mw * 1.45)
        mx, my = (w - mw) // 2, int(h * rng.uniform(0.18, 0.28))
        ds.rounded_rectangle([mx - 10, my - 10, mx + mw + 10, my + mh + 10], 18, fill=255)
        dl.rounded_rectangle([mx + 8, my + 8, mx + mw - 8, my + mh - 8], 12, fill=55)
        for _ in range(7):
            x1 = mx + int(mw * rng.random())
            y1 = my + int(mh * rng.random())
            ds.line([x1, y1, x1 + int(mw * rng.uniform(-0.35, 0.35)),
                     y1 + int(mh * rng.uniform(-0.30, 0.30))], fill=255, width=3)

    elif kind == "object":
        ds.rectangle([0, int(h * 0.72), w, h], fill=255)
        cx, cy = int(w * rng.uniform(0.35, 0.65)), int(h * 0.70)
        ow, oh = int(w * 0.07), int(h * 0.06)
        ds.rectangle([cx - ow, cy - oh, cx + ow, cy], fill=255)
        dl.ellipse([cx - int(w * 0.16), cy - int(h * 0.14),
                    cx + int(w * 0.16), cy + int(h * 0.05)], fill=150)
        dl.rectangle([cx - ow, cy - oh, cx + ow, cy], fill=250)

    elif kind == "table":
        ds.rectangle([0, int(h * 0.66), w, h], fill=255)
        for _ in range(9):
            px = int(w * rng.uniform(0.12, 0.88))
            py = int(h * rng.uniform(0.52, 0.66))
            ds.rectangle([px - int(w * 0.05), py - int(h * 0.02),
                          px + int(w * 0.05), py + int(h * 0.02)], fill=255)
        dl.ellipse([int(w * 0.28), int(h * 0.28), int(w * 0.72), int(h * 0.68)], fill=120)

    else:  # path
        ds.polygon([(int(w * 0.44), horizon), (int(w * 0.56), horizon),
                    (int(w * 0.86), h), (int(w * 0.14), h)], fill=255)
        for _ in range(rng.randint(3, 6)):
            tx = int(w * rng.uniform(-0.05, 1.0))
            th = int(h * rng.uniform(0.26, 0.50))
            ty = horizon + int(h * 0.04)
            tw = max(5, int(th * 0.045))
            ds.rectangle([tx - tw // 2, ty - th, tx + tw // 2, ty], fill=255)
            for _ in range(rng.randint(8, 15)):
                cx = tx + int(rng.gauss(0, th * 0.20))
                cy = ty - th + int(rng.gauss(0, th * 0.22))
                rr = int(th * rng.uniform(0.06, 0.16))
                ds.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=255)

    return sil, light, horizon


def _vignette(size):
    w, h = size
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(mask)
    d.ellipse([-w * 0.22, -h * 0.30, w * 1.22, h * 1.30], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(int(min(w, h) * 0.10)))
    return Image.eval(mask, lambda v: 255 - v)


def _fog_layer(size, rng, horizon):
    w, h = size
    layer = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(layer)
    for _ in range(rng.randint(3, 6)):
        cy = int(horizon + h * rng.uniform(-0.02, 0.22))
        hh = int(h * rng.uniform(0.02, 0.07))
        d.ellipse([-w * 0.3, cy - hh, w * 1.3, cy + hh], fill=rng.randint(60, 120))
    return layer.filter(ImageFilter.GaussianBlur(int(h * 0.022)))


def procedural(out_path: str, w: int, h: int, seed: int, prompt: str = "") -> str:
    from PIL import ImageChops

    rng = random.Random(seed)
    kind = _scene_kind(prompt)
    top, bottom, warm = PALETTES[rng.randrange(len(PALETTES))]
    indoor = kind in ("interior", "mirror", "table", "wall_shadow")

    # 1. sky / base
    base = _gradient(w, h, top, tuple(int(c * 2.0) + 12 for c in bottom))

    # 2. horizon glow
    glow = Image.new("RGB", (w, h), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gy = int(h * rng.uniform(0.55, 0.70))
    gd.ellipse([-w * 0.4, gy - int(h * 0.16), w * 1.4, gy + int(h * 0.14)],
               fill=tuple(int(c * (0.35 if indoor else 0.55)) for c in warm))
    base = ImageChops.add(base, glow.filter(ImageFilter.GaussianBlur(int(h * 0.09))))

    # 3. moon (andhere kamre mein nahi)
    if not indoor:
        mask = Image.new("L", (w, h), 0)
        md = ImageDraw.Draw(mask)
        r = int(min(w, h) * rng.uniform(0.045, 0.080))
        cx, cy = int(w * rng.uniform(0.12, 0.88)), int(h * rng.uniform(0.10, 0.30))
        for i in range(16, 0, -1):
            rr = r * (1 + i * 0.28)
            md.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=int(150 / (i * 0.9 + 1)))
        md.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(r * 0.25))
        base = Image.composite(ImageChops.add(base, Image.new("RGB", (w, h), (250, 244, 220))),
                               base, mask)

    # 4. composition
    sil, light, horizon = _compose(kind, w, h, rng)
    base = Image.composite(Image.new("RGB", (w, h), (7, 6, 11)), base,
                           sil.filter(ImageFilter.GaussianBlur(1.1)))

    light_rgb = Image.new("RGB", (w, h), (255, 236, 190))
    lit = ImageChops.multiply(light_rgb, light.convert("RGB"))
    base = ImageChops.add(base, lit.filter(ImageFilter.GaussianBlur(int(h * 0.012))))

    # 5. fog + vignette + grain
    fog = _fog_layer((w, h), rng, horizon)
    base = Image.composite(Image.new("RGB", (w, h), (188, 196, 214)), base,
                           fog.point(lambda v: int(v * 0.45)))
    base = Image.composite(Image.new("RGB", (w, h), (0, 0, 0)), base, _vignette((w, h)))
    noise = Image.effect_noise((w, h), 20).convert("L")
    base = Image.blend(base, Image.merge("RGB", (noise, noise, noise)), 0.035)
    base = base.filter(ImageFilter.UnsharpMask(radius=2, percent=55, threshold=3))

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
    procedural(out_path, w, h, seed, prompt)
    return "procedural"


def _try_local():
    """Local SD-Turbo available hai kya (diffusers + torch installed)."""
    try:
        from local_image_gen import available
        return bool(available())
    except Exception:
        return False


def make_scene_set(visuals, out_dir: str, w: int, h: int, seed: int,
                   use_ai: bool = True):
    """
    Saare scenes ke images banao. Image engine priority:

      1. LOCAL  — SD-Turbo runner ke CPU par (no key, no billing)  <- default
      2. CDN    — Pollinations, agar POLLINATIONS_TOKEN secret mila ho
      3. ART    — designed scene art (AI ke bina bhi kahani jaisa lage)

    Returns (paths, stats)
    """
    import os as _os

    os.makedirs(out_dir, exist_ok=True)
    prefer = (_os.getenv("IMAGE_ENGINE") or "auto").lower()

    local_ok = use_ai and prefer in ("auto", "local") and _try_local()
    cdn_ok = use_ai and prefer in ("auto", "cdn", "pollinations") and bool(
        _os.getenv("POLLINATIONS_TOKEN", "").strip())

    if local_ok:
        print("   🧠 engine: local SD-Turbo (CPU)")
    elif cdn_ok:
        print("   ☁️  engine: Pollinations (token mila)")
    else:
        print("   🎨 engine: designed scene art")
        if use_ai and prefer in ("auto", "local") and not _try_local():
            print("      (local AI ke liye: pip install torch diffusers transformers accelerate)")

    paths = []
    total = len(visuals)
    ai_count, proc_count = 0, 0
    local_fails, streak_fail = 0, 0

    for i, prompt in enumerate(visuals):
        p = os.path.join(out_dir, f"scene_{i:03d}.jpg")
        if os.path.exists(p) and os.path.getsize(p) > 10000:
            paths.append(p)
            ai_count += 1
            continue

        print(f"  🖼️  Scene {i+1}/{total} ...")

        ok = "art"

        # --- 1. local model
        if local_ok:
            try:
                from local_image_gen import generate_one
                generate_one(f"{prompt}, {STYLE_SUFFIX}", p, w, h, seed + i * 977)
                ok = "local"
                local_fails = 0
            except Exception as e:
                local_fails += 1
                print(f"      ⚠️  local fail: {str(e)[:90]}")
                if local_fails >= 3:
                    local_ok = False
                    print("      ⚠️  local engine band — fallback par ja rahe hain")

        # --- 2. CDN (agar token hai)
        if ok == "art" and cdn_ok:
            if i:
                time.sleep(2.0)
            ok = "cdn" if scene_image(prompt, p, w, h, seed + i * 977, use_ai=True) == "ai" else "art"

        # --- 3. designed art
        if ok == "art":
            if not (os.path.exists(p) and os.path.getsize(p) > 10000):
                scene_image(prompt, p, w, h, seed + i * 977, use_ai=False)
            proc_count += 1
            streak_fail += 1
        else:
            ai_count += 1
            streak_fail = 0

        paths.append(p)

    stats = {"ai_images": ai_count, "procedural_images": proc_count,
             "engine": "local" if ai_count and local_ok else
                       ("cdn" if ai_count and cdn_ok else "art")}
    print(f"   images: {ai_count} AI, {proc_count} designed art  [{stats['engine']}]")
    return paths, stats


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
