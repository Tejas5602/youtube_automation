"""
Device Flow Token Generator — koi URL/code paste nahi karna.

Kaise kaam karta hai:
  1. Ye script ek chhota code dikhata hai (jaise "ABCD-EFGH")
  2. Tum google.com/device khol ke wo code type karte ho
  3. Script khud wait karta hai, phir token khud bana leta hai

Console flow mein URL copy-paste karna padta tha — yahan wo step hi nahi hai.

ZARURI: OAuth client ka type hona chahiye
        "TVs and Limited Input devices"
        (Desktop app client is flow ke saath kaam nahi karta)

Usage:
  python3 automation/device_token.py --client credentials/tv_client_secrets.json

Ya env var se:
  YOUTUBE_CLIENT_SECRETS_JSON='{"installed":{...}}' python3 automation/device_token.py
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

DEVICE_CODE_URL = "https://oauth2.googleapis.com/device/code"
TOKEN_URL = "https://oauth2.googleapis.com/token"
GRANT = "urn:ietf:params:oauth:grant-type:device_code"

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
]

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "credentials", "token.json")


def post(url: str, data: dict) -> dict:
    body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(
        url, data=body, headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        raw = e.read().decode()
        try:
            return json.loads(raw)
        except Exception:
            return {"error": f"http_{e.code}", "error_description": raw[:300]}


def load_client(path: str = "") -> dict:
    """client_secrets dict — file ya env var se."""
    if path and os.path.exists(path):
        data = json.load(open(path, encoding="utf-8"))
    else:
        raw = os.environ.get("YOUTUBE_CLIENT_SECRETS_JSON", "").strip()
        if not raw:
            print("❌ client_secrets nahi mila.")
            print("   --client path do, ya YOUTUBE_CLIENT_SECRETS_JSON env var set karo")
            sys.exit(1)
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            import base64
            data = json.loads(base64.b64decode(raw).decode())

    block = data.get("installed") or data.get("web") or data
    if not block.get("client_id"):
        print("❌ JSON mein client_id nahi mila.")
        sys.exit(1)
    return block


def main():
    ap = argparse.ArgumentParser(description="Device flow se YouTube token banao")
    ap.add_argument("--client", default="", help="TV/limited-input OAuth client JSON path")
    ap.add_argument("--out", default=OUT, help="token.json kahan save karein")
    args = ap.parse_args()

    client = load_client(args.client)
    client_id = client["client_id"]
    client_secret = client.get("client_secret", "")

    print("📱 Device code maang raha hoon...")
    dc = post(DEVICE_CODE_URL, {"client_id": client_id, "scope": " ".join(SCOPES)})

    if "device_code" not in dc:
        print(f"❌ Device code nahi mila: {dc.get('error')}")
        print(f"   {dc.get('error_description', '')[:300]}")
        print("")
        print("   Sabse common wajah: client type galat hai.")
        print("   Google Cloud → Credentials → Create client →")
        print("   'TVs and Limited Input devices' chuno (Desktop app nahi).")
        sys.exit(1)

    user_code = dc["user_code"]
    verify_url = dc.get("verification_url") or "https://www.google.com/device"
    interval = int(dc.get("interval", 5))
    expires = int(dc.get("expires_in", 1800))

    print()
    print("=" * 60)
    print("  📱 GOOGLE DEVICE LOGIN")
    print("=" * 60)
    print()
    print(f"  1. Ye link kholo:  {verify_url}")
    print("  2. Ye code type karo:  " + f"\033[93m{user_code}\033[0m")
    print("  3. Google login karo → Allow dabao")
    print()
    print(f"  ⏳ Main khud wait kar raha hoon (max {expires // 60} minute)...")
    print("=" * 60)
    print()

    deadline = time.time() + expires
    token = {}
    while time.time() < deadline:
        time.sleep(interval)
        resp = post(TOKEN_URL, {
            "client_id": client_id,
            "client_secret": client_secret,
            "device_code": dc["device_code"],
            "grant_type": GRANT,
        })

        err = resp.get("error")
        if not err:
            token = resp
            break
        if err == "authorization_pending":
            print("   … abhi approve nahi hua, wait kar raha hoon", flush=True)
            continue
        if err == "slow_down":
            interval += 2
            continue
        if err in ("access_denied", "expired_token"):
            print(f"\n❌ {err}: {resp.get('error_description', '')}")
            if err == "expired_token":
                print("   Code expire ho gaya — script dobara chalao.")
            else:
                print("   Tumne Allow nahi kiya. Dobara chalao aur Allow dabao.")
            sys.exit(1)
        print(f"\n❌ Error: {err} — {resp.get('error_description', '')[:300]}")
        sys.exit(1)

    if not token.get("refresh_token"):
        print("\n⚠️  Token mila par refresh_token nahi.")
        print("   Dobara chalao. (Agar phir bhi na aaye, purani permission revoke karo:")
        print("   https://myaccount.google.com/permissions)")
        if token.get("access_token"):
            print("   Access token mila hai par wo 1 ghante mein expire ho jata hai.")
        sys.exit(1)

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    save = {
        "token": token.get("access_token", ""),
        "refresh_token": token["refresh_token"],
        "token_uri": TOKEN_URL,
        "client_id": client_id,
        "client_secret": client_secret,
        "scopes": token.get("scope", " ".join(SCOPES)).split(),
        "universe_domain": "googleapis.com",
        "account": "",
        "expiry": "",
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(save, f, indent=2)

    print()
    print("=" * 60)
    print("  ✅ TOKEN BAN GAYA!")
    print("=" * 60)
    print(f"  Saved: {args.out}")
    print("  refresh_token: ✅ present")
    print()
    print("  👇 GitHub Secret YOUTUBE_TOKEN_JSON mein ye poora JSON paste karo:")
    print("=" * 60)
    print(json.dumps(save, indent=2))
    print("=" * 60)


if __name__ == "__main__":
    main()
