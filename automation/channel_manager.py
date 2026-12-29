"""
Channel Manager — YouTube API se channel ki settings khud set karo.

Kya kar sakta hai (API se):
  ✅ Description badalna
  ✅ Keywords (channel tags) set karna
  ✅ Country = India
  ✅ Banner upload karna
  ✅ Video watermark lagana
  ✅ Channel info dekhna (subs, views, video count)

Kya NAHI kar sakta (YouTube API mein option hi nahi hai — manual karna padega):
  ❌ Avatar (profile picture) upload
  ❌ Handle (@name) change
  ❌ My Community ON/OFF
  ❌ 2-Step Verification
  ❌ AdSense / monetization apply

Usage:
  python3 automation/channel_manager.py show          # abhi kya hai
  python3 automation/channel_manager.py profile       # description + keywords + country
  python3 automation/channel_manager.py banner        # banner.jpg upload
  python3 automation/channel_manager.py watermark     # watermark.png lagao
  python3 automation/channel_manager.py all           # sab kuch
  python3 automation/channel_manager.py all --dry-run # bina bheje dikhao kya bhejna hai
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CH_DIR = os.path.join(ROOT, "channel")
BRAND_DIR = os.path.join(ROOT, "branding")


def _read(path: str, default: str = "") -> str:
    if os.path.exists(path):
        return open(path, encoding="utf-8").read().strip()
    return default


def load_profile() -> dict:
    meta = {}
    meta_path = os.path.join(CH_DIR, "meta.json")
    if os.path.exists(meta_path):
        meta = json.load(open(meta_path, encoding="utf-8"))

    return {
        "title": meta.get("channel_title", "Kahani Ka Pitara"),
        "description": _read(os.path.join(CH_DIR, "description.txt")),
        # YouTube keywords ek hi string hoti hai, spaces allowed in quotes
        "keywords": _read(os.path.join(CH_DIR, "keywords.txt")).replace("\n", " "),
        "country": meta.get("country", "IN"),
        "default_language": meta.get("default_language", "hi"),
    }


def get_service():
    from youtube_uploader import get_youtube_service
    return get_youtube_service()


def fetch_channel(service) -> dict:
    """Apni channel ki info lo."""
    resp = service.channels().list(part="snippet,statistics,brandingSettings", mine=True).execute()
    items = resp.get("items", [])
    if not items:
        return {}
    return items[0]


def cmd_show(service=None, dry_run=False):
    service = service or get_service()
    if not service:
        return

    ch = fetch_channel(service)
    if not ch:
        print("❌ Channel nahi mila. Ye Gmail kisi YouTube channel se juda hai?")
        return

    sn = ch.get("snippet", {})
    st = ch.get("statistics", {})
    br = ch.get("brandingSettings", {}).get("channel", {})
    img = ch.get("brandingSettings", {}).get("image", {})

    print("=" * 58)
    print("📺 CHANNEL INFO")
    print("=" * 58)
    print(f"  ID:           {ch.get('id', '')}")
    print(f"  Title:        {sn.get('title', '')}")
    print(f"  Custom URL:   {sn.get('customUrl', '(nahi hai)')}")
    print(f"  Country:      {sn.get('country', '(set nahi)')}")
    print(f"  Subs:         {st.get('subscriberCount', '?')}")
    print(f"  Views:        {st.get('viewCount', '?')}")
    print(f"  Videos:       {st.get('videoCount', '?')}")
    print()
    print(f"  Keywords set: {'✅ haan' if br.get('keywords') else '❌ nahi'}")
    desc = br.get("description", "")
    print(f"  Description:  {len(desc)} chars {'✅' if len(desc) > 200 else '❌ (bahut chhoti — kam se kam 200 chahiye)'}")
    if desc:
        first = desc.split("\n")[0][:70]
        print(f"                pehli line: {first}...")
    print(f"  Banner:       {'✅ lagi hai' if img.get('bannerExternalUrl') else '❌ nahi lagi'}")
    print("=" * 58)


def cmd_profile(service=None, dry_run=False):
    """Description + keywords + country + language set karo."""
    profile = load_profile()

    if not profile["description"]:
        print(f"❌ Description file khaali hai: channel/description.txt")
        return

    service = service or get_service()
    if not service:
        return

    ch = fetch_channel(service)
    if not ch:
        print("❌ Channel nahi mila.")
        return

    body = {
        "id": ch["id"],
        "brandingSettings": {
            "channel": {
                "title": profile["title"],
                "description": profile["description"],
                "keywords": profile["keywords"],
                "country": profile["country"],
                "defaultLanguage": profile["default_language"],
            }
        },
    }

    print("📝 Channel profile update kar raha hoon...")
    print(f"   Title:       {profile['title']}")
    print(f"   Description: {len(profile['description'])} chars")
    print(f"   Keywords:    {profile['keywords'][:60]}...")
    print(f"   Country:     {profile['country']}")
    print(f"   Language:    {profile['default_language']}")

    if dry_run:
        print("\n🧪 Dry run — kuch nahi bheja. Payload:")
        print(json.dumps(body, ensure_ascii=False, indent=2)[:800])
        return

    try:
        service.channels().update(part="brandingSettings", body=body).execute()
        print("✅ Profile update ho gaya!")
    except Exception as e:
        msg = str(e)
        print(f"❌ Update fail: {msg[:300]}")
        if "insufficient" in msg.lower() or "scope" in msg.lower() or "403" in msg:
            print("   → Token mein 'youtube.force-ssl' scope nahi hai.")
            print("   → Fix: credentials/token.json delete karo, phir")
            print("          python3 automation/setup_wizard.py  (dobara login)")


def cmd_banner(service=None, dry_run=False):
    """Banner upload karo (channelBanners.insert → channels.update)."""
    path = os.path.join(BRAND_DIR, "banner.jpg")
    if not os.path.exists(path):
        print(f"❌ Banner nahi mila: {path}")
        print("   Banao: python3 automation/brand_assets.py")
        return

    service = service or get_service()
    if not service:
        return

    ch = fetch_channel(service)
    if not ch:
        print("❌ Channel nahi mila.")
        return

    if dry_run:
        print(f"🧪 Dry run — banner upload hota: {path}")
        return

    from googleapiclient.http import MediaFileUpload
    print(f"🖼️  Banner upload: {path}")
    try:
        res = service.channelBanners().insert(
            media_body=MediaFileUpload(path, mimetype="image/jpeg")
        ).execute()
        url = res.get("url", "")
        print(f"   Upload ho gaya → {url[:60]}...")

        body = {
            "id": ch["id"],
            "brandingSettings": {"image": {"bannerExternalUrl": url}},
        }
        service.channels().update(part="brandingSettings", body=body).execute()
        print("✅ Banner channel par lag gaya!")
        print("   (YouTube ko process hone mein 1-2 minute lag sakte hain)")
    except Exception as e:
        print(f"❌ Banner fail: {str(e)[:300]}")


def cmd_watermark(service=None, dry_run=False):
    """Video watermark lagao (subscribe button)."""
    path = os.path.join(BRAND_DIR, "watermark.png")
    if not os.path.exists(path):
        print(f"❌ Watermark nahi mila: {path}")
        print("   Banao: python3 automation/brand_assets.py")
        return

    service = service or get_service()
    if not service:
        return

    ch = fetch_channel(service)
    if not ch:
        print("❌ Channel nahi mila.")
        return

    if dry_run:
        print(f"🧪 Dry run — watermark lagta: {path}")
        return

    from googleapiclient.http import MediaFileUpload
    try:
        # Pehle image upload karke URL lo
        res = service.channelBanners().insert(
            media_body=MediaFileUpload(path, mimetype="image/png")
        ).execute()
        url = res.get("url", "")

        body = {
            "position": {"type": "corner", "cornerPosition": "bottomRight"},
            "timing": {"type": "offset", "offsetMs": 0},
            "imageUrl": url,
            "targetChannelId": ch["id"],
        }
        service.watermarks().set(channelId=ch["id"], body=body).execute()
        print("✅ Watermark lag gaya (bottom-right, poore video par)")
    except Exception as e:
        print(f"❌ Watermark fail: {str(e)[:300]}")


MANUAL = """
╔══════════════════════════════════════════════════════════╗
║  YE 3 CHEEZEIN SIRF TUM KAR SAKTE HO (API mein option nahi) ║
╚══════════════════════════════════════════════════════════╝

1. AVATAR (profile picture) — 1 minute
   Studio → Customization → Branding → Picture
   File: branding/avatar.png

2. HANDLE (@name) — 1 minute
   Studio → Customization → Basic info → Handle
   Try: @KahaniKaPitara
   ⚠️ 14 din mein 2 baar hi change hota hai

3. MY COMMUNITY OFF — 10 second
   Channel → Community → Settings → "Viewers can post" → OFF

BAAKI SAB AUTOMATIC:
   ✅ Description      → channel_manager.py profile
   ✅ Keywords         → channel_manager.py profile
   ✅ Country India    → channel_manager.py profile
   ✅ Banner           → channel_manager.py banner
   ✅ Watermark        → channel_manager.py watermark
   ✅ Videos publish   → auto_publisher.py
   ✅ Thumbnails       → pipeline
   ✅ Shorts           → shorts_maker.py
"""


def main():
    parser = argparse.ArgumentParser(description="Channel Manager")
    parser.add_argument("action", choices=["show", "profile", "banner", "watermark", "all", "manual"])
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    if args.action == "manual":
        print(MANUAL)
        return

    if args.action == "show":
        cmd_show(dry_run=args.dry_run)
        return

    if args.action == "all":
        cmd_profile(dry_run=args.dry_run)
        print()
        cmd_banner(dry_run=args.dry_run)
        print()
        cmd_watermark(dry_run=args.dry_run)
        print()
        print(MANUAL)
        return

    {"profile": cmd_profile, "banner": cmd_banner, "watermark": cmd_watermark}[args.action](
        dry_run=args.dry_run
    )


if __name__ == "__main__":
    main()
