"""
Shorts Maker — Long video se 3 Shorts kaato (yt-shorts skill).
Har long video mein 3 Shorts chhupe hain: Hook, Climax, Twist.

Usage:
  python3 automation/shorts_maker.py --video output/.../video.mp4 --audio output/.../audio.mp3 --output output/.../shorts/
"""
import argparse
import os
import subprocess
import sys

try:
    import imageio_ffmpeg
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
except ImportError:
    FFMPEG = "ffmpeg"


def get_duration(path: str) -> float:
    try:
        result = subprocess.run([FFMPEG, "-i", path], capture_output=True, text=True, timeout=10)
        import re
        m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", result.stderr)
        if m:
            return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    except Exception:
        pass
    return 360.0  # 6 min default


def make_short(video_path: str, audio_path: str, start: float, duration: float,
               output_path: str, title: str = ""):
    """Ek Short kaato: vertical 9:16 crop + audio."""
    # 9:16 vertical crop (center)
    vf = "crop=ih*9/16:ih,scale=720:1280"
    cmd = [
        FFMPEG, "-y",
        "-ss", str(start), "-i", video_path,
        "-ss", str(start), "-i", audio_path,
        "-t", str(duration),
        "-vf", vf,
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-shortest",
        output_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if os.path.exists(output_path):
        size = os.path.getsize(output_path) / (1024 * 1024)
        print(f"  ✅ Short: {output_path} ({size:.1f} MB, {duration:.0f}s)")
        return output_path
    else:
        print(f"  ❌ Short fail: {result.stderr[-500:]}")
        return ""


def make_shorts_from_long(video_path: str, audio_path: str, output_dir: str, title: str = ""):
    """Long video se 3 Shorts banao."""
    os.makedirs(output_dir, exist_ok=True)
    duration = get_duration(video_path)
    print(f"📹 Long video: {duration:.0f}s — 3 Shorts nikal raha hoon...")

    # 3 Shorts: Hook (0-30s), Climax (middle 45s), Twist (end-60s)
    shorts = [
        {"name": "short_1_hook.mp4", "start": 0, "duration": 30, "label": "Hook"},
        {"name": "short_2_climax.mp4", "start": max(0, duration * 0.5 - 22), "duration": 45, "label": "Climax"},
        {"name": "short_3_twist.mp4", "start": max(0, duration - 60), "duration": 45, "label": "Twist"},
    ]

    results = []
    for s in shorts:
        print(f"  ✂️  {s['label']} ({s['start']:.0f}s - {s['start'] + s['duration']:.0f}s)...")
        out = os.path.join(output_dir, s["name"])
        result = make_short(video_path, audio_path, s["start"], s["duration"], out, title)
        if result:
            results.append(result)

    print(f"\n✅ {len(results)} Shorts ready: {output_dir}")
    print(f"   Ab inhe YouTube Shorts ke roop mein upload karo (vertical, <60s)")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Shorts Maker")
    parser.add_argument("--video", required=True)
    parser.add_argument("--audio", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--title", default="")
    args = parser.parse_args()
    make_shorts_from_long(args.video, args.audio, args.output, args.title)
