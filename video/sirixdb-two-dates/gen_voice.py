#!/usr/bin/env python3
"""Speak lines again with Higgsfield. COSTS CREDITS, about 0.23 to 0.46 a line; asks first.

Usage: ./gen_voice.py 3        speak line 3 (edit it in build/script.json first)
       ./gen_voice.py all      speak every line
       ./gen_voice.py 3 --job ID   fetch a job that was paid already but took too long
The take goes to audio/takes/b<N>.mp3 (the old one is kept in audio/replaced/), then
tools/voice.py turns it into the clip. Model, voice and settings: "voice" in build/script.json.
"""
import json, pathlib, shutil, subprocess, sys, time, urllib.request

PROJECT = pathlib.Path(__file__).resolve().parent
cfg = json.loads((PROJECT / "build" / "script.json").read_text())
voice = cfg["voice"]


def higgsfield(*args, timeout=60):
    r = subprocess.run(["higgsfield", *args, "--json"], capture_output=True, text=True,
                       stdin=subprocess.DEVNULL, timeout=timeout)
    if r.returncode:
        raise SystemExit(f"higgsfield {' '.join(args[:2])} failed: {r.stderr or r.stdout}")
    return json.loads(r.stdout)


def request(n):
    beat = cfg["beats"][n - 1]
    line = {"text": beat.get("tts", beat["text"]), "voice_id": voice["voice_id"], "voice_type": voice["voice_type"]}
    return [voice["model"], "--stability", str(voice["stability"]), "--similarity_boost",
            str(voice["similarity_boost"]), "--dialogue", json.dumps([line])]


def fetch(n, job):
    for _ in range(40):
        state = higgsfield("generate", "get", job)
        if state["status"] == "completed":
            take = PROJECT / "audio" / "takes" / f"b{n}.mp3"
            if take.exists():
                old = PROJECT / "audio" / "replaced"
                old.mkdir(exist_ok=True)
                shutil.move(take, old / f"b{n}.{time.strftime('%Y%m%d-%H%M%S')}.mp3")
            urllib.request.urlretrieve(state["result_url"], take)
            subprocess.run([sys.executable, PROJECT / "tools" / "voice.py", str(n)], check=True)
            return
        if state["status"] in ("failed", "canceled", "cancelled", "nsfw"):
            raise SystemExit(f"line {n}: job {job} ended as {state['status']}")
        time.sleep(3)
    raise SystemExit(f"line {n} is still waiting. It is paid already; fetch it later with:\n  ./gen_voice.py {n} --job {job}")


args = sys.argv[1:]
if not args:
    raise SystemExit(__doc__)
if len(args) == 3 and args[1] == "--job":
    fetch(int(args[0]), args[2])
else:
    lines = range(1, len(cfg["beats"]) + 1) if args == ["all"] else [int(a) for a in args]
    total = 0.0
    for n in lines:
        price = float(higgsfield("generate", "cost", *request(n))["credits"])
        total += price
        print(f"line {n}: {price} credits  {cfg['beats'][n - 1]['text']}")
    if input(f"Generate for {total:.2f} credits? [y/N] ") != "y":
        raise SystemExit("nothing generated")
    for n in lines:  # one at a time: the starter plan rejects a second concurrent job
        fetch(n, higgsfield("generate", "create", *request(n))[0])
    print("Next: if a line's length changed, move its clip and the scenes in video/index.html, then ./render.sh")
