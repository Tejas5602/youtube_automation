# -*- coding: utf-8 -*-
"""
Story Engine — har din nayi Hindi kahani, bina kisi external API ke.

- LONG kahani  : 1450-1950 shabd  ->  10-14 minute video
- SHORT kahani : 200-320 shabd   ->  1:30-2:30 minute Shorts

Kaam kaise karta hai:
  seed -> slots (naam, gaon, jagah, cheez) -> beat sequence -> prose
Same seed = same kahani (reproducible). Naya seed = nayi kahani.
Isliye "kabhi khatam nahi hone wala" content bank banta hai.
"""
import random
import re

import genre as GENRE
from content_bank import (
    SLOTS, FLAVOR_AMBIENT, FLAVOR_DREAD, DREAD_BEATS, AMBIENT_BEATS,
    LONG_BEATS, SHORT_BEATS,
    TITLE_PATTERNS, SHORT_TITLE_PATTERNS, HASHTAGS, VISUAL_KEYWORDS,
)

STICKY = ("hero", "hero_f", "village", "old", "friend", "object")
LOOSE = ("sound", "time", "smell", "weather", "fear", "light", "number", "deed", "moral")

# Long story mein kaun se beats "extra" hain (length adjust ke liye)
OPTIONAL_BEATS = {"doubt", "investigation", "escalation", "ally", "resolution"}

LONG_MIN_WORDS = 1450
LONG_MAX_WORDS = 1950
SHORT_MIN_WORDS = 205
SHORT_MAX_WORDS = 315

_SLOT_RE = re.compile(r"\{(\w+)\}")


def _pick(rng, pool):
    return pool[rng.randrange(len(pool))]


def _make_slots(rng):
    """Ek kahani ke pakke hue slots (kahani bhar same rehte hain)."""
    slots = {k: _pick(rng, SLOTS[k]) for k in STICKY}
    slots["gplace"] = _pick(rng, SLOTS["place"])
    # hero_f ko hero se alag rakho
    if slots["hero_f"] == slots["hero"]:
        slots["hero_f"] = _pick(rng, [n for n in SLOTS["hero_f"] if n != slots["hero"]])
    return slots


def _fill(template, sticky, rng, beat="", add_flavor=True, used=None):
    """Slot bharo. Sticky slots same rehte hain, loose har baar badalte hain."""
    def repl(m):
        key = m.group(1)
        if key in sticky:
            return sticky[key]
        if key in SLOTS:
            return _pick(rng, SLOTS[key])
        return m.group(0)

    text = _SLOT_RE.sub(repl, template)

    # Beech mein flavour line — sirf sahi beat mein, aur duplicate ke bina
    if add_flavor and rng.random() < 0.55:
        bank = []
        if beat in AMBIENT_BEATS:
            bank += FLAVOR_AMBIENT
        if beat in DREAD_BEATS:
            bank += FLAVOR_DREAD
        if bank:
            for _ in range(5):
                flavor = _SLOT_RE.sub(repl, _pick(rng, bank))
                # jo shabd already paragraph mein hain, unhe dobara mat daalo
                words = [w for w in re.findall(r"\w{4,}", flavor)][:2]
                if any(w in text for w in words):
                    continue
                if used is not None:
                    if flavor in used:
                        continue
                    used.add(flavor)
                # aakhri vaakya se pehle daalo (flow theek rehta hai)
                parts = re.split(r"\s(?=[^।!?]*[।!?]\s*$)", text, maxsplit=1)
                if len(parts) == 2:
                    text = parts[0] + " " + flavor + " " + parts[1]
                else:
                    text = text + " " + flavor
                break

    # Saaf karo
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"\s+([।,!?])", r"\1", text)
    return text


def _beats_for(kind):
    return LONG_BEATS if kind == "long" else SHORT_BEATS


def _word_count(paragraphs):
    return sum(len(p["text"].split()) for p in paragraphs)


GHOST_SWAP = [("भूत-प्रेत", "साया-परछाई"), ("भूत", "साया"), ("आत्मा", "परछाई"),
              ("प्रेत", "कोई"), ("चुड़ैल", "कोई"), ("डरावनी", "अजीब")]


def _soften(text):
    """Bhoot wale shabd hatao — mystery/suspense mein wahi cheez insaan nikalti hai."""
    for a, b in GHOST_SWAP:
        text = text.replace(a, b)
    return text


def _build(kind, seed, genre=None):
    rng = random.Random(seed)
    sticky = _make_slots(rng)

    # genre ke hisaab se jagah badlo
    pool = GENRE.places(genre) if genre else None
    if pool:
        sticky["gplace"] = _pick(rng, pool)

    beats = list(_beats_for(kind))
    if kind == "long":
        rng.shuffle(beats)  # beat order thoda vary karo? nahi — order zaroori hai
        beats = list(_beats_for(kind))  # order wapas theek

    paragraphs = []
    used_flavors = set()
    for beat_name, variants in beats:
        template = _pick(rng, variants)
        no_flavor = beat_name in ("hook", "close", "reveal")
        paragraphs.append({
            "beat": beat_name,
            "text": _fill(template, sticky, rng, beat_name,
                          add_flavor=not no_flavor, used=used_flavors),
        })

    if kind == "long":
        paragraphs = _fit_length_long(paragraphs, rng, sticky, seed, used_flavors)
    else:
        paragraphs = _fit_length_short(paragraphs, rng, sticky, used_flavors)

    if genre and genre != "horror":
        for p in paragraphs:
            p["text"] = _soften(p["text"])
        line = GENRE.REVEAL.get(genre)
        if line:
            txt = _SLOT_RE.sub(lambda m: str(sticky.get(m.group(1), "")), line)
            paragraphs.insert(max(1, len(paragraphs) - 1),
                              {"beat": "reveal", "text": txt})

    return sticky, paragraphs


def _fit_length_long(paragraphs, rng, sticky, seed, used_flavors=None):
    """Bahut chhoti ho to extra beats jodo, bahut lambi ho to optional hatao."""
    pool = temp_rng = random.Random(seed ^ 0xBEEF)
    extra_pool = [b for b in LONG_BEATS if b[0] in ("escalation", "doubt", "investigation", "night_one")]

    # Chhoti hai -> aur paragraphs
    guard = 0
    while _word_count(paragraphs) < LONG_MIN_WORDS and guard < 6:
        guard += 1
        beat_name, variants = _pick(temp_rng, extra_pool)
        template = _pick(temp_rng, variants)
        paragraphs.insert(-1, {"beat": beat_name, "text": _fill(template, sticky, temp_rng, beat_name, used=used_flavors)})

    # Lambi hai -> optional beats nikaalo
    guard = 0
    while _word_count(paragraphs) > LONG_MAX_WORDS and guard < 6:
        guard += 1
        for i, p in enumerate(paragraphs):
            if p["beat"] in OPTIONAL_BEATS:
                paragraphs.pop(i)
                break
        else:
            break
    return paragraphs


def _fit_length_short(paragraphs, rng, sticky, used_flavors=None):
    guard = 0
    while _word_count(paragraphs) < SHORT_MIN_WORDS and guard < 4:
        guard += 1
        used = {p["beat"] for p in paragraphs}
        fresh = [b for b in SHORT_BEATS if b[0] in ("setup", "rise", "turn") and b[0] not in used]
        if not fresh:
            break
        beat_name, variants = _pick(rng, fresh)
        paragraphs.insert(-1, {
            "beat": beat_name,
            "text": _fill(_pick(rng, variants), sticky, rng, beat_name, used=used_flavors),
        })

    guard = 0
    while _word_count(paragraphs) > SHORT_MAX_WORDS and guard < 4:
        guard += 1
        # pehle duplicate beats hataao, phir setup
        seen, dup_index = set(), None
        for i, p in enumerate(paragraphs):
            if p["beat"] in ("setup", "rise", "turn"):
                if p["beat"] in seen:
                    dup_index = i
                    break
                seen.add(p["beat"])
        if dup_index is None:
            for i, p in enumerate(paragraphs):
                if p["beat"] == "setup" and i > 0:
                    dup_index = i
                    break
        if dup_index is None:
            break
        paragraphs.pop(dup_index)
    return paragraphs


def _title(kind, sticky, rng):
    if kind == "short":
        t = _pick(rng, SHORT_TITLE_PATTERNS)
    else:
        t = _pick(rng, TITLE_PATTERNS)
    return _SLOT_RE.sub(lambda m: sticky.get(m.group(1), _pick(rng, SLOTS.get(m.group(1), ["?"]))), t)


THUMB_SUFFIX = ["का राज़", "की रात", "का सच", "में क्या था?", "का आख़िरी दरवाज़ा",
                "की कहानी", "का श्राप", "में बंद कमरा"]


def _thumb_lines(title, sticky):
    """Thumbnail ke liye 2 chhoti lines — 3 second mein padhne layak."""
    place = sticky.get("gplace", "")
    rng = random.Random(title)
    suffix = _pick(rng, THUMB_SUFFIX)
    if len(place) <= 13:
        return [place, suffix]
    words = [w for w in re.split(r"[\s—,?]+", title) if w]
    return words[:2]


def _tags(title, sticky, kind):
    base = list(HASHTAGS)
    base += ["hindi kahani", "darawani kahani", "hindi horror story",
             "kahani ka pitara", "hindi stories", "bhoot ki kahani",
             sticky["gplace"].replace(" ", ""), sticky["village"]]
    if kind == "short":
        base += ["shorts", "hindi shorts", "horror shorts"]
    # unique, 8+ words wale hashtags YouTube description ke liye
    seen, out = set(), []
    for t in base:
        if t.lower() not in seen:
            seen.add(t.lower())
            out.append(t)
    return out[:18]


def make_story(seed: int, kind: str = "long", min_words=None, max_words=None,
               genre: str = None) -> dict:
    """
    Ek nayi kahani banao.
    min_words/max_words se lambai control kar sakte hain (10+ min video ke liye).
    """
    global LONG_MIN_WORDS, LONG_MAX_WORDS
    old_min, old_max = LONG_MIN_WORDS, LONG_MAX_WORDS
    if min_words:
        LONG_MIN_WORDS = int(min_words)
    if max_words:
        LONG_MAX_WORDS = int(max_words)
    try:
        sticky, paragraphs = _build(kind, seed, genre)
    finally:
        LONG_MIN_WORDS, LONG_MAX_WORDS = old_min, old_max
    rng = random.Random(seed ^ 0x5EED)

    title = _title(kind, sticky, rng)
    if genre in GENRE.TITLES:
        pat = _pick(rng, GENRE.TITLES[genre])
        title = _SLOT_RE.sub(lambda m: str(sticky.get(m.group(1), "")), pat)
    plain = "\n\n".join(p["text"] for p in paragraphs)

    visuals = []
    for p in paragraphs:
        key = p["beat"]
        base = VISUAL_KEYWORDS.get(key, VISUAL_KEYWORDS.get("dark_hour"))
        visuals.append(base)

    first = re.split(r"(?<=[।!?])\s", paragraphs[0]["text"])[0]

    return {
        "seed": seed,
        "kind": kind,
        "title": title,
        "category": genre or "horror",
        "genre": genre or "horror",
        "slots": {k: v for k, v in sticky.items()},
        "paragraphs": paragraphs,
        "visuals": visuals,
        "plain": plain,
        "word_count": _word_count(paragraphs),
        "est_minutes": round(_word_count(paragraphs) / 118.0, 1),
        "thumb_lines": _thumb_lines(title, sticky),
        "tags": _tags(title, sticky, kind),
        "hook": first,
    }


if __name__ == "__main__":
    import argparse
    import json

    ap = argparse.ArgumentParser(description="Hindi Story Engine")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--kind", default="long", choices=["long", "short"])
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    story = make_story(args.seed, args.kind)
    if args.json:
        print(json.dumps({k: v for k, v in story.items() if k != "paragraphs"}, ensure_ascii=False, indent=2))
    else:
        print(story["title"])
        print("=" * 60)
        print(story["plain"])
        print("\n---")
        print(f"Words: {story['word_count']} | ~{story['est_minutes']} min | beats: {len(story['paragraphs'])}")
