"""
Setup Wizard — Ek command mein poori setup. Kuch bhi pata na ho to ye chalao.

Kya karta hai:
1. Packages check + install (pip)
2. client_secrets.json maangta hai (paste karne ko bolta hai)
3. Google login karta hai (browser khulega — Allow dabana)
4. token.json bana ke save karta hai
5. GitHub Secrets ke liye exact text print karta hai
6. Ek test upload karta hai (private) — sab chalu hai ya nahi

Usage:
  python3 automation/setup_wizard.py
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRED_DIR = os.path.join(ROOT, "credentials")
CLIENT_FILE = os.path.join(CRED_DIR, "client_secrets.json")
TOKEN_FILE = os.path.join(CRED_DIR, "token.json")

BANNER = """
╔══════════════════════════════════════════════════════════╗
║   🎬 KAHANI KA PITARA — SETUP WIZARD                     ║
║   Ye tumhare liye sab set kar dega. 5 minute.            ║
╚══════════════════════════════════════════════════════════╝
"""


def pause(msg="\n👉 Enter dabao jab ready ho..."):
    try:
        input(msg)
    except (EOFError, KeyboardInterrupt):
        print("\n\n👋 Wizard band. Dobara chalao jab ready ho.")
        sys.exit(0)


def step(num, title):
    print()
    print("─" * 60)
    print(f"  STEP {num}: {title}")
    print("─" * 60)


def install_packages():
    step(1, "PACKAGES INSTALL")
    needed = {
        "PIL": "pillow",
        "edge_tts": "edge-tts",
        "imageio_ffmpeg": "imageio-ffmpeg",
        "googleapiclient": "google-api-python-client",
        "google_auth_oauthlib": "google-auth-oauthlib",
    }
    missing = []
    for module, pkg in needed.items():
        try:
            __import__(module)
            print(f"  ✅ {pkg}")
        except ImportError:
            print(f"  ⬇️  {pkg} — install kar raha hoon...")
            missing.append(pkg)

    if missing:
        cmd = [sys.executable, "-m", "pip", "install", "--quiet"] + missing
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            # externally-managed-environment fix
            cmd.append("--break-system-packages")
            result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode == 0:
            print("  ✅ Packages install ho gaye!")
        else:
            print("  ⚠️  Install fail. Ye manually chalao:")
            print(f"     pip install {' '.join(missing)}")
    pause()


def get_client_secrets():
    step(2, "GOOGLE CLOUD SE CREDENTIALS")
    print("""
  Ye kaam tumhe ek baar karna hai (Google ki security hai):

  1. Kholo: https://console.cloud.google.com/projectcreate
     → Project name: Kahani Ka Pitara → CREATE

  2. Kholo: https://console.cloud.google.com/apis/library/youtube.googleapis.com
     → ENABLE dabao

  3. Kholo: https://console.cloud.google.com/apis/credentials/consent
     → User Type: External → CREATE
     → App name: Kahani Ka Pitara Uploader
     → Tumhara email daalo (do baar) → SAVE AND CONTINUE
     → SAVE AND CONTINUE (scopes) → SAVE AND CONTINUE (test users)
     → Test users: ADD USERS → apna Gmail daalo → SAVE

  4. Kholo: https://console.cloud.google.com/apis/credentials
     → CREATE CREDENTIALS → OAuth client ID
     → Application type: Desktop app → Name: Uploader → CREATE
     → DOWNLOAD JSON dabao

  5. Us file ka poora text neeche paste karo.
""")

    if os.path.exists(CLIENT_FILE):
        print(f"  ✅ client_secrets.json already hai: {CLIENT_FILE}")
        ans = input("  Naya use karna hai? (y/N): ").strip().lower()
        if ans != "y":
            return True

    pause("👉 Google Cloud ka kaam kar liya? Enter dabao (phir paste karna)...")
    print()
    print("  📋 client_secrets.json ka poora text paste karo.")
    print("  (Windows: notepad se Ctrl+A, Ctrl+C | Mac: Cmd+A, Cmd+C)")
    print("  Paste karke Enter dabao. Cancel karna ho to 'skip' likho.")
    print()

    lines = []
    while True:
        try:
            line = input()
        except EOFError:
            break
        if line.strip().lower() == "skip":
            print("  ⏭️  Skip. Baad mein banao.")
            return False
        if line.strip() == "EOF":
            break
        lines.append(line)
        # JSON complete lag raha ho to break
        text = "\n".join(lines).strip()
        if text.startswith("{") and text.endswith("}"):
            try:
                data = json.loads(text)
                if "installed" in data or "web" in data:
                    break
            except json.JSONDecodeError:
                pass

    text = "\n".join(lines).strip()
    if not text:
        print("  ⚠️  Kuch paste nahi hua. Skip.")
        return False

    try:
        # Kabhi kabhi quotes add ho jaate hain paste karte waqt
        if text.startswith("'") and text.endswith("'"):
            text = text[1:-1]
        data = json.loads(text)
    except json.JSONDecodeError:
        print("  ❌ Ye valid JSON nahi hai. Dobara try karo.")
        print("     Tip: file ko notepad mein kholo, poora content copy karo.")
        return False

    if "installed" not in data and "web" not in data:
        print("  ❌ Ye OAuth client JSON nahi lagta ('installed' key nahi mili).")
        print("     Desktop app wala client download karo, Web app wala nahi.")
        return False

    os.makedirs(CRED_DIR, exist_ok=True)
    with open(CLIENT_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    print(f"  ✅ Save ho gaya: {CLIENT_FILE}")
    print("  🔒 Ye file gitignored hai — GitHub par kabhi nahi jayegi.")
    return True


def do_login():
    step(3, "GOOGLE LOGIN (browser khulega)")
    from google_auth_oauthlib.flow import InstalledAppFlow

    SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
    print("""
  Ab browser khulega. Usme:
    1. Apna Gmail chuno (jispe YouTube channel hai)
    2. "This app isn't verified" aaye to: Advanced → Go to ... (unsafe)
       (Ye normal hai — tumhara khud ka app hai, verify nahi kiya)
    3. Allow / Continue dabao
    4. Browser band ho jayega — token save ho jayega
""")
    pause("👉 Enter dabao — browser kholne ke liye...")

    try:
        flow = InstalledAppFlow.from_client_secrets_file(CLIENT_FILE, SCOPES)
        creds = flow.run_local_server(port=0, open_browser=True)
    except Exception as e:
        print(f"  ❌ Login fail: {e}")
        print("  Tip: browser manually khol ke URL paste karo, ya")
        print("       flow.run_console() use karo — CREDENTIALS_SETUP.md dekho.")
        return False

    os.makedirs(CRED_DIR, exist_ok=True)
    with open(TOKEN_FILE, "w", encoding="utf-8") as f:
        f.write(creds.to_json())
    print(f"  ✅ Login ho gaya! Token saved: {TOKEN_FILE}")
    return True


def show_github_secrets():
    step(4, "GITHUB SECRETS (optional — cloud se chalane ke liye)")
    print("""
  Agar tum chahte ho ki GitHub khud video publish kare
  (tumhara PC on na ho tab bhi), to ye 2 secrets add karo:

  Jao: https://github.com/Tejas5602/youtube_automation/settings/secrets/actions
  → New repository secret

  Secret 1:
    Name:  YOUTUBE_CLIENT_SECRETS_JSON
    Value: client_secrets.json ka poora text

  Secret 2:
    Name:  YOUTUBE_TOKEN_JSON
    Value: token.json ka poora text
""")
    if os.path.exists(CLIENT_FILE) and os.path.exists(TOKEN_FILE):
        try:
            secrets_text = open(CLIENT_FILE).read()
            token_text = open(TOKEN_FILE).read()
            show = input("  📋 Values screen par dikhau? (y/N): ").strip().lower()
            if show == "y":
                print("\n" + "=" * 60)
                print("SECRET 1 — YOUTUBE_CLIENT_SECRETS_JSON")
                print("=" * 60)
                print(secrets_text)
                print("=" * 60)
                print("SECRET 2 — YOUTUBE_TOKEN_JSON")
                print("=" * 60)
                print(token_text)
                print("=" * 60)
            print("  🔒 Screenshot le lo, phir terminal clear kar do.")
        except Exception as e:
            print(f"  ⚠️  Files padhne mein error: {e}")

    print("""
  Ya sabse aasan: GitHub par file upload karke workflow chalao
  (Actions → Weekly Publish → Run workflow)
""")
    pause()


def test_upload():
    step(5, "TEST UPLOAD (private — sirf tum dekhoge)")
    if not os.path.exists(TOKEN_FILE) and not os.environ.get("YOUTUBE_TOKEN_JSON"):
        print("  ⏭️  Token nahi hai, test skip.")
        return

    output_dir = os.path.join(ROOT, "output")
    video = ""
    if os.path.isdir(output_dir):
        for d in sorted(os.listdir(output_dir)):
            p = os.path.join(output_dir, d, "video.mp4")
            if os.path.exists(p):
                video = p
                break

    if not video:
        print("  ⏭️  Koi bana hua video nahi mila.")
        print("     Pehle banao: python3 automation/pipeline.py --title 'Test' --category horror")
        return

    print(f"  📤 Test video: {os.path.relpath(video, ROOT)}")
    ans = input("  Upload karke check karein? (y/N): ").strip().lower()
    if ans != "y":
        print("  ⏭️  Skip.")
        return

    from youtube_uploader import upload_video
    vid = upload_video(video, "Setup Test — Kahani Ka Pitara",
                       "Ye setup test hai. Private video, delete kar dena.",
                       ["test"], privacy="private")
    if vid:
        print(f"\n  🎉 SAB CHALU HAI! Video yahan hai:")
        print(f"     https://studio.youtube.com/video/{vid}/edit")
    else:
        print("  ❌ Upload fail. CREDENTIALS_SETUP.md ka Troubleshooting dekho.")


def main():
    print(BANNER)
    print("""
  Ye wizard tumhe step-by-step le jayega:
    1. Packages install
    2. Google Cloud credentials
    3. Google login
    4. GitHub Secrets (optional)
    5. Test upload (optional)

  Har step mein sirf Enter dabana hai (ya paste karna hai).
""")
    pause("👉 Shuru karne ke liye Enter dabao...")

    install_packages()
    got_secrets = get_client_secrets()

    if got_secrets and os.path.exists(CLIENT_FILE):
        logged_in = do_login()
        if logged_in:
            show_github_secrets()
            test_upload()

    print()
    print("=" * 60)
    print("  ✅ SETUP COMPLETE (jo steps kiye wo)")
    print("=" * 60)
    print("""
  Ab ye chalao:

    # Check: sab ready hai?
    python3 automation/setup_check.py

    # Channel settings main set kar dunga (description, keywords, banner, watermark)
    python3 automation/channel_manager.py all

    # Ek video banao + upload karo
    python3 automation/auto_publisher.py --week

  Sirf 3 cheezein tumhe karni hongi (API mein option nahi):
    - Avatar upload: branding/avatar.png
    - Handle change: @KahaniKaPitara try karo
    - My Community OFF: Community -> Settings

  Kuch atka to: CREDENTIALS_SETUP.md padho
  """)


if __name__ == "__main__":
    main()
