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

import base64
import json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# youtube.upload  → video upload, thumbnail, banner, watermark
# youtube.force-ssl → channel details update (description, keywords, country)
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
]

# Credentials kahan dhundhein (is order mein):
# 1. Environment variable (GitHub Actions / server ke liye) — RECOMMENDED
# 2. credentials/ folder (local, gitignored)
# 3. automation/ folder (purana location, gitignored)
CRED_DIR_CANDIDATES = [
    os.path.join(ROOT, "credentials"),
    os.path.join(ROOT, "automation"),
]
CRED_DIR = os.path.join(ROOT, "credentials")
CLIENT_SECRETS = os.path.join(CRED_DIR, "client_secrets.json")
TOKEN_FILE = os.path.join(CRED_DIR, "token.json")


def _decode_env_json(value: str) -> dict:
    """Env var se JSON padho — raw JSON ya base64, dono chalega."""
    value = value.strip()
    if not value:
        return {}
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        pass
    try:
        return json.loads(base64.b64decode(value).decode("utf-8"))
    except Exception:
        return {}


def _find_file(name: str) -> str:
    """Credentials file ko saari possible jagah dhundho."""
    for folder in CRED_DIR_CANDIDATES:
        path = os.path.join(folder, name)
        if os.path.exists(path):
            return path
    return ""


def credential_status() -> dict:
    """Kya-kya ready hai — setup check ke liye."""
    env_token = bool(os.environ.get("YOUTUBE_TOKEN_JSON", "").strip())
    env_secrets = bool(os.environ.get("YOUTUBE_CLIENT_SECRETS_JSON", "").strip())
    return {
        "google_api_installed": HAS_GOOGLE_API,
        "client_secrets_env": env_secrets,
        "token_env": env_token,
        "client_secrets_file": _find_file("client_secrets.json"),
        "token_file": _find_file("token.json"),
    }


def get_youtube_service():
    """Credentials load karo — env var pehle, phir file. Login sirf zarurat par."""
    if not HAS_GOOGLE_API:
        print("❌ google-api-python-client nahi hai.")
        print("   pip install google-api-python-client google-auth-oauthlib")
        return None

    creds = None

    # --- 1. GitHub Actions / server: token env var se ---
    env_token = os.environ.get("YOUTUBE_TOKEN_JSON", "").strip()
    if env_token:
        token_dict = _decode_env_json(env_token)
        if token_dict:
            try:
                creds = Credentials.from_authorized_user_info(token_dict, SCOPES)
                print("🔑 Credentials env var (YOUTUBE_TOKEN_JSON) se load hue")
            except Exception as e:
                print(f"⚠️  Env token invalid: {e}")

    # --- 2. Local: token.json file ---
    if creds is None:
        token_file = _find_file("token.json")
        if token_file:
            creds = Credentials.from_authorized_user_file(token_file, SCOPES)
            print(f"🔑 Credentials file se load hue: {token_file}")

    # --- 3. Refresh ya naya login ---
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
            print("♻️  Token refresh ho gaya")
        else:
            # client_secrets dhundho — env var pehle, phir file
            secrets_dict = _decode_env_json(os.environ.get("YOUTUBE_CLIENT_SECRETS_JSON", ""))
            secrets_file = _find_file("client_secrets.json")

            if not secrets_dict and not secrets_file:
                print("❌ Credentials nahi mile. Do options hain:")
                print("")
                print("   OPTION A (GitHub Actions — recommended, kuch install nahi karna):")
                print("     GitHub repo → Settings → Secrets and variables → Actions")
                print("     → New repository secret")
                print("     → Name: YOUTUBE_CLIENT_SECRETS_JSON")
                print("     → Value: client_secrets.json ka poora text paste karo")
                print("")
                print("   OPTION B (apne PC par):")
                print(f"     client_secrets.json ko yahan rakho: {CLIENT_SECRETS}")
                print("     phir ye script dobara chalao — browser khulega, login karo")
                print("")
                print("   Poora guide: CREDENTIALS_SETUP.md")
                return None

            print("🔐 Pehli baar Google login — browser khulega...")
            if secrets_dict:
                flow = InstalledAppFlow.from_client_config(secrets_dict, SCOPES)
            else:
                flow = InstalledAppFlow.from_client_secrets_file(secrets_file, SCOPES)
            creds = flow.run_local_server(port=0)

        # Token save karo (file system writable ho tab)
        try:
            if not os.path.exists(CRED_DIR):
                os.makedirs(CRED_DIR, exist_ok=True)
            with open(os.path.join(CRED_DIR, "token.json"), "w") as f:
                f.write(creds.to_json())
            print("✅ Login ho gaya! token.json save ho gaya. Ab kabhi login nahi karna padega.")
            print("   GitHub Actions ke liye: token.json ka poora text")
            print("   YOUTUBE_TOKEN_JSON secret mein daal do.")
        except Exception:
            pass  # read-only FS (Actions) — env var refresh se kaam chalega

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


def list_recent_titles(max_results: int = 60) -> list:
    """
    Channel par already jo titles hain (duplicate rokne ke liye).
    Fail ho to khaali list — publish kabhi is wajah se ruke nahi.
    """
    try:
        service = get_youtube_service()
        if not service:
            return []
        ch = service.channels().list(part="contentDetails", mine=True).execute()
        items = ch.get("items", [])
        if not items:
            return []
        uploads = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
        titles, token = [], None
        while len(titles) < max_results:
            resp = service.playlistItems().list(
                part="snippet", playlistId=uploads,
                maxResults=min(50, max_results - len(titles)), pageToken=token
            ).execute()
            for it in resp.get("items", []):
                t = it["snippet"].get("title", "")
                if t:
                    titles.append(t)
            token = resp.get("nextPageToken")
            if not token:
                break
        print(f"🔎 YouTube par {len(titles)} titles mile (duplicate check ke liye)")
        return titles
    except Exception as e:
        print(f"⚠️  titles nahi mile: {str(e)[:100]}")
        return []
