# -*- coding: utf-8 -*-
"""
Voice Cast — ek kahani mein kai awaazein.

User ne 4 tarah ki voices choose ki thin:
  • aadmi (narrator)      • aurat (narrator)
  • ladka (boy)           • ladki (girl)

Automatic pipeline (GitHub Actions) mein paid studio voices nahi chalti, isliye
wahan **free Azure neural voices** (edge-tts) use hoti hain — wahi family jo
phone/Windows ke narrator mein hoti hai. Har role ke liye kai options hote hain
aur code khud dekh leta hai ki kaun si voice available hai.

Kahani ka structure:
  narration  -> narrator ki awaaz
  quotes     -> "..." ke andar wali lines character ki awaaz mein
Isse ek hi video mein 3-5 alag awaazein sunai deti hain — audio-drama feel.
"""
import asyncio
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tts_engine import FFMPEG, probe_duration, narrate

# ---------------------------------------------------------------------------
# SINGLE VOICE MODE (default) — ek hi aadmi ki awaaz, poori kahani.
#
# Pehle har quote par voice badalti thi aur narration 20-40 tukdon mein tootta
# tha; har tukda alag edge-tts call hai, isliye beech mein seam + pause sunai
# deta tha ("atak atak"). Ab poori kahani ek hi voice mein, bade chunks mein.
# ---------------------------------------------------------------------------

SINGLE_MODE = os.getenv("VOICE_MODE", "single").lower() not in ("multi", "drama", "cast")
NARRATOR_VOICE = os.getenv("HINDI_VOICE", "hi-IN-MadhurNeural")
NARRATOR_RATE = os.getenv("TTS_RATE", "+0%")
NARRATOR_PITCH = os.getenv("TTS_PITCH", "+0Hz")

# ---------------------------------------------------------------------------
# Role -> voice preferences (sirf multi mode ke liye)
# ---------------------------------------------------------------------------

ROLE_VOICES = {
    "narrator_m": {
        "prefs": ["hi-IN-MadhurNeural"],
        "rate": "-8%", "pitch": "+0Hz",
    },
    "narrator_f": {
        "prefs": ["hi-IN-SwaraNeural"],
        "rate": "-6%", "pitch": "+0Hz",
    },
    "boy": {
        # Rehaan bachche jaisi voice hai; na mile to koi bhi male + pitch upar
        "prefs": ["hi-IN-RehaanNeural", "hi-IN-AaravNeural", "hi-IN-KunalNeural",
                  "hi-IN-MadhurNeural"],
        "rate": "+4%", "pitch": "+16Hz",
    },
    "girl": {
        "prefs": ["hi-IN-AnanyaNeural", "hi-IN-AashiNeural", "hi-IN-KavyaNeural",
                  "hi-IN-SwaraNeural"],
        "rate": "+4%", "pitch": "+14Hz",
    },
    "elder_m": {
        "prefs": ["hi-IN-MadhurNeural", "hi-IN-KunalNeural"],
        "rate": "-12%", "pitch": "-10Hz",
    },
    "elder_f": {
        "prefs": ["hi-IN-SwaraNeural", "hi-IN-KavyaNeural"],
        "rate": "-12%", "pitch": "-8Hz",
    },
}

FALLBACK_MALE = ["hi-IN-MadhurNeural", "hi-IN-AaravNeural", "hi-IN-KunalNeural"]
FALLBACK_FEMALE = ["hi-IN-SwaraNeural", "hi-IN-AnanyaNeural", "hi-IN-KavyaNeural"]

VOICE_CACHE = None


def available_hindi_voices():
    """edge-tts se poochho kaun si hi-IN voices asli mein available hain."""
    global VOICE_CACHE
    if VOICE_CACHE is not None:
        return VOICE_CACHE
    names, gender = [], {}
    try:
        import edge_tts

        async def _list():
            return await edge_tts.list_voices()

        for v in asyncio.run(_list()):
            if v.get("Locale", "").lower().startswith("hi"):
                names.append(v["ShortName"])
                gender[v["ShortName"]] = v.get("Gender", "")
    except Exception as e:
        print(f"  ⚠️  voice list nahi mili ({str(e)[:60]}) — fallback use ho raha hai")

    if not names:
        names = FALLBACK_MALE + FALLBACK_FEMALE
        gender = {n: ("Male" if n in FALLBACK_MALE else "Female") for n in names}

    VOICE_CACHE = (names, gender)
    print(f"  🎭 Hindi voices available: {len(names)} -> {', '.join(names[:8])}")
    return VOICE_CACHE


def _pick_voice(prefs):
    names, _ = available_hindi_voices()
    for p in prefs:
        if p in names:
            return p
    return names[0] if names else FALLBACK_MALE[0]


def cast_story(story, narrator_gender="male"):
    """
    Kahani ke hisaab se cast banao.
    Returns dict role -> {"voice":..., "rate":..., "pitch":...}
    """
    lead = story.get("slots", {})

    if SINGLE_MODE:
        one = {"voice": NARRATOR_VOICE, "rate": NARRATOR_RATE, "pitch": NARRATOR_PITCH}
        return {role: dict(one) for role in list(ROLE_VOICES) + ["narrator"]}

    cast = {}

    for role, spec in ROLE_VOICES.items():
        vocals = dict(spec)
        vocals["voice"] = _pick_voice(spec["prefs"])
        cast[role] = vocals

    # narrator: user ki pasand
    cast["narrator"] = cast["narrator_m"] if narrator_gender == "male" else cast["narrator_f"]
    return cast


# ---------------------------------------------------------------------------
# Text -> segments (narration vs quotes)
# ---------------------------------------------------------------------------

QUOTE_RE = re.compile(r"(['\"])(.+?)\1", re.S)

ELDER_HINTS = ["बूढ़े", "बाबा", "दादा", "ठाकुर साहब", "पंडित जी", "मास्टर जी", "हजारी"]


def clean_for_speech(text: str) -> str:
    """
    Text ko bolne ke liye saaf karo.
    Quotes hatao (ek hi voice hai, quote marks bolne ki zaroorat nahi),
    spacing normal karo, danda wale sentence rakho.
    """
    t = text.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")
    t = re.sub(r'["\'`]', "", t)
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r" *\n *", "\n", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    t = re.sub(r"([।!?])\1+", r"\1", t)
    return t.strip()


def split_segments(text):
    """Text ko [(chunk, is_quote), ...] mein todo."""
    out, pos = [], 0
    for m in QUOTE_RE.finditer(text):
        if m.start() > pos:
            out.append((text[pos:m.start()], False))
        out.append((m.group(2), True))
        pos = m.end()
    if pos < len(text):
        out.append((text[pos:], False))
    return out


def drama_script(story, max_character_lines=14):
    """
    Kahani se audio-drama segment list banao:
    [(role, text), ...] — narration aur character lines alag alag.
    """
    if SINGLE_MODE:
        return [("narrator", clean_for_speech(story["plain"]))]

    image = story.get("slots", {})
    hero_is_female = image.get("hero_f") and story["plain"].count(image.get("hero_f", "§")) > \
        story["plain"].count(image.get("hero", "§"))

    paragraphs = [p["text"] for p in story.get("paragraphs", [])] or [story["plain"]]

    # pehle saare quotes nikaalo, lambai ke hisaab se chuno
    candidates = []
    for pi, para in enumerate(paragraphs):
        for chunk, is_quote in split_segments(para):
            if is_quote and 12 <= len(chunk.strip()) <= 320:
                candidates.append((pi, chunk.strip(), para))

    candidates.sort(key=lambda x: -len(x[1]))
    chosen = {(pi, text) for pi, text, _ in candidates[:max_character_lines]}

    segments = []
    quote_no = 0
    for pi, para in enumerate(paragraphs):
        for chunk, is_quote in split_segments(para):
            chunk = chunk.strip()
            if not chunk:
                continue
            if is_quote and (pi, chunk) in chosen:
                # kaun bol raha hai?
                if any(h in para for h in ELDER_HINTS):
                    role = "elder_f" if hero_is_female else "elder_m"
                else:
                    role = "girl" if quote_no % 2 else "boy"
                quote_no += 1
                segments.append((role, chunk))
            else:
                segments.append(("narrator", chunk))

    # ek hi role ke lagataar tukde jodo
    merged = []
    for role, text in segments:
        if merged and merged[-1][0] == role:
            merged[-1] = (role, merged[-1][1] + " " + text)
        else:
            merged.append((role, text))
    return merged


# ---------------------------------------------------------------------------
# Narration
# ---------------------------------------------------------------------------

def _loudnorm(path: str) -> str:
    """
    Awaaz ko YouTube ke level par lao (single pass loudnorm).
    Bina iske narration kabhi dheemi kabhi tez lagti hai — amatuer sunai deta hai.
    """
    tmp = path.replace(".mp3", "_norm.mp3")
    try:
        # Two pass: pehle naapo, phir linear apply. Single pass "dynamic" mode
        # volume ko har line par ghatata-badhatta hai — awaaz phir bhi kharab lagti hai.
        import json as _json
        af = "loudnorm=I=-16:TP=-1.5:LRA=11"
        probe = subprocess.run([FFMPEG, "-hide_banner", "-i", path,
                                "-af", af + ":print_format=json", "-f", "null", "-"],
                               capture_output=True, text=True, timeout=1800)
        m = None
        try:
            tail = (probe.stderr or "").strip()
            m = _json.loads(tail[tail.rindex("{"):tail.rindex("}") + 1])
        except Exception:
            m = None
        if m:
            af = (f"loudnorm=I=-16:TP=-1.5:LRA=11:linear=true"
                  f":measured_I={m['input_i']}:measured_TP={m['input_tp']}"
                  f":measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}"
                  f":offset={m.get('target_offset', 0)}")
        r = subprocess.run([FFMPEG, "-y", "-v", "error", "-i", path,
                            "-af", af,
                            "-c:a", "libmp3lame", "-b:a", "160k",
                            "-ar", "44100", tmp],
                           capture_output=True, text=True, timeout=1800)
        if os.path.exists(tmp) and os.path.getsize(tmp) > 5000:
            os.replace(tmp, path)
            print("   🔊 loudness normalized (-16 LUFS)")
        else:
            print(f"   ⚠️  loudnorm skip: {r.stderr[-160:]}")
    except Exception as e:
        print(f"   ⚠️  loudnorm fail: {str(e)[:100]}")
    return path


def narrate_drama(story, out_path, cast):
    """
    Multi-voice narration. Returns {"path","duration","words","engine","cast_used"}
    """
    segments = drama_script(story)
    tmp = out_path + "_parts"
    os.makedirs(tmp, exist_ok=True)

    parts, all_words = [], []
    offset = 0.0
    used = {}
    engine = "edge-tts"

    print(f"  🎭 {len(segments)} voice segments")
    for i, (role, text) in enumerate(segments):
        spec = cast.get(role) or cast["narrator"]
        path = os.path.join(tmp, f"seg{i:03d}.mp3")
        try:
            res = narrate(text, path, voice=spec["voice"],
                          rate=spec.get("rate", "-8%"),
                          pitch=spec.get("pitch", "+0Hz"))
        except TypeError:
            # purana tts_engine (pitch support nahi) — bas voice/rate
            res = narrate(text, path, voice=spec["voice"], rate=spec.get("rate", "-8%"))
        if not res["path"] or res["duration"] <= 0:
            print(f"    ⚠️  segment {i} fail — skip")
            continue
        used[role] = spec["voice"]
        engine = res.get("engine", engine)
        all_words.extend([(w, s + offset, e + offset) for w, s, e in res["words"]])
        offset += res["duration"]
        parts.append(res["path"])

    if not parts:
        return {"path": "", "duration": 0, "words": [], "engine": engine, "cast_used": used}

    lst = os.path.join(tmp, "list.txt")
    with open(lst, "w", encoding="utf-8") as f:
        for p in parts:
            f.write("file '%s'\n" % p.replace("'", "'\\''"))
    subprocess.run([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", lst,
                    "-c", "copy", out_path], capture_output=True)
    if not os.path.exists(out_path) or os.path.getsize(out_path) < 2000:
        subprocess.run([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", lst,
                        out_path], capture_output=True)

    out_path = _loudnorm(out_path)

    duration = probe_duration(out_path)
    print(f"  ✅ Drama audio: {duration/60:.1f} min | voices: "
          + ", ".join(f"{r}={v}" for r, v in used.items()))
    return {"path": out_path, "duration": duration, "words": all_words,
            "engine": engine, "cast_used": used}


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

    if "--sample" in sys.argv:
        import argparse
        ap = argparse.ArgumentParser()
        ap.add_argument("--sample", required=True, help="output mp3")
        ap.add_argument("--rate", default="+0%")
        ap.add_argument("--voice", default="hi-IN-MadhurNeural")
        ap.add_argument("--chars", type=int, default=900)
        ap.add_argument("--text", default="")
        a = ap.parse_args()
        if a.text and os.path.exists(a.text):
            txt = open(a.text, encoding="utf-8").read()
        else:
            from story_engine import make_story
            txt = make_story(100, "long")["plain"]
        body = clean_for_speech(txt)[: a.chars]
        cut = body.rfind("।")
        body = body[: cut + 1] if cut > 200 else body
        os.makedirs(os.path.dirname(os.path.abspath(a.sample)), exist_ok=True)
        res = narrate(body, a.sample, voice=a.voice, rate=a.rate)
        _loudnorm(a.sample)
        print(f"\n🎧 {a.sample} | {res['duration']:.1f}s | voice={a.voice} rate={a.rate}")
        sys.exit(0)

    from story_engine import make_story

    st = make_story(3, "short")
    segs = drama_script(st)
    print(f"\n{len(segs)} segments:")
    for role, t in segs:
        print(f"  [{role:9s}] {t[:90]}")
    print("\ncast:", {k: v["voice"] for k, v in cast_story(st).items()})
