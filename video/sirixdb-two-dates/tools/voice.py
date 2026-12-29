#!/usr/bin/env python3
"""Turn raw voice takes into the clips the film uses. Free: local ffmpeg only.

Usage: tools/voice.py all | tools/voice.py 3 7
Reads audio/takes/b<N>.mp3 and writes video/assets/vo-<N>.wav: trimmed, pauses set, slowed and
levelled with the audio helpers and the settings of the first film (../sirixdb-explainer/tools).
"""
import json, pathlib, sys

PROJECT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT.parent / "sirixdb-explainer" / "tools"))
from common import duration, loudness, tighten  # noqa: E402

cfg = json.loads((PROJECT / "build" / "script.json").read_text())
timing = cfg["timing"]
lines = range(1, len(cfg["beats"]) + 1) if sys.argv[1:] == ["all"] else [int(a) for a in sys.argv[1:]]
if not lines:
    raise SystemExit(__doc__)
(PROJECT / "video" / "assets").mkdir(exist_ok=True)
for n in lines:
    src, dst = PROJECT / "audio" / "takes" / f"b{n}.mp3", PROJECT / "video" / "assets" / f"vo-{n}.wav"
    gain = 0.0
    for attempt in range(5):  # the peak limiter takes a little loudness back, so correct and repeat
        tighten(src, dst, cap=timing["max_pause_in_take"], tempo=timing["tempo"], gain_db=gain,
                pauses=cfg["beats"][n - 1].get("take_pauses"))
        miss = timing["voice_lufs"] - loudness(dst)
        if abs(miss) < 0.15:
            break
        gain += miss
    print(f"vo-{n}.wav: {duration(dst):.3f} s, {loudness(dst):.1f} LUFS")
