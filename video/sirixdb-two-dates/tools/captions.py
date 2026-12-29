#!/usr/bin/env python3
"""Write the captions from build/script.json. Free.

Usage: tools/captions.py
Writes out/sirixdb-two-dates.en.vtt, the website captions track, including the end card.
"""
import html, json, pathlib

PROJECT = pathlib.Path(__file__).resolve().parent.parent


def webvtt(captions):
    def ts(x):
        m, ms = divmod(round(x * 1000), 60000)
        return f"{m:02}:{ms // 1000:02}.{ms % 1000:03}"
    return "WEBVTT\n\n" + "\n".join(f"{ts(a)} --> {ts(b)}\n{html.escape(t, quote=False)}\n" for a, b, t in captions)


if __name__ == "__main__":
    cfg = json.loads((PROJECT / "build" / "script.json").read_text())
    (PROJECT / "out").mkdir(exist_ok=True)
    (PROJECT / "out" / "sirixdb-two-dates.en.vtt").write_text(webvtt(cfg["captions"] + cfg["end_card_captions"]))
