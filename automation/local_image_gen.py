# -*- coding: utf-8 -*-
"""
Local AI image generation — GitHub Actions ke CPU par hi image banati hai.

Kyun: Pollinations ka free tier khatam ho gaya (HTTP 402 Payment Required).
Ab koi API key, koi signup, koi click nahi — model khud runner par chalta hai.

Model : stabilityai/sdxl-turbo  (probe se chuna — SD-Turbo grainy tha)
Speed : 4 steps, 832x480 — CPU par ~99 second per image
        (SD-Turbo 512px: 34 s par dana-dar/grainy; SDXL 4-step saaf, cinematic)
        (SDXL 2-step: 58 s — theek par halka; dreamshaper 20-step: 337 s — bahut slow)
Cost  : public repo par Actions minutes unlimited

Usage:
  python automation/local_image_gen.py --probe          # speed + sample test
  from local_image_gen import generate_batch
"""
import argparse
import json
import os
import sys
import time

from PIL import Image

MODEL = os.getenv("LOCAL_IMAGE_MODEL", "stabilityai/sdxl-turbo")
STEPS = int(os.getenv("LOCAL_IMAGE_STEPS", "4"))
BASE_W = int(os.getenv("LOCAL_IMAGE_WIDTH", "832"))
BASE_H = int(os.getenv("LOCAL_IMAGE_HEIGHT", "480"))
BASE = BASE_W  # purane callers ke liye

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_PIPE = None


def available():
    try:
        import diffusers  # noqa: F401
        import torch  # noqa: F401
        return True
    except Exception:
        return False


def load_pipeline():
    """Model ek hi baar load hota hai (har video ke liye dobara nahi)."""
    global _PIPE
    if _PIPE is not None:
        return _PIPE

    import torch
    from diffusers import AutoPipelineForText2Image

    torch.set_num_threads(max(1, (os.cpu_count() or 4)))
    print(f"  🧠 Model load: {MODEL} (CPU, {torch.get_num_threads()} threads)")

    t0 = time.time()
    pipe = AutoPipelineForText2Image.from_pretrained(
        MODEL, torch_dtype=torch.float32, safety_checker=None
    )
    pipe.set_progress_bar_config(disable=True)
    pipe.to("cpu")
    print(f"  ✅ Model ready in {time.time()-t0:.0f}s")
    _PIPE = pipe
    return pipe


def _fit(img, w, h):
    """Square output ko target aspect par crop + upscale."""
    sw, sh = img.size
    target = w / h
    if sw / sh > target:
        new_w = int(sh * target)
        left = (sw - new_w) // 2
        img = img.crop((left, 0, left + new_w, sh))
    else:
        new_h = int(sw / target)
        top = (sh - new_h) // 2
        img = img.crop((0, top, sw, top + new_h))
    return img.resize((w, h), Image.LANCZOS)


def generate_one(prompt, out_path, w, h, seed, steps=STEPS):
    import torch

    pipe = load_pipeline()
    gen = torch.Generator("cpu").manual_seed(int(seed) % (2 ** 31))
    t0 = time.time()
    result = pipe(
        prompt=prompt,
        num_inference_steps=steps,
        guidance_scale=0.0,          # turbo models: 0 chahiye
        width=BASE_W,
        height=BASE_H,
        generator=gen,
    )
    img = result.images[0]
    img = _fit(img, w, h)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    img.save(out_path, "JPEG", quality=92)
    return {"path": out_path, "seconds": round(time.time() - t0, 1), "ok": True}


def generate_batch(prompts, out_dir, w, h, seed, budget_sec=2100, steps=STEPS):
    """
    Saare prompts ke images banao.
    Returns (paths, stats). Budget khatam ho to jo bana hai wahi deta hai.
    """
    os.makedirs(out_dir, exist_ok=True)
    paths, stats = [], {"engine": "local", "model": MODEL, "made": 0,
                        "failed": 0, "seconds": 0}
    t_start = time.time()

    for i, prompt in enumerate(prompts):
        out = os.path.join(out_dir, f"scene_{i:03d}.jpg")
        if os.path.exists(out) and os.path.getsize(out) > 10000:
            paths.append(out)
            stats["made"] += 1
            continue
        if time.time() - t_start > budget_sec:
            print(f"  ⏳ Image budget khatam ({budget_sec}s) — baaki fallback se")
            stats["failed"] += len(prompts) - i
            paths.extend([""] * (len(prompts) - i))
            break
        try:
            print(f"  🎨 Image {i+1}/{len(prompts)} ... {prompt[:60]}")
            r = generate_one(prompt, out, w, h, seed + i * 977, steps)
            print(f"      ✅ {r['seconds']}s")
            paths.append(out)
            stats["made"] += 1
            stats["seconds"] += r["seconds"]
        except Exception as e:
            import traceback
            traceback.print_exc()
            print(f"      ❌ {str(e)[:120]}")
            paths.append("")
            stats["failed"] += 1

    return paths, stats


def probe():
    """Speed aur quality test — sample images state/samples mein."""
    out_dir = os.path.join(ROOT, "state", "samples")
    os.makedirs(out_dir, exist_ok=True)
    prompts = [
        "cinematic photo of a decaying Indian haveli at night, thick fog, "
        "moonlight through broken windows, horror atmosphere, film grain",
        "dark abandoned room interior, a single wooden door ajar, warm light "
        "spilling through the gap, dust in the air, cinematic, horror",
    ]
    t0 = time.time()
    res = []
    for i, p in enumerate(prompts):
        out = os.path.join(out_dir, f"probe_{i}.jpg")
        r = generate_one(p, out, 1280, 720, 1234 + i)
        res.append(r)
        print(f"  sample {i}: {r['seconds']}s -> {out}")

    total = round(time.time() - t0, 1)
    report = {
        "model": MODEL, "steps": STEPS, "base_size": f"{BASE_W}x{BASE_H}",
        "samples": res, "total_seconds": total,
        "per_image_seconds": round(sum(r["seconds"] for r in res) / max(1, len(res)), 1),
    }
    with open(os.path.join(ROOT, "state", "image_local_probe.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--probe", action="store_true")
    a = ap.parse_args()
    if not available():
        print("❌ diffusers/torch nahi hai. pip install torch diffusers transformers accelerate")
        sys.exit(2)
    if a.probe:
        probe()
    else:
        print(__doc__)
