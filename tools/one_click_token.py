#!/usr/bin/env python3
"""
🎬 One-Click Token — Kahani Ka Pitara
=====================================
Apne PC par chalao. Bas double click, ya:

    python one_click_token.py

Kya karta hai:
  1. Zaruri packages install karta hai (agar nahi hain)
  2. Tumhari Downloads folder se client_secret*.json khud dhoondh leta hai
  3. Browser kholta hai → tum Allow dabate ho
  4. token.json save karta hai
  5. GitHub Secret ki ready value screen par dikhata hai

PASTE KARNE KI ZARURAT NAHI — browser khud redirect catch kar leta hai.
"""

import glob
import json
import os
import subprocess
import sys

SEP = "=" * 62
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
]


def banner():
    print(f"""
{SEP}
  🎬 KAHANI KA PITARA — TOKEN SETUP
{SEP}
  Ye script browser khol dega. Tum bas 'Allow' dabana.
  Kuch copy-paste nahi karna.
{SEP}
""")


def ensure_packages():
    need = {
        "google_auth_oauthlib": "google-auth-oauthlib",
        "googleapiclient": "google-api-python-client",
    }
    missing = []
    for mod, pkg in need.items():
        try:
            __import__(mod)
        except ImportError:
            missing.append(pkg)

    if not missing:
        return True

    print(f"📦 Installing: {', '.join(missing)}")
    for extra in ([], ["--break-system-packages"], ["--user"]):
        r = subprocess.run([sys.executable, "-m", "pip", "install", "-q", *missing, *extra])
        if r.returncode == 0:
            print("✅ Install ho gaya\n")
            return True

    print("❌ Install fail. Manually chalao:")
    print(f"   pip install {' '.join(missing)}")
    return False


def find_client_secrets():
    """Downloads/Desktop/current folder se client_secret*.json dhoondho."""
    here = os.path.dirname(os.path.abspath(__file__))
    home = os.path.expanduser("~")
    search_dirs = [
        os.getcwd(),
        here,
        os.path.join(home, "Downloads"),
        os.path.join(home, "Desktop"),
        os.path.join(home, "OneDrive", "Downloads"),
        os.path.join(home, "OneDrive", "Desktop"),
    ]

    found = []
    for d in search_dirs:
        if not d or not os.path.isdir(d):
            continue
        for pat in ("client_secret*.json", "client_secrets*.json", "*client*secret*.json"):
            for f in glob.glob(os.path.join(d, pat)):
                found.append(f)

    # unique + newest first
    found = sorted(set(found), key=lambda p: os.path.getmtime(p), reverse=True)

    valid = []
    for path in found:
        try:
            data = json.load(open(path, encoding="utf-8"))
        except Exception:
            continue
        if "installed" in data:
            valid.append((path, data))
    return valid


def load_client():
    valid = find_client_secrets()

    if valid:
        print(f"🔍 Client secrets mil gaye ({len(valid)}):")
        for i, (path, _) in enumerate(valid, 1):
            print(f"   {i}. {path}")
        print()

        if len(valid) == 1:
            path, data = valid[0]
            print(f"👉 Use kar raha hoon: {os.path.basename(path)}\n")
            return data
        else:
            while True:
                try:
                    n = input(f"Kaunsa use karein? (1-{len(valid)}): ").strip()
                    idx = int(n) - 1
                    if 0 <= idx < len(valid):
                        return valid[idx][1]
                except (ValueError, EOFError, KeyboardInterrupt):
                    print("   Number likho.")

    # Kuch nahi mila — path poochho
    print("❌ client_secret*.json apne aap nahi mila.")
    print()
    print("   Iski zarurat hai: Google Cloud → Credentials →")
    print("   'Kahani Ka Pitara Uploader' → Download JSON")
    print()
    while True:
        try:
            path = input("File ka poora path paste karo (ya 'q' band karne ke liye): ").strip()
        except (EOFError, KeyboardInterrupt):
            sys.exit(0)
        if path.lower() == "q":
            sys.exit(0)
        path = path.strip("'\" ")
        if os.path.exists(path):
            try:
                data = json.load(open(path, encoding="utf-8"))
            except Exception as e:
                print(f"   ❌ File padh nahi paya: {e}")
                continue
            if "installed" not in data:
                print("   ❌ Ye Desktop app client nahi hai ('installed' key nahi mili).")
                print("      Google Cloud → Credentials → 'Kahani Ka Pitara Uploader'")
                print("      → Download JSON (Desktop type hi hona chahiye)")
                continue
            return data


def do_login(client_data):
    from google_auth_oauthlib.flow import InstalledAppFlow

    print(f"{SEP}")
    print("  🔐 BROWSER KHULEGA — GOOGLE LOGIN")
    print(f"{SEP}")
    print()
    print("  Browser mein ye karo:")
    print("   1. Apna Gmail chuno (tejaskhairmode2020@gmail.com)")
    print("   2. 'This app isn't verified' aaye to:")
    print("      Advanced → 'Go to Kahani Ka Pitara Uploader (unsafe)'")
    print("   3. Allow / Continue dabao")
    print()
    print("  ⏳ Browser na khule to neeche wala link khud kholo.\n")

    try:
        flow = InstalledAppFlow.from_client_config(client_data, SCOPES)
        creds = flow.run_local_server(
            port=0,
            open_browser=True,
            authorization_prompt_message="",
            success_message="✅ Ho gaya! Ab browser band kar do, terminal dekho.",
        )
        return creds
    except Exception as e:
        msg = str(e)
        print(f"\n❌ Login fail: {msg[:300]}")
        print()
        if "access_denied" in msg:
            print("   → Tumne Allow nahi kiya. Dobara chalao aur Allow dabao.")
        elif "invalid_client" in msg:
            print("   → Client galat hai. Naya JSON download karo.")
        elif "redirect" in msg.lower():
            print("   → Desktop app client hona chahiye (Web app nahi).")
        else:
            print("   → Check karo internet chal raha hai.")
        return None


def save_token(creds):
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "token.json")
    with open(path, "w", encoding="utf-8") as f:
        f.write(creds.to_json())
    return path


def verify(creds):
    print(f"\n{SEP}")
    print("  🧪 CHANNEL CHECK")
    print(f"{SEP}")
    try:
        from googleapiclient.discovery import build
        svc = build("youtube", "v3", credentials=creds)
        items = svc.channels().list(part="snippet,statistics", mine=True).execute().get("items", [])
        if not items:
            print("  ⚠️  Channel nahi mila — is Gmail se channel bana hua hai?")
            return
        ch = items[0]
        print(f"  📺 Channel: {ch['snippet']['title']}")
        print(f"     Handle:  {ch['snippet'].get('customUrl', '(nahi set)')}")
        print(f"     Subs:    {ch['statistics']['subscriberCount']}")
        print(f"     Videos:  {ch['statistics']['videoCount']}")
        print("\n  ✅ Upload permission kaam kar rahi hai!")
    except Exception as e:
        print(f"  ⚠️  Verify nahi hua: {str(e)[:200]}")


def show_secret(token_path):
    value = open(token_path, encoding="utf-8").read()
    print(f"""
{SEP}
  ✅ TOKEN BAN GAYA!
{SEP}

  File: {token_path}

  👇 Neeche wala POORA text copy karo:
{SEP}
{value}
{SEP}

  Ab ye karo:

  1. Kholo:
     https://github.com/Tejas5602/youtube_automation/settings/secrets/actions

  2. 'YOUTUBE_TOKEN_JSON' par click → 'Update'

  3. Purana value poora delete karo

  4. Upar wala JSON paste karo

  5. 'Save changes' dabao

{SEP}

  ⚠️  Ye text kisi ko mat bhejo — na chat mein, na WhatsApp par.
      Sirf GitHub Secret mein daalo.

  ✅ Kaam ke baad is file ko delete kar sakte ho:
     {token_path}
{SEP}
""")


def main():
    banner()

    if not ensure_packages():
        sys.exit(1)

    client_data = load_client()
    creds = do_login(client_data)
    if not creds:
        sys.exit(1)

    path = save_token(creds)
    print(f"\n✅ Token save: {path}")

    verify(creds)
    show_secret(path)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Band kar diya.")
        sys.exit(0)
