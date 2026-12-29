# -*- coding: utf-8 -*-
"""
Image Quality Probe — kaun sa model "saaf" images deta hai, aur kitna time lagta hai.

3 configs, har ek par 2 prompt (ek jagah, ek insaan), dono 1280x720 mein upscale.
Result: state/image_quality_probe.json + state/samples/quality_*.jpg
"""
import json
import os
import sys
import time

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLES = os.path.join(ROOT, "state", "samples")
OUT = os.path.join(ROOT, "state", "image_quality_probe.json")

NEG = ("text, watermark, signature, logo, blurry, low quality, jpeg artifacts, "
       "deformed, extra limbs, extra fingers, cartoon, anime, 3d render, oversaturated")

PROMPTS = [
    "abandoned Indian haveli mansion at night, one window lit warm orange, "
    "thick fog, bare banyan tree, moonlight, cinematic film still, 35mm",

    "a young Indian man in a white kurta standing in a dark crumbling room, "
    "single shaft of light through broken roof, dust in the air, fear on his face, "
    "cinematic film still, shallow depth of field",
]

CONFIGS = [
    {"name": "sdxl_turbo_2st_768", "model": "stabilityai/sdxl-turbo",
     "steps": 2, "w": 768, "h": 448, "guidance": 0.0, "negative": ""},
    {"name": "sdxl_turbo_4st_832", "model": "stabilityai/sdxl-turbo",
     "steps": 4, "w": 832, "h": 480, "guidance": 0.0, "negative": ""},
    {"name": "dreamshaper8_20st_768", "model": "Lykon/dreamshaper-8",
     "steps": 20, "w": 768, "h": 448, "guidance": 7.0, "negative": NEG},
]


def upscale(img, w, h):
    """Target aspect par crop karke upscale (video ke liye)."""
    tw, th = 1280, 720
    ar = tw / th
    iw, ih = img.size
    if iw / ih > ar:
        nw = int(ih * ar)
        img = img.crop(((iw - nw) // 2, 0, (iw + nw) // 2, ih))
    else:
        nh = int(iw / ar)
        img = img.crop((0, (ih - nh) // 2, iw, (ih + nh) // 2))
    return img.resize((tw, th), Image.LANCZOS)


def main():
    os.makedirs(SAMPLES, exist_ok=True)
    import torch
    from diffusers import AutoPipelineForText2Image

    torch.set_num_threads(os.cpu_count() or 4)
    results = {"configs": [], "torch": torch.__version__}

    for cfg in CONFIGS:
        print(f"\n=== {cfg['name']} ({cfg['model']}) ===", flush=True)
        t0 = time.time()
        try:
            pipe = AutoPipelineForText2Image.from_pretrained(
                cfg["model"], torch_dtype=torch.float32, safety_checker=None)
            pipe = pipe.to("cpu")
            pipe.set_progress_bar_config(disable=True)
            load_s = round(time.time() - t0, 1)
        except Exception as e:
            print(f"  ❌ load fail: {str(e)[:200]}")
            results["configs"].append({"name": cfg["name"], "error": str(e)[:300]})
            continue

        per, files = [], []
        for i, prompt in enumerate(PROMPTS):
            t1 = time.time()
            kw = {"num_inference_steps": cfg["steps"], "guidance_scale": cfg["guidance"]}
            if cfg["negative"]:
                kw["negative_prompt"] = cfg["negative"]
            try:
                img = pipe(prompt=prompt, height=cfg["h"], width=cfg["w"],
                           generator=torch.Generator("cpu").manual_seed(1000 + i),
                           **kw).images[0]
                sec = round(time.time() - t1, 1)
                out = os.path.join(SAMPLES, f"quality_{cfg['name']}_{i}.jpg")
                upscale(img.convert("RGB"), cfg["w"], cfg["h"]).save(out, quality=92)
                per.append(sec)
                files.append(out)
                print(f"  ✅ {i}: {sec}s -> {out}", flush=True)
            except Exception as e:
                print(f"  ❌ gen fail {i}: {str(e)[:150]}", flush=True)

        results["configs"].append({
            "name": cfg["name"], "model": cfg["model"], "steps": cfg["steps"],
            "size": f"{cfg['w']}x{cfg['h']}", "load_seconds": load_s,
            "per_image_seconds": per, "avg_seconds": round(sum(per) / len(per), 1) if per else 0,
            "samples": files,
            "est_19_images_min": round(sum(per) / len(per) * 19 / 60, 1) if per else None,
        })
        del pipe
        try:
            import gc
            gc.collect()
        except Exception:
            pass

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print("\n📄", OUT)


if __name__ == "__main__":
    main()
