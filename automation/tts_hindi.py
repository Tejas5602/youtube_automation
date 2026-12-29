"""
Hindi TTS — edge-tts (free, no API key) se Hindi narration audio.
Fallback: gTTS, phir silent placeholder.
"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from config import HINDI_VOICE, HINDI_VOICE_MALE, TTS_RATE


async def _edge_tts(text: str, output_path: str, voice: str = HINDI_VOICE) -> bool:
    try:
        import edge_tts
        communicate = edge_tts.Communicate(text, voice, rate=TTS_RATE)
        await communicate.save(output_path)
        return os.path.exists(output_path) and os.path.getsize(output_path) > 1000
    except Exception as e:
        print(f"  edge-tts failed: {e}")
        return False


def _gtts(text: str, output_path: str) -> bool:
    try:
        from gtts import gTTS
        tts = gTTS(text=text, lang="hi", slow=False)
        tts.save(output_path)
        return os.path.exists(output_path)
    except Exception as e:
        print(f"  gTTS failed: {e}")
        return False


def _placeholder_audio(output_path: str, duration_sec: int = 60):
    """Silent audio placeholder — jab internet blocked ho."""
    try:
        import imageio_ffmpeg
        import subprocess
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        subprocess.run([
            ffmpeg, "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
            "-t", str(duration_sec), output_path
        ], capture_output=True)
        print(f"  ⚠️  Silent placeholder audio banaya ({duration_sec}s).")
        print(f"  ⚠️  Apne computer par edge-tts se asli Hindi voice generate karo:")
        print(f"     pip install edge-tts && edge-tts --voice hi-IN-SwaraNeural --file script.txt --write-media audio.mp3")
        return True
    except Exception as e:
        print(f"  Placeholder failed: {e}")
        return False


def generate_hindi_audio(script_text: str, output_path: str, voice: str = HINDI_VOICE) -> str:
    """
    Script text se Hindi audio banao.
    Returns: output_path (success) ya "" (fail)
    """
    # Sirf narration lines lo (headings, brackets hatao)
    clean_lines = []
    for line in script_text.split("\n"):
        line = line.strip()
        if not line or line.startswith("#") or line.startswith("##"):
            continue
        # [Beat] prefix hatao
        if line.startswith("[") and "]" in line:
            line = line.split("]", 1)[1].strip()
        if line:
            clean_lines.append(line)

    narration = " ".join(clean_lines)
    if not narration:
        narration = script_text

    # edge-tts ki 1500 char limit — chunks mein todo
    chunks = [narration[i:i+1400] for i in range(0, len(narration), 1400)]

    print(f"  🎙️  Hindi TTS: {len(narration)} chars, {len(chunks)} chunks, voice={voice}")

    # Pehle chunk try karo
    success = asyncio.run(_edge_tts(chunks[0], output_path, voice))

    if success and len(chunks) > 1:
        # Baaki chunks alag files mein, phir concat karo
        import subprocess
        import imageio_ffmpeg
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        chunk_files = [output_path]
        for i, chunk in enumerate(chunks[1:], 1):
            chunk_path = output_path.replace(".mp3", f"_part{i}.mp3")
            if asyncio.run(_edge_tts(chunk, chunk_path, voice)):
                chunk_files.append(chunk_path)
        if len(chunk_files) > 1:
            concat_list = output_path.replace(".mp3", "_list.txt")
            with open(concat_list, "w") as f:
                for cf in chunk_files:
                    f.write(f"file '{cf}'\n")
            merged = output_path.replace(".mp3", "_merged.mp3")
            subprocess.run([ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", concat_list, "-c", "copy", merged],
                           capture_output=True)
            if os.path.exists(merged):
                os.replace(merged, output_path)
                for cf in chunk_files[1:]:
                    try: os.remove(cf)
                    except: pass
                try: os.remove(concat_list)
                except: pass

    if success:
        size_mb = os.path.getsize(output_path) / (1024 * 1024)
        print(f"  ✅ Audio ready: {output_path} ({size_mb:.1f} MB)")
        return output_path

    # Fallback: gTTS
    print("  🔄 gTTS try kar raha hoon...")
    if _gtts(narration[:5000], output_path):
        print(f"  ✅ gTTS audio ready: {output_path}")
        return output_path

    # Last fallback: placeholder
    print("  🔄 Placeholder audio bana raha hoon...")
    duration = max(30, len(narration) // 12)  # ~12 chars/sec Hindi
    if _placeholder_audio(output_path, duration):
        return output_path

    return ""


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Hindi TTS")
    parser.add_argument("--script", required=True, help="Script .txt file")
    parser.add_argument("--output", required=True, help="Output .mp3 file")
    parser.add_argument("--voice", default=HINDI_VOICE)
    args = parser.parse_args()

    text = open(args.script, encoding="utf-8").read()
    result = generate_hindi_audio(text, args.output, args.voice)
    print(f"Done: {result or 'FAILED'}")
