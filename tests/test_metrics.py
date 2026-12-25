"""User-visible examples and edge cases for the English measurements."""

import math
import random
import string
import unittest

from voiceid.metrics import CATALOG, measure, sentences, tokens


class MetricsTests(unittest.TestCase):
    def test_unicode_tokens(self):
        self.assertEqual(
            tokens("WE’RE still co-writing Naïma’s bio — it’s 2026. #Now 🪴"),
            ["we're", "still", "co-writing", "naïma's", "bio", "it's", "2026", "now"],
        )

    def test_sentence_boundaries_and_preserved_typography(self):
        self.assertEqual(
            sentences("Dr. Kim paid 3.50. Why?! “No way.”\nNext line\n\nKeep going…"),
            ["Dr. Kim paid 3.50.", "Why?!", "“No way.”", "Next line", "Keep going…"],
        )
        self.assertEqual(sentences("E.g. this one. A. Lee was there."), [
            "E.g. this one.", "A. Lee was there."
        ])
        self.assertEqual(sentences("... 😎 \n\n --- "), [])

    def test_rhythm_and_layout(self):
        result = measure("Go now!\nStay right there.\n\nWe can do more here.")
        self.assertAlmostEqual(result["sentence_words"], 10 / 3)
        self.assertAlmostEqual(result["sentence_spread"], math.sqrt(14 / 9))
        self.assertEqual(result["paragraph_words"], 5)
        self.assertEqual(result["single_sentence_paragraphs"], 50)
        self.assertAlmostEqual(result["tiny_lines"], 200 / 3)
        self.assertEqual(result["short_sentences"], 100)
        self.assertEqual(result["long_sentences"], 0)
        self.assertEqual(result["fragment_proxy"], 0)
        self.assertEqual(measure("Two words\nAnother pair.")["fragment_proxy"], 50)

    def test_sentence_length_thresholds(self):
        text = ". ".join(" ".join(["yes"] * n) for n in [6, 7, 24, 25])
        values = measure(text)
        self.assertEqual(values["long_sentences"], 25)
        self.assertEqual(values["short_sentences"], 25)

    def test_question_transition_and_repeated_openings(self):
        values = measure("“Are you sure?” Yes. Yes, I am. But why?")
        self.assertEqual(values["questions"], 50)
        self.assertEqual(values["opening_question"], 100)
        self.assertEqual(values["closing_question"], 100)
        self.assertAlmostEqual(values["question_then_statement"], 100 / 3)
        self.assertAlmostEqual(values["repeated_openings"], 100 / 3)
        self.assertEqual(values["connective_openings"], 25)
        self.assertEqual(measure("Why?")["question_then_statement"], 0)

    def test_pronouns_in_contractions_and_possessives(self):
        for name, expected in {
            "first_person": 10, "first_plural": 20, "second_person": 20,
            "third_person": 10, "contractions": 40,
        }.items():
            result = measure("I’m we're you’ve she’ll our your dog’s house is green.")
            self.assertEqual(result[name], expected, name)
        self.assertEqual(measure("can't won't is't James's")["contractions"], 50)

    def test_function_word_rates(self):
        values = measure("A book and a pen can sit on the shelf.")
        for key, expected in {
            "articles": 30, "conjunctions": 10, "modals": 10, "prepositions": 10,
        }.items():
            self.assertEqual(values[key], expected, key)

    def test_modal_negation_and_terminal_questions(self):
        self.assertEqual(measure("We can't, couldn't, shouldn't, wouldn't, won't.")["modals"], 500 / 6)
        self.assertEqual(measure("Ready?\nYes, I think so.\nWait...")["questions"], 100 / 3)
        self.assertEqual(measure("Can I?")["opening_question"], 100)
        self.assertEqual(measure("Can I?")["closing_question"], 100)
        self.assertEqual(measure("Which one?!”")["exclamations"], 100)

    def test_wordless_and_punctuation_only_lines(self):
        values = measure("😄\n\n🎂!")
        self.assertEqual(values["emoji_lines"], 100.0)
        self.assertEqual(values["short_sentences"], 0.0)
        self.assertEqual(values["exclamations"], 0.0)
        self.assertEqual(values["paragraph_words"], 0.0)
        self.assertEqual(measure("A. B. Carter, PhD. Good morning.")["sentence_words"], 3.0)

    def test_numeric_prefix_list_measurement(self):
        text = "1. Keep it simple.\r\n2. Say it twice.\r\n\r\nFollow through."
        self.assertEqual(measure(text)["paragraph_words"], 4.0)
        self.assertEqual(sentences(text), ["Keep it simple.", "Say it twice.", "Follow through."])

    def test_typography_and_lists(self):
        values = measure("1. Why, NOW?!\n- Wait — here (please)… 😃")
        for key in (
            "questions", "exclamations", "dash_sentences", "comma_sentences",
            "ellipsis_sentences", "parenthetical_sentences", "emoji_lines",
        ):
            self.assertEqual(values[key], 50, key)
        self.assertEqual(values["list_lines"], 100)
        self.assertEqual(values["uppercase_words"], 20)
        self.assertEqual(measure("Hi.\n🪴")["emoji_lines"], 50)
        self.assertEqual(measure("YES!!🔥")["exclamations"], 100)

    def test_sliding_vocabulary(self):
        self.assertEqual(measure("a a b b")["lexical_variety"], 50)
        self.assertEqual(measure("a " * 40)["lexical_variety"], 5)
        self.assertEqual(measure("a " * 20 + "b")["lexical_variety"], 7.5)
        self.assertEqual(measure("Marigold and chrysanthemums.")["long_words"], 200 / 3)

    def test_catalog_complete(self):
        self.assertLessEqual(len(CATALOG), 36)
        required = {"sentence_words", "paragraph_words", "short_sentences", "questions",
                    "contractions", "first_person", "second_person", "exclamations",
                    "opening_question", "closing_question"}
        self.assertTrue(required.issubset(CATALOG))
        for label, unit, floor, category, below, above in CATALOG.values():
            self.assertIn(unit, {"words", "%"})
            self.assertGreater(floor, 0)
            self.assertTrue(all([label, category, below, above]))
            self.assertNotEqual(below, above)

    def test_empty_and_noise(self):
        self.assertEqual(measure(""), dict.fromkeys(CATALOG, 0.0))
        rng = random.Random(25)
        for i in range(120):
            text = "".join(rng.choices(string.printable + "😆∑è’", k=i * 4))
            values = measure(text)
            self.assertEqual(values.keys(), CATALOG.keys())
            self.assertEqual(values, measure(text))
            for key, value in values.items():
                self.assertIsInstance(value, float)
                self.assertTrue(math.isfinite(value))
                self.assertGreaterEqual(value, 0)
                if CATALOG[key][1] == "%":
                    self.assertLessEqual(value, 100)

    def test_invalid_input(self):
        for fn in (measure, sentences, tokens):
            with self.assertRaises(TypeError):
                fn(None)
