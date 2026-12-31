# -*- coding: utf-8 -*-
"""
Render a 3D shot into an MP4 without the skill's --video mode.

Kyun: unka video mode runner par turant exit ho raha hai (log bhi nahi likhta).
Unka --stills mode kaam karta hai — ek hi page, har timestamp par PNG — isliye
hum khud timestamps ki list dete hain aur frames khud ffmpeg se jodte hain.

Cost (measured): 640x360, n=1 -> ~0.3 s per picture after the first (first ~80 s
mein shader compile hota hai).

Usage:
  python automation/render_anim.py --shot haveli_gate --fps 24 --seconds 8 \
      --size 640x360 --n 1 --out out/haveli_gate.mp4
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.getenv("SKILL_DIR", os.path.join(ROOT, "_skill", "skills", "3d-animator-lite"))
SHOTS = os.path.join(ROOT, "automation", "anim_shots")


def which_ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


def render(shot: str, fps: int, seconds: float, size: str, n: int,
           out_path: str, workdir: str = "", q: str = "") -> dict:
    if not os.path.isdir(SKILL):
        raise SystemExit(f"skill nahi mila: {SKILL}\npehle: git clone https://github.com/codesiddhant/3d-animator-lite _skill")

    # shot ek folder ho sakta hai, ya ek .js file (look wrapper)
    if os.path.isfile(shot):
        shot_target = os.path.abspath(shot)
    else:
        cand = shot if os.path.isdir(shot) else os.path.join(SHOTS, shot)
        if not os.path.isdir(cand):
            raise SystemExit(f"shot nahi mila: {shot}")
        shot_target = cand

    total = int(round(seconds * fps))
    times = [round(i / fps, 4) for i in range(total)]
    stamp = ",".join(f"{t:.4f}".rstrip("0").rstrip(".") if t else "0" for t in times)

    work = workdir or tempfile.mkdtemp(prefix="anim_")
    os.makedirs(work, exist_ok=True)

    cmd = ["node", "render.mjs", f"--stills={stamp}", f"--n={n}", f"--size={size}",
           shot_target, f"--out={work}", "--keep"]
    if q:
        # node ke baad, render.mjs se pehle — index 1 par daalne se node ise apna
        # option samajh leta hai ("bad option: --q=...")
        cmd.insert(cmd.index("render.mjs") + 1, f"--q={q}")
    print(f"  🎬 rendering {total} pictures ({seconds}s @ {fps}fps, {size}, n={n})")
    t0 = time.time()
    r = subprocess.run(cmd, cwd=SKILL, capture_output=True, text=True, timeout=7200)
    dur = time.time() - t0
    log = (r.stdout or "") + (r.stderr or "")

    frames = []
    for f in os.listdir(work):
        m = re.match(r"still_([\d.]+)\.png$", f)
        if m:
            frames.append((float(m.group(1)), os.path.join(work, f)))
    frames.sort()

    if len(frames) < 2:
        raise SystemExit(f"❌ koi picture nahi bani ({len(frames)})\n{log[-1500:]}")

    # sequential names -> ffmpeg
    seq = os.path.join(work, "seq")
    os.makedirs(seq, exist_ok=True)
    for i, (_, p) in enumerate(frames):
        shutil.copy(p, os.path.join(seq, f"{i:05d}.png"))

    ff = which_ffmpeg()
    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
    j = subprocess.run([ff, "-y", "-v", "error", "-framerate", str(fps),
                        "-i", os.path.join(seq, "%05d.png"),
                        "-vf", "scale=out_color_matrix=bt709:out_range=tv",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                        "-pix_fmt", "yuv420p",
                        "-color_primaries", "bt709", "-color_trc", "bt709",
                        "-colorspace", "bt709", "-movflags", "+faststart",
                        out_path], capture_output=True, text=True)
    if not os.path.exists(out_path):
        raise SystemExit(f"❌ ffmpeg fail:\n{j.stderr[-1200:]}")

    mb = os.path.getsize(out_path) / 1e6
    print(f"  ✅ {out_path}  {len(frames)} frames, {mb:.1f} MB, {dur:.0f}s render "
          f"({dur/max(1,len(frames)):.2f} s/frame)")

    return {
        "shot": os.path.basename(shot_target), "frames": len(frames),
        "render_seconds": round(dur, 1),
        "seconds_per_frame": round(dur / len(frames), 3),
        "size": size, "fps": fps, "n": n, "mb": round(mb, 2),
        "out": out_path,
        "errors": [l for l in log.splitlines() if "Error" in l or "gave up" in l][:5],
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--shot", default="haveli_gate")
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--seconds", type=float, default=8)
    ap.add_argument("--size", default="640x360")
    ap.add_argument("--n", type=int, default=1)
    ap.add_argument("--out", default="out/anim.mp4")
    ap.add_argument("--meta", default="", help="json report kahan likhe")
    ap.add_argument("--q", default="", help='shot ke params, e.g. "look=room"')
    a = ap.parse_args()

    res = render(a.shot, a.fps, a.seconds, a.size, a.n, a.out, q=a.q)
    if a.meta:
        os.makedirs(os.path.dirname(os.path.abspath(a.meta)) or ".", exist_ok=True)
        with open(a.meta, "w", encoding="utf-8") as f:
            json.dump(res, f, indent=2)
    print(json.dumps(res, indent=2))
