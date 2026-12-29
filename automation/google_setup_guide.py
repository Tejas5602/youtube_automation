"""
Google Setup Guide — Interactive. Har step par sahi page khud kholta hai.

Usage:
  python3 automation/google_setup_guide.py

Kya karta hai:
  1. Browser mein ek-ek karke sahi Google Cloud page kholta hai
  2. Batata hai exactly kya click karna hai
  3. Class 12 ke student ko bhi samajh aaye — aisi bhasha
  4. Aakhir mein verify karta hai ki sab sahi hua
"""
import json
import os
import sys
import time
import webbrowser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRED_DIR = os.path.join(ROOT, "credentials")
CLIENT_FILE = os.path.join(CRED_DIR, "client_secrets.json")

LINKS = {
    "project": "https://console.cloud.google.com/projectcreate",
    "api": "https://console.cloud.google.com/apis/library/youtube.googleapis.com",
    "consent": "https://console.cloud.google.com/apis/credentials/consent",
    "credentials": "https://console.cloud.google.com/apis/credentials",
    "youtube": "https://studio.youtube.com",
    "sites": "https://sites.google.com/new",
}

STYLE = {"bold": "\033[1m", "gold": "\033[93m", "green": "\033[92m",
         "red": "\033[91m", "dim": "\033[2m", "end": "\033[0m"}


def b(t):
    return f"{STYLE['bold']}{t}{STYLE['end']}"


def gold(t):
    return f"{STYLE['gold']}{t}{STYLE['end']}"


def green(t):
    return f"{STYLE['green']}{t}{STYLE['end']}"


def dim(t):
    return f"{STYLE['dim']}{t}{STYLE['end']}"


def open_link(key):
    url = LINKS[key]
    print(f"\n  🌐 Browser mein khol raha hoon:\n  {gold(url)}")
    try:
        opened = webbrowser.open(url, new=2)
        if not opened:
            print(dim("  (browser khud se nahi khula — upar wala link copy kar lo)"))
    except Exception:
        print(dim("  (browser nahi khul paya — link copy kar lo)"))
    return url


def pause(msg="  👉 Kaam ho gaya to ENTER dabao (ya 'q' likh ke band karo): "):
    try:
        ans = input(f"\n{msg}").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print("\n\n👋 Band kar diya. Dobara chalao jab ready ho.")
        sys.exit(0)
    if ans == "q":
        print("\n👋 Theek hai. Dobara chalao jab ready ho.")
        sys.exit(0)
    return ans


def header(n, title):
    print("\n" + "═" * 62)
    print(f"  {gold(f'STEP {n}')}  {b(title)}")
    print("═" * 62)


def main():
    print(f"""
{b('╔' + '═' * 60 + '╗')}
{b('║')}  🚀 GOOGLE SETUP GUIDE — main tumhare saath chalunga          {b('║')}
{b('╚' + '═' * 60 + '╝')}

Ye guide tumhe 5 step mein YouTube API aur Google Sites set karwayega.
Har step par page khud khulega. Bas jo likha hai wahi click karna hai.

{dim('Total time: ~20 minute. Beech mein ')}{gold('q')}{dim(' likh ke band kar sakte ho — progress save rehti hai.')}
""")
    pause("  👉 Shuru karne ke liye ENTER dabao...")

    # ---------------------------------------------------------------- STEP 1
    header(1, "Google Cloud PROJECT banao")
    open_link("project")
    print(f"""
  Wahan ye karo:

  1. {b('Project name')} box mein likho:  {gold('Kahani Ka Pitara')}
  2. {b('Location')} waisa hi chhod do (No organization)
  3. "{b('CREATE')}" dabao
  4. 20-30 second wait — upar notification aayega "Project created"

  {dim('Project = tumhare saare Google API ka dabba. Ek baar banana hai.')}
""")
    pause()

    # ---------------------------------------------------------------- STEP 2
    header(2, "YouTube Data API chalu karo")
    open_link("api")
    print(f"""
  Wahan ye karo:

  1. Upar agar project ka naam nahi dikh raha, to project selector
     (upar left mein "Select a project") → {gold('Kahani Ka Pitara')} chuno
  2. Page par bada {b('ENABLE')} button dikhega — usse dabao
  3. Wait karo — "API enabled" aayega

  {dim('Ye API hi tumhare channel par video upload karegi.')}
""")
    pause()

    # ---------------------------------------------------------------- STEP 3
    header(3, "Consent screen — permission ka form")
    open_link("consent")
    print(f"""
  Ye step logon ko confuse karta hai, isliye dhyaan se:

  1. {b('User Type')}: {gold('External')} chuno → {b('CREATE')} dabao
  2. {b('App name')}: {gold('Kahani Ka Pitara Uploader')}
  3. {b('User support email')}: apna Gmail chuno (dropdown se)
  4. Neeche {b('Developer contact information')}: wahi Gmail daalo
  5. {b('SAVE AND CONTINUE')} dabao
  6. Agla page (Scopes) — kuch mat badlo, seedha {b('SAVE AND CONTINUE')}
  7. Agla page (Test users) — {b('+ ADD USERS')} dabao
     → apna Gmail daalo → {b('SAVE')} dabao

  {b('⚠️ Sabse zaruri: Test users mein apna Gmail add karna.')}
  {dim('Agar ye nahi kiya to login ke waqt "Access blocked" aayega.')}

  {dim('"External" darane wala shabd hai, par tumhara khud ka app hai — safe hai.')}
""")
    pause()

    # ---------------------------------------------------------------- STEP 4
    header(4, "OAuth Client ID — ye tumhari chaabi hai")
    open_link("credentials")
    print(f"""
  Wahan ye karo:

  1. Upar {b('+ CREATE CREDENTIALS')} dabao
  2. Menu mein {gold('OAuth client ID')} chuno
  3. {b('Application type')} dropdown → {gold('Desktop app')}
     {dim('⚠️ Desktop app hi chuno — Web application nahi')}
  4. {b('Name')} mein likho: {gold('Kahani Ka Pitara Uploader')}
  5. {b('CREATE')} dabao
  6. Popup aayega → {b('DOWNLOAD JSON')} dabao
  7. File download hogi (naam aisa: client_secret_xxxx.json)

  {b('Ab us file ko yahan rakho:')}
  {gold(CLIENT_FILE)}

  File khol ke poora text copy karna ho to neeche paste kar sakte ho.
""")

    ans = pause("  👉 File download ho gayi? ENTER dabao... (ya 'p' likho paste karne ke liye): ")

    if ans == "p" or not os.path.exists(CLIENT_FILE):
        print(f"""
  {b('File ka poora text paste karo:')}
  (Notepad/TextEdit mein kholo → Ctrl+A → Ctrl+C → yahan Ctrl+V)
  Khaali chhod ke ENTER dabao to skip ho jayega.
""")
        lines = []
        while True:
            try:
                line = input()
            except EOFError:
                break
            if line.strip() == "" and lines:
                break
            lines.append(line)
            text = "\n".join(lines).strip()
            if text.startswith("{") and text.endswith("}"):
                try:
                    json.loads(text)
                    break
                except json.JSONDecodeError:
                    continue
        text = "\n".join(lines).strip()
        if text:
            try:
                data = json.loads(text)
                os.makedirs(CRED_DIR, exist_ok=True)
                with open(CLIENT_FILE, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2)
                print(green(f"\n  ✅ Save ho gaya: {CLIENT_FILE}"))
            except json.JSONDecodeError:
                print(f"  {STYLE['red']}❌ Valid JSON nahi hai.{STYLE['end']} File manually rakh do.")

    # ---------------------------------------------------------------- STEP 5
    header(5, "Login + verify")
    if not os.path.exists(CLIENT_FILE):
        print(f"""
  {STYLE['red']}❌ client_secrets.json nahi mila.{STYLE['end']}
  Step 4 dobara karo — file yahan rakho:
  {gold(CLIENT_FILE)}
""")
        return

    print(f"""
  {green('✅ client_secrets.json mil gaya!')}

  Ab browser khulega — Google login ke liye.
  Agar warning aaye (This app isn't verified) to:
     {b('Advanced')} → {b('Go to Kahani Ka Pitara Uploader (unsafe)')}
     {dim('(Ye normal hai — tumhara khud ka app hai, Google ne verify nahi kiya)')}

  Phir {b('Allow')} / {b('Continue')} dabao.
""")
    if pause("  👉 Login shuru karein? ENTER dabao... ") == "q":
        return

    try:
        from google_auth_oauthlib.flow import InstalledAppFlow
        SCOPES = [
            "https://www.googleapis.com/auth/youtube.upload",
            "https://www.googleapis.com/auth/youtube.force-ssl",
        ]
        flow = InstalledAppFlow.from_client_secrets_file(CLIENT_FILE, SCOPES)
        creds = flow.run_local_server(port=0, open_browser=True)
        os.makedirs(CRED_DIR, exist_ok=True)
        token_path = os.path.join(CRED_DIR, "token.json")
        with open(token_path, "w", encoding="utf-8") as f:
            f.write(creds.to_json())
        print(green(f"\n  ✅ Login ho gaya! Token save: {token_path}"))
    except Exception as e:
        print(f"\n  {STYLE['red']}❌ Login fail: {e}{STYLE['end']}")
        print("  Ye check karo:")
        print("   1. Test users mein apna Gmail add kiya? (Step 3)")
        print("   2. Desktop app type chuna? (Step 4)")
        print("   3. Browser popup block to nahi hua?")
        return

    # ------------------------------------------------------------ VERIFY
    print("\n" + "═" * 62)
    print(f"  {b('VERIFY — sab sahi hai?')}")
    print("═" * 62)
    try:
        from channel_manager import cmd_show
        cmd_show()
    except Exception as e:
        print(f"  ⚠️  Verify nahi hua: {e}")

    print(f"""
{green('🎉 GOOGLE SETUP COMPLETE!')}

Ab ye 2 command chalao — main channel set kar dunga:

  {gold('python3 automation/channel_manager.py all')}     ← description + keywords + banner + watermark
  {gold('python3 automation/auto_publisher.py --week')}   ← 4 videos + schedule

{b('Tumhare 3 chhote kaam (2 minute):')}
  1. Avatar upload: branding/avatar.png  → Studio → Branding → Picture
  2. Handle: @KahaniKaPitara try karo   → Studio → Basic info
  3. My Community OFF                    → Channel → Community → Settings

Google Sites ke liye: google-sites/PASTE_GUIDE.md padho
""")


if __name__ == "__main__":
    main()
