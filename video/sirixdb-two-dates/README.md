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
```

Rendering needs Node 22+, ffmpeg, python3 and Chrome, and costs no credits. The first run builds the
voice clips from the raw takes; to open `video/` in HyperFrames Studio before that, run
`python3 tools/voice.py all` once.

- **Pictures and timing:** `video/index.html` places the scenes and voice clips;
  `video/compositions/` holds the scenes. The `M` object in each scene lists its moments in seconds.
- **Captions:** `captions` and `end_card_captions` in `build/script.json`, then
  `python3 tools/captions.py` writes `out/sirixdb-two-dates.en.vtt` for the website player.
- **Pace and loudness:** `timing` and `take_pauses` in `build/script.json`, then
  `python3 tools/voice.py all`.

Publish a new cut from the repository root:

```bash
cp video/sirixdb-two-dates/out/sirixdb-two-dates{.mp4,.en.vtt,-poster.webp} assets/video/
```

## What costs money

Voice: Holden, Eleven v4, stability 0.35, similarity 0.75, tempo 0.9; see [the first film’s voice script](../sirixdb-explainer/gen_voice.sh) for how to make a new take. Only a new take costs credits; rendering costs none.

## Layout

| Path | What |
|---|---|
| `video/` | the HyperFrames project (open this in Studio) |
| `video/compositions/` | `s1` the calendar, `page` the library's page, `map` the questions and the map, `end` the end card |
| `build/script.json` | the spoken lines, voice settings, pauses and captions |
| `audio/takes/` | the raw voice takes, one per line |
| `tools/` | `voice.py` (take to clip, with the audio helpers of the first film) and `captions.py` |
| `render.sh` | render the film, captions track and poster |
