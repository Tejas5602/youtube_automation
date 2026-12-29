# 🔑 Credentials Kahan Add Karein?
### Sabse important rule, phir step-by-step (bilkul shuru se)

---

## ⚠️ Pehle ye padho — Galti mat karo

> **Credentials GitHub par file ke roop mein KABHI mat daalo.**
> Agar `client_secrets.json` ya `token.json` GitHub par chala gaya, to koi bhi tumhare YouTube channel par video upload/delete kar sakta hai. Bot 24 ghante mein scan kar lete hain.

**Sahi jagah — 2 options:**

| Option | Kahan | Kab use karo |
|---|---|---|
| **A. GitHub Secrets** ⭐ | GitHub repo → Settings → Secrets → Actions | Recommended. Credentials encrypted, kahin dikhte nahi |
| **B. Local file** | Apne PC par `credentials/` folder | Simple, lekin PC se hi chalega |

Dono hi already set up hain code mein. Neeche dono ke steps hain.

---

# ✅ OPTION A — GitHub Secrets (Recommended, kuch install nahi karna)

**Fayda:** Tumhara PC band ho, phone se ho — GitHub ka server khud video bana ke upload kar dega. Roz.

## Step A1 — Google Cloud se client_secrets.json lo (ek baar, 8 min)

Ye file Google deta hai. Iska matlab: "ye app tumhare channel par video daal sakta hai".

1. **Project banao**
   - Kholo: https://console.cloud.google.com/projectcreate
   - Project name: `Kahani Ka Pitara`
   - **CREATE** dabao → 20 second wait

2. **YouTube API chalu karo**
   - Kholo: https://console.cloud.google.com/apis/library/youtube.googleapis.com
   - Upar project select karo: `Kahani Ka Pitara`
   - **ENABLE** dabao → wait

3. **Consent screen banao**
   - Kholo: https://console.cloud.google.com/apis/credentials/consent
   - User Type: **External** → CREATE
   - App name: `Kahani Ka Pitara Uploader`
   - User support email: apna Gmail
   - Developer contact: apna Gmail
   - **SAVE AND CONTINUE** (3 baar)
   - Left menu → **Test users** → **+ ADD USERS** → apna Gmail → SAVE
     > ⚠️ Ye step chhodna mat. Warna login ke waqt "access blocked" aayega.

4. **OAuth client banao**
   - Kholo: https://console.cloud.google.com/apis/credentials
   - **+ CREATE CREDENTIALS** → **OAuth client ID**
   - Application type: **Desktop app** ← Desktop hi, Web nahi
   - Name: `Uploader`
   - **CREATE**
   - **DOWNLOAD JSON** dabao → file download hogi

5. **File kholo**
   - Notepad / TextEdit mein kholo
   - **Ctrl+A** (Mac: **Cmd+A**) → **Ctrl+C** (copy)
   - File mein aisa kuch dikhega:
     ```json
     {"installed":{"client_id":"123456-abc.apps.googleusercontent.com","project_id":"kahani-ka-pitara","auth_uri":"https://accounts.google.com/o/oauth2/auth","token_uri":"https://oauth2.googleapis.com/token","auth_provider_x509_cert_url":"...","client_secret":"GOCSPX-xxxxx","redirect_uris":["http://localhost"]}}
     ```

## Step A2 — GitHub Secret #1 add karo

1. Kholo: **https://github.com/Tejas5602/youtube_automation/settings/secrets/actions**
2. **New repository secret** dabao
3. **Name:** `YOUTUBE_CLIENT_SECRETS_JSON`
   *(exactly aisa hi, capital letters, underscore)*
4. **Secret:** jo JSON copy kiya tha, paste karo
5. **Add secret**

## Step A3 — Token banao (login ek baar)

Token = "maine Google ko permission de di hai" wala proof. Iske liye ek baar login karna padta hai.

### Aasan tarika: GitHub Actions se
1. Kholo: **https://github.com/Tejas5602/youtube_automation/actions/workflows/check_credentials.yml**
2. **Run workflow** → **Run workflow**
3. Chalega → ❌ aayega "YOUTUBE_TOKEN_JSON missing" — **ye normal hai**, pehle token chahiye

### Token local se banao (recommended)
Apne PC par:
```bash
git clone https://github.com/Tejas5602/youtube_automation.git
cd youtube_automation
pip install -r requirements.txt
python3 automation/setup_wizard.py
```
Wizard sab karega:
- Packages install
- client_secrets paste karne ko bolega
- Browser khol ke login karayega (Allow dabana)
- `credentials/token.json` bana dega
- **GitHub Secret ke liye value screen par print karega**

## Step A4 — GitHub Secret #2 add karo

1. Wapas: **https://github.com/Tejas5602/youtube_automation/settings/secrets/actions**
2. **New repository secret**
3. **Name:** `YOUTUBE_TOKEN_JSON`
4. **Secret:** `token.json` ka poora text paste karo
   ```bash
   cat credentials/token.json   # iska output copy karo
   ```
5. **Add secret**

## Step A5 — Verify karo

1. Kholo: **https://github.com/Tejas5602/youtube_automation/actions/workflows/check_credentials.yml**
2. **Run workflow** → Run
3. 30 second baad green ✅ aaye to **sab ready hai!**

## Step A6 — Pehla video publish karo

1. **https://github.com/Tejas5602/youtube_automation/actions/workflows/weekly_publish.yml**
2. **Run workflow**
3. Mode chuno:
   - `dry-run` — sirf video banayega, upload nahi (test ke liye, safest)
   - `publish-week` — 4 long videos bana ke Mon/Wed/Fri/Sun 8 PM schedule karega
4. **Run workflow** dabao

**Bas!** Uske baad har Monday 9 baje IST apne aap chalega. Tumhe kuch nahi karna.

---

# 💻 OPTION B — Local (apne PC se, simple)

Sirf 3 command:

```bash
# 1. Install
pip install -r requirements.txt

# 2. Wizard chalao — sab guided hai
python3 automation/setup_wizard.py

# 3. Har hafte
python3 automation/auto_publisher.py --week
```

Wizard kya karega:
```
STEP 1: Packages install
STEP 2: Google Cloud links dega, client_secrets paste karne ko bolega
STEP 3: Browser khol ke login karayega (Allow dabana)
STEP 4: GitHub Secrets ki values print karega (optional)
STEP 5: Test upload (private) — sab chalu hai check karne ke liye
```

File yahan jayegi: `credentials/client_secrets.json` aur `credentials/token.json`
**Ye folder gitignored hai** — GitHub par kabhi nahi jayega. Safe.

---

## 🔒 Credentials ke 5 Rules

1. **`client_secrets.json` kisi ko mat bhejo** — na WhatsApp, na screenshot, na chat
2. **Git mein commit mat karo** — `.gitignore` already rok raha hai, dhyaan rakho
3. **`token.json` password jaisa hai** — isse channel control hota hai
4. **Kabhi bhi revoke kar sakte ho:** https://myaccount.google.com/permissions → "Kahani Ka Pitara Uploader" → Remove access
5. **Naya token banane ke liye:** `credentials/token.json` delete karo → wizard dobara chalao

---

## 🧪 Check Karo Ki Sab Ready Hai

```bash
python3 automation/setup_check.py
```

Output aisa aayega:
```
📦 PACKAGES
✅ Pillow (thumbnail)
✅ edge-tts (Hindi voice)
✅ imageio-ffmpeg (video)
✅ Google API client (auto-publish)

🔑 CREDENTIALS
✅ YouTube token (file: credentials/token.json)
✅ client_secrets (file: credentials/client_secrets.json)

📝 CONTENT
✅ Ready scripts (5 mile)
✅ Bane hue video packages (2 mile)

🎉 SAB READY!
```

---

## ❓ Problem Aayi To

| Error | Matlab | Fix |
|---|---|---|
| `Credentials nahi mile` | Secrets add nahi hue | Step A2, A4 dobara |
| `access blocked` / `app not verified` | Test user add nahi kiya | Step A1 part 3 → Test users mein Gmail daalo |
| `invalid_grant` | Token expire/revoke ho gaya | Naya token banao (wizard dobara) |
| `quotaExceeded` | Daily API limit | 1 upload = 1,600 units, limit 10,000/day. Kal try karo |
| `The request is missing a valid API key` | API enable nahi hai | Step A1 part 2 → ENABLE |
| `redirect_uri_mismatch` | Web app banaya, Desktop nahi | Naya client banao — **Desktop app** |
| `403 forbidden` | Channel nahi hai ya permission nahi | Pehle YouTube channel banao |
| GitHub Actions fail `secret not set` | Secret name galat | Exactly `YOUTUBE_CLIENT_SECRETS_JSON` aur `YOUTUBE_TOKEN_JSON` |

---

## 📊 Kya-Kya Chahiye — Checklist

- [ ] YouTube channel bana (`@KahaniKaPitara`)
- [ ] 2-Step Verification ON (YPP ke liye zaruri)
- [ ] Google Cloud project bana
- [ ] YouTube Data API v3 ENABLE
- [ ] OAuth consent screen + **test user** (apna Gmail)
- [ ] OAuth client (Desktop) → `client_secrets.json` download
- [ ] GitHub Secret `YOUTUBE_CLIENT_SECRETS_JSON` add
- [ ] Wizard se login → `token.json`
- [ ] GitHub Secret `YOUTUBE_TOKEN_JSON` add
- [ ] Credentials Check workflow → ✅ green

**10 minute ka kaam. Ek baar. Phir hamesha ke liye automatic.**

---

## 🔗 Saare Links Ek Jagah

| Kya | Link |
|---|---|
| Repo | https://github.com/Tejas5602/youtube_automation |
| **Secrets add karo** | https://github.com/Tejas5602/youtube_automation/settings/secrets/actions |
| Weekly publish chalao | https://github.com/Tejas5602/youtube_automation/actions/workflows/weekly_publish.yml |
| Credentials check | https://github.com/Tejas5602/youtube_automation/actions/workflows/check_credentials.yml |
| Google Cloud project | https://console.cloud.google.com/projectcreate |
| YouTube API enable | https://console.cloud.google.com/apis/library/youtube.googleapis.com |
| Consent screen | https://console.cloud.google.com/apis/credentials/consent |
| OAuth credentials | https://console.cloud.google.com/apis/credentials |
| YouTube Studio | https://studio.youtube.com |
| Permissions revoke | https://myaccount.google.com/permissions |
