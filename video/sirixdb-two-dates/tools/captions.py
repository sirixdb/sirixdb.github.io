#!/usr/bin/env python3
"""Write the captions from build/script.json. Free.

Usage: tools/captions.py
Writes video/compositions/cap.html (captions in the picture) and out/sirixdb-two-dates.en.vtt
(the captions track of the website, which also has the words spoken over the end card).
"""
import html, json, pathlib

PROJECT = pathlib.Path(__file__).resolve().parent.parent


def composition(captions):
    rows = "".join(
        f'    <div class="clip cap" id="cap-{i}" data-start="{a}" data-duration="{b - a:.2f}" data-track-index="0"><span>{html.escape(t)}</span></div>\n'
        for i, (a, b, t) in enumerate(captions, 1))
    return f"""<template>
  <style>
#root {{ position: absolute; inset: 0; font-family: 'Inter', sans-serif; }}
.cap {{ position: absolute; left: 100px; right: 100px; top: 922px; height: 100px; text-align: center; font-size: 72px; line-height: 100px; font-weight: 700; letter-spacing: -.025em; color: #ecebe8; white-space: nowrap; }}
</style>
  <div id="root" data-composition-id="cap" data-width="1920" data-height="1080">
{rows}  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    document.querySelectorAll(".cap").forEach((c) => {{
      const s = Number(c.dataset.start);
      tl.fromTo("#" + c.id + " span", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.12, ease: "none" }}, s);
    }});
    window.__timelines["cap"] = tl;
  </script>
</template>
"""


def webvtt(captions):
    def ts(x):
        m, ms = divmod(round(x * 1000), 60000)
        return f"{m:02}:{ms // 1000:02}.{ms % 1000:03}"
    return "WEBVTT\n\n" + "\n".join(f"{ts(a)} --> {ts(b)}\n{html.escape(t, quote=False)}\n" for a, b, t in captions)


if __name__ == "__main__":
    cfg = json.loads((PROJECT / "build" / "script.json").read_text())
    (PROJECT / "video" / "compositions" / "cap.html").write_text(composition(cfg["captions"]))
    (PROJECT / "out").mkdir(exist_ok=True)
    (PROJECT / "out" / "sirixdb-two-dates.en.vtt").write_text(webvtt(cfg["captions"] + cfg["end_card_captions"]))
