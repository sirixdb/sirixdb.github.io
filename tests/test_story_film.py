"""The published captions of the two-dates film must be the ones in its editable source."""
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
FILM = ROOT / "video" / "sirixdb-two-dates"
spec = spec_from_file_location("story_captions", FILM / "tools" / "captions.py")
captions = module_from_spec(spec)
spec.loader.exec_module(captions)


class StoryFilmTest(unittest.TestCase):
    def setUp(self):
        self.script = json.loads((FILM / "build" / "script.json").read_text())
        self.cues = self.script["captions"] + self.script["end_card_captions"]

    def test_captions_say_exactly_what_is_spoken(self):
        spoken = " ".join(beat["text"] for beat in self.script["beats"])
        self.assertEqual(" ".join(text for _, _, text in self.cues), spoken)

    def test_captions_never_overlap(self):
        for (_, end, text), (start, _, _) in zip(self.cues, self.cues[1:]):
            self.assertLessEqual(end, start, text)

    def test_published_track_and_picture_match_the_script(self):
        published = ROOT / "assets" / "video" / "sirixdb-two-dates.en.vtt"
        self.assertEqual(published.read_text(), captions.webvtt(self.cues))
        picture = FILM / "video" / "compositions" / "cap.html"
        self.assertEqual(picture.read_text(), captions.composition(self.script["captions"]))


if __name__ == "__main__":
    unittest.main()
