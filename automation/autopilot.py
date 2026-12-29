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
from tts_engine import narrate, probe_duration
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

LONG_DAYS = {0, 3}          # Monday, Thursday
LONG_SLOT = (20, 0)         # 8:00 PM IST
SHORT_SLOT = (19, 0)        # 7:00 PM IST

LONG_BAND = (600, 870)      # 10 - 14.5 minute
SHORT_BAND = (88, 152)      # 1:30 - 2:30 minute

BASE_RATE = "-8%"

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
    """Aaj kya karna hai."""
    jobs = []
    today = now.strftime("%Y-%m-%d")

    if force in ("short", "both") or force is None:
        if not already_done(state, today, "short"):
            jobs.append({"kind": "short", "slot": slot_for("short", now)})

    want_long = force in ("long", "both") or (force is None and now.weekday() in LONG_DAYS)
    if want_long and not already_done(state, today, "long"):
        jobs.append({"kind": "long", "slot": slot_for("long", now)})

    return jobs


# ---------------------------------------------------------------------------
# narration ko duration band mein laao
# ---------------------------------------------------------------------------

def fit_narration(kind, story, out_dir):
    """TTS karo aur duration 10-14 min (ya 1:30-2:30) mein laao."""
    lo, hi = LONG_BAND if kind == "long" else SHORT_BAND
    audio_path = os.path.join(out_dir, "audio.mp3")
    rate = BASE_RATE
    result = None

    for attempt in range(3):
        res = narrate(story["plain"], audio_path, rate=rate)
        d = res["duration"]
        result = res
        print(f"  ⏱️  Attempt {attempt+1}: {d:.0f}s (target {lo}-{hi}s) @ {rate}")
        if lo <= d <= hi:
            return result, rate
        if attempt == 2:
            break
        if d < lo:
            factor = lo / max(d, 1)
            pct = min(35, int((factor - 1) * 100) + 3)
            rate = f"-{pct}%"
        else:
            factor = hi / max(d, 1)
            pct = min(20, int((1 - factor) * 100) + 3)
            rate = f"+{pct}%"

    print(f"  ⚠️  Band se bahar: {result['duration']:.0f}s — phir bhi aage badh rahe hain")
    return result, rate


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

def run_job(job, state, dry_run=False):
    kind = job["kind"]
    spec = SPECS[kind]
    slot = job["slot"]
    seed = next_seed(state, kind)

    print("\n" + "=" * 64)
    print(f"🎬 {kind.upper()} video — seed {seed}")
    print(f"   slot: {slot.isoformat()}")
    print("=" * 64)

    story = make_story(seed, kind)
    print(f"📖 Title: {story['title']}")
    print(f"   {story['word_count']} words (~{story['est_minutes']} min estimate)")

    out_dir = os.path.join(WORK_DIR, f"{kind}_{seed}")
    os.makedirs(out_dir, exist_ok=True)

    with open(os.path.join(out_dir, "script.txt"), "w", encoding="utf-8") as f:
        f.write(story["title"] + "\n\n" + story["plain"])

    # 1. narration
    print("\n🎙️  Narration...")
    audio, rate = fit_narration(kind, story, out_dir)
    duration = audio["duration"]
    words = audio["words"]
    print(f"   final: {duration:.0f}s ({duration/60:.1f} min), rate {rate}")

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
        "scheduled_for": slot.isoformat(), "tags": tags,
        "tts_engine": audio.get("engine", "?"),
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
        privacy="private",
        schedule=slot.isoformat(),
        made_for_kids=False,
    )
    if not video_id:
        print("❌ Upload fail")
        return None

    meta["video_id"] = video_id
    with open(os.path.join(out_dir, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)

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

    failed = 0
    for job in jobs:
        try:
            meta = run_job(job, state, dry_run=args.dry_run)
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
