"""
Auto Publisher — Poora weekly cycle ek command mein.
Script → Audio → Thumbnail → Video → SEO → YouTube Upload (scheduled)

Usage:
  # Ek video banao + upload karo
  python3 automation/auto_publisher.py --title "Purani Haveli Ka Raaz" --category horror --story scripts/002_purani_haveli_ka_raaz.txt --schedule "2026-12-30T20:00:00+05:30"

  # Poora week (4 long videos schedule karo)
  python3 automation/auto_publisher.py --week

  # Sirf test (bina upload ke)
  python3 automation/auto_publisher.py --title "..." --category horror --dry-run
"""
import argparse
import os
import sys
import time
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(__file__))

from pipeline import run_pipeline
from youtube_uploader import upload_video


# Weekly schedule (IST) — WEEKLY_PLAN.md ke hisaab se
WEEKLY_SCHEDULE = [
    {"day": "Monday", "time": "20:00", "type": "long", "category": "horror"},
    {"day": "Wednesday", "time": "20:00", "type": "long", "category": "horror"},
    {"day": "Friday", "time": "20:00", "type": "long", "category": "moral"},
    {"day": "Sunday", "time": "20:00", "type": "long", "category": "mythology"},
]

# Ready scripts (scripts/ folder)
READY_SCRIPTS = [
    {"title": "Gareeb Nagin Ma Ki Kahani", "category": "moral", "file": "scripts/001_gareeb_nagin_ma.txt"},
    {"title": "Purani Haveli Ka Raaz", "category": "horror", "file": "scripts/002_purani_haveli_ka_raaz.txt"},
    {"title": "Chudail Aur Do Dost", "category": "horror", "file": "scripts/003_chudail_aur_do_dost.txt"},
    {"title": "Panchtantra: Lalchi Kutta", "category": "panchtantra", "file": "scripts/004_panchtantra_lalchi_kutta.txt"},
    {"title": "Shiv-Parvati Vivah Katha", "category": "mythology", "file": "scripts/005_shiv_parvati_vivah.txt"},
]


def publish_one(title: str, category: str, story_file: str = "",
                schedule: str = "", dry_run: bool = False) -> str:
    """Ek video: pipeline + upload."""
    story_text = ""
    if story_file and os.path.exists(story_file):
        story_text = open(story_file, encoding="utf-8").read()

    # Pipeline (script + audio + thumbnail + video + SEO)
    output_dir = run_pipeline(title, category, story_text)

    if dry_run:
        print("🧪 Dry run — upload skip. Package ready hai.")
        return output_dir

    # SEO padho
    seo_path = os.path.join(output_dir, "seo.txt")
    seo_text = open(seo_path, encoding="utf-8").read() if os.path.exists(seo_path) else ""
    # Simple parse: TITLE line, TAGS line
    seo_title = title
    seo_desc = ""
    seo_tags = ["hindi kahani", "hindi kahaniya", "kahani ka pitara"]
    for line in seo_text.split("\n"):
        if line.startswith("TITLE:"):
            seo_title = line.replace("TITLE:", "").strip()
        elif line.startswith("TAGS:"):
            seo_tags = [t.strip() for t in line.replace("TAGS:", "").split(",")]
    seo_desc = seo_text  # Full SEO file as description (simple)

    # Upload
    video_path = os.path.join(output_dir, "video.mp4")
    kids = category in ("moral", "panchtantra")
    video_id = upload_video(video_path, seo_title, seo_desc, seo_tags,
                            privacy="private", schedule=schedule, made_for_kids=kids)
    return video_id


def publish_week(start_date: str = "", dry_run: bool = False):
    """Poora week schedule karo (4 long videos)."""
    if not start_date:
        # Agla Monday
        today = datetime.now()
        days_ahead = (7 - today.weekday()) % 7
        if days_ahead == 0:
            days_ahead = 7
        start_date = (today + timedelta(days=days_ahead)).strftime("%Y-%m-%d")

    print(f"\n📅 Week starting: {start_date}")
    print(f"   4 long videos schedule honge (Mon/Wed/Fri/Sun 8 PM IST)\n")

    day_offsets = {"Monday": 0, "Wednesday": 2, "Friday": 4, "Sunday": 6}
    base = datetime.strptime(start_date, "%Y-%m-%d")

    for i, slot in enumerate(WEEKLY_SCHEDULE):
        script = READY_SCRIPTS[i % len(READY_SCRIPTS)]
        date = base + timedelta(days=day_offsets[slot["day"]])
        schedule = date.strftime("%Y-%m-%d") + f"T{slot['time']}:00+05:30"

        print(f"\n{'='*50}")
        print(f"📹 Video {i+1}/4: {script['title']} ({slot['day']} {slot['time']})")
        print(f"{'='*50}")

        publish_one(script["title"], script["category"], script["file"],
                    schedule=schedule, dry_run=dry_run)
        time.sleep(2)

    print(f"\n✅ Week complete! 4 videos scheduled.")
    print(f"   YouTube Studio mein jaake check karo — sab 'Scheduled' dikhenge.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Auto Publisher — Kahani Ka Pitara")
    parser.add_argument("--title", help="Kahani ka title (single video)")
    parser.add_argument("--category", default="horror")
    parser.add_argument("--story", help="Story file path")
    parser.add_argument("--schedule", default="", help="ISO datetime")
    parser.add_argument("--week", action="store_true", help="Poora week schedule karo")
    parser.add_argument("--dry-run", action="store_true", help="Bina upload ke test")
    args = parser.parse_args()

    if args.week:
        publish_week(dry_run=args.dry_run)
    elif args.title:
        publish_one(args.title, args.category, args.story, args.schedule, args.dry_run)
    else:
        print("Usage:")
        print("  Single: python3 automation/auto_publisher.py --title '...' --category horror --story scripts/xxx.txt --schedule '2026-12-30T20:00:00+05:30'")
        print("  Week:   python3 automation/auto_publisher.py --week")
        print("  Test:   python3 automation/auto_publisher.py --title '...' --dry-run")
