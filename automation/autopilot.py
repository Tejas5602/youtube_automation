# -*- coding: utf-8 -*-
"""
AUTOPILOT — poora channel khud chalata hai. Zero clicks.

Roz:
  • 1 Short        (1:30 - 2:30 minute, vertical)
Somvaar + Guruvaar:
  • 1 LONG video   (10 - 14 minute, 16:9)

Pipeline (sab automatic):
  story_engine  -> nayi Hindi kahani (koi API key nahi)
  visuals       -> scene AI images (Pollinations, free) + procedural fallback
  tts_engine    -> Hindi narration + exact word timings
  cinematic     -> Ken Burns motion + burned captions + thumbnail
  youtube       -> schedule (raat 8 baje IST)

State: state/autopilot.json  — kaun sa seed use hua, kya publish hua.
Isse dobara wahi kahani kabhi nahi jaati.

Usage:
  python3 automation/autopilot.py --status
  python3 automation/autopilot.py --dry-run
  python3 automation/autopilot.py --force long
"""
import argparse
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from story_engine import make_story
from tts_engine import probe_duration
from voice_cast import cast_story, narrate_drama
from dedupe import unique_story, remember as remember_story
from visuals import make_scene_set
from cinematic import (build_captions, build_video, make_thumbnail,
                       scene_spans_from_words, CHANNEL_TAG)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE_PATH = os.path.join(ROOT, "state", "autopilot.json")
WORK_DIR = os.path.join(ROOT, "output")

IST = timezone(timedelta(hours=5, minutes=30))

CHANNEL_URL = "https://www.youtube.com/@kahanikapitara-bytejas"
SITE_PRIVACY = "https://cdn.jsdelivr.net/gh/Tejas5602/youtube_automation@main/docs/privacy.html"
SITE_TERMS = "https://cdn.jsdelivr.net/gh/Tejas5602/youtube_automation@main/docs/terms.html"

DAILY_LONG = True           # roz ek long video (user ki demand)
LONG_SLOT = (20, 0)         # 8:00 PM IST
SHORT_SLOT = (19, 0)        # 7:00 PM IST

LONG_BAND = (620, 2400)     # minimum 10 minute, upar ki koi limit nahi
SHORT_BAND = (88, 152)      # 1:30 - 2:30 minute

BASE_RATE = "-8%"
NARRATOR_GENDER = os.getenv("NARRATOR_GENDER", "male")   # male | female

SPECS = {
    "long": {"w": 1920, "h": 1080, "font": 58, "margin_v": 110, "per_line": 34},
    "short": {"w": 1080, "h": 1920, "font": 68, "margin_v": 380, "per_line": 22},
}


# ---------------------------------------------------------------------------
# state
# ---------------------------------------------------------------------------

def load_state():
    if not os.path.exists(STATE_PATH):
        return {"long_seed": 100, "short_seed": 5000, "log": []}
    try:
        with open(STATE_PATH, encoding="utf-8") as f:
            s = json.load(f)
        s.setdefault("long_seed", 100)
        s.setdefault("short_seed", 5000)
        s.setdefault("log", [])
        return s
    except Exception:
        return {"long_seed": 100, "short_seed": 5000, "log": []}


def _write_last_run(entry):
    """Har run ka chhota summary — GitHub mein dekhne ke liye (state/last_run.json)."""
    path = os.path.join(os.path.dirname(STATE_PATH), "last_run.json")
    data = {"runs": []}
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            data = {"runs": []}
    data.setdefault("runs", []).append(entry)
    data["runs"] = data["runs"][-20:]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def save_state(state):
    os.makedirs(os.path.dirname(STATE_PATH), exist_ok=True)
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)


def already_done(state, date_str, kind):
    return any(e.get("date") == date_str and e.get("kind") == kind
               for e in state.get("log", []))


def next_seed(state, kind):
    key = "long_seed" if kind == "long" else "short_seed"
    seed = int(state.get(key, 1))
    used = {e.get("seed") for e in state.get("log", [])}
    while seed in used:
        seed += 1
    state[key] = seed + 1
    return seed


# ---------------------------------------------------------------------------
# scheduling
# ---------------------------------------------------------------------------

def slot_for(kind, now):
    """Aaj ka slot; agar nikal gaya to kal ka."""
    hh, mm = LONG_SLOT if kind == "long" else SHORT_SLOT
    slot = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if slot <= now + timedelta(minutes=15):
        slot += timedelta(days=1)
    return slot


def plan(now, state, force=None):
    """Aaj kya karna hai: roz ek LONG (10+ min) aur roz ek SHORT."""
    jobs = []
    today = now.strftime("%Y-%m-%d")

    if force == "long":
        kinds = ["long"]
    elif force == "short":
        kinds = ["short"]
    elif force == "both":
        kinds = ["long", "short"]
    else:
        kinds = (["long", "short"] if DAILY_LONG else ["short"])

    for kind in kinds:
        if not already_done(state, today, kind):
            jobs.append({"kind": kind, "slot": slot_for(kind, now)})
    return jobs


# ---------------------------------------------------------------------------
# narration ko duration band mein laao
# ---------------------------------------------------------------------------

def _parse_pct(rate):
    if not rate:
        return 0
    try:
        return int(str(rate).replace("%", "").replace("+", ""))
    except ValueError:
        return 0


def _scale_rates(cast, factor):
    """Poori cast ki speed ko ek saath adjust karo (duration band ke liye)."""
    out = {}
    for role, spec in cast.items():
        v = dict(spec)
        pct = _parse_pct(v.get("rate", "-8%"))
        pct = max(-35, min(20, int(pct * factor)))
        v["rate"] = f"{pct:+d}%"
        out[role] = v
    return out


def fit_drama(kind, story, out_dir, cast):
    """
    Multi-voice narration banao aur duration ko band mein laao.
    Pehle speed adjust, phir kahani lambi.
    """
    lo, hi = LONG_BAND if kind == "long" else SHORT_BAND
    audio_path = os.path.join(out_dir, "audio.mp3")
    result = None

    for attempt in range(4):
        result = narrate_drama(story, audio_path, cast)
        d = result["duration"]
        print(f"  ⏱️  Attempt {attempt+1}: {d/60:.1f} min "
              f"(target {lo/60:.1f}-{hi/60:.1f} min)")
        if lo <= d <= hi:
            return story, result, cast
        if attempt == 3:
            break
        if d < lo:
            if attempt == 0:
                cast = _scale_rates(cast, 1.14)          # dheere bolo
            else:
                need = int(story["word_count"] * (lo / max(d, 1)))
                story = make_story(story["seed"], kind,
                                   min_words=max(story["word_count"] + 400, need))
                print(f"  📖 Kahani lambi ki: {story['word_count']} words")
        else:
            cast = _scale_rates(cast, 0.90)              # tez bolo

    print(f"  ⚠️  Band se bahar: {result['duration']/60:.1f} min — phir bhi aage badh rahe hain")
    return story, result, cast


# ---------------------------------------------------------------------------
# description
# ---------------------------------------------------------------------------

CHAPTERS = {
    "long": ["शुरुआत", "गाँव का डर", "पहली रात", "राज़ खुलता है", "सच्चाई", "अंत"],
    "short": ["शुरुआत", "डर", "अंत"],
}


def _ts(seconds):
    seconds = int(max(0, seconds))
    return f"{seconds // 60}:{seconds % 60:02d}"


def build_description(story, kind, spans):
    lines = []

    if kind == "long":
        lines.append("🔔 " + story["hook"].replace("\n", " "))
        lines.append("")
        lines.append("इस कहानी में जो हुआ, वो गाँव के बुज़ुर्ग आज भी याद करते हैं। "
                     "पूरी कहानी सुनो — आख़िरी दो मिनट तक रुकना, तभी असली राज़ खुलेगा।")
        lines.append("")

        # chapters
        chapters = CHAPTERS["long"]
        n = len(spans)
        if n >= 6:
            step = max(1, n // len(chapters))
            lines.append("⏱️ TIMESTAMPS")
            for ci, name in enumerate(chapters):
                idx = min(n - 1, ci * step)
                t = spans[idx][0]
                lines.append(f"{_ts(t)} {name}")
            lines.append("")
    else:
        lines.append(story["hook"].replace("\n", " "))
        lines.append("")
        lines.append("पूरा वीडियो देखो — आख़िरी 15 सेकंड में जो है, उसके बाद तुम रात में "
                     "अकेले नहीं बैठोगे। 😨")
        lines.append("")
        lines.append("#Shorts #hindishorts")
        lines.append("")

    lines.append("────────────────────")
    lines.append(f"📖 {CHANNEL_TAG} — हर रात एक नई कहानी, रात 8 बजे")
    lines.append(f"▶️ चैनल: {CHANNEL_URL}")
    lines.append("")
    lines.append("अगर कहानी पसंद आई तो लाइक करो, कमेंट में बताओ कि आगे क्या हुआ होगा, "
                 "और चैनल सब्सक्राइब करके घंटी 🔔 दबा दो।")
    lines.append("")
    lines.append("⚠️ ये कहानियाँ काल्पनिक हैं, सिर्फ़ मनोरंजन के लिए हैं। "
                 "इनसे किसी धर्म, जाति या व्यक्ति का अपमान नहीं है।")
    lines.append("")
    lines.append("Privacy Policy: " + SITE_PRIVACY)
    lines.append("Terms of Service: " + SITE_TERMS)
    lines.append("")
    tags_line = " ".join("#" + t.replace(" ", "") for t in story["tags"][:12])
    lines.append(tags_line)

    return "\n".join(lines)[:4900]


def build_title(story, kind):
    title = story["title"]
    if kind == "short" and "#shorts" not in title.lower():
        title = title + " #shorts"
    return title[:95]


# ---------------------------------------------------------------------------
# ek job chalao
# ---------------------------------------------------------------------------

def run_job(job, state, dry_run=False, youtube_titles=None, publish_now=False):
    kind = job["kind"]
    spec = SPECS[kind]
    slot = job["slot"]
    seed = next_seed(state, kind)

    print("\n" + "=" * 64)
    print(f"🎬 {kind.upper()} video — seed {seed}")
    print(f"   slot: {slot.isoformat()}")
    print("=" * 64)

    # duplicate kabhi nahi
    story, seed = unique_story(make_story, kind, state, seed, youtube_titles)
    if story is None:
        print("❌ 40 seed try kiye, sab duplicate lag rahe hain — aaj ruk rahe hain")
        return None

    key = "long_seed" if kind == "long" else "short_seed"
    state[key] = seed + 1

    print(f"📖 Title: {story['title']}")
    print(f"   {story['word_count']} words (~{story['est_minutes']} min estimate)")

    out_dir = os.path.join(WORK_DIR, f"{kind}_{seed}")
    os.makedirs(out_dir, exist_ok=True)

    with open(os.path.join(out_dir, "script.txt"), "w", encoding="utf-8") as f:
        f.write(story["title"] + "\n\n" + story["plain"])

    # 1. narration (multi-voice)
    print("\n🎙️  Narration (multi-voice)...")
    cast = cast_story(story, NARRATOR_GENDER)
    story, audio, cast = fit_drama(kind, story, out_dir, cast)
    duration = audio["duration"]
    words = audio["words"]
    rate = ", ".join(f"{r}:{c['rate']}" for r, c in list(cast.items())[:3])
    print(f"   final: {duration:.0f}s ({duration/60:.2f} min)")
    print(f"   voices: {audio.get('cast_used')}")

    # 2. images
    print("\n🖼️  Scene images...")
    t0 = time.time()
    images, img_stats = make_scene_set(story["visuals"], os.path.join(out_dir, "scenes"),
                                       spec["w"], spec["h"], seed)
    print(f"   {len(images)} images in {time.time()-t0:.0f}s "
          f"({img_stats['ai_images']} AI, {img_stats['procedural_images']} procedural)")

    # 3. captions + scene timing
    caps = build_captions(words, max_words=6 if kind == "long" else 4,
                          max_chars=40 if kind == "long" else 20)
    counts = [len(p["text"].split()) for p in story["paragraphs"]]
    spans = scene_spans_from_words(words, counts, duration)

    # 4. video
    print("\n🎬 Rendering video...")
    video_path = os.path.join(out_dir, "video.mp4")
    video = build_video(images, spans, audio["path"], caps, video_path,
                        w=spec["w"], h=spec["h"], font_size=spec["font"],
                        margin_v=spec["margin_v"], per_line=spec["per_line"],
                        audio_duration=duration)
    if not video:
        print("❌ Video build fail")
        return None

    # 4b. preview — video ki asli images repo mein (user dekh sake)
    try:
        from PIL import Image as _Img
        prev_dir = os.path.join(ROOT, "state", "preview")
        os.makedirs(prev_dir, exist_ok=True)
        picks = [0, len(images) // 3, (2 * len(images)) // 3]
        for n, idx in enumerate(picks):
            src = images[idx] if idx < len(images) else ""
            if not src or not os.path.exists(src):
                continue
            im = _Img.open(src).convert("RGB")
            im.thumbnail((720, 720))
            im.save(os.path.join(prev_dir, f"{kind}_{seed}_{n}.jpg"), quality=84)
        # purani previews saaf karo (max 12 file)
        files = sorted((os.path.join(prev_dir, f) for f in os.listdir(prev_dir)),
                       key=os.path.getmtime)
        for old in files[:-12]:
            try:
                os.remove(old)
            except Exception:
                pass
    except Exception as e:
        print(f"   ⚠️  preview skip: {str(e)[:80]}")

    # 5. thumbnail
    thumb = make_thumbnail(images[0], story["thumb_lines"],
                           os.path.join(out_dir, "thumbnail.jpg"),
                           kicker="DARAWNI KAHANI" if kind == "long" else "SHORTS")

    title = build_title(story, kind)
    desc = build_description(story, kind, spans)
    tags = story["tags"]

    meta = {
        "kind": kind, "seed": seed, "title": title, "duration": round(duration),
        "rate": rate, "words": story["word_count"], "video_id": "",
        "scheduled_for": ("" if publish_now else slot.isoformat()), "tags": tags,
        "publish_now": publish_now,
        "tts_engine": audio.get("engine", "?"),
        "voices": audio.get("cast_used", {}),
        "voice_segments": len(audio.get("cast_used", {})) and "multi" or "single",
        "images": img_stats,
        "in_band": (LONG_BAND if kind == "long" else SHORT_BAND)[0] <= duration
                   <= (LONG_BAND if kind == "long" else SHORT_BAND)[1],
        "finished_at": datetime.now(IST).isoformat(timespec="seconds"),
    }
    _write_last_run(meta)

    if dry_run:
        print("\n🧪 Dry run — upload nahi hua")
        meta["dry_run"] = True
        with open(os.path.join(out_dir, "meta.json"), "w", encoding="utf-8") as f:
            json.dump(meta, f, indent=2, ensure_ascii=False)
        print(f"   📁 {out_dir}")
        return meta

    # 6. upload
    print("\n📤 Upload...")
    from youtube_uploader import upload_video

    video_id = upload_video(
        video, title, desc, tags,
        privacy="public" if publish_now else "private",
        schedule="" if publish_now else slot.isoformat(),
        made_for_kids=False,
    )
    if not video_id:
        print("❌ Upload fail")
        return None

    meta["video_id"] = video_id
    with open(os.path.join(out_dir, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)

    remember_story(state, story)

    state.setdefault("log", []).append({
        "date": datetime.now(IST).strftime("%Y-%m-%d"),
        "kind": kind,
        "seed": seed,
        "title": title,
        "video_id": video_id,
        "duration": round(duration),
        "scheduled_for": slot.isoformat(),
    })
    save_state(state)

    print(f"\n✅ {kind.upper()} scheduled → {slot.isoformat()} (id {video_id})")
    return meta


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--force", choices=["long", "short", "both"], default=None,
                    help="Aaj ka plan ignore karke ye banao")
    ap.add_argument("--now", default="", help="Test ke liye ISO time (IST)")
    ap.add_argument("--publish-now", action="store_true",
                    help="Schedule ke bajaye turant public karo")
    args = ap.parse_args()

    state = load_state()

    if args.status:
        log = state.get("log", [])
        longs = [e for e in log if e["kind"] == "long"]
        shorts = [e for e in log if e["kind"] == "short"]
        print("🤖 AUTOPILOT STATUS")
        print(f"   Long videos : {len(longs)}")
        print(f"   Shorts      : {len(shorts)}")
        print(f"   Next long seed : {state['long_seed']}")
        print(f"   Next short seed: {state['short_seed']}")
        for e in log[-8:]:
            print(f"   • {e['date']}  {e['kind']:5s}  {e['title'][:42]:42s}  {e['video_id']}")
        return

    now = datetime.fromisoformat(args.now).replace(tzinfo=IST) if args.now else datetime.now(IST)
    jobs = plan(now, state, args.force)

    print(f"🕒 {now.isoformat()}  ({now.strftime('%A')})")
    if not jobs:
        print("😴 Aaj kuch pending nahi (sab ho chuka).")
        return

    print("📋 Aaj ka plan:")
    for j in jobs:
        print(f"   • {j['kind']:5s} → {j['slot'].isoformat()}")

    youtube_titles = []
    if not args.dry_run:
        try:
            from youtube_uploader import list_recent_titles
            youtube_titles = list_recent_titles()
        except Exception as e:
            print(f"⚠️  YouTube titles skip: {str(e)[:80]}")

    failed = 0
    for job in jobs:
        try:
            meta = run_job(job, state, dry_run=args.dry_run,
                           youtube_titles=youtube_titles,
                           publish_now=args.publish_now)
            if meta is None:
                failed += 1
        except Exception as e:
            import traceback
            traceback.print_exc()
            print(f"❌ {job['kind']} fail: {e}")
            failed += 1

    if failed:
        print(f"\n⚠️  {failed} job fail hui — kal dobara koshish hogi")
        sys.exit(1)
    print("\n🎉 Sab ho gaya. Kuch karna nahi hai.")


if __name__ == "__main__":
    main()
