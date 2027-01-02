# -*- coding: utf-8 -*-
"""Kya aaj (IST) ki long video publish hui?

Watchdog isse poochhta hai. output GitHub step output ke liye:
    today=2027-01-02 published=1
    ok=yes
    video=<id>

Exit code hamesha 0 — decision output se hota hai.
"""
import datetime
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(ROOT, "state", "last_run.json")


def main() -> None:
    ist = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
    today = datetime.datetime.now(ist).date().isoformat()

    runs = []
    try:
        with open(STATE, encoding="utf-8") as f:
            runs = json.load(f).get("runs", [])
    except Exception:
        runs = []

    done = [r for r in runs
            if r.get("date") == today and r.get("video_id") and r.get("kind") == "long"]

    print(f"today={today} published={len(done)}")
    print("ok=" + ("yes" if done else "no"))
    if done:
        print("video=" + done[-1]["video_id"])


if __name__ == "__main__":
    main()
