# -*- coding: utf-8 -*-
"""
Cinematic Video Builder — AI images + Ken Burns motion + burned Hindi captions
+ narration. 16:9 long video aur 9:16 Shorts dono.

ffmpeg (imageio-ffmpeg) mein libass hai, isliye Devanagari captions sahi
shape hoke burn hote hain. Font repo ke andar hai, koi system install nahi.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PIL import Image, ImageDraw, ImageFont, ImageFilter

try:
    import imageio_ffmpeg
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
except Exception:  # pragma: no cover
    FFMPEG = "ffmpeg"

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_DIR = os.path.join(ROOT, "assets", "fonts")
FONT_BOLD = os.path.join(FONT_DIR, "NotoSansDevanagari-Bold.ttf")
FONT_REG = os.path.join(FONT_DIR, "NotoSansDevanagari-Regular.ttf")
FONT_LATIN_BOLD = os.path.join(FONT_DIR, "NotoSans-Bold.ttf")
FONT_LATIN_REG = os.path.join(FONT_DIR, "NotoSans-Regular.ttf")

_DEVANAGARI = re.compile(r"[\u0900-\u097F]")

FPS = 24
CHANNEL_TAG = "Kahani Ka Pitara"


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def probe_duration(path):
    try:
        out = subprocess.run([FFMPEG, "-i", path], capture_output=True, text=True, timeout=30)
        m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", out.stderr)
        if m:
            return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    except Exception:
        pass
    return 0.0


def _run(cmd, label=""):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(f"  ❌ ffmpeg fail {label}: {r.stderr[-700:]}")
    return r.returncode == 0


def _load_font(size, bold=True, text=""):
    """Hindi ke liye Devanagari font, Latin ke liye Noto Sans (dono repo mein hain)."""
    hindi = bool(_DEVANAGARI.search(text or ""))
    order = ([FONT_BOLD, FONT_REG] if hindi else [FONT_LATIN_BOLD, FONT_LATIN_REG])
    order += [FONT_BOLD, FONT_LATIN_BOLD,
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
    for p in order:
        if p and os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    return ImageFont.load_default()


def _ass_time(t):
    t = max(0.0, t)
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def _ass_escape(text):
    return text.replace("\\", "\\\\").replace("{", "(").replace("}", ")")


# ---------------------------------------------------------------------------
# caption building
# ---------------------------------------------------------------------------

def _is_break(word):
    return bool(re.search(r"[।!?,;:]$", word))


def build_captions(words, max_words=6, max_chars=38):
    """
    Words [(w,start,end)] -> caption lines [{text,start,end}]
    Punctuation par line todte hain, warna ~6 shabd.
    """
    if not words:
        return []

    groups, cur = [], []
    for w, s, e in words:
        cur.append((w, s, e))
        chars = len(" ".join(x[0] for x in cur))
        if len(cur) >= max_words or chars >= max_chars or _is_break(w):
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)

    caps = []
    for i, g in enumerate(groups):
        text = " ".join(x[0] for x in g)
        start = g[0][1]
        end = g[-1][2] + 0.35
        if i + 1 < len(groups):
            end = min(end, groups[i + 1][0][1] - 0.02)
        end = max(end, start + 0.6)
        caps.append({"text": text, "start": start, "end": end})
    return caps


def _wrap_for_screen(text, per_line):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        if len(cur) + len(w) + 1 > per_line and cur:
            lines.append(cur)
            cur = ""
        cur = (cur + " " + w).strip()
    if cur:
        lines.append(cur)
    return "\\N".join(lines[:3])


def write_ass(captions, path, w, h, font_size, margin_v, per_line,
              brand=True, brand_text=CHANNEL_TAG):
    ass = [
        "[Script Info]",
        "ScriptType: v4.00+",
        f"PlayResX: {w}",
        f"PlayResY: {h}",
        "WrapStyle: 2",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
        "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, "
        "ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, "
        "MarginL, MarginR, MarginV, Encoding",
        f"Style: Hindi,Noto Sans Devanagari,{font_size},&H00FFFFFF,&H000000FF,"
        f"&H00100804,&H64000000,-1,0,0,0,100,100,0,0,1,4,2,2,70,70,{margin_v},1",
        f"Style: Brand,Noto Sans Devanagari,{max(20, font_size//3)},&H60FFFFFF,"
        f"&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,2,0,3,40,40,28,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, "
        "Effect, Text",
    ]

    if brand and captions:
        end_all = captions[-1]["end"]
        ass.append(f"Dialogue: 1,{_ass_time(0)},{_ass_time(end_all)},Brand,,0,0,0,,"
                   f"{_ass_escape(brand_text)}")

    for c in captions:
        text = _wrap_for_screen(_ass_escape(c["text"]), per_line)
        ass.append(f"Dialogue: 0,{_ass_time(c['start'])},{_ass_time(c['end'])},"
                   f"Hindi,,0,0,0,,{text}")

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(ass) + "\n")
    return path


# ---------------------------------------------------------------------------
# scene clips
# ---------------------------------------------------------------------------

def _scene_clip(image, out_path, dur, w, h, index, fps=FPS):
    """Ken Burns motion ke saath ek scene ka clip."""
    frames = max(int(dur * fps), 2)
    big_w, big_h = w * 2, h * 2

    zoom_speed = 0.0009 + (index % 3) * 0.0003
    if index % 2 == 0:
        zexpr = f"min(zoom+{zoom_speed:.5f},1.20)"
        xexpr = "iw/2-(iw/zoom/2)"
        yexpr = "ih/2-(ih/zoom/2)"
    else:
        zexpr = f"min(zoom+{zoom_speed:.5f},1.20)"
        xexpr = f"(iw-iw/zoom)*on/{frames}"
        yexpr = "ih/2-(ih/zoom/2)"

    vf = (
        f"scale={big_w}:{big_h}:force_original_aspect_ratio=increase,"
        f"crop={big_w}:{big_h},"
        f"zoompan=z='{zexpr}':x='{xexpr}':y='{yexpr}':d=1:s={w}x{h}:fps={fps},"
        f"fade=t=in:st=0:d=0.55,fade=t=out:st={max(0.0, dur-0.55):.2f}:d=0.55,"
        f"format=yuv420p"
    )

    cmd = [FFMPEG, "-y", "-loop", "1", "-framerate", str(fps), "-i", image,
           "-t", f"{dur:.3f}", "-vf", vf, "-c:v", "libx264", "-preset", "veryfast",
           "-crf", "22", "-pix_fmt", "yuv420p", "-r", str(fps), "-an", out_path]
    return _run(cmd, f"scene {index}")


# ---------------------------------------------------------------------------
# main build
# ---------------------------------------------------------------------------

def build_video(scene_images, scene_spans, audio_path, captions, out_path,
                w=1920, h=1080, font_size=58, margin_v=90, per_line=30,
                audio_duration=None):
    """
    scene_images : list of image paths
    scene_spans  : list of (start, end) seconds — same length
    captions     : list from build_captions()
    """
    tmpdir = tempfile.mkdtemp(prefix="cine_")
    try:
        duration = audio_duration or probe_duration(audio_path)
        print(f"  🎬 {len(scene_images)} scenes, {duration/60:.1f} min target")

        # scene timings ko audio se match karo — par captions ko hilao mat
        spans = [list(x) for x in scene_spans]
        total = sum(max(0.0, e - s) for s, e in spans)
        if total < duration:
            # audio lamba hai -> aakhri scene ko kheench do
            spans[-1][1] += duration - total
            scale = 1.0
        elif total > duration:
            scale = duration / total
        else:
            scale = 1.0

        clips = []
        for i, (img, (s, e)) in enumerate(zip(scene_images, spans)):
            dur = max(1.2, (e - s) * scale)
            clip = os.path.join(tmpdir, f"clip_{i:03d}.mp4")
            if not _scene_clip(img, clip, dur, w, h, i):
                continue
            clips.append(clip)
            print(f"    ✓ scene {i+1}/{len(scene_images)} ({dur:.1f}s)")

        if not clips:
            print("  ❌ koi clip nahi bana")
            return ""

        # concat
        lst = os.path.join(tmpdir, "list.txt")
        with open(lst, "w") as f:
            for c in clips:
                f.write(f"file '{c}'\n")
        silent = os.path.join(tmpdir, "silent.mp4")
        if not _run([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", lst,
                     "-c", "copy", silent], "concat"):
            return ""

        # captions
        ass = write_ass(captions, os.path.join(tmpdir, "cap.ass"), w, h,
                        font_size, margin_v, per_line)
        ass_esc = ass.replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
        fonts_esc = FONT_DIR.replace("\\", "/").replace(":", "\\:")

        vf = f"subtitles='{ass_esc}':fontsdir='{fonts_esc}'"
        ok = _run([FFMPEG, "-y", "-i", silent, "-i", audio_path,
                   "-vf", vf, "-c:v", "libx264", "-preset", "medium", "-crf", "21",
                   "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                   "-shortest", "-movflags", "+faststart", out_path], "final")
        if not ok:
            # captions ke bina phir bhi video ban jaye
            print("  ⚠️  captions burn fail — bina captions ke bana raha hoon")
            ok = _run([FFMPEG, "-y", "-i", silent, "-i", audio_path,
                       "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                       "-shortest", "-movflags", "+faststart", out_path], "final-nocap")
        if not ok:
            return ""

        size_mb = os.path.getsize(out_path) / (1024 * 1024)
        print(f"  ✅ Video ready: {out_path} ({size_mb:.1f} MB)")
        return out_path
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


# ---------------------------------------------------------------------------
# thumbnail
# ---------------------------------------------------------------------------

def make_thumbnail(bg_image, lines, out_path, w=1280, h=720, brand=CHANNEL_TAG,
                   kicker="DARAWNI KAHANI"):
    img = Image.open(bg_image).convert("RGB")
    # cover crop
    sw, sh = img.size
    scale = max(w / sw, h / sh)
    img = img.resize((int(sw * scale) + 1, int(sh * scale) + 1), Image.LANCZOS)
    left = (img.width - w) // 2
    top = (img.height - h) // 2
    img = img.crop((left, top, left + w, top + h)).filter(
        ImageFilter.GaussianBlur(0.6))

    # dark gradient neeche se upar
    shade = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(shade)
    for y in range(h):
        d.line([(0, y), (w, y)], fill=int(200 * (y / h) ** 1.4))
    img = Image.composite(Image.new("RGB", (w, h), (6, 4, 12)), img, shade)

    d = ImageDraw.Draw(img)
    # gold accent bar
    d.rectangle([0, 0, w, 10], fill=(255, 198, 74))
    d.rectangle([0, h - 8, w, h], fill=(255, 198, 74))

    # kicker
    kf = _load_font(34, text=kicker)
    d.text((44, 34), kicker, font=kf, fill=(255, 198, 74))

    # title lines — bada, width ke hisaab se auto-fit
    size = 116 if len(lines) <= 2 else 96
    while size > 48:
        tf = _load_font(size, text=" ".join(lines))
        widest = max(d.textbbox((0, 0), ln, font=tf)[2] for ln in lines)
        if widest <= w - 120:
            break
        size -= 6
    tf = _load_font(size, text=" ".join(lines))

    line_h = int(size * 1.22)
    total_h = len(lines) * line_h
    y = (h - total_h) // 2 + 26
    for line in lines:
        bbox = d.textbbox((0, 0), line, font=tf)
        x = (w - (bbox[2] - bbox[0])) // 2
        for dx, dy in ((5, 6), (0, 0)):
            colour = (0, 0, 0) if dx else (255, 245, 225)
            d.text((x + dx, y + dy), line, font=tf, fill=colour)
        y += line_h

    bf = _load_font(30, text=brand)
    bb = d.textbbox((0, 0), brand, font=bf)
    d.text(((w - (bb[2] - bb[0])) // 2, h - 64), brand, font=bf, fill=(210, 205, 220))

    img.save(out_path, "JPEG", quality=92)
    return out_path


def scene_spans_from_words(words, paragraph_word_counts, total_duration):
    """Har paragraph -> (start, end) seconds."""
    spans, idx = [], 0
    for count in paragraph_word_counts:
        seg = words[idx: idx + count]
        idx += count
        if not seg:
            spans.append((0.0, 0.0))
            continue
        spans.append((seg[0][1], seg[-1][2]))
    # gaps bharo + end ko audio tak kheencho
    fixed = []
    for i, (s, e) in enumerate(spans):
        nxt = spans[i + 1][0] if i + 1 < len(spans) else total_duration
        fixed.append((s, max(e, nxt)))
    return fixed


if __name__ == "__main__":
    print("cinematic.py — library module. autopilot.py ise use karta hai.")
    print("ffmpeg:", FFMPEG)
    print("font:", FONT_BOLD, os.path.exists(FONT_BOLD))
