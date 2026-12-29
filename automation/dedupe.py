# -*- coding: utf-8 -*-
"""
Dedupe — "duplicate video kabhi publish na ho".

Teen layer ka check:

1. **Seed ledger**   — `state/autopilot.json` mein har publish hua seed.
                       Wahi seed dobara use hi nahi hota.
2. **SimHash**       — kahani ke text ka 64-bit fingerprint. Do kahaniyon ka
                       Hamming distance <= 6 hai to wo "almost same" hai
                       (LEANN/RAG jaisa hi idea: storage kam, comparison fast).
3. **YouTube check** — channel par jo titles already hain, unke saath
                       token-overlap dekha jata hai.

Sab pass ho tabhi video banti hai. Warna naya seed try hota hai.
"""
import hashlib
import re

HAMMING_LIMIT = 6          # 6 bits se zyada diff = alag kahani
TITLE_OVERLAP_LIMIT = 0.72  # title 72% same = duplicate
MAX_TRIES = 40

DEV = re.compile(r"[\u0900-\u097F]+")


# ---------------------------------------------------------------------------
# fingerprints
# ---------------------------------------------------------------------------

def _tokens(text):
    """Chhote shabd hatao, sirf matlab wale token rakho."""
    words = re.findall(r"[\u0900-\u097F]+", text.lower())
    return [w for w in words if len(w) > 2]


def normalize(text):
    return " ".join(_tokens(text))


def text_hash(text):
    return hashlib.sha256(normalize(text).encode("utf-8")).hexdigest()[:24]


def simhash(text, bits=64):
    """Classic SimHash — similar text => similar bits."""
    tokens = _tokens(text)
    if not tokens:
        return 0
    vector = [0] * bits
    for tok in tokens:
        h = int(hashlib.md5(tok.encode("utf-8")).hexdigest(), 16)
        for i in range(bits):
            vector[i] += 1 if (h >> i) & 1 else -1
    out = 0
    for i in range(bits):
        if vector[i] > 0:
            out |= (1 << i)
    return out


def hamming(a, b):
    return bin((a or 0) ^ (b or 0)).count("1")


def _bigrams(text):
    t = normalize(text).split()
    return set(zip(t, t[1:])) if len(t) > 1 else set(t)


def jaccard(a, b):
    A, B = _bigrams(a), _bigrams(b)
    if not A or not B:
        return 0.0
    return len(A & B) / len(A | B)


def title_overlap(a, b):
    A, B = set(normalize(a).split()), set(normalize(b).split())
    if not A or not B:
        return 0.0
    return len(A & B) / min(len(A), len(B))


# ---------------------------------------------------------------------------
# public
# ---------------------------------------------------------------------------

def history(state):
    """Purani kahaniyon ke fingerprints."""
    return state.get("fingerprints", [])


def remember(state, story):
    """Nayi kahani yaad rakho (state mein chhoti entry)."""
    entry = {
        "seed": story["seed"],
        "kind": story["kind"],
        "hash": text_hash(story["plain"]),
        "simhash": simhash(story["plain"]),
        "title": story["title"],
    }
    state.setdefault("fingerprints", []).append(entry)
    state["fingerprints"] = state["fingerprints"][-400:]
    return entry


def check(story, state, youtube_titles=None):
    """
    Returns (ok: bool, reason: str)
    ok=True -> bilkul nayi kahani, publish kar sakte hain.
    """
    h = text_hash(story["plain"])
    sh = simhash(story["plain"])

    for old in history(state):
        if old.get("hash") == h:
            return False, f"exact same text (seed {old.get('seed')})"
        if hamming(sh, old.get("simhash", 0)) <= HAMMING_LIMIT:
            return False, f"almost same kahani (seed {old.get('seed')})"
        if title_overlap(story["title"], old.get("title", "")) >= TITLE_OVERLAP_LIMIT:
            return False, f"same title (seed {old.get('seed')})"

    for t in (youtube_titles or []):
        if title_overlap(story["title"], t) >= TITLE_OVERLAP_LIMIT:
            return False, f"YouTube par pehle se hai: {t[:60]}"
        if jaccard(story["plain"][:4000], t) > 0.9:
            return False, "YouTube title/description se match"

    return True, "nayi kahani"


def unique_story(make_story, kind, state, start_seed, youtube_titles=None):
    """
    Jab tak unique kahani na mile, naye seed try karo.
    Returns (story, seed_used) ya (None, None).
    """
    seed = start_seed
    for attempt in range(MAX_TRIES):
        story = make_story(seed, kind)
        ok, reason = check(story, state, youtube_titles)
        if ok:
            print(f"   ✅ unique kahani (seed {seed}, try {attempt + 1})")
            return story, seed
        print(f"   ♻️  seed {seed} skip — {reason}")
        seed += 1
    return None, None


if __name__ == "__main__":
    import sys
    sys.path.insert(0, "automation")
    from story_engine import make_story

    a = make_story(7, "short")
    b = make_story(7, "short")
    c = make_story(8, "short")

    print("same seed  ->", check(b, {"fingerprints": [{
        "seed": 7, "hash": text_hash(a["plain"]),
        "simhash": simhash(a["plain"]), "title": a["title"]}]}))
    print("diff seed  ->", check(c, {"fingerprints": [{
        "seed": 7, "hash": text_hash(a["plain"]),
        "simhash": simhash(a["plain"]), "title": a["title"]}]}))
