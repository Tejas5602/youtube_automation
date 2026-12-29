"""
Script Generator — yt-script skill ka Hindi version.
21 hook formulas se 5 hooks banata hai, hookscore.py se score karta hai,
phir full Hindi script with retention beats deta hai.
"""
import json
import os
import random
import subprocess
import sys

HOOKS_PATH = os.path.join(os.path.dirname(__file__), "..", ".claude", "skills", "yt-script", "hooks.json")
HOOKSCORE_PATH = os.path.join(os.path.dirname(__file__), "..", ".claude", "skills", "yt-script", "hookscore.py")

# Hindi hook templates per formula (story niche ke liye)
HINDI_HOOK_TEMPLATES = {
    "the-statistic": [
        "10 mein se 9 log ye kahani aadhi mein chhod dete hain. Tum rukoge ya nahi?",
        "100 saal purani haveli mein aaj bhi ek kamra band hai. Kyun?",
    ],
    "the-warning": [
        "Agar tum raat ko akele ye kahani sun rahe ho, to light on kar lo. Aage jo hoga...",
        "Is kahani ko akele mat padhna. Pehle ye warning sun lo.",
    ],
    "the-question": [
        "Kya tum jaante ho gaon ki chudail asal mein kaun thi?",
        "Nagin Ma ne apne bete ko bachane ke liye kya kiya tha?",
    ],
    "the-reveal": [
        "Main tumhe haveli ka woh raaz dikhata hoon jo 20 saal se kisi ne nahi khola.",
        "Is kahani ka twist tumhe shock kar dega. Suno.",
    ],
    "the-mistake": [
        "Tum ye kahani galat samajh rahe ho. Asli seekh end mein hai.",
    ],
    "the-list": [
        "3 cheezein jo chudail ko pehchanne mein madad karegi. Teesri sabse darawni hai.",
        "5 darawni kahaniya jo tumhe raat bhar jagayegi.",
    ],
    "the-clock": [
        "Agले 5 minute mein tumhe ek kahani sunata hoon jo tumhe rulayegi bhi aur darayegi bhi.",
    ],
    "the-insider": [
        "Gaon ke buzurg ye kahani kisi ko nahi sunate. Aaj main sunata hoon.",
    ],
    "the-before-after": [
        "Pehle ye gareeb ladka tha. Phir ek raat sab badal gaya.",
    ],
    "the-direct-address": [
        "Agar tum raat ko kahani sunna pasand karte ho, to ye kahani sirf tumhare liye hai.",
    ],
}

STORY_STRUCTURES = {
    "horror": [
        ("Hook (0:00-0:15)", "Darawna hook, title confirm, sawal khula chhodo"),
        ("Setup (0:15-1:00)", "Gaon/haveli ka mahaul, characters ka intro"),
        ("Tension (1:00-3:00)", "Ajeeb harkatein, dar badhta hai, har 30 sec mein naya rahasya"),
        ("Climax (3:00-4:30)", "Sabse darawna pal, chudail/bhoot saamne"),
        ("Twist (4:30-5:30)", "Kahani palat ti hai, asli raaz khulta hai"),
        ("Seekh + Close (5:30-6:00)", "Moral, ek sawal, subscribe ka ek ask"),
    ],
    "moral": [
        ("Hook (0:00-0:15)", "Emotional hook, gareeb/mushkil dikhao"),
        ("Setup (0:15-1:00)", "Character ki zindagi, mushkil"),
        ("Struggle (1:00-3:00)", "Mehnat, dhokha, ya lalach"),
        ("Turn (3:00-4:30)", "Jadu/naseeb/mehnat ka mod"),
        ("Payoff (4:30-5:30)", "Khushi, sab theek hota hai"),
        ("Seekh + Close (5:30-6:00)", "Seekh saaf bolo, comment ka sawal"),
    ],
    "mythology": [
        ("Hook (0:00-0:15)", "Devotional hook, katha ka vaada"),
        ("Setup (0:15-1:00)", "Devtaon ki duniya, samasya"),
        ("Katha (1:00-4:00)", "Kahani aage badhti hai, har beat mein seekh"),
        ("Vijay (4:00-5:30)", "Burai par acchai ki jeet"),
        ("Seekh + Close (5:30-6:00)", "Dharmik seekh, Jai Shree Ram / Har Har Mahadev"),
    ],
}


def generate_hooks(title: str, category: str = "horror") -> list:
    """5 hooks generate karo, 21 formulas se."""
    hooks = []
    templates = list(HINDI_HOOK_TEMPLATES.values())
    random.shuffle(templates)
    for t in templates[:5]:
        hooks.append(random.choice(t))
    # Title-based hook bhi add karo
    hooks[0] = f"{title} — ye kahani tumhe end tak rokegi. Suno."
    return hooks


def score_hooks(hooks: list) -> list:
    """hookscore.py se hooks score karo."""
    if not os.path.exists(HOOKSCORE_PATH):
        return [(h, 50, "Unscored") for h in hooks]
    scored = []
    for hook in hooks:
        try:
            result = subprocess.run(
                [sys.executable, HOOKSCORE_PATH, "--hook", hook],
                capture_output=True, text=True, timeout=10
            )
            output = result.stdout.strip()
            # hookscore output se score nikalo
            score = 50
            formula = "Hindi Hook"
            for line in output.split("\n"):
                if "VERDICT" in line or "score" in line.lower():
                    import re
                    m = re.search(r"(\d+)", line)
                    if m:
                        score = int(m.group(1))
                if "Formula" in line or "formula" in line.lower():
                    formula = line.split(":")[-1].strip()
            scored.append((hook, score, formula))
        except Exception:
            scored.append((hook, 50, "Hindi Hook"))
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored


def generate_script(title: str, category: str = "horror", story_text: str = "") -> dict:
    """Full script generate karo."""
    hooks = generate_hooks(title, category)
    scored = score_hooks(hooks)
    best_hook = scored[0][0]
    structure = STORY_STRUCTURES.get(category, STORY_STRUCTURES["horror"])

    script_lines = [
        f"# {title}",
        f"# Category: {category}",
        f"# Best Hook (score {scored[0][1]}): {best_hook}",
        f"# Second Hook (score {scored[1][1]}): {scored[1][0]}",
        "",
        "## NARRATION SCRIPT (Hindi)",
        "",
        f"[HOOK - 0:00-0:15] {best_hook}",
        "",
    ]

    if story_text:
        # User ki story ko beats mein todo
        paragraphs = [p.strip() for p in story_text.split("\n\n") if p.strip()]
        for i, para in enumerate(paragraphs):
            beat = structure[min(i, len(structure)-1)][0]
            script_lines.append(f"[{beat}] {para}")
            script_lines.append("")
    else:
        # Template script — pipeline mein AI se replace karo
        script_lines.extend([
            "[Setup] Ek baar ki baat hai, ek chhote se gaon mein...",
            "",
            "[Tension] Lekin us raat kuch ajeeb hua...",
            "",
            "[Climax] Aur tabhi...",
            "",
            "[Twist] Sach ye hai ki...",
            "",
            "[Seekh] Seekh ye hai ki...",
            "",
            "[Close] Kahani kaisi lagi? Comment mein batao. Agli kahani kal raat 8 baje. Subscribe karo.",
        ])

    word_count = len(" ".join(script_lines).split())
    runtime_min = round(word_count / 150, 1)  # 150 wpm

    return {
        "title": title,
        "category": category,
        "hooks": scored,
        "best_hook": best_hook,
        "script": "\n".join(script_lines),
        "word_count": word_count,
        "runtime_min": runtime_min,
        "structure": structure,
    }


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Hindi Story Script Generator")
    parser.add_argument("--title", required=True, help="Kahani ka title")
    parser.add_argument("--category", default="horror", choices=["horror", "moral", "mythology", "panchtantra"])
    parser.add_argument("--story", help="Kahani ka text (file path ya direct)")
    args = parser.parse_args()

    story_text = ""
    if args.story and os.path.exists(args.story):
        story_text = open(args.story, encoding="utf-8").read()

    result = generate_script(args.title, args.category, story_text)
    print(result["script"])
    print(f"\n---\nWords: {result['word_count']} | Runtime: ~{result['runtime_min']} min")
    print(f"Best hook score: {result['hooks'][0][1]}")
