import json
import unittest

from hindi_caption_tool import (
    build_captions, captions_from_segments, estimate_duration,
    split_sentences, to_json, to_srt, to_vtt, wrap_sentence,
)


class TestSplitAndWrap(unittest.TestCase):
    def test_devanagari_sentences(self):
        text = "रुको! ये बात हर घर के काम की है। क्या आपने सुना?"
        self.assertEqual(len(split_sentences(text)), 3)

    def test_roman_hindi_sentences(self):
        text = "Ruko bhai. Ye jaankari kaam ki hai! Share karo."
        self.assertEqual(len(split_sentences(text)), 3)

    def test_wrap_respects_limits(self):
        chunks = wrap_sentence(
            "aaj hum aapko ek bahut hi kaam ki baat batane wale hain",
            max_chars=32, max_words=7)
        self.assertGreater(len(chunks), 1)
        for chunk in chunks:
            self.assertLessEqual(len(chunk), 32)
            self.assertLessEqual(len(chunk.split()), 7)

    def test_long_word_never_broken(self):
        word = "अंतरराष्ट्रीयकरण"  # single long Devanagari word
        self.assertEqual(wrap_sentence(word, max_chars=8), [word])

    def test_bad_limits_rejected(self):
        with self.assertRaises(ValueError):
            wrap_sentence("hello world", max_chars=4)


class TestTiming(unittest.TestCase):
    def test_min_duration(self):
        self.assertGreaterEqual(estimate_duration("रुको"), 1.2)

    def test_longer_text_longer_duration(self):
        short = estimate_duration("ek do teen")
        long = estimate_duration("ek do teen chaar paanch chhe saat aath nau das")
        self.assertGreater(long, short)

    def test_captions_are_sequential(self):
        caps = build_captions("Pehli baat ye hai. Dusri baat ye hai. Teesri bhi suno!")
        self.assertTrue(caps)
        for prev, nxt in zip(caps, caps[1:]):
            self.assertLessEqual(prev.end, nxt.start)
            self.assertEqual(nxt.index, prev.index + 1)


class TestFormats(unittest.TestCase):
    def setUp(self):
        self.caps = build_captions("रुको! बैंक बंद है, पर UPI chalu hai.")

    def test_srt_shape(self):
        srt = to_srt(self.caps)
        self.assertIn("-->", srt)
        self.assertIn(",000 -->", srt)  # first caption starts at 0
        self.assertIn("रुको!", srt)

    def test_vtt_shape(self):
        vtt = to_vtt(self.caps)
        self.assertTrue(vtt.startswith("WEBVTT"))
        self.assertIn(".000 -->", vtt)

    def test_json_round_trip(self):
        data = json.loads(to_json(self.caps))
        self.assertEqual(data[0]["index"], 1)
        self.assertIn("text", data[0])


class TestSegments(unittest.TestCase):
    def test_rewrap_whisper_style_segments(self):
        segments = [{
            "start": 0.0, "end": 6.0,
            "text": "aaj hum baat karenge ek bahut zaroori cheez ki jo har ghar ke kaam aayegi",
        }]
        caps = captions_from_segments(segments, max_chars=32, max_words=7)
        self.assertGreater(len(caps), 1)
        self.assertEqual(caps[0].start, 0.0)
        self.assertEqual(caps[-1].end, 6.0)

    def test_empty_segments_skipped(self):
        caps = captions_from_segments(
            [{"start": 0, "end": 1, "text": "  "},
             {"start": 1, "end": 3, "text": "suno bhai"}])
        self.assertEqual(len(caps), 1)


if __name__ == "__main__":
    unittest.main()


class TestSpeakerAndTranslation(unittest.TestCase):
    def test_speaker_and_english_translation(self):
        caps = build_captions("Ladhaad: रुको! Bank band hai. || Wait! The bank is closed.")
        self.assertTrue(all(c.speaker == "Ladhaad" for c in caps))
        srt = to_srt(caps)
        self.assertIn("Ladhaad:", srt)
        self.assertIn("Wait!", srt)

    def test_no_translation_lost(self):
        caps = build_captions("Kalu: Suno bhai. || Listen brother this is very important news today.")
        joined = " ".join(c.translation or "" for c in caps)
        self.assertIn("important", joined)

    def test_punctuation_pause(self):
        self.assertGreater(estimate_duration("suno bhai ye bahut zaroori baat hai!"), estimate_duration("suno bhai ye bahut zaroori baat hai"))
