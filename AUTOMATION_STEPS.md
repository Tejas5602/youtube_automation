# 🤖 Automation Steps — Poora System (Ek Baar Setup, Phir Sab Auto)

> **Sach ye hai:** Agent YouTube par khud publish kar sakta hai — **lekin ek baar tumhe Google login karna padega** (security ke liye). Uske baad agent sab karega, tumhe kuch nahi karna padega.

---

## Tumhe Kya Karna Hai? (Sirf Ek Baar — 20 minute)

### Step 1: YouTube Channel Banao (5 min)
```
1. youtube.com → Sign in (Gmail)
2. Create a channel → Brand Account → Name: "Kahani Ka Pitara"
3. Handle: @KahaniKaPitara
4. 2-Step Verification ON karo (myaccount.google.com → Security)
```

### Step 2: Google Cloud Setup (10 min) — YouTube API ke liye
```
1. console.cloud.google.com → Create Project → "Kahani Ka Pitara"
2. APIs & Services → Library → "YouTube Data API v3" → Enable
3. APIs & Services → Credentials → Create Credentials → OAuth Client ID
4. Application type: Desktop App → Name: "Kahani Ka Pitara Uploader"
5. client_secrets.json download karo
6. File ko automation/ folder mein rakho
```

### Step 3: Google Sites Banao (5 min)
```
1. sites.google.com → Blank → Name: "Kahani Ka Pitara"
2. Pages: Home, Kahaniya, About, Privacy Policy, Terms, Contact
3. Privacy/Terms text: google-sites/ folder se copy-paste
4. Publish → URL: sites.google.com/kahani-ka-pitara
5. YouTube Studio → Customization → Links mein website add karo
```

### Step 4: Pehli Baar Login (2 min)
```bash
pip install -r requirements.txt
python3 automation/youtube_uploader.py --video output/gareeb_nagin_ma_ki_kahani/video.mp4 --title "Test" --privacy private
# Browser khulega → Google login → Allow → token.json ban jayega
# Uske baad kabhi login nahi karna padega!
```

**Bas! Yehi tumhara kaam hai. Uske baad sab agent karega.**

---

## Agent Kya Karega? (Har Din — Tumhe Kuch Nahi)

### Roz ka cycle:
```
1. Script banao (yt-script: 5 hooks, scored, best select)
2. Hindi audio banao (edge-tts, free)
3. Thumbnail banao (1280x720)
4. Video banao (slideshow + audio + subtitles)
5. SEO banao (title + description + tags, yt-package lint)
6. YouTube API se upload + schedule karo (raat 8 baje)
7. Shorts kaato (long se 3 Shorts)
8. Shorts upload karo (12 PM + 7 PM schedule)
```

### Ek command mein poora week:
```bash
python3 automation/auto_publisher.py --week
# 4 long videos banege + schedule honge (Mon/Wed/Fri/Sun 8 PM)
```

### Ek video:
```bash
python3 automation/auto_publisher.py --title "Purani Haveli Ka Raaz" --category horror --story scripts/002_purani_haveli_ka_raaz.txt --schedule "2026-12-30T20:00:00+05:30"
```

---

## Weekly Plan (Growth — Recommended)

| | Per Week | Per Month |
|---|----------|-----------|
| Long videos | **4** (Mon/Wed/Fri/Sun 8 PM) | 16 |
| Shorts | **14** (roz 2: 12 PM + 7 PM) | 60 |
| Total | 18 | 78 |

Details: `WEEKLY_PLAN.md`

---

## Monetization Roadmap

```
Month 1-2:  500 subs → Fan Funding (Memberships, Super Chat)
Month 3-4:  1000 subs + 4000 watch hours → YPP apply
Month 4-5:  Review → AdSense → Monetization ON
Month 6+:   Har mahine payout
```

Details: `YOUTUBE_POLICY_MONETIZATION.md`

---

## Google Sites — Kya-Kya Hai?

| Page | File | Status |
|------|------|--------|
| Home | (Sites mein banao) | Template ready |
| Kahaniya | (Sites mein banao) | Template ready |
| About | `google-sites/about.md` | ✅ Ready |
| Privacy Policy | `google-sites/privacy-policy.md` | ✅ Ready |
| Terms of Service | `google-sites/terms-of-service.md` | ✅ Ready |
| Contact | (Email + links) | Template ready |

Details: `GOOGLE_SITES_SETUP.md`

---

## Tumne Kaha: "Baad mein GitHub repo dunga"

**Ready hoon!** Jab repo bhejo, main:
1. Uske audio/video generation code ko `automation/` mein integrate karunga
2. TTS voice ko uske engine se replace karunga (agar better hai)
3. Video quality improve karunga (uske templates se)
4. Pipeline ko uske hisaab se update karunga

**Tab tak** current pipeline (edge-tts + PIL + ffmpeg) kaam kar raha hai — test ho chuka hai.

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `client_secrets.json nahi mila` | Step 2 follow karo, file automation/ mein rakho |
| `token expired` | token.json delete karke dobara login karo |
| `quota exceeded` | YouTube API daily limit (10,000 units). 1 upload = 1,600 units. Roz 6 uploads max. |
| `Hindi audio silent` | PC par edge-tts chalao (sandbox mein internet blocked hai) |
| `Video fail` | `pip install imageio-ffmpeg` — bundled ffmpeg hai |

---

## Security Note

- `client_secrets.json` aur `token.json` **kabhi GitHub par mat daalo** — `.gitignore` mein hai
- Agent tumhara password kabhi nahi mangega — OAuth se login hota hai
- Tum kabhi bhi YouTube Studio se API access revoke kar sakte ho

---

**Aakhri baat:** Setup ek baar (20 min), phir agent sab karega. Tum sirf results dekho. 🚀
