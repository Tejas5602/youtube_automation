"""
Setup Check — Batata hai kya ready hai aur kya missing hai.
Kuch install ya edit nahi karta, sirf check karta hai.

Usage:
  python3 automation/setup_check.py
"""
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

OK = "✅"
NO = "❌"
WARN = "⚠️ "

checks = []


def check(label, passed, fix=""):
    checks.append((label, passed, fix))
    icon = OK if passed else NO
    print(f"{icon} {label}")
    if not passed and fix:
        for line in fix.strip().split("\n"):
            print(f"     → {line.strip()}")


print("=" * 60)
print("🔍 KAHANI KA PITARA — SETUP CHECK")
print("=" * 60)
print()

# --- 1. Python packages ---
print("📦 PACKAGES")
try:
    import PIL  # noqa
    check("Pillow (thumbnail)", True)
except ImportError:
    check("Pillow (thumbnail)", False, "pip install pillow")

try:
    import edge_tts  # noqa
    check("edge-tts (Hindi voice)", True)
except ImportError:
    check("edge-tts (Hindi voice)", False, "pip install edge-tts")

try:
    import imageio_ffmpeg  # noqa
    check("imageio-ffmpeg (video)", True)
except ImportError:
    check("imageio-ffmpeg (video)", False, "pip install imageio-ffmpeg")

google_ok = True
try:
    import googleapiclient  # noqa
    import google_auth_oauthlib  # noqa
    check("Google API client (auto-publish)", True)
except ImportError:
    google_ok = False
    check("Google API client (auto-publish)", False,
          "pip install google-api-python-client google-auth-oauthlib")

# --- 2. Credentials ---
print()
print("🔑 CREDENTIALS")

from youtube_uploader import credential_status  # noqa: E402
status = credential_status()

if status["token_env"]:
    check("YouTube token (GitHub Secret YOUTUBE_TOKEN_JSON)", True)
elif status["token_file"]:
    check(f"YouTube token (file: {os.path.relpath(status['token_file'], ROOT)})", True)
else:
    check("YouTube token (login)", False,
          "python3 automation/setup_wizard.py  ← ye chalao, sab ho jayega\n"
          "ya GitHub Settings → Secrets → YOUTUBE_TOKEN_JSON")

if status["client_secrets_env"]:
    check("client_secrets (GitHub Secret)", True)
elif status["client_secrets_file"]:
    check(f"client_secrets (file: {os.path.relpath(status['client_secrets_file'], ROOT)})", True)
else:
    check("client_secrets (Google Cloud se download)", False,
          "CREDENTIALS_SETUP.md → Step 2 padho\n"
          "ya python3 automation/setup_wizard.py")

# --- 3. Content ---
print()
print("📝 CONTENT")
scripts_dir = os.path.join(ROOT, "scripts")
scripts = [f for f in os.listdir(scripts_dir) if f.endswith(".txt")] if os.path.isdir(scripts_dir) else []
check(f"Ready scripts ({len(scripts)} mile)", len(scripts) > 0)

# Branding
branding_dir = os.path.join(ROOT, "branding")
brand_files = ["avatar.png", "banner.jpg", "watermark.png"]
have_brand = [f for f in brand_files if os.path.exists(os.path.join(branding_dir, f))]
check(f"Brand assets ({len(have_brand)}/{len(brand_files)})", len(have_brand) == len(brand_files),
      "python3 automation/brand_assets.py")

# Channel profile files
ch_dir = os.path.join(ROOT, "channel")
check("Channel description file", os.path.exists(os.path.join(ch_dir, "description.txt")))

output_dir = os.path.join(ROOT, "output")
packages = []
if os.path.isdir(output_dir):
    for d in os.listdir(output_dir):
        p = os.path.join(output_dir, d, "video.mp4")
        if os.path.exists(p):
            packages.append(d)
check(f"Bane hue video packages ({len(packages)} mile)", len(packages) > 0)

# --- 4. Docs ---
print()
print("📄 DOCUMENTS")
for doc in ["CHANNEL_SETUP_REVIEW.md", "CHANNEL_AUTOMATION_CAPABILITIES.md",
            "CREDENTIALS_SETUP.md", "AUTOMATION_STEPS.md", "WEEKLY_PLAN.md",
            "YOUTUBE_POLICY_MONETIZATION.md", "GOOGLE_SITES_SETUP.md"]:
    check(doc, os.path.exists(os.path.join(ROOT, doc)))

# --- Summary ---
print()
print("=" * 60)
missing = [c for c in checks if not c[1]]
if not missing:
    print("🎉 SAB READY! Ab ye chalao:")
    print("   python3 automation/auto_publisher.py --week")
else:
    print(f"⚠️  {len(missing)} cheez baaki hai:")
    for label, _, fix in missing:
        print(f"   • {label}")
    print()
    print("👉 SABSE AASAN TARIKA — ek command:")
    print("   python3 automation/setup_wizard.py")
print("=" * 60)
