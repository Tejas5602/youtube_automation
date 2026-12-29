"""
Video Maker — Slideshow video + Hindi audio + subtitles.
ffmpeg (imageio-ffmpeg bundled) se bina system ffmpeg ke kaam karta hai.
"""
import os
import subprocess
import sys
import textwrap

sys.path.insert(0, os.path.dirname(__file__))
from config import VIDEO_WIDTH, VIDEO_HEIGHT, FPS

try:
    from PIL import Image, ImageDraw, ImageFont
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

try:
    import imageio_ffmpeg
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
    HAS_FFMPEG = True
except ImportError:
    FFMPEG = "ffmpeg"
    HAS_FFMPEG = False


def _get_audio_duration(audio_path: str) -> float:
    """Audio ki duration nikalo."""
    try:
        result = subprocess.run(
            [FFMPEG, "-i", audio_path],
            capture_output=True, text=True, timeout=10
        )
        for line in result.stderr.split("\n"):
            if "Duration" in line:
                import re
                m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", line)
                if m:
                    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    except Exception:
        pass
    return 60.0  # default


def _make_slide(text: str, output_path: str, bg_color=(25, 15, 35), text_color=(255, 240, 200)):
    """Ek slide image banao (kahani ka text + dark bg)."""
    img = Image.new("RGB", (VIDEO_WIDTH, VIDEO_HEIGHT), bg_color)
    draw = ImageDraw.Draw(img)

    # Subtle gradient
    for y in range(VIDEO_HEIGHT):
        factor = 1 - (y / VIDEO_HEIGHT) * 0.3
        r = int(bg_color[0] * factor)
        g = int(bg_color[1] * factor)
        b = int(bg_color[2] * factor)
        draw.line([(0, y), (VIDEO_WIDTH, y)], fill=(r, g, b))

    # Font
    font = None
    for path in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                 "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"]:
        if os.path.exists(path):
            try:
                font = ImageFont.truetype(path, 52)
                break
            except Exception:
                continue
    if font is None:
        font = ImageFont.load_default()

    # Text wrap
    lines = textwrap.wrap(text, width=35)
    if len(lines) > 8:
        lines = lines[:8]

    total_h = len(lines) * 70
    start_y = (VIDEO_HEIGHT - total_h) // 2

    for i, line in enumerate(lines):
        bbox = draw.textbbox((0, 0), line, font=font)
        w = bbox[2] - bbox[0]
        x = (VIDEO_WIDTH - w) // 2
        y = start_y + i * 70
        draw.text((x + 3, y + 3), line, fill=(0, 0, 0), font=font)
        draw.text((x, y), line, fill=text_color, font=font)

    img.save(output_path, "JPEG", quality=88)


def make_video(script_text: str, audio_path: str, output_path: str, title: str = "") -> str:
    """
    Slideshow video banao: har sentence = 1 slide, audio ke saath.
    """
    if not HAS_PIL:
        print("  ❌ PIL nahi hai")
        return ""

    duration = _get_audio_duration(audio_path)
    print(f"  🎬 Video bana raha hoon... (audio: {duration:.0f}s)")

    # Script se sentences nikalo
    clean = []
    for line in script_text.split("\n"):
        line = line.strip()
        if not line or line.startswith("#") or line.startswith("##"):
            continue
        if line.startswith("[") and "]" in line:
            line = line.split("]", 1)[1].strip()
        if line:
            clean.append(line)

    full_text = " ".join(clean)
    # Sentences mein todo
    import re
    sentences = re.split(r'(?<=[.!?।])\s+', full_text)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 10]

    if not sentences:
        sentences = [title or "Kahani Suno", "Ek baar ki baat hai...", "Kahani kaisi lagi?"]

    # Slides banao
    import tempfile
    tmpdir = tempfile.mkdtemp(prefix="yt_video_")
    slide_paths = []
    slide_duration = duration / len(sentences)

    for i, sent in enumerate(sentences):
        slide_path = os.path.join(tmpdir, f"slide_{i:04d}.jpg")
        _make_slide(sent, slide_path)
        slide_paths.append(slide_path)

    # Slides se video banao (ffmpeg concat)
    concat_list = os.path.join(tmpdir, "concat.txt")
    with open(concat_list, "w") as f:
        for sp in slide_paths:
            f.write(f"file '{sp}'\n")
            f.write(f"duration {slide_duration}\n")
        # Last slide repeat (ffmpeg concat requirement)
        f.write(f"file '{slide_paths[-1]}'\n")

    silent_video = os.path.join(tmpdir, "silent.mp4")
    subprocess.run([
        FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", concat_list,
        "-vf", f"scale={VIDEO_WIDTH}:{VIDEO_HEIGHT},fps={FPS}",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", silent_video
    ], capture_output=True)

    # Audio mix karo
    if os.path.exists(silent_video) and os.path.exists(audio_path):
        subprocess.run([
            FFMPEG, "-y", "-i", silent_video, "-i", audio_path,
            "-c:v", "copy", "-c:a", "aac", "-shortest", output_path
        ], capture_output=True)

    if os.path.exists(output_path):
        size_mb = os.path.getsize(output_path) / (1024 * 1024)
        print(f"  ✅ Video ready: {output_path} ({size_mb:.1f} MB, {len(sentences)} slides)")
        # Cleanup
        import shutil
        shutil.rmtree(tmpdir, ignore_errors=True)
        return output_path
    else:
        print(f"  ❌ Video fail. Silent video: {silent_video}")
        return ""


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Video Maker")
    parser.add_argument("--script", required=True)
    parser.add_argument("--audio", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--title", default="")
    args = parser.parse_args()
    text = open(args.script, encoding="utf-8").read()
    make_video(text, args.audio, args.output, args.title)
