# -*- coding: utf-8 -*-
"""
Animated 3D story video — 3D clips + ek male narrator awaaz.

Har scene ke liye ek 3D look chuna jata hai (kahani ke shabdon se), clips ko scene
ki lambai tak loop kiya jata hai, phir ffmpeg se jod ke audio mux hota hai.

Clips pehle alag-alag jobs par render hote hain (parallel), yahan sirf assembly.

Usage:
  python automation/anim_video.py --build --clips out/clips --publish-now
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

LOOKS = ["gate", "courtyard", "room", "stairs", "roof", "path", "door",
         "mandir", "kabristan", "kuaan", "bazaar", "kothri", "pul",
         "gaon", "khet", "angana", "jungle"]

LOOK_KW = {
    "gate": ["दरवाज़ा", "दरवाजा", "द्वार", "गेट", "फाटक", "दरवाज़े"],
    "courtyard": ["आँगन", "आंगन", "चौक", "बरामदा", "अहाता", "अंगना", "कुआँ", "कुएँ", "कुआं"],
    "room": ["कमरा", "कमरे", "कोठी", "बिस्तर", "चारपाई", "पलंग", "दीवार", "अलमारी", "संदूक"],
    "stairs": ["सीढ़ी", "सीढ़ियाँ", "ऊपर", "मंज़िल", "छज्जा"],
    "roof": ["छत", "छतर", "ऊपर से", "आसमान"],
    "path": ["रास्ता", "रास्ते", "जंगल", "पगडंडी", "सड़क", "बाहर", "भागता"],
    "door": ["ताला", "कुंडी", "दस्तक", "हाथ", "चाबी", "दरवाज़े के"],
    "mandir": ["मंदिर", "मन्दिर", "देवी", "देवता", "मूर्ति", "घंटी", "आरती", "पूजा", "माता", "मंदिर में"],
    "kabristan": ["कब्र", "क़ब्र", "कब्रिस्तान", "मुर्दा", "लाश", "दफ़न", "दफन", "श्मशान", "मरघट", "मिट्टी"],
    "kuaan": ["कुआँ", "कुएँ", "कुआं", "कुएं", "बाल्टी", "रस्सी", "गहरा"],
    "bazaar": ["बाज़ार", "बाजार", "दुकान", "गली", "बत्ती", "दुकानें", "बाज़ार में"],
    "jungle": ["जंगल", "जंगलों", "पेड़", "पेड़ों", "झाड़ी", "घने", "बरगद", "नीम", "बांस", "घास"],
    "gaon": ["गाँव", "गांव", "गाँव वाले", "चौपाल", "गली", "सुबह", "दोपहर", "धूप", "सूरज", "मेला"],
    "khet": ["खेत", "खेतों", "फसल", "गेहूँ", "गेहूं", "किसान", "बैल", "हल", "मेड़"],
    "angana": ["आँगन", "आंगन", "अंगना", "चारपाई", "चक्की", "बरामदा", "बरामदे"],
    "kothri": ["तहखाना", "कोठरी", "पीपे", "ज़ंजीर", "जंजीर", "खून", "सीलन", "कालकोठरी"],
    "pul": ["पुल", "नदी", "नदिया", "पानी", "धारा", "बाढ़", "बरसात", "किनारे"],
}


def pick_look(text, used, last=None):
    """Shabdon se sabse fit look. Lagataar wahi look dobara nahi aana chahiye."""
    best, best_score = None, -1e9
    for look in LOOKS:
        score = sum(text.count(k) for k in LOOK_KW[look]) * 2
        score -= used.get(look, 0)                  # kam istemaal wale ko badhava
        if look == last:
            score -= 6                              # turant repeat mat karo
        if score > best_score:
            best, best_score = look, score
    return best or "gate"


def plan_scenes(story, n_scenes):
    """
    Kahani ko n scene mein baanto, har scene ko ek look do.

    Paragraph-level grouping se sirf 19 scene bante the (19 paragraph), isliye
    scene 50-60 second lambe ho jaate the aur video "still" lagti thi. Ab vaakya
    (sentence) level par grouping hoti hai, to 15 second ke chhote shots bante
    hain — film ki tarah cuts.
    """
    import re as _re

    paras = story.get("paragraphs") or [{"text": story["plain"]}]
    sentences = []
    for p in paras:
        for piece in _re.split(r"(?<=[।!?])\s+", p["text"]):
            piece = piece.strip()
            if not piece:
                continue
            # lamba vaakya do-teen shot mein tod do, warna ek hi shot 20 s chalta hai
            if len(piece) > 95:
                parts = _re.split(r"(?<=[,;])\s+", piece)
                buf = ""
                for part in parts:
                    if buf and len(buf) + len(part) > 95:
                        sentences.append(buf.strip())
                        buf = part
                    else:
                        buf = (buf + " " + part).strip()
                if buf:
                    sentences.append(buf.strip())
            else:
                sentences.append(piece)

    total_chars = sum(len(x) for x in sentences) or 1
    target = total_chars / max(1, n_scenes)

    groups, cur, cur_len = [], [], 0
    for sent in sentences:
        cur.append(sent)
        cur_len += len(sent)
        if cur_len >= target and len(groups) < n_scenes - 1:
            groups.append(cur)
            cur, cur_len = [], 0
    if cur:
        groups.append(cur)

    used, scenes, last = {}, [], None
    for g in groups:
        text = " ".join(g)
        look = pick_look(text, used, last)
        used[look] = used.get(look, 0) + 1
        last = look
        scenes.append({"look": look, "chars": len(text)})
    return scenes


def ffmpeg_exe():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


def run(cmd, timeout=3600):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0:
        print(f"   ⚠️  ffmpeg: {r.stderr[-400:]}")
    return r.returncode == 0


def find_clip(clips_dir, look):
    direct = os.path.join(clips_dir, f"{look}.mp4")
    if os.path.exists(direct):
        return direct
    for root, _, files in os.walk(clips_dir):
        if f"{look}.mp4" in files:
            return os.path.join(root, f"{look}.mp4")
    return ""


def assemble(clips_dir, scenes, durations, audio_path, out_path, fps=24, size=(1280, 720)):
    """Har scene ka segment banao, phir jodo, phir audio mux."""
    ff = ffmpeg_exe()
    W, H = size
    tmp = tempfile.mkdtemp(prefix="asm_")
    segs = []

    for i, (sc, dur) in enumerate(zip(scenes, durations)):
        clip = find_clip(clips_dir, sc["look"])
        if not clip or not os.path.exists(clip):
            print(f"   ❌ clip missing: {clip}")
            return False
        seg = os.path.join(tmp, f"seg_{i:03d}.mp4")
        # clip ko loop karo, scene ki lambai tak; shuruaat alag offset se taaki repeat na lage
        offset = round((i * 2.35) % 6.2, 2)
        # Coverage: har teesra shot close, beech wala medium. Reference film bhi
        # ek hi drishya ko teen size mein kaatti hai. Crop asli resolution par hota
        # hai (clips 1440p), isliye close-up bhi sharp rehta hai.
        zoom = (1.0, 1.45, 1.25)[i % 3]
        if zoom <= 1.001:
            vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1"
        else:
            # chehra ab frame ke beech hota hai, isliye crop bhi beech se
            vf = (f"crop=iw/{zoom}:ih/{zoom}:(iw-iw/{zoom})/2:(ih-ih/{zoom})*0.44,"
                  f"scale={W}:{H}:flags=lanczos,setsar=1")
        vf += (f",fade=t=in:st=0:d=0.28"
               f",fade=t=out:st={max(0, dur - 0.28):.3f}:d=0.28")
        ok = run([ff, "-y", "-v", "error",
                  "-ss", str(offset), "-stream_loop", "-1", "-i", clip,
                  "-t", f"{dur:.3f}", "-r", str(fps),
                  "-vf", vf,
                  "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                  "-maxrate", "9M", "-bufsize", "18M", "-profile:v", "high", "-tune", "film",
                  "-pix_fmt", "yuv420p", "-g", "48", seg])
        if not ok:
            return False
        segs.append(seg)
        print(f"   🎞️  scene {i+1}/{len(scenes)} {sc['look']:9s} {dur:5.1f}s", flush=True)

    lst = os.path.join(tmp, "list.txt")
    with open(lst, "w", encoding="utf-8") as f:
        for s in segs:
            f.write("file '%s'\n" % s)

    silent = os.path.join(tmp, "silent.mp4")
    if not run([ff, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst,
                "-c", "copy", silent]):
        if not run([ff, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                    "-maxrate", "9M", "-bufsize", "18M", silent]):
            return False

    ok = run([ff, "-y", "-v", "error", "-i", silent, "-i", audio_path,
              "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
              "-shortest", "-movflags", "+faststart", out_path], timeout=1800)
    return ok and os.path.exists(out_path)


def build(clips_dir, out_dir, seed=100, publish_now=False, dry_run=False):
    import autopilot as AP
    from story_engine import make_story
    import genre as GENRE
    from voice_cast import cast_story
    from dedupe import unique_story, remember as remember_story

    out_dir = os.path.abspath(out_dir)
    clips_dir = os.path.abspath(clips_dir)
    os.makedirs(out_dir, exist_ok=True)
    state = AP.load_state()
    kind = "long"

    print("📖 kahani...")
    gnr = GENRE.today_genre()
    print(f"   🎭 genre: {gnr}")
    story, seed = unique_story(lambda s, k: make_story(s, k, genre=gnr), kind, state, seed, None)
    cast = cast_story(story, "male")
    story, result, cast = AP.fit_drama(kind, story, out_dir, cast)
    dur = result["duration"]
    print(f"   ✅ audio {dur/60:.1f} min")

    # scene plan
    target_scene = 8.0                       # ~8 s per shot — reference films jitne cuts
    n_scenes = max(8, min(96, round(dur / target_scene)))
    scenes = plan_scenes(story, n_scenes)
    total_chars = sum(s["chars"] for s in scenes) or 1
    durations = [max(6.0, s["chars"] / total_chars * dur) for s in scenes]
    # rounding se farq na aaye
    scale = dur / sum(durations)
    durations = [d * scale for d in durations]
    print(f"   🎬 {len(scenes)} scenes, looks: " +
          ", ".join(f"{s['look']}({d:.0f}s)" for s, d in zip(scenes, durations)))

    # ---- music + sound effects narration ke neeche
    audio_for_video = result["path"]
    try:
        import sound_design as SD
        timeline, _t = [], 0.0
        for sc, d in zip(scenes, durations):
            timeline.append((_t, sc["look"]))
            _t += d
        mixed = os.path.join(out_dir, "mixed_audio.mp3")
        if SD.design(result["path"], dur, mixed, timeline, seed):
            audio_for_video = mixed
            print("   🎵 music + sound effects mix ho gaye")
        else:
            print("   ⚠️  sound design skip — sirf narration")
    except Exception as e:
        print(f"   ⚠️  sound design fail: {str(e)[:140]}")

    video = os.path.join(out_dir, "animated_long.mp4")
    if not assemble(clips_dir, scenes, durations, audio_for_video, video):
        raise SystemExit("assembly fail")

    try:
        from tts_engine import probe_duration as _pd
        vdur = _pd(video) or dur
    except Exception:
        vdur = dur
    mb = os.path.getsize(video) / 1e6
    print(f"   ✅ video {video} ({vdur/60:.1f} min, {mb:.1f} MB)")

    # 45 sec preview — poora file bhaari hota hai, isliye alag
    preview = os.path.join(out_dir, "preview.mp4")
    try:
        ff = ffmpeg_exe()
        run([ff, "-y", "-v", "error", "-ss", "6", "-i", video, "-t", "80",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "27",
             "-vf", "scale=1280:720", "-c:a", "aac", "-b:a", "112k", preview])
        print(f"   🎧 preview: {preview}")
    except Exception as e:
        print("preview skip:", e)

    title = AP.build_title(story, kind)
    spans = []
    t = 0.0
    for d in durations:
        spans.append((t, t + d))
        t += d
    desc = AP.build_description(story, kind, spans)
    tags = story["tags"]

    if os.environ.get("SKIP_UPLOAD") == "1":
        dry_run = True
        print("   ⏭️  upload skip (SKIP_UPLOAD=1)")

    video_id = ""
    if not dry_run:
        from youtube_uploader import upload_video
        try:
            video_id = upload_video(video, title, desc, tags,
                                    privacy="public" if publish_now else "private",
                                    schedule="", made_for_kids=False)
            print(f"   📤 video_id={video_id}")
        except Exception as e:
            msg = str(e)[:300]
            print(f"   ❌ upload fail: {msg}")
            if "uploadLimitExceeded" in msg:
                print("   ⏳ YouTube ki daily upload limit — kal automatic retry hoga")
            with open(os.path.join(ROOT, "state", "upload_error.txt"), "w",
                      encoding="utf-8") as f:
                f.write(msg)

    from datetime import date as _date
    entry = {
        "date": _date.today().isoformat(),
        "kind": kind, "title": title, "video_id": video_id,
        "duration": vdur, "seed": seed,
        "images": {"engine": "3d", "clips": len(scenes)},
        "voices": {"narrator": cast.get("narrator", {}).get("voice", "")},
        "tts_engine": result.get("engine", ""),
        "publish_now": publish_now,
    }
    if video_id:
        state["log"].append(entry)
        remember_story(state, story)
        AP.save_state(state)
        try:
            AP._write_last_run(entry)
        except Exception as e:
            print("last_run skip:", e)
    print(json.dumps(entry, indent=2, ensure_ascii=False))
    return entry


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--clips", default="out/clips")
    ap.add_argument("--out", default="out")
    ap.add_argument("--seed", type=int, default=100)
    ap.add_argument("--publish-now", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if a.build:
        build(a.clips, a.out, a.seed, a.publish_now, a.dry_run)
