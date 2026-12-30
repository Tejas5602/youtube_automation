# -*- coding: utf-8 -*-
"""
Background music aur sound effects — sab ffmpeg se banaate hain, koi external
audio file nahi chahiye.

Reference horror films (jaise Horror Tales ki KARAAL series) mein teen cheezein
hoti hain jo khaali narration mein nahi hoti: ek dheemi music bed, har waqt
hawa/ambience, aur mauke par sound effects — bijli, dhadkan, cheekh, darwaza.
Ye module wahi banata hai, aur narration ke neeche aise mix karta hai ki bolne
ke waqt bed apne aap dab jaaye (ducking), warna awaaz dab jaati hai.
"""
import os
import random
import subprocess
import tempfile

SR = 44100


def ffmpeg_exe():
    try:
        from imageio_ffmpeg import get_ffmpeg_exe
        return get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


def _run(args, timeout=900):
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return False
    if r.returncode != 0:
        print("   ⚠️  ffmpeg:", (r.stderr or "").strip()[-300:])
    return r.returncode == 0


def _synth(out_path, source, chain, seconds):
    """Ek lavfi source se chhota wav banao."""
    ff = ffmpeg_exe()
    args = [ff, "-y", "-v", "error", "-f", "lavfi",
            "-i", source.replace("__D__", f"{seconds:.3f}")]
    if chain:
        args += ["-af", chain.replace("__D__", f"{seconds:.3f}")]
    args += ["-ar", str(SR), "-ac", "1", "-t", f"{seconds:.3f}",
             "-c:a", "pcm_s16le", out_path]
    return _run(args)


# ---------------------------------------------------------------- bed
def ambience(duration, out_path):
    """Dheema drone + hawa. Poori video ke neeche rehta hai."""
    ff = ffmpeg_exe()
    d = f"{duration:.3f}"
    graph = (
        f"sine=frequency=55:duration={d},tremolo=f=0.12:d=0.35,volume=0.30[a];"
        f"sine=frequency=82.4:duration={d},tremolo=f=0.10:d=0.5,volume=0.16[b];"
        f"sine=frequency=164.8:duration={d},tremolo=f=0.10:d=0.6,volume=0.05[c];"
        f"anoisesrc=color=brown:amplitude=0.32:duration={d}:r={SR},"
        f"lowpass=f=430,tremolo=f=0.10:d=0.55,volume=0.9[e];"
        f"[a][b][c][e]amix=inputs=4:normalize=0,lowpass=f=2400,volume=0.55[out]"
    )
    return _run([ff, "-y", "-v", "error", "-filter_complex",
                 f"{graph}", "-map", "[out]", "-t", d, "-ar", str(SR), "-ac", "1",
                 "-c:a", "pcm_s16le", out_path])


# ---------------------------------------------------------------- cues
CUES = {
    # naam: (source, filter chain, seconds, volume)
    "thunder": ("anoisesrc=color=brown:amplitude=0.95:duration=2.6:r=44100",
                "lowpass=f=260,afade=t=in:st=0:d=0.06,afade=t=out:st=0.7:d=1.9", 2.6, 1.0),
    "sting": ("sine=frequency=1470:duration=1.3",
              "tremolo=f=13:d=0.9,afade=t=out:st=0.15:d=1.15,vibrato=f=5:d=0.6", 1.3, 0.55),
    "thump": ("sine=frequency=46:duration=0.5",
              "afade=t=out:st=0.04:d=0.46", 0.5, 0.85),
    "creak": ("sine=frequency=230:duration=1.6",
              "vibrato=f=5.5:d=0.95,afade=t=in:st=0:d=0.1,afade=t=out:st=0.9:d=0.7", 1.6, 0.5),
    "breath": ("anoisesrc=color=pink:amplitude=0.55:duration=1.2:r=44100",
               "bandpass=f=760:width_type=h:w=700,tremolo=f=8:d=0.85,"
               "afade=t=in:st=0:d=0.25,afade=t=out:st=0.6:d=0.6", 1.2, 0.55),
    "stab": ("sine=frequency=320:duration=0.9",
             "tremolo=f=22:d=1.0,afade=t=out:st=0.05:d=0.85", 0.9, 0.45),
}


def _cue_files(tmpdir):
    made = {}
    for name, (src, chain, secs, vol) in CUES.items():
        p = os.path.join(tmpdir, f"cue_{name}.wav")
        if _synth(p, src, chain, secs):
            made[name] = (p, secs, vol)
    return made


def schedule(timeline, duration, seed=0):
    """Kahan par kaunsa effect bajega. timeline = [(start, look), ...]"""
    rnd = random.Random(seed)
    scary = {"door", "kothri", "kabristan", "pul", "mandir"}
    cues = []

    # bijli: chaar jagah, shuruaat ke baad
    for frac in (0.08, 0.33, 0.58, 0.84):
        t = duration * frac + rnd.uniform(-6, 6)
        if 1.0 < t < duration - 4:
            cues.append((max(1.0, t), "thunder", 0.9))

    # scene ke shuru mein sting — sirf dar wale look par, thoda kam
    for start, look in timeline:
        if look in scary and rnd.random() < 0.42 and start > 2:
            cues.append((start + rnd.uniform(0.0, 0.8), "sting", 0.5))
        elif look in ("gate", "path", "bazaar", "stairs") and rnd.random() < 0.18 and start > 2:
            cues.append((start, "creak", 0.4))

    # dhadkan: aakhri hisse mein, har ~2.4 s
    heart_start = duration * 0.62
    t = heart_start
    while t < duration - 3:
        cues.append((t, "thump", 0.55))
        cues.append((t + 0.28, "thump", 0.35))
        t += 2.4

    # saans / stab: kabhi kabhi
    for start, look in timeline:
        if look in scary and rnd.random() < 0.22 and start > 5:
            cues.append((start + 0.2, "breath", 0.4))
            cues.append((start + 1.1, "stab", 0.3))

    cues.sort()
    return cues[:70]


def build_bed(duration, out_path, timeline=None, seed=0):
    """Ambience + saare cues ko ek hi bed file mein milao."""
    ff = ffmpeg_exe()
    tmp = tempfile.mkdtemp(prefix="sfx_")
    amb = os.path.join(tmp, "amb.wav")
    if not ambience(duration, amb):
        return False
    files = _cue_files(tmp)
    if not files:
        os.replace(amb, out_path)
        return True

    cues = [c for c in schedule(timeline or [], duration, seed) if c[1] in files]
    if not cues:
        os.replace(amb, out_path)
        return True

    args = [ff, "-y", "-v", "error", "-i", amb]
    parts = []
    for i, (start, name, vol) in enumerate(cues):
        path, secs, base = files[name]
        args += ["-i", path]
        ms = int(max(0.0, start) * 1000)
        parts.append(f"[{i + 1}:a]adelay={ms}|{ms},volume={vol:.2f}[c{i}]")
    mix_in = "[0:a]" + "".join(f"[c{i}]" for i in range(len(cues)))
    graph = ";".join(parts) + (
        f";{mix_in}amix=inputs={len(cues) + 1}:normalize=0:duration=first,"
        f"alimiter=limit=0.92,volume=1.0[out]")
    args += ["-filter_complex", graph, "-map", "[out]",
             "-t", f"{duration:.3f}", "-ar", str(SR), "-ac", "1",
             "-c:a", "pcm_s16le", out_path]
    ok = _run(args, timeout=1800)
    print(f"   🎵 bed: {len(cues)} cues, {duration/60:.1f} min")
    return ok


def mix_with_voice(voice_path, bed_path, out_path, bed_db=-9.0):
    """
    Narration ke neeche bed. Bolte waqt bed dab jaata hai (sidechain ducking),
    chup ho to wapas upar — isi se reference videos jaisa "polished" feel aata hai.
    """
    ff = ffmpeg_exe()
    graph = (
        f"[0:a]aformat=sample_rates={SR}:channel_layouts=mono,asplit=2[v1][v2];"
        f"[1:a]aformat=sample_rates={SR}:channel_layouts=mono,volume={bed_db}dB[bed];"
        f"[bed][v1]sidechaincompress=threshold=0.035:ratio=9:attack=12:release=420[duck];"
        f"[v2][duck]amix=inputs=2:normalize=0:duration=first,"
        f"alimiter=limit=0.96,aresample={SR}[out]"
    )
    ok = _run([ff, "-y", "-v", "error", "-i", voice_path, "-i", bed_path,
               "-filter_complex", graph, "-map", "[out]",
               "-c:a", "libmp3lame", "-b:a", "192k", "-ar", str(SR), out_path],
              timeout=1800)
    return ok and os.path.exists(out_path) and os.path.getsize(out_path) > 2000


def design(story_audio, duration, out_path, timeline=None, seed=0):
    """Poora sound design: bed banao, phir voice ke saath mix karo."""
    tmp = tempfile.mkdtemp(prefix="sd_")
    bed = os.path.join(tmp, "bed.wav")
    if not build_bed(duration, bed, timeline, seed):
        return False
    return mix_with_voice(story_audio, bed, out_path)
