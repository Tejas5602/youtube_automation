# -*- coding: utf-8 -*-
"""
Image source probe — GitHub Actions ke network se poochta hai:
"kaun sa free image endpoint asli mein kaam karta hai, aur kitni der leta hai?"

Ye khud koi video nahi banata. Sirf naapta hai:
  • Pollinations ke kaun se URL/params chalte hain
  • fail hone par asli reason kya hai (429 rate-limit / 500 / timeout)
  • kitne parallel requests allowed hain
  • backup source (Openverse, Wikimedia) chalte hain ya nahi

Result: state/image_probe.json  (workflow commit karta hai)
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "state", "image_probe.json")

PROMPT = "haunted Indian haveli at night, moonlit, cinematic"
STYLE = "cinematic still, Indian village horror story, deep shadows, volumetric fog, film grain"
UA = {"User-Agent": "kahani-bot/1.0 (+https://github.com/Tejas5602/youtube_automation)",
      "Accept": "image/*,application/json"}


def fetch(url, timeout=120):
    t0 = time.time()
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = r.read()
            ctype = r.headers.get("Content-Type", "")
            status = getattr(r, "status", 200)
        return {
            "ok": len(data) > 15000 and ctype.startswith("image"),
            "status": status,
            "bytes": len(data),
            "content_type": ctype,
            "ms": int((time.time() - t0) * 1000),
        }
    except urllib.error.HTTPError as e:
        return {"ok": False, "status": e.code, "error": f"HTTP {e.code}",
                "body": (e.read()[:200].decode("utf-8", "ignore") if hasattr(e, "read") else ""),
                "ms": int((time.time() - t0) * 1000)}
    except Exception as e:
        return {"ok": False, "error": f"{type(e).__name__}: {str(e)[:100]}",
                "ms": int((time.time() - t0) * 1000)}


def run_candidate(name, url_template, tries=3, gap=6, w=1280, h=720):
    results = []
    for i in range(tries):
        url = url_template.format(q=urllib.parse.quote(PROMPT), s=100 + i, w=w, h=h,
                                  qs=urllib.parse.quote(PROMPT + ", " + STYLE))
        r = fetch(url)
        results.append(r)
        print(f"  [{name}] try {i+1}: ok={r['ok']} "
              f"status={r.get('status')} {r.get('error', '')} {r['ms']}ms")
        if not r["ok"] and i < tries - 1:
            time.sleep(gap)
    ok = sum(1 for r in results if r["ok"])
    return {"name": name, "ok": f"{ok}/{tries}", "results": results}


def probe_models():
    r = fetch("https://image.pollinations.ai/models", timeout=30)
    return r


def probe_openverse():
    url = "https://api.openverse.org/v1/images/?q=haunted%20house&page_size=3"
    return fetch(url, timeout=30)


def probe_wikimedia():
    url = ("https://commons.wikimedia.org/w/api.php?action=query&generator=search"
           "&gsrsearch=haunted%20house&gsrnamespace=6&gsrlimit=3"
           "&prop=imageinfo&iiprop=url&iiurlwidth=1280&format=json")
    return fetch(url, timeout=30)


def concurrency_test(n=4):
    urls = [f"https://image.pollinations.ai/prompt/{urllib.parse.quote(PROMPT)}"
            f"?width=768&height=432&seed={900+i}&nologo=true&model=sana" for i in range(n)]
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=n) as pool:
        res = list(pool.map(fetch, urls))
    return {"parallel": n, "ok": sum(1 for r in res if r["ok"]),
            "seconds": int(time.time() - t0), "results": res}


def main():
    report = {"when": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "candidates": []}

    print("=== models ===")
    report["models"] = probe_models()
    print(report["models"])

    candidates = [
        ("pollinations_sana_nologo",
         "https://image.pollinations.ai/prompt/{q}?width={w}&height={h}&seed={s}&nologo=true&model=sana"),
        ("pollinations_sana_plain",
         "https://image.pollinations.ai/prompt/{q}?width={w}&height={h}&seed={s}&model=sana"),
        ("pollinations_sana_style",
         "https://image.pollinations.ai/prompt/{qs}?width={w}&height={h}&seed={s}&nologo=true&model=sana"),
        ("pollinations_short_p",
         "https://pollinations.ai/p/{q}?width={w}&height={h}&seed={s}&model=sana"),
    ]

    for name, tpl in candidates:
        print(f"=== {name} ===")
        report["candidates"].append(run_candidate(name, tpl, tries=2, gap=5, w=768, h=432))

    print("=== concurrency ===")
    report["concurrency"] = concurrency_test(4)
    print({k: v for k, v in report["concurrency"].items() if k != "results"})

    print("=== backups ===")
    report["openverse"] = probe_openverse()
    report["wikimedia"] = probe_wikimedia()
    print("openverse:", report["openverse"].get("status"), report["openverse"].get("error"))
    print("wikimedia:", report["wikimedia"].get("status"), report["wikimedia"].get("error"))

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(f"\nreport -> {OUT}")

    best = [(c["name"], c["ok"]) for c in report["candidates"]]
    print("SUMMARY:", best, "| parallel:", report["concurrency"]["ok"],
          "/", report["concurrency"]["parallel"])


if __name__ == "__main__":
    main()
