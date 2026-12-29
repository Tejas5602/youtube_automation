# 🎬 Kahani Ka Pitara — Hindi Stories YouTube Automation

**India | Hindi Audio | Faceless | Full Automation**

Skill: [youtube-agent-skill](https://github.com/jakeschincariol/youtube-agent-skill) (11 skills installed)

---

## 🚀 Quick Start (5 minute mein pehla video)

```bash
# 1. Install
pip install -r requirements.txt

# 2. Pehla video banao
python3 automation/pipeline.py --title "Gareeb Nagin Ma Ki Kahani" --category moral --story scripts/001_gareeb_nagin_ma.txt

# 3. Output check karo
ls output/gareeb_nagin_ma_ki_kahani/
# video.mp4 | thumbnail.jpg | script.txt | seo.txt | UPLOAD_CHECKLIST.md

# 4. YouTube Studio mein upload karo (raat 8 baje schedule)
```

## 📁 Project Structure

```
youtube_automation/
├── .claude/skills/          # 11 yt-* skills (youtube-agent-skill)
├── automation/              # Pipeline code
│   ├── pipeline.py          # Ek command mein poora video
│   ├── auto_publisher.py    # 🌟 FULL AUTO: banao + upload + schedule
│   ├── channel_manager.py   # Channel settings API se (desc/banner/watermark)
│   ├── youtube_uploader.py  # YouTube API v3 se auto-publish
│   ├── shorts_maker.py      # Long video se 3 Shorts kaato
│   ├── script_generator.py  # yt-script: 5 hooks, scored, full script
│   ├── tts_hindi.py         # Hindi AI voice (edge-tts, free)
│   ├── thumbnail_maker.py   # 1280x720 thumbnail
│   ├── video_maker.py       # Slideshow video + audio
│   ├── seo_package.py       # Title + description + tags
│   └── config.py            # Channel settings
├── .github/workflows/       # GitHub Actions (cloud se auto-publish)
│   ├── weekly_publish.yml   # Har Monday 9 AM IST — 4 videos banao + publish
│   └── check_credentials.yml# Secrets sahi hain ya nahi, verify
├── branding/                # Avatar, banner, watermark (YouTube sizes)
├── channel/                 # Channel description + keywords + meta
├── scripts/                 # 5 ready Hindi kahani scripts
├── output/                  # Generated video packages
├── google-sites/            # Website ka ready text (privacy/terms/about)
├── CHANNEL_SETUP_REVIEW.md  # ⭐ Channel audit + fix list
├── CHANNEL_AUTOMATION_CAPABILITIES.md # Kya auto hai, kya manual
├── CREDENTIALS_SETUP.md     # Credentials kahan daalein (GitHub Secrets / local)
├── AUTOMATION_STEPS.md      # Setup + full automation guide
├── YOUTUBE_POLICY_MONETIZATION.md # Policy, YPP, safe rules
├── WEEKLY_PLAN.md           # Kitne Shorts, kitne long, schedule
├── GOOGLE_SITES_SETUP.md    # Website setup step-by-step
├── CHANNEL_PLAN.md          # Strategy, names, niche research
├── CONTENT_CALENDAR_30DAYS.md # 30-day posting plan
├── voice.md                 # Channel voice profile (har skill padhta hai)
├── UPLOAD_CHECKLIST.md      # Har upload ke liye checklist
└── requirements.txt
```

## 🤖 Main kya kar sakta hoon, kya nahi

**85% automatic (code ready hai) | 15% tumhe ek baar — 8 minute**

| ✅ Main karunga | ❌ Sirf tum kar sakte ho |
|---|---|
| Videos publish + schedule | Avatar upload (API mein endpoint nahi) |
| Thumbnail, Shorts, SEO | Handle change (API support nahi) |
| **Description + keywords + country** | My Community ON/OFF |
| **Banner + watermark upload** | 2-Step Verification |
| Script, voice, video banana | AdSense + YPP apply |
| Stats se next video improve | Google Sites pages |

Poora sach: **[CHANNEL_AUTOMATION_CAPABILITIES.md](CHANNEL_AUTOMATION_CAPABILITIES.md)**

```bash
python3 automation/channel_manager.py show       # abhi kya set hai
python3 automation/channel_manager.py all        # description + banner + watermark
python3 automation/channel_manager.py manual     # jo tumhe karna hai
```

## 🔑 Credentials kahan add karein? (ye padho pehle)

> **GitHub par credentials ki FILE kabhi mat daalo** — channel hijack ho sakta hai.
> **GitHub Secrets** use karo, ya local `credentials/` folder (gitignored).

**Sabse aasan — ek command:**
```bash
python3 automation/setup_wizard.py    # packages + login + secrets, sab guided
python3 automation/setup_check.py     # kya ready hai, kya missing
```

**Ya cloud se (PC on na ho tab bhi chalega):**
1. https://github.com/Tejas5602/youtube_automation/settings/secrets/actions
2. Secret `YOUTUBE_CLIENT_SECRETS_JSON` = client_secrets.json ka poora text
3. Secret `YOUTUBE_TOKEN_JSON` = token.json ka poora text
4. https://github.com/Tejas5602/youtube_automation/actions → Run workflow

Poora step-by-step: **[CREDENTIALS_SETUP.md](CREDENTIALS_SETUP.md)**

## 🤖 Full Automation (publish tak — tumhe kuch nahi karna)

```bash
# One-time: Google Cloud OAuth setup (AUTOMATION_STEPS.md, 10 min)
# Then forever:

# Ek video: banao + upload + raat 8 baje schedule
python3 automation/auto_publisher.py --title "Purani Haveli Ka Raaz" \
  --category horror --story scripts/002_purani_haveli_ka_raaz.txt \
  --schedule "2026-12-30T20:00:00+05:30"

# Poora week: 4 long videos auto-schedule
python3 automation/auto_publisher.py --week

# Long video se 3 Shorts
python3 automation/shorts_maker.py --video output/x/video.mp4 \
  --audio output/x/audio.mp3 --output output/x/shorts/
```

## 🟢 Status: LIVE aur AUTOMATIC

**Poora status:** [STATUS.md](STATUS.md)

- ✅ Token working (14/14 checks pass)
- ✅ Description + keywords + country set (API se)
- ✅ Banner + watermark set (API se)
- ✅ 4 videos scheduled — Mon/Wed/Fri/Sun 8 PM IST
- ⏰ Har Monday 9 AM IST: 4 nayi videos khud banengi + schedule hongi
- 🟡 Tumhare liye 3 kaam: avatar upload, handle change, My Community OFF

## 📺 Channel (ban gaya ✅)

| | |
|---|---|
| Name | Kahani ka Pitara |
| Handle | `@kahanikapitara-bytejas` |
| URL | https://www.youtube.com/@kahanikapitara-bytejas |
| Status | 0 subs, 0 videos |

**Audit + fix list:** [CHANNEL_SETUP_REVIEW.md](CHANNEL_SETUP_REVIEW.md) — description, handle, branding, upload defaults

**Brand assets (ready to upload):**
| File | Size | Kahan |
|---|---|---|
| `branding/avatar.png` | 800×800 | Profile picture |
| `branding/banner.jpg` | 2048×1152 | Channel banner |
| `branding/watermark.png` | 150×150 | Video watermark |

Banane ke liye: `python3 automation/brand_assets.py`

## 🎯 Niche: Darawni Moral Kahaniya

**Kyun:** Horror (#1 growth 2026) + Moral (4.26M subs proven) = best combo
**Format:** Faceless, Hindi TTS voice, slideshow visuals, 5-8 min long + Shorts
**Schedule:** Long video raat 8 baje (Mon/Wed/Fri/Sun) + Shorts roz 12 PM & 7 PM

## 📺 Channel Names

✅ **Decide ho gaya: Kahani Ka Pitara** (channel ban gaya)

Backup names (agar handle change karna ho): Raat Ki Kahani, Dar Kahaniya, Zindagi Ke Kisse
Poori list: `CHANNEL_PLAN.md` mein 25 names

## 🛠️ Skills (11 installed)

| Skill | Kaam |
|-------|------|
| `/yt-script` | Script + scored hooks |
| `/yt-package` | Title + thumbnail lint |
| `/yt-seo` | Description + tags |
| `/yt-plan` | Weekly calendar |
| `/yt-viral` | Competitor research |
| `/yt-shorts` | Long se Shorts |
| `/yt-retention` | Analytics reader |
| `/yt-comment` | Comment triage |
| `/yt-edit` | Edit decision list |
| `/yt-chapters` | Chapters |
| `/yt-audit` | Channel audit |

## 📝 5 Ready Scripts

| # | Title | Category |
|---|-------|----------|
| 1 | Gareeb Nagin Ma Ki Kahani | Moral |
| 2 | Purani Haveli Ka Raaz | Horror |
| 3 | Chudail Aur Do Dost | Horror + Comedy |
| 4 | Panchtantra: Lalchi Kutta | Moral |
| 5 | Shiv-Parvati Vivah Katha | Mythology |

## ⚠️ Important (Monetization Safe)

- Har video **original script** — copy-paste template nahi
- AI voice allowed hai, lekin **mass-produced content** ban hai (YouTube policy 15 July 2025)
- Har kahani alag, har video alag — format same, substance alag
- Realistic AI scene ho to upload time par "AI use: Yes" tick karo

---

**ship it, or change it?**
Pehla video upload karo. Perfect ka wait mat karo.
