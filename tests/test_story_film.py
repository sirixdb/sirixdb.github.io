"""Published WebVTT must cover the narration within the approved 53.2-second film.

The narration script is the word-order oracle; the approved duration bounds every cue.
These checks reject missing or reordered speech, overlapping cues and out-of-film timing.
"""
import html
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
FILM = ROOT / "video" / "sirixdb-two-dates"


class StoryFilmTest(unittest.TestCase):
    def setUp(self):
        self.script = json.loads((FILM / "build" / "script.json").read_text())
        published = ROOT / "assets" / "video" / "sirixdb-two-dates.en.vtt"
        blocks = published.read_text(encoding="utf-8").strip().split("\n\n")
        self.assertEqual(blocks[0], "WEBVTT")
        self.cues = []
        for block in blocks[1:]:
            timing, text = block.split("\n", 1)
            start, end = timing.split(" --> ")
            self.cues.append((self.timestamp(start), self.timestamp(end), html.unescape(text)))
        self.assertTrue(self.cues)

    def timestamp(self, value):
        match = re.fullmatch(r"(?:(\d{2,}):)?([0-5]\d):([0-5]\d)\.(\d{3})", value)
        self.assertIsNotNone(match, value)
        hours, minutes, seconds, millis = match.groups()
        return ((int(hours or 0) * 60 + int(minutes)) * 60 + int(seconds)) * 1000 + int(millis)

    def test_published_captions_say_exactly_what_is_spoken(self):
        spoken = " ".join(beat["text"] for beat in self.script["beats"])
        self.assertEqual(" ".join(text for _, _, text in self.cues).split(), spoken.split())

    def test_published_captions_never_overlap(self):
        for (_, end, text), (start, _, _) in zip(self.cues, self.cues[1:]):
            self.assertLessEqual(end, start, text)

    def test_published_captions_stay_inside_the_film(self):
        for start, end, text in self.cues:
            self.assertGreaterEqual(start, 0, text)
            self.assertLess(start, end, text)
            self.assertLessEqual(end, 53200, text)


if __name__ == "__main__":
    unittest.main()
