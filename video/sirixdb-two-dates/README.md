# "What was true that day?": source

This is the editable source of the 53-second story on the sirix.io landing page
(`assets/video/sirixdb-two-dates.mp4`), below the 95-second explainer. It is a
[HyperFrames](https://hyperframes.heygen.com) 0.9.42 project like the
[first film](../sirixdb-explainer/README.md): every scene is HTML and GSAP, so text, colours and
timing are plain files. The narration is ElevenLabs Eleven v4 (voice "Holden") generated through
Higgsfield, with the settings of the first film; there is no music.

## The story and its dates

The library and its rule are invented. The dates (all 2026) must fit in every scene:

| Date | What happens |
|---|---|
| 1 November | The new rule starts: 21 days. The page still says 14. |
| 2 November | The book is borrowed, after the new rule started. |
| 20 November | It comes back after 18 days. The page says 14, so there is a fine for 4 days. |
| 8 December | The page is corrected: 21 days, since 1 November. |
| 15 December | The second look on the map. |

Two colours have one meaning each, everywhere: **orange** is what was true (twenty-one), **blue** is
what you knew (fourteen). Ground, grid and light are those of the first film.

## Edit and render (free)

```bash
cd video/sirixdb-two-dates
./render.sh               # out/: the film for the website, its captions track and the poster
./render.sh --captions    # out/: the same film with the captions in the picture, for other places
```

Rendering needs Node 22+, ffmpeg, python3 and Chrome, and costs no credits. The first run builds the
voice clips from the raw takes; to open `video/` in HyperFrames Studio before that, run
`python3 tools/voice.py all` once.

- **Pictures and timing:** `video/index.html` places the scenes and voice clips;
  `video/compositions/` holds the scenes. The `M` object in each scene lists its moments in seconds.
- **Captions:** `captions` in `build/script.json`, then `python3 tools/captions.py`. It overwrites
  `video/compositions/cap.html`, so do not edit that file.
- **Pace and loudness:** `timing` and `take_pauses` in `build/script.json`, then
  `python3 tools/voice.py all`.

Publish a new cut from the repository root:

```bash
cp video/sirixdb-two-dates/out/sirixdb-two-dates{.mp4,.en.vtt,-poster.webp} assets/video/
```

## What costs money

Only speaking a line again, through the Higgsfield CLI: about 0.23 to 0.46 credits a line, 3.22 for
all nine. `./gen_voice.py 3` shows the price and asks first. It needs a logged-in `higgsfield`.

## Layout

| Path | What |
|---|---|
| `video/` | the HyperFrames project (open this in Studio) |
| `video/compositions/` | `s1` the calendar, `page` the library's page, `map` the questions and the map, `end` the end card, `cap` the captions |
| `build/script.json` | the spoken lines, voice settings, pauses and captions |
| `audio/takes/` | the raw voice takes, one per line |
| `tools/` | `voice.py` (take to clip, with the audio helpers of the first film) and `captions.py` |
| `gen_voice.py`, `render.sh` | speak lines again; render |
