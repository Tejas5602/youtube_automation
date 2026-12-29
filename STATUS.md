# ✅ Channel Status — Live aur Automatic

**Last updated:** 29 December 2026

---

## 🎭 Voices (4 roles) — audio drama

Har kahani mein ek nahi, **kai awaazein** hoti hain:

| Role | Voice | Kab |
|---|---|---|
| Narrator (aadmi/aurat) | `hi-IN-MadhurNeural` / `hi-IN-SwaraNeural` | poori kahani |
| Boy (ladka) | `hi-IN-RehaanNeural` → `AaravNeural` | "..." wali ladke ki lines |
| Girl (ladki) | `hi-IN-AnanyaNeural` → `AashiNeural` | "..." wali ladki ki lines |
| Elder (buzurg) | Madhur/Swara + pitch neeche | jab boodhe ka dialogue ho |

- Kahani ke **quotes** apne aap character ki awaaz mein bante hain, baaki narrator
- Voice list runtime par check hoti hai — jo voice available na ho, uska fallback
- Demo files: `demo/01_narrator_man.mp3`, `02_boy.mp3`, `03_girl.mp3`, `04_woman.mp3`
  aur sab mila kar `demo/voice_demo_hindi.mp3`

> Studio (paid) voices GitHub Actions se nahi chalti. Wahan ye free Azure neural
> voices use hoti hain — same family jo phone/TV ke narrator mein hoti hai.
> Ek se zyada awaaz hone se "AI narration" wala feel kaafi kam ho jata hai.

## 🔒 Duplicate kabhi nahi

`automation/dedupe.py` — teen layer:

1. **Seed ledger** (`state/autopilot.json`) — wahi seed dobara nahi
2. **SimHash** 64-bit — Hamming distance ≤ 6 matlab "almost same" → skip
3. **YouTube titles** — channel par jo titles hain unse 72%+ match → skip

Match mile to agla seed try hota hai (max 40). Kuch na mile to din skip —
galat/duplicate video publish nahi hoti.

## 🤖 AUTOPILOT v3 — "mujhe kuch nahi karna"

Ek hi workflow sab kuch karta hai: **`🤖 Autopilot`**. Roz subah 8 baje IST chalta hai.

| Kab | Kya banta hai | Length |
|---|---|---|
| **Roz** | 1 LONG video (16:9, chapters, multi-voice) | **minimum 10 min** — upar ki koi limit nahi |
| **Roz** | 1 SHORT (vertical 9:16, captions) | 1:30 – 2:30 min |

Long video ki length band `(620, 2400)` seconds hai: 10:20 se 40 minute tak.
Agar narration 10 min se chhoti bani to code khud (a) speed dheemi karta hai,
(b) kahani lambi karta hai, aur phir dobara check karta hai.

Har video ke liye pipeline khud:

1. **Kahani likhta hai** — `story_engine.py`, 19 beats × kai variants × 100+ slots.
   Koi ChatGPT/API key nahi chahiye. Seed badalta hai → nayi kahani, kabhi repeat nahi.
2. **AI images banata hai** — `visuals.py`, Pollinations (free, no key).
   Down ho to PIL se moody night art — video phir bhi banti hai.
3. **Hindi voiceover** — `tts_engine.py`, edge-tts (free). Word-level timings bhi milte hain.
4. **Video render** — `cinematic.py`: Ken Burns motion, scene ke beech fade,
   burned Devanagari captions, brand tag, thumbnail.
5. **Upload + schedule** — YouTube API, raat 8 baje IST ke liye.

Duration apne aap fix hoti hai: TTS ki speed naap ke rate adjust hota hai jab tak
video 10-14 min (long) ya 1:30-2:30 (short) band mein na aa jaye.

**State:** `state/autopilot.json` — kaun sa seed use hua, kaun si video gayi.
Workflow khud commit karta hai. Isliye dobara wahi kahani kabhi nahi jaati.

---

## 🟢 Jo ho gaya (automatic)

| Kaam | Kaise | Status |
|---|---|---|
| Channel bana | Manual | ✅ `@kahanikapitara-bytejas` |
| YouTube Data API enable | Google Cloud | ✅ |
| OAuth client + token | Colab flow | ✅ Token working |
| **Token GitHub Secrets mein** | `YOUTUBE_TOKEN_JSON` | ✅ Verified live |
| **Description set** | API se | ✅ 616 chars, keywords ke saath |
| **Keywords set** | API se | ✅ 16 terms |
| **Country = India** | API se | ✅ |
| **Banner upload** | API se | ✅ |
| **Video watermark** | API se | ✅ bottom-right |
| **4 videos publish + schedule** | API se | ✅ Mon/Wed/Fri/Sun 8 PM |
| **Shorts maker** | Code ready | ✅ `shorts_maker.py` |

### Verification run results

```
🔑 Credentials Check   → 14/14 steps PASS
📺 Channel Setup       → PASS (profile + banner + watermark)
🎬 Weekly Publish      → PASS (4 videos uploaded)
✅ Verify Uploads      → PASS (scheduled videos mil gaye)
```

---

## 🌐 Website (Privacy + Terms) — ZERO click, abhi live

GitHub Pages enable karna **zaroori nahi**. jsDelivr seedha GitHub repo se serve karta hai —
koi setting nahi, koi button nahi, free aur permanent.

| Page | URL (YouTube description mein daalo) |
|---|---|
| Home | https://cdn.jsdelivr.net/gh/Tejas5602/youtube_automation@main/docs/index.html |
| Privacy Policy | https://cdn.jsdelivr.net/gh/Tejas5602/youtube_automation@main/docs/privacy.html |
| Terms of Service | https://cdn.jsdelivr.net/gh/Tejas5602/youtube_automation@main/docs/terms.html |

- `automation/site_builder.py` se generate hoti hai; `site.yml` mahine mein ek baar refresh karta hai
- Har nayi video ki description mein privacy + terms link **khud** chala jata hai
- (Optional) GitHub Pages bhi chala sakte ho: repo Settings → Pages → `main` / `/docs`

## ⏰ Automatic schedule (kuch nahi karna)

| Kab | Kya hota hai |
|---|---|
| **Roz 8:00 AM IST** | 🤖 Autopilot → 1 LONG (10+ min) + 1 Short → raat 8 PM schedule |
| **Har mahine 1 tareekh** | 💓 Keep Alive → heartbeat commit (GitHub 60-din rule se bachne ke liye) |
| **Har mahine 1 tareekh** | 🌐 Website Update → privacy/terms refresh |
| **Mon / Wed / Fri / Sun 8:00 PM** | Video khud publish ho jati hai |
| **Roz** | Shorts ke liye `shorts_maker.py` (manual trigger ya add karna hai) |

### Kahan dekhein
- YouTube Studio → Content → **Scheduled** tab
- https://studio.youtube.com

---

## 🟡 Tumhe sirf 3 cheezein karni hain (API mein option nahi)

| # | Kaam | Kahan | File |
|---|---|---|---|
| 1 | **Avatar upload** | Studio → Customization → Branding → Picture | `branding/avatar.png` |
| 2 | **Handle change** | Studio → Customization → Basic info → Handle | `@KahaniKaPitara` try karo |
| 3 | **My Community OFF** | Channel → Community → Settings | "Viewers can post" → OFF |

**~2 minute total.** Baaki sab api se ho chuka hai.

---

## 🔵 Google Sites (optional, 15 min)

Poora text `GOOGLE_SITES_SETUP.md` aur `google-sites/` mein hai:
- `google-sites/privacy-policy.md`
- `google-sites/terms-of-service.md`
- `google-sites/about.md`

Publish karne ke baad YouTube Studio → Customization → Links mein add karo.

---

## 📊 Monetization roadmap

| Milestone | Chahiye | Kab tak (est.) |
|---|---|---|
| Fan Funding | 500 subs + 3,000 hrs | Month 2-3 |
| **YPP (ads)** | **1,000 subs + 4,000 hrs** | Month 4-5 |
| ⚠️ Naye rules | 1 Feb 2027 se 8,000 hrs / 20M Shorts views | Isliye jaldi |

**Abhi:** 0 subs. 4 videos scheduled. Weekly 4 long + 14 Shorts target.

---

## 🔧 Zaruri commands (agar dobara chahiye)

```bash
# Credentials verify
gh workflow run check_credentials.yml --ref main

# Channel settings dobara set
gh workflow run channel_setup.yml --ref main -f action=all

# 4 videos banao + schedule
gh workflow run weekly_publish.yml --ref main -f mode=publish-week

# Sirf test (upload nahi)
gh workflow run weekly_publish.yml --ref main -f mode=dry-run

# Videos check
gh workflow run verify_uploads.yml --ref main

# Autopilot test (upload nahi)
gh workflow run autopilot.yml --ref main -f dry_run=true

# Zabardasti long video banao (aaj Monday nahi hai to bhi)
gh workflow run autopilot.yml --ref main -f force=long

# Kitni videos ban chuki
python3 automation/autopilot.py --status

# Kitne scripts bache
python3 automation/publish_next.py --status

# Website dobara banao
python3 automation/site_builder.py

# Channel ki info
gh workflow run channel_setup.yml --ref main -f action=show
```

---

## 🔒 Security

| Cheez | Kahan | Status |
|---|---|---|
| `client_secrets.json` | GitHub Secret + `credentials/` (gitignored) | ✅ Safe |
| `token.json` | GitHub Secret only | ✅ Safe |
| Repo mein credentials | — | ✅ Koi nahi |
| Token revoke | https://myaccount.google.com/permissions | Kabhi bhi |

---

## ⚠️ Policy yaad rakho

- Har video **original script** — template copy nahi
- Har kahani alag — format same, substance alag
- Roz 10 video mat daalo — mass production signal
- AI disclosure: realistic AI scene = Yes, cartoon/TTS = No

Poora: `YOUTUBE_POLICY_MONETIZATION.md`

---

## 📅 Aage ka plan

1. **Aaj:** 3 manual kaam (avatar, handle, community) — 2 min
2. **Is hafte:** Google Sites publish karo
3. **Har Monday:** Action khud chalega — tum kuch mat karo
4. **Month 2:** Shorts roz 2 — `shorts_maker.py` se
5. **Month 4-5:** 1,000 subs + 4,000 hrs → YPP apply

---

**Status: 🟢 LIVE aur AUTOMATED**
