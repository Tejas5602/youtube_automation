# -*- coding: utf-8 -*-
"""
Channel Cleanup — channel par jo bhi videos hain, list karo aur (chaho to) delete karo.

Usage:
  python automation/channel_cleanup.py --list
  python automation/channel_cleanup.py --delete-all --confirm DELETE
  python automation/channel_cleanup.py --delete-all --confirm DELETE --keep vj7Y6vxPbIc,DLTpiChDfbw

Safety: --delete-all ko --confirm DELETE chahiye, warna kuch delete nahi hota.
"""
import argparse
import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIT = os.path.join(ROOT, "state", "channel_audit.json")

from youtube_uploader import get_youtube_service


def list_videos(svc):
    """Channel ki saari videos (metadata ke saath)."""
    ch = svc.channels().list(part="contentDetails", mine=True).execute()["items"][0]
    uploads = ch["contentDetails"]["relatedPlaylists"]["uploads"]

    items, page = [], ""
    while True:
        r = svc.playlistItems().list(part="snippet,contentDetails",
                                     playlistId=uploads, maxResults=50,
                                     pageToken=page).execute()
        items += r.get("items", [])
        page = r.get("nextPageToken", "")
        if not page:
            break

    ids = [i["contentDetails"]["videoId"] for i in items]
    if not ids:
        return []

    out = []
    for start in range(0, len(ids), 50):
        chunk = ids[start:start + 50]
        r = svc.videos().list(part="snippet,status,contentDetails",
                              id=",".join(chunk)).execute()
        for v in r.get("items", []):
            st = v["status"]
            out.append({
                "id": v["id"],
                "title": v["snippet"]["title"],
                "privacy": st["privacyStatus"],
                "publish_at": st.get("publishAt", ""),
                "duration": v.get("contentDetails", {}).get("duration", ""),
                "uploaded": v["snippet"].get("publishedAt", ""),
            })
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--delete-all", action="store_true")
    ap.add_argument("--confirm", default="", help='delete ke liye "DELETE" likho')
    ap.add_argument("--keep", default="", help="comma separated video ids jo delete nahi karne")
    args = ap.parse_args()

    svc = get_youtube_service()
    if not svc:
        print("❌ credentials load nahi hue")
        sys.exit(1)

    vids = list_videos(svc)
    print("=" * 72)
    print(f"CHANNEL PAR {len(vids)} VIDEO(S)")
    print("=" * 72)
    for v in vids:
        flag = "📅" if v["publish_at"] else ("🔒" if v["privacy"] == "private" else "🌐")
        print(f"{flag} {v['id']}  {v['privacy']:8s} {v['publish_at'][:16]:16s} {v['title'][:44]}")
    print("=" * 72)

    def _write_audit(extra=None):
        os.makedirs(os.path.dirname(AUDIT), exist_ok=True)
        data = {"videos": vids}
        if extra:
            data.update(extra)
        with open(AUDIT, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print(f"📄 audit -> {AUDIT}")

    if not args.delete_all:
        _write_audit()
        print("Sirf list. Delete karne ke liye: --delete-all --confirm DELETE")
        return

    if args.confirm.strip().upper() != "DELETE":
        print('❌ Safety: --confirm DELETE bhi do (bada DELETE)')
        sys.exit(1)

    keep = {k.strip() for k in args.keep.split(",") if k.strip()}
    targets = [v for v in vids if v["id"] not in keep]

    print(f"\n🗑️  {len(targets)} video delete ho rahi hain"
          + (f" ({len(keep)} kept)" if keep else ""))

    deleted, failed = [], []
    for v in targets:
        try:
            svc.videos().delete(id=v["id"]).execute()
            deleted.append(v)
            print(f"   ✅ deleted {v['id']}  {v['title'][:50]}")
        except Exception as e:
            failed.append(v)
            print(f"   ❌ fail {v['id']}  {str(e)[:110]}")

    _write_audit({"deleted": [v["id"] for v in deleted],
                  "failed": [v["id"] for v in failed],
                  "kept": sorted(keep)})

    print("\n" + "=" * 72)
    print(f"deleted: {len(deleted)} | failed: {len(failed)}")
    if failed:
        print("Fail wali videos:")
        for v in failed:
            print(f"   - {v['id']}  {v['title'][:50]}")
        sys.exit(1)
    print("✅ Channel saaf")


if __name__ == "__main__":
    main()
