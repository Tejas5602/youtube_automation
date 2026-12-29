"""Verify: channel par videos hain? scheduled hain? Sab sahi hai?"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from youtube_uploader import get_youtube_service

def main():
    svc = get_youtube_service()
    if not svc:
        print("credentials load nahi hue"); sys.exit(1)

    ch = svc.channels().list(part="contentDetails,statistics,snippet", mine=True).execute()["items"][0]
    uploads = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    st = ch["statistics"]

    print("=" * 60)
    print("CHANNEL:", ch["snippet"]["title"])
    print("  subs  :", st.get("subscriberCount"))
    print("  videos:", st.get("videoCount"))
    print("=" * 60)

    items = []
    page = ""
    while True:
        r = svc.playlistItems().list(part="snippet,contentDetails", playlistId=uploads,
                                     maxResults=50, pageToken=page).execute()
        items += r.get("items", [])
        page = r.get("nextPageToken", "")
        if not page:
            break

    if not items:
        print("❌ Koi video nahi mili")
        sys.exit(1)

    ids = [i["contentDetails"]["videoId"] for i in items]
    vids = svc.videos().list(part="snippet,status", id=",".join(ids)).execute().get("items", [])

    scheduled = 0
    for v in vids:
        s, stt = v["snippet"], v["status"]
        pub = stt.get("publishAt", "")
        icon = "📅" if pub else ("🔒" if stt["privacyStatus"] == "private" else "🌐")
        print(f"{icon} {s['title'][:58]}")
        print(f"    privacy={stt['privacyStatus']}  publishAt={pub or '(abhi nahi)'}")
        if pub:
            scheduled += 1

    print("=" * 60)
    print(f"total: {len(vids)} | scheduled: {scheduled}")
    if scheduled == 0:
        print("❌ Koi video scheduled nahi hai")
        sys.exit(1)
    print("✅ Scheduled videos maujood hain")
    print("=" * 60)

if __name__ == "__main__":
    main()
