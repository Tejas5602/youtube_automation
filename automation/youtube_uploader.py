"""
YouTube Auto-Uploader — YouTube Data API v3 se video publish karo.
Agent khud publish karega — tumhe YouTube Studio kholne ki zarurat nahi.

ONE-TIME SETUP (sirf ek baar, 10 min):
1. console.cloud.google.com → New Project → "Kahani Ka Pitara"
2. APIs & Services → Enable "YouTube Data API v3"
3. Credentials → Create OAuth Client ID → Desktop App
4. client_secrets.json download karo → is folder mein rakho
5. Pehli baar run karo → browser mein Google login → Allow
6. token.json ban jayega → uske baad kabhi login nahi karna padega

Usage:
  python3 automation/youtube_uploader.py --video output/.../video.mp4 --title "..." --description "..." --tags "hindi kahani" --schedule "2026-12-30T20:00:00+05:30"
  python3 automation/youtube_uploader.py --video ... --title ... --privacy private  # test ke liye
"""
import argparse
import os
import sys
import time

# Google API imports (requirements.txt mein hai)
try:
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    HAS_GOOGLE_API = True
except ImportError:
    HAS_GOOGLE_API = False

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
CLIENT_SECRETS = os.path.join(os.path.dirname(__file__), "client_secrets.json")
TOKEN_FILE = os.path.join(os.path.dirname(__file__), "token.json")


def get_youtube_service():
    """OAuth login karo ya saved token use karo."""
    if not HAS_GOOGLE_API:
        print("❌ google-api-python-client nahi hai.")
        print("   pip install google-api-python-client google-auth-oauthlib")
        return None

    if not os.path.exists(CLIENT_SECRETS):
        print(f"❌ client_secrets.json nahi mila: {CLIENT_SECRETS}")
        print("   ONE-TIME SETUP (10 min):")
        print("   1. console.cloud.google.com → New Project")
        print("   2. YouTube Data API v3 enable karo")
        print("   3. OAuth Client ID (Desktop) banao")
        print("   4. client_secrets.json yahan rakho")
        print("   Details: AUTOMATION_STEPS.md mein hai")
        return None

    creds = None
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            print("🔐 Pehli baar Google login — browser khulega...")
            flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRETS, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, "w") as f:
            f.write(creds.to_json())
        print("✅ Login ho gaya! token.json save ho gaya. Ab kabhi login nahi karna padega.")

    return build("youtube", "v3", credentials=creds)


def upload_video(video_path: str, title: str, description: str, tags: list,
                 privacy: str = "private", schedule: str = "",
                 category_id: str = "24", made_for_kids: bool = False) -> str:
    """
    Video upload karo. Returns video_id ya "".
    privacy: "private" | "unlisted" | "public"
    schedule: ISO 8601 datetime (e.g. "2026-12-30T20:00:00+05:30") — private + publishAt
    """
    service = get_youtube_service()
    if not service:
        return ""

    if not os.path.exists(video_path):
        print(f"❌ Video nahi mili: {video_path}")
        return ""

    body = {
        "snippet": {
            "title": title[:100],  # YouTube limit
            "description": description[:5000],
            "tags": tags[:15],
            "categoryId": category_id,  # 24 = Entertainment
        },
        "status": {
            "privacyStatus": "private" if schedule else privacy,
            "selfDeclaredMadeForKids": made_for_kids,
            "madeForKids": made_for_kids,
        }
    }

    if schedule:
        body["status"]["publishAt"] = schedule
        print(f"📅 Schedule: {schedule}")

    media = MediaFileUpload(video_path, chunksize=-1, resumable=True)
    request = service.videos().insert(part="snippet,status", body=body, media_body=media)

    print(f"📤 Uploading: {title}")
    print(f"   File: {video_path} ({os.path.getsize(video_path) / (1024*1024):.1f} MB)")
    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            progress = int(status.progress() * 100)
            print(f"   ⏳ {progress}%", end="\r")
    print()

    video_id = response.get("id", "")
    print(f"✅ Upload ho gaya! Video ID: {video_id}")
    print(f"   URL: https://www.youtube.com/watch?v={video_id}")

    # Thumbnail set karo (agar hai)
    thumb_path = os.path.join(os.path.dirname(video_path), "thumbnail.jpg")
    if os.path.exists(thumb_path):
        try:
            service.thumbnails().set(videoId=video_id,
                                     media_body=MediaFileUpload(thumb_path)).execute()
            print(f"🖼️  Thumbnail set ho gaya")
        except Exception as e:
            print(f"⚠️  Thumbnail fail: {e}")

    return video_id


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="YouTube Auto-Uploader")
    parser.add_argument("--video", required=True, help="video.mp4 path")
    parser.add_argument("--title", required=True)
    parser.add_argument("--description", default="")
    parser.add_argument("--tags", default="hindi kahani")
    parser.add_argument("--privacy", default="private", choices=["private", "unlisted", "public"])
    parser.add_argument("--schedule", default="", help="ISO datetime, e.g. 2026-12-30T20:00:00+05:30")
    parser.add_argument("--kids", action="store_true", help="Made for kids")
    args = parser.parse_args()

    tags = [t.strip() for t in args.tags.split(",") if t.strip()]
    upload_video(args.video, args.title, args.description, tags,
                 args.privacy, args.schedule, made_for_kids=args.kids)
