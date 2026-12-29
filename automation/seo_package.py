"""
SEO Package — yt-package + yt-seo skill ka Hindi version.
Title + thumbnail lint, description, tags, chapters.
"""
import os
import subprocess
import sys

TITLE_PY = os.path.join(os.path.dirname(__file__), "..", ".claude", "skills", "yt-package", "title.py")


def lint_title_thumbnail(title: str, thumbnail_text: str) -> dict:
    """title.py se title+thumbnail lint karo."""
    if not os.path.exists(TITLE_PY):
        return {"ok": True, "note": "title.py not found, manual check karo"}
    try:
        result = subprocess.run(
            [sys.executable, TITLE_PY, "--title", title, "--thumb", thumbnail_text],
            capture_output=True, text=True, timeout=10
        )
        return {"ok": True, "output": result.stdout.strip(), "stderr": result.stderr.strip()}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def generate_seo(title: str, category: str, hook: str = "") -> dict:
    """Full SEO package generate karo."""
    # Title variations (Hinglish — Hindi search ke liye best, 60 chars ke andar)
    # yt-package rule: title aur thumbnail ek jaise nahi hone chahiye
    titles = [
        f"{title} | Hindi Kahani",
        f"{title} — Darawni Kahani Hindi Mein",
        f"{title} | Kahani Suno Hindi",
    ]

    # Thumbnail text (3 words max, title se alag — curiosity gap)
    # Title repeat mat karo — thumbnail mein curiosity wala twist likho
    thumb_map = {
        "horror": "Band Kamra",
        "moral": "Raat Bhar Suno",
        "mythology": "Sachhi Katha",
        "panchtantra": "Badi Seekh",
    }
    thumb_text = thumb_map.get(category, "Raat Bhar Suno")

    lint = lint_title_thumbnail(titles[0], thumb_text)

    description = f"""{title}

{hook}

Ek nayi kahani, har raat 8 baje. Subscribe karo aur kahani suno.

⏰ Chapters:
0:00 — Kahani shuru
1:00 — Kahani aage badhti hai
3:00 — Sabse darawna pal
4:30 — Twist
5:30 — Seekh

📌 Ye ek kaalpanik kahani hai. Manoranjan ke liye hai.

#HindiKahani #Kahani #HindiStories #MoralStories #DarawniKahani #KahaniKaPitara
"""

    tags = [
        "hindi kahani", "hindi kahaniya", "moral stories hindi", "darawni kahani",
        "hindi horror story", "kahani suno", "panchtantra kahani", "nagin kahani",
        "chudail kahani", "hindi story", "kahani ka pitara", "raat ki kahani",
        "hindi moral story", "gaon ki kahani", "hindi katha",
    ]

    return {
        "titles": titles,
        "best_title": titles[0],
        "thumbnail_text": thumb_text,
        "lint": lint,
        "description": description,
        "tags": tags,
        "category": category,
    }


def save_seo_package(seo: dict, output_dir: str):
    """SEO package ko file mein save karo."""
    seo_path = os.path.join(output_dir, "seo.txt")
    with open(seo_path, "w", encoding="utf-8") as f:
        f.write(f"TITLE: {seo['best_title']}\n\n")
        f.write(f"THUMBNAIL TEXT: {seo['thumbnail_text']}\n\n")
        f.write(f"DESCRIPTION:\n{seo['description']}\n\n")
        f.write(f"TAGS: {', '.join(seo['tags'])}\n\n")
        f.write(f"CATEGORY: {seo['category']}\n")
        if seo.get("lint", {}).get("output"):
            f.write(f"\nLINT RESULT:\n{seo['lint']['output']}\n")
    print(f"  📝 SEO package: {seo_path}")
    return seo_path


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="SEO Package")
    parser.add_argument("--title", required=True)
    parser.add_argument("--category", default="horror")
    args = parser.parse_args()
    seo = generate_seo(args.title, args.category)
    print(f"Title: {seo['best_title']}")
    print(f"Thumbnail: {seo['thumbnail_text']}")
    print(f"Tags: {', '.join(seo['tags'])}")
