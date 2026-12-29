"""
🎬 Full Automation Pipeline — Ek command mein poora video package.
Usage:
  python3 automation/pipeline.py --title "Gareeb Nagin Ma Ki Kahani" --category moral
  python3 automation/pipeline.py --title "Purani Haveli Ka Raaz" --category horror --story scripts/haveli.txt
"""
import argparse
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))

from script_generator import generate_script
from tts_hindi import generate_hindi_audio
from thumbnail_maker import make_thumbnail
from video_maker import make_video
from seo_package import generate_seo, save_seo_package


def slugify(text: str) -> str:
    """Title se folder name banao."""
    # Hindi ko romanize nahi karte — safe slug
    slug = re.sub(r'[^\w\s-]', '', text.lower())
    slug = re.sub(r'[\s_]+', '_', slug)
    return slug[:50] or "kahani"


def run_pipeline(title: str, category: str, story_text: str = "", output_base: str = "output"):
    print(f"\n{'='*60}")
    print(f"🎬 KAHANI KA PITARA — Automation Pipeline")
    print(f"   Title: {title}")
    print(f"   Category: {category}")
    print(f"{'='*60}\n")

    slug = slugify(title)
    output_dir = os.path.join(output_base, slug)
    os.makedirs(output_dir, exist_ok=True)

    start = time.time()

    # Step 1: Script
    print("📝 Step 1/5: Script generate kar raha hoon...")
    result = generate_script(title, category, story_text)
    script_path = os.path.join(output_dir, "script.txt")
    with open(script_path, "w", encoding="utf-8") as f:
        f.write(result["script"])
    print(f"   ✅ Script: {result['word_count']} words, ~{result['runtime_min']} min")
    print(f"   ✅ Best hook (score {result['hooks'][0][1]}): {result['hooks'][0][0][:80]}...")

    # Step 2: Hindi Audio
    print("\n🎙️  Step 2/5: Hindi audio bana raha hoon...")
    audio_path = os.path.join(output_dir, "audio.mp3")
    audio_result = generate_hindi_audio(result["script"], audio_path)
    if not audio_result:
        print("   ⚠️  Audio fail — placeholder try karo ya apne PC par edge-tts chalao")
        audio_path = ""

    # Step 3: Thumbnail
    print("\n🖼️  Step 3/5: Thumbnail bana raha hoon...")
    thumb_path = os.path.join(output_dir, "thumbnail.jpg")
    make_thumbnail(title, category, thumb_path, subtitle="Hindi Kahani")

    # Step 4: Video
    print("\n🎬 Step 4/5: Video bana raha hoon...")
    video_path = os.path.join(output_dir, "video.mp4")
    if audio_path and os.path.exists(audio_path):
        make_video(result["script"], audio_path, video_path, title)
    else:
        print("   ⚠️  Audio nahi hai — video skip. Script + thumbnail ready hai.")

    # Step 5: SEO
    print("\n📝 Step 5/5: SEO package bana raha hoon...")
    seo = generate_seo(title, category, result["best_hook"])
    save_seo_package(seo, output_dir)

    # Upload checklist
    checklist_path = os.path.join(output_dir, "UPLOAD_CHECKLIST.md")
    with open(checklist_path, "w", encoding="utf-8") as f:
        f.write(f"""# 📤 Upload Checklist — {title}

## Files (output/{slug}/)
- [ ] video.mp4 — video upload karo
- [ ] thumbnail.jpg — thumbnail set karo
- [ ] script.txt — backup
- [ ] seo.txt — title, description, tags copy karo

## YouTube Studio Steps
1. YouTube Studio → Create → Upload video
2. Title: `{seo['best_title']}`
3. Description: seo.txt se copy karo
4. Thumbnail: thumbnail.jpg upload karo
5. Audience: "No, it's not made for kids" (horror) ya "Yes" (moral/panchtantra)
6. Language: Hindi
7. Category: Entertainment
8. Tags: seo.txt se copy karo
9. AI use: Agar realistic AI scene hai to "Yes", cartoon/illustration hai to "No"
10. Visibility: Schedule → {time.strftime('%d %b %Y')} 8:00 PM IST
11. Publish!

## After Upload
- [ ] 48 ghante baad yt-retention se analytics check karo
- [ ] Comments ka reply karo (yt-comment skill)
- [ ] Best performing video ko community post mein share karo

---
**ship it, or change it?**
""")
    print(f"  ✅ Checklist: {checklist_path}")

    elapsed = time.time() - start
    print(f"\n{'='*60}")
    print(f"✅ DONE in {elapsed:.0f}s — Package ready: output/{slug}/")
    print(f"   📄 script.txt | 🎙️ audio.mp3 | 🖼️ thumbnail.jpg | 🎬 video.mp4 | 📝 seo.txt")
    print(f"\n   Ab YouTube Studio mein upload karo. Raat 8 baje schedule karo.")
    print(f"{'='*60}\n")

    return output_dir


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Hindi Stories Automation Pipeline")
    parser.add_argument("--title", required=True, help="Kahani ka title")
    parser.add_argument("--category", default="horror",
                        choices=["horror", "moral", "mythology", "panchtantra"])
    parser.add_argument("--story", help="Kahani text file (optional)")
    parser.add_argument("--output", default="output", help="Output folder")
    args = parser.parse_args()

    story_text = ""
    if args.story and os.path.exists(args.story):
        story_text = open(args.story, encoding="utf-8").read()
        print(f"📖 Story file loaded: {args.story} ({len(story_text)} chars)")

    run_pipeline(args.title, args.category, story_text, args.output)
