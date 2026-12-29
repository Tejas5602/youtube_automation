# 🎬 Hindi Stories YouTube Channel — Full Automation Plan
### India | Hindi Audio | Faceless | Zero Content, Full System

> Skill used: [youtube-agent-skill](https://github.com/jakeschincariol/youtube-agent-skill) (11 skills installed in `.claude/skills/`)
> Date: 29 Dec 2026 | Market: India, Hindi-speaking audience (500M+ users)

---

## 1. Sabse zyada konsi stories chalti hain? (Research Result)

2025-2026 ke data ke hisaab se Hindi YouTube par **top 6 categories**:

| Rank | Category | Proof | CPM (India) | Competition | Verdict |
|------|----------|-------|-------------|-------------|---------|
| **#1** | **Horror / Darawni Kahaniya** | Spotify India 2026 Top 10 Podcast mein 5 horror shows (Khooni Monday #2, Akshay Horror #3). YouTube par Scary Pumpkin, Horror Tape, Chacha Ke Facts — sab growing | ₹20-50 | Medium | **BEST for new channel** |
| **#2** | **Moral Stories / Panchtantra / Nagin-Chudail** | Moral Stories Hindi Kahaniya: **4.26M subs, 1.33B views**. Top video "Gareeb Nagin Ma" = 25.37M views (38x outlier!). Crazy Hindi Stories: 1.46M subs | ₹15-40 | High | Evergreen, kids + family |
| **#3** | **Devotional / Mythology** | Shemaroo Bhakti 8M+, Bhakti Sagar 5M+ — India ka #1 faceless niche by subs | ₹40-80 | Very High | Scale bada, entry hard |
| **#4** | **True Crime Hindi** | Crime Patrol Dial 100 (3M), Bharat Crime Story (800K). Tier-2/3 mein fast growth | ₹30-60 | Medium | Horror se overlap |
| **#5** | **Motivational / Success Stories** | Sandeep Maheshwari 28M (face), faceless equivalents 1M+ | ₹20-50 | Very High | Saturated |
| **#6** | **Love / Emotional / Relationship** | Shorts par sabse high retention, comments sabse zyada | ₹10-30 | High | Shorts ke liye best |

### ✅ Meri Recommendation: **Horror + Moral Mix**
**Niche: "Darawni Moral Kahaniya"** — har kahani mein dar + end mein seekh.

**Kyun ye jeetega:**
- Horror = click + retention (log end tak rukte hain "aage kya hoga?")
- Moral = family-friendly = YouTube monetization safe + kids bhi dekhte hain = double audience
- Nagin, Chudail, Bhoot, Gaon ki kahani — ye 3 topics Hindi audience mein kabhi fail nahi hote
- Faceless + Hindi TTS voice = 100% automation possible, face nahi dikhana
- 67/100 fastest-growing Indian channels faceless hain (TubeBuddy 2026)

**Content Mix (har 10 video mein):**
- 5x Horror (Chudail, Bhoot, Purani Haveli, Gaon)
- 3x Moral / Panchtantra (Nagin, Janwaron ki kahani, Gareeb ki kahani)
- 2x Mythology / Devotional (Ramayan, Mahabharat, Shiv-Parvati katha)

---

## 2. Channel Name Suggestions (25 names)

### ⭐ Top 3 Recommended (short, searchable, brandable)

| # | Name | Handle | Kyun best hai |
|---|------|--------|---------------|
| **1** | **Kahani Ka Pitara** | @KahaniKaPitara | "Pitara" = treasure box, yaad rehta hai, Hindi + English dono search mein aata hai |
| **2** | **Raat Ki Kahani** | @RaatKiKahani | Horror ke liye perfect — raat = dar, short hai, emotional connect |
| **3** | **Dar Kahaniya** | @DarKahaniya | 2 words, niche clear, thumbnail par bada likha ja sakta hai |

### Baaki 22 names (category-wise)

**Horror focus:**
- Andhera Kahani
- Gehra Raaz
- Raaz Ki Kahani
- Darawni Kahani
- Kahani Raat Bhar

**Moral / Family focus:**
- Sunehri Kahaniya
- Kahani Ghar
- Kahani Ki Duniya
- Dil Ki Kahani
- Sachhi Kahani Hindi

**General / Brandable:**
- Kahani Adda Hindi
- Kahani Suno Hindi
- Kahani Junction
- Kahani Wala
- Awaaz Kahani
- Kahani Safar
- Desi Kahani
- Apni Kahani
- Kahani Box Hindi
- Ghar Ghar Ki Kahani
- Kahani Time Hindi
- Suno Kahani

### Name select karne ke rules:
1. **2-3 words max** — lamba naam type nahi hota
2. **"Kahani" word zaroor rakho** — Hindi search mein #1 keyword hai
3. **English letters mein likho** (Hinglish) — "Kahani Ka Pitara" not "कहानी का पिटारा"
4. YouTube Studio mein jaake handle check karo — `@KahaniKaPitara` free hai ya nahi
5. Ek baar naam fix ho gaya to **kabhi mat badlo** — algorithm confuse hota hai

---

## 3. Channel Setup Checklist (Pehla Din — 30 min)

```
[ ] Gmail se YouTube channel banao (brand account best hai)
[ ] Channel name upar se select karo
[ ] Profile pic: generate_image se "mysterious story book + lantern" logo
[ ] Banner: "Roz Raat 8 Baje | Nayi Kahani" text ke saath
[ ] About: "Har raat ek nayi darawni + seekh wali kahani Hindi mein. Subscribe karo aur kahani suno."
[ ] Language: Hindi | Country: India | Category: Entertainment
[ ] 3 playlists banao: "Horror Kahaniya", "Moral Kahaniya", "Panchtantra"
[ ] Pehla video upload karo (neeche pipeline se bana hua)
```

---

## 4. Automation Pipeline (Ye repo kya karta hai)

```
Idea (1 line)
  → yt-script skill: 5 hooks, scored, best 2 select
  → script_generator.py: full Hindi script (150 wpm, retention beats)
  → tts_hindi.py: Hindi AI voice (edge-tts, free, no API key)
  → thumbnail_maker.py: 1280x720 thumbnail (PIL, Hindi text)
  → video_maker.py: slideshow video + audio + subtitles (ffmpeg)
  → seo_package.py: title + description + tags (yt-package + yt-seo skill)
  → UPLOAD_CHECKLIST.md: copy-paste ready package
  → Tum YouTube Studio mein upload karo (skill publish nahi karta — tum karoge)
```

**Ek video banane mein time: ~10 minute (computer par) + 5 minute upload**

### Run karne ke liye:
```bash
pip install -r requirements.txt
python3 automation/pipeline.py --title "Gareeb Nagin Ma Ki Kahani" --category horror
# Output: output/<title>/ mein video.mp4, thumbnail.jpg, script.txt, seo.txt
```

---

## 5. Posting Schedule (Algorithm ke hisaab se)

| Din | Time (IST) | Format | Kyun |
|-----|-----------|--------|------|
| Mon, Wed, Fri, Sun | **8:00 PM** | Long video (5-8 min) | India mein sabse zyada watch time raat 8-10 baje |
| Roz | **12:00 PM + 7:00 PM** | Shorts (30-45 sec) | Lunch + evening scroll time |
| Sat | 8:00 PM | Compilation "5 Kahaniya Ek Saath" | Weekend binge |

**Pehle 30 din: 12 long videos + 30 Shorts = 42 uploads.** Yehi yt-plan skill ka formula hai: 1 anchor + 1 cheap + 3 Shorts per week.

---

## 6. Monetization (YouTube Partner Program)

- **Eligibility:** 1000 subs + 4000 watch hours (ya 10M Shorts views in 90 days)
- **AI voice allowed hai** — YouTube ne 15 July 2025 ko clarify kiya: AI voice ban nahi hai, **mass-produced / repetitive content** ban hai
- **Safe raho:** har video original script, alag kahani, alag visuals — template copy-paste mat karo
- **Disclosure:** realistic AI scene ho to upload time par "AI use: Yes" tick karo (yeh monetization affect nahi karta)
- **Hindi CPM:** ₹15-50 per 1000 views (entertainment). 1M views/month = ₹15,000-50,000

---

## 7. Skill Map (Kaunsa skill kab use hoga)

| Skill | Kab use karna hai |
|-------|-------------------|
| `/yt-script` | Har nayi kahani ka script likhne se pehle |
| `/yt-package` | Title + thumbnail final karne se pehle |
| `/yt-seo` | Description + tags likhne ke liye |
| `/yt-plan` | Har Monday ko week ka plan |
| `/yt-viral` | Har mahine competitor research |
| `/yt-shorts` | Long video se Shorts nikalne ke liye |
| `/yt-retention` | Video ke 48 ghante baad analytics check |
| `/yt-comment` | Comments ka reply + pin |
| `/yt-audit` | Har 3 mahine channel audit |

---

## 8. Pehle 5 Videos (Ready Scripts — `scripts/` folder mein)

1. **Gareeb Nagin Ma Ki Kahani** — Moral + Horror (25M views wala proven topic, fresh version)
2. **Purani Haveli Ka Raaz** — Horror (gaon, chudail, twist ending)
3. **Chudail Aur Do Dost** — Horror + Comedy (Shorts ke liye bhi perfect)
4. **Panchtantra: Lalchi Kutta** — Moral (kids audience, evergreen)
5. **Shiv-Parvati Vivah Katha** — Mythology (devotional audience)

Har script mein: scored hooks, retention beats, on-screen directions, Hindi narration text.

---

**Aakhri line (skill ka rule): ship it, or change it?**
Pehla video upload karo, 48 ghante baad retention check karo, phir dusra banao. Perfect ka wait mat karo — algorithm ko volume chahiye.
