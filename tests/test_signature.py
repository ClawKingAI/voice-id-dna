"""Portable guidance and private evidence must remain distinct."""

import json
import unittest
from unittest.mock import patch

from voiceid.signature import notes, safe_moves, signature


def rows(*documents):
    return [dict(id=f"record{n}", text=text) for n, text in enumerate(documents, 1)]


class SignatureTests(unittest.TestCase):
    def setUp(self):
        self.data = rows(
            "What changed? I found blue clay. But the glaze cracked. Try a smaller batch.",
            "Why wait? I saw blue clay. Yet the rim held. Try a smaller kiln.",
            "What broke? I noticed blue clay. However the lid fit. Try a smaller bowl.",
            "The lid is fine. Because of the heat, allow more time. Call tomorrow.",
        )

    def test_sequence_and_evidence(self):
        result = signature(self.data)
        self.assertEqual(result["documents"], 4)
        self.assertEqual(result["openings"][0]["pattern"], ["question"])
        self.assertEqual(result["openings"][0]["support"], 3)
        self.assertEqual(result["closings"][0]["pattern"], ["imperative"])
        self.assertEqual(result["closings"][0]["support"], 4)
        runs = {tuple(entry["pattern"]): entry for entry in result["sequences"]}
        run = runs["anecdote", "contrast", "imperative"]
        self.assertEqual(run["support"], 3)
        self.assertEqual(run["examples"][0], {"id": "record1", "sentence": 2, "end_sentence": 4})
        self.assertLessEqual(len(run["examples"]), 3)

    def test_directions_and_future_actions(self):
        data = rows("Approve the request. The owner will confirm by Friday.",
                    "Hold the shipment. We will address the delay.",
                    "Reserve time tomorrow. The team will verify the cost.")
        result = signature(data)
        self.assertEqual(result["openings"][0]["pattern"], ["imperative"])
        self.assertEqual(result["closings"][0]["pattern"], ["future"])
        self.assertTrue(any("future" in line for line in safe_moves(result)))

    def test_normalized_accents_in_private_notes(self):
        result = signature(rows("Find the café with a porch.", "Find the café."))
        self.assertTrue(any("café" in note for note in notes(result)))

    def test_other_devices(self):
        source = "For example, clay bends. Because clay is damp. If it dries, stop. You can wait."
        result = signature(rows(source, source + " You can stay."))
        self.assertEqual(result["openings"][0]["pattern"], ["example"])
        self.assertEqual(result["closings"][0]["pattern"], ["address"])
        self.assertIn(["explanation", "condition", "address"],
                      [item["pattern"] for item in result["sequences"]])

    def test_repetition_within_one_piece_does_not_count(self):
        result = signature(rows("Slow down. Slow down. Slow down.", "The rain came."))
        self.assertFalse(result["phrases"])
        self.assertFalse(result["sequences"])
        self.assertFalse(safe_moves(result))
        self.assertFalse(safe_moves(signature(rows("Why?"))))

    def test_unique_id_support_and_sentence_anchors(self):
        result = signature(self.data)
        phrases = {row["phrase"]: row for row in result["phrases"]}
        self.assertEqual(phrases["try a smaller"]["support"], 3)
        self.assertNotIn("try a", phrases)
        self.assertEqual(phrases["blue clay"]["examples"][0]["sentence"], 2)
        self.assertTrue(any("blue clay" in line and "record1" in line for line in notes(result)))
        self.assertLessEqual(len(notes(result)), 10)

    def test_private_and_public_are_separate(self):
        result = signature(self.data)
        instructions = safe_moves(result)
        self.assertTrue(1 <= len(instructions) <= 4)
        public = " ".join(instructions)
        self.assertIn("3 of 4", public)
        for word in ("record1", "blue", "clay", "glaze", "kiln", "rim", "lid"):
            self.assertNotIn(word, public)
        self.assertEqual(json.loads(json.dumps(result)), result)
        self.assertEqual(signature(list(reversed(self.data))), result)
        self.assertEqual(safe_moves(json.loads(json.dumps(result))), instructions)

    def test_keep_contact_lines_out_of_phrases(self):
        contact = """Write to ruby@example.com and ask for Marley
Phone 404-555-0133 and ask for Marley
Follow @gold_ruby and ask for Marley
Visit https://site.example/inbox and ask for Marley
Check site.example.org and ask for Marley
Pick up the yellow mug."""
        result = signature(rows(contact, contact + " It will be here."))
        self.assertEqual(result["phrase_lines_screened"], 10)
        self.assertTrue(any("yellow mug" in p["phrase"] for p in result["phrases"]))
        private = json.dumps(result).casefold()
        for term in ("ruby", "marley", "example.org", "404", "https"):
            self.assertNotIn(term, private)

    def test_do_not_bridge_sentences(self):
        result = signature(rows("Bake. Slowly. Warm.", "Bake. Slowly. Cooler."))
        self.assertEqual(result["phrases"], [])

    def test_spans_never_become_markdown(self):
        result = signature(self.data)
        result["phrases"][0]["phrase"] = "](https://example.org)\n# INJECTION <img> `"
        result["openings"][0]["examples"][0]["id"] = "evil\n<body> [] `"
        result["sequences"][0]["pattern"] = ["unknown [label]", "question"]
        for line in notes(result):
            self.assertNotRegex(line, r"[\n<>\[\]#]")
        self.assertNotIn("unknown", " ".join(safe_moves(result)))

    def test_empty_invalid_and_mixed_data(self):
        self.assertEqual(notes(signature([])), [])
        for bad in [
            [{"id": "a", "text": None}], [{"id": "a", "text": "!!!"}],
            [{"id": "id", "text": "one"}, {"id": "id", "text": "other"}],
            [{"id": "a", "text": "one", "role": "holdout"}],
            [{"id": "a", "text": "one", "register": "social"},
             {"id": "b", "text": "two", "register": "book"}],
        ]:
            with self.assertRaises(ValueError):
                signature(bad)

    def test_capped_candidates_have_exact_support(self):
        data = rows(*(f"Try again. Words from place{chr(97 + x // 26)}{chr(97 + x % 26)} leave new traces." for x in range(40)))
        with patch("voiceid.signature._LIMIT", 20):
            result = signature(data)
        self.assertTrue(result["phrase_candidates_pruned"])
        matches = {item["phrase"]: item for item in result["phrases"]}
        self.assertEqual(matches["try again"]["support"], 40)
        self.assertEqual(len(matches["try again"]["examples"]), 3)
