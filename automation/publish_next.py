"""
Publish Next — har din ek nayi kahani, bina repeat.

- scripts/manifest.json se next UNUSED script uthata hai
- video bana ke YouTube par kal 8 PM ke liye schedule karta hai
- published.json mein record karta hai (dobara same kahani nahi)
- Scripts khatam ho to SAFELY ruk jata hai (kai baar same content = demonetize risk)

Usage:
  python3 automation/publish_next.py              # agla script publish
  python3 automation/publish_next.py --dry-run    # bina upload
  python3 automation/publish_next.py --status     # kitne bache hain
"""
import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")
MANIFEST = os.path.join(SCRIPTS, "manifest.json")
PUBLISHED = os.path.join(ROOT, "published.json")

IST = timezone(timedelta(hours=5, minutes=30))


def load_manifest():
    if not os.path.exists(MANIFEST):
        return []
    return json.load(open(MANIFEST, encoding="utf-8"))


def load_published():
    if not os.path.exists(PUBLISHED):
        return {"published": []}
    try:
        return json.load(open(PUBLISHED, encoding="utf-8"))
    except Exception:
        return {"published": []}


def save_published(data):
    with open(PUBLISHED, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def pending(manifest, done):
    used = {p["file"] for p in done.get("published", [])}
    return [m for m in manifest if m["file"] not in used]


def next_slot():
    """Kal shaam 8 baje IST."""
    tomorrow = (datetime.now(IST) + timedelta(days=1)).replace(
        hour=20, minute=0, second=0, microsecond=0
    )
    return tomorrow.isoformat(timespec="seconds")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--status", action="store_true")
    args = ap.parse_args()

    manifest = load_manifest()
    done = load_published()
    left = pending(manifest, done)

    print(f"📚 Total scripts : {len(manifest)}")
    print(f"✅ Published     : {len(done.get('published', []))}")
    print(f"🟡 Bacha hai     : {len(left)}")

    if args.status:
        for m in left[:12]:
            print(f"   • {m['title']}  ({m['category']})")
        return

    if not left:
        print("\n⚠️  Naye scripts khatam ho gaye.")
        print("   Purani kahani dobara publish NAHI kar rahe — YouTube ki")
        print("   'inauthentic content' policy ke against hai.")
        print("\n   Fix: scripts/manifest.json mein naye scripts add karo.")
        print("   (Action fail nahi hoga — safely ruk jayega.)")
        return

    item = left[0]
    story_path = os.path.join(SCRIPTS, item["file"])
    if not os.path.exists(story_path):
        print(f"❌ Story file nahi mili: {story_path}")
        sys.exit(1)

    slot = next_slot()
    print(f"\n🎬 Agla video: {item['title']}")
    print(f"   Category : {item['category']}")
    print(f"   File     : {item['file']}")
    print(f"   Schedule : {slot}")

    from auto_publisher import publish_one

    result = publish_one(
        title=item["title"],
        category=item["category"],
        story_file=story_path,
        schedule=slot,
        dry_run=args.dry_run,
    )

    if args.dry_run:
        print("\n🧪 Dry run — record nahi kiya")
        return

    ok = bool(result)
    if not ok:
        print("\n❌ Upload fail — record nahi kiya, kal dobara try hoga")
        sys.exit(1)

    done.setdefault("published", []).append({
        "file": item["file"],
        "title": item["title"],
        "category": item["category"],
        "video_id": result if isinstance(result, str) else "",
        "published_at": datetime.now(IST).isoformat(timespec="seconds"),
        "scheduled_for": slot,
    })
    save_published(done)

    print(f"\n✅ Done! Video ID: {result}")
    print(f"   Ab bache: {len(pending(manifest, done))} scripts")


if __name__ == "__main__":
    main()
