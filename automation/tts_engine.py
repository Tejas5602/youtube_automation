# -*- coding: utf-8 -*-
"""
TTS Engine — Hindi narration + exact word timings.

edge-tts free hai (koi API key nahi) aur WordBoundary events deta hai.
In timings se captions bilkul sahi second par dikhte hain — guess nahi.

Fallback order:
  1. edge-tts (best, timings ke saath)
  2. gTTS (timings approximate)
  3. silent placeholder (video phir bhi ban jaye)
"""
import asyncio
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    import imageio_ffmpeg
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
except Exception:  # pragma: no cover
    FFMPEG = "ffmpeg"

DEFAULT_VOICE = os.getenv("HINDI_VOICE", "hi-IN-MadhurNeural")
RATE = os.getenv("TTS_RATE", "+0%")
MAX_CHUNK = 1200


def probe_duration(path: str) -> float:
    """Audio/video ki length seconds mein."""
    try:
        out = subprocess.run([FFMPEG, "-i", path], capture_output=True, text=True, timeout=30)
        m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", out.stderr)
        if m:
            return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    except Exception:
        pass
    return 0.0


def split_sentences(text: str):
    text = re.sub(r"\s+", " ", text).strip()
    parts = re.split(r"(?<=[।!?])\s+", text)
    return [p.strip() for p in parts if p.strip()]


def chunk_text(text: str, limit: int = MAX_CHUNK):
    """Sentence boundaries par todo (bech mein nahi)."""
    chunks, cur = [], ""
    for sent in split_sentences(text):
        if len(cur) + len(sent) + 1 > limit and cur:
            chunks.append(cur.strip())
            cur = ""
        cur += sent + " "
    if cur.strip():
        chunks.append(cur.strip())
    return chunks or [text[:limit]]


async def _edge_chunk(text, out_path, voice, rate, pitch="+0Hz"):
    """ek chunk -> mp3 + word timings (seconds)"""
    import edge_tts

    try:
        communicate = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)
    except TypeError:
        communicate = edge_tts.Communicate(text, voice, rate=rate)
    words = []
    with open(out_path, "wb") as f:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start = chunk["offset"] / 1e7
                dur = chunk.get("duration", 0) / 1e7
                words.append((chunk["text"], start, start + dur))
    ok = os.path.exists(out_path) and os.path.getsize(out_path) > 1500
    return ok, words


def _concat_mp3(parts, out_path, tmpdir):
    if len(parts) == 1:
        os.replace(parts[0], out_path)
        return True
    lst = os.path.join(tmpdir, "concat.txt")
    with open(lst, "w", encoding="utf-8") as f:
        for p in parts:
            f.write("file '%s'\n" % p.replace("'", "'\\''"))
    # MP3 ko "--c copy" se jodne par har jod par click aata hai (MP3 frames ke
    # andar gapless info nahi hoti). Isliye hamesha decode karke ek saath encode.
    r = subprocess.run([FFMPEG, "-y", "-v", "error", "-f", "concat", "-safe", "0",
                        "-i", lst, "-c:a", "libmp3lame", "-b:a", "128k",
                        "-ar", "24000", "-ac", "1", out_path],
                       capture_output=True, text=True, timeout=3600)
    if os.path.exists(out_path) and os.path.getsize(out_path) > 1500:
        return True
    print("   ⚠️  concat:", (r.stderr or "")[-300:])
    return False


def _gtts_fallback(text, out_path):
    try:
        from gtts import gTTS
        gTTS(text=text[:4800], lang="hi", slow=False).save(out_path)
        return os.path.exists(out_path)
    except Exception as e:
        print("  gTTS fail:", e)
        return False


def _silent(duration_sec, out_path):
    subprocess.run([FFMPEG, "-y", "-f", "lavfi", "-i",
                    "anullsrc=r=44100:cl=stereo", "-t", str(int(duration_sec)), out_path],
                   capture_output=True)
    return os.path.exists(out_path)


def narrate(text: str, out_path: str, voice: str = DEFAULT_VOICE,
            rate: str = RATE, pitch: str = "+0Hz") -> dict:
    """
    Text -> mp3 + timings.
    Returns {"path":..., "duration":..., "words":[(word,start,end)], "engine":...}
    """
    import tempfile

    chunks = chunk_text(text)
    tmpdir = tempfile.mkdtemp(prefix="tts_")

    print(f"  🎙️  TTS: {len(text)} chars, voice={voice}, rate={rate}, pitch={pitch}")

    parts, all_words, offset = [], [], 0.0
    engine = "edge-tts"

    try:
        for i, chunk in enumerate(chunks):
            part = os.path.join(tmpdir, f"part{i:03d}.mp3")
            ok, words = False, []
            # ek chunk fail = poori awaaz badalna (gTTS robotic). Isliye retry.
            for attempt in range(4):
                try:
                    ok, words = asyncio.run(_edge_chunk(chunk, part, voice, rate, pitch))
                except Exception as e:
                    print(f"      ⚠️  chunk {i} try {attempt+1}: {str(e)[:80]}")
                    ok = False
                if ok:
                    break
                time.sleep(1.5 * (attempt + 1))
            if not ok:
                raise RuntimeError(f"edge-tts chunk {i} fail (4 tries)")
            d = probe_duration(part)
            all_words.extend([(w, s + offset, e + offset) for w, s, e in words])
            offset += d if d else (len(chunk) / 13.0)
            parts.append(part)
        if not _concat_mp3(parts, out_path, tmpdir):
            raise RuntimeError("concat fail")
    except Exception as e:
        print(f"  ⚠️  edge-tts fail ({e}) — gTTS try kar raha hoon")
        engine = "gTTS"
        if not _gtts_fallback(text, out_path):
            print("  ⚠️  gTTS bhi fail — silent audio")
            engine = "silent"
            _silent(max(3, len(text) / 13.0), out_path)
        duration = probe_duration(out_path)
        all_words = _approx_words(text, duration)

    duration = probe_duration(out_path)
    if not all_words or duration <= 0:
        all_words = _approx_words(text, duration or 60)

    # cleanup
    for f in os.listdir(tmpdir):
        try:
            os.remove(os.path.join(tmpdir, f))
        except Exception:
            pass
    try:
        os.rmdir(tmpdir)
    except Exception:
        pass

    print(f"  ✅ Audio: {duration:.0f}s ({duration/60:.1f} min), {len(all_words)} words, engine={engine}")
    return {"path": out_path, "duration": duration, "words": all_words, "engine": engine}


def _approx_words(text: str, duration: float):
    """Timings na mile to character-proportional estimate."""
    tokens = text.split()
    if not tokens:
        return []
    total_chars = sum(len(t) + 1 for t in tokens)
    t = 0.0
    out = []
    for tok in tokens:
        d = (len(tok) + 1) / total_chars * duration
        out.append((tok, t, t + d))
        t += d
    return out


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--script", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    txt = open(a.script, encoding="utf-8").read()
    res = narrate(txt, a.out)
    print(res["duration"], "seconds")
