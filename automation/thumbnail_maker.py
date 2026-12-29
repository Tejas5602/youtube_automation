"""
Thumbnail Maker — 1280x720, Hindi text, high contrast.
yt-package skill ke rules: 3 words max, bada text, 1 character, curiosity gap.
"""
import os
import sys
import textwrap

sys.path.insert(0, os.path.dirname(__file__))
from config import THUMBNAIL_WIDTH, THUMBNAIL_HEIGHT, THUMBNAIL_COLORS

try:
    from PIL import Image, ImageDraw, ImageFont
    HAS_PIL = True
except ImportError:
    HAS_PIL = False


def _find_hindi_font(size: int):
    """Hindi font dhoondo (Devanagari support)."""
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf",
        "/usr/share/fonts/truetype/lohit-devanagari/lohit_devanagari.ttf",
    ]
    # System fonts try karo
    import subprocess
    try:
        result = subprocess.run(["fc-list", ":lang=hi", "file"], capture_output=True, text=True, timeout=5)
        for line in result.stdout.split("\n"):
            if line.strip():
                candidates.insert(0, line.strip())
    except Exception:
        pass

    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    # Fallback: default font
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size)
    except Exception:
        return ImageFont.load_default()


def make_thumbnail(title: str, category: str, output_path: str, subtitle: str = "") -> str:
    """
    Thumbnail banao: dark bg, bada Hindi text, category color.
    """
    if not HAS_PIL:
        print("  ❌ PIL nahi hai. pip install pillow")
        return ""

    colors = THUMBNAIL_COLORS.get(category, THUMBNAIL_COLORS["horror"])
    bg_color = colors["bg"]
    text_color = colors["text"]
    accent_color = colors["accent"]

    img = Image.new("RGB", (THUMBNAIL_WIDTH, THUMBNAIL_HEIGHT), bg_color)
    draw = ImageDraw.Draw(img)

    # Gradient effect (simple: darker bottom)
    for y in range(THUMBNAIL_HEIGHT):
        factor = 1 - (y / THUMBNAIL_HEIGHT) * 0.4
        r = int(bg_color[0] * factor)
        g = int(bg_color[1] * factor)
        b = int(bg_color[2] * factor)
        draw.line([(0, y), (THUMBNAIL_WIDTH, y)], fill=(r, g, b))

    # Accent border
    draw.rectangle([0, 0, THUMBNAIL_WIDTH, 12], fill=accent_color)
    draw.rectangle([0, THUMBNAIL_HEIGHT - 12, THUMBNAIL_WIDTH, THUMBNAIL_HEIGHT], fill=accent_color)

    # Category badge
    badge_font = _find_hindi_font(36)
    badge_text = {"horror": "👻 DARAWNI KAHANI", "moral": "❤️ MORAL KAHANI",
                  "mythology": "🙏 KATHA", "panchtantra": "🦁 PANCHTANTRA"}.get(category, "📖 KAHANI")
    draw.text((40, 30), badge_text, fill=accent_color, font=badge_font)

    # Title text (bada, center)
    # Title ko 2-3 lines mein todo
    title_font = _find_hindi_font(90)
    lines = textwrap.wrap(title, width=18)
    if len(lines) > 3:
        lines = lines[:3]

    total_height = len(lines) * 110
    start_y = (THUMBNAIL_HEIGHT - total_height) // 2 - 20

    for i, line in enumerate(lines):
        # Text shadow
        bbox = draw.textbbox((0, 0), line, font=title_font)
        text_w = bbox[2] - bbox[0]
        x = (THUMBNAIL_WIDTH - text_w) // 2
        y = start_y + i * 110
        draw.text((x + 4, y + 4), line, fill=(0, 0, 0), font=title_font)
        draw.text((x, y), line, fill=text_color, font=title_font)

    # Subtitle (agar ho)
    if subtitle:
        sub_font = _find_hindi_font(44)
        bbox = draw.textbbox((0, 0), subtitle, font=sub_font)
        text_w = bbox[2] - bbox[0]
        x = (THUMBNAIL_WIDTH - text_w) // 2
        y = start_y + total_height + 20
        draw.text((x, y), subtitle, fill=accent_color, font=sub_font)

    # Channel name bottom
    ch_font = _find_hindi_font(32)
    ch_text = "Kahani Ka Pitara"
    bbox = draw.textbbox((0, 0), ch_text, font=ch_font)
    text_w = bbox[2] - bbox[0]
    draw.text(((THUMBNAIL_WIDTH - text_w) // 2, THUMBNAIL_HEIGHT - 60), ch_text,
              fill=(200, 200, 200), font=ch_font)

    img.save(output_path, "JPEG", quality=92)
    print(f"  🖼️  Thumbnail ready: {output_path}")
    return output_path


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Thumbnail Maker")
    parser.add_argument("--title", required=True)
    parser.add_argument("--category", default="horror")
    parser.add_argument("--output", required=True)
    parser.add_argument("--subtitle", default="")
    args = parser.parse_args()
    make_thumbnail(args.title, args.category, args.output, args.subtitle)
