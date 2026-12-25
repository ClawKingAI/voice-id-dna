"""Owner feedback is local, evidence-backed, and opt-in."""

import json
import tempfile
import unittest
from pathlib import Path

from voiceid.feedback import approved_guidance, check_rules, learn


def pair(before, after, register="customer"):
    return {"register": register, "before": before, "after": after}


def approved(policy):
    return dict(policy, rules=[dict(r, approved=True) for r in policy["rules"]])


class FeedbackTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "edits.jsonl"

    def learn_rows(self, *rows):
        self.path.write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
        return learn(self.path, "customer")

    def test_learn_round_trip_manual_approval(self):
        path = Path(__file__).resolve().parents[1] / "examples" / "edits.jsonl"
        policy = json.loads(json.dumps(learn(path, "customer")))
        self.assertEqual(policy["register"], "customer")
        self.assertEqual(policy["counts"]["duplicates"], 1)
        self.assertEqual(policy["counts"]["other_register"], 1)
        self.assertEqual([r["support"] for r in policy["rules"]], [3, 2])
        self.assertEqual(policy["rules"][0]["phrase"], "We're excited to announce")
        self.assertEqual(policy["rules"][0]["replacement"], "")
        self.assertEqual(policy["rules"][1]["replacement"], "when you can")
        text = "We’re excited to announce our hours.\n  At your earliest convenience, visit."
        self.assertEqual(check_rules(policy, text, "customer"), [])
        self.assertEqual(approved_guidance(policy, "customer"), [])
        saved = approved(policy)
        hits = check_rules(saved, text, "customer")
        self.assertEqual([(h["line"], h["column"]) for h in hits], [(1, 1), (2, 3)])
        self.assertIn("Remove", hits[0]["message"])
        self.assertIn("when you can", hits[1]["message"])
        self.assertEqual(len(approved_guidance(saved, "customer")), 2)
        self.assertFalse(policy["rules"][0]["approved"])

    def test_distinct_pairs_with_provenance_and_literal_matches(self):
        item = pair("Private client A always asks ASAP. ASAP.", "Private client A always asks soon. soon.")
        single = self.learn_rows(item, item, pair("ASAP please", "soon please", "social"))
        self.assertEqual(single["rules"], [])
        policy = self.learn_rows(item, pair("Send ASAP", "send soon"), item, pair("Hello", "hello"))
        self.assertEqual(policy["counts"], {"pairs": 2, "duplicates": 1, "unchanged": 1, "other_register": 0})
        self.assertEqual(policy["rules"][0]["evidence_lines"], [1, 2])
        self.assertNotIn("Private client", json.dumps(policy))
        hits = check_rules(approved(policy), "asapish asap ASap", "customer")
        self.assertEqual([h["column"] for h in hits], [9, 14])

    def test_ignores_punctuation_insertions_and_overlong_edits(self):
        result = self.learn_rows(*[
            pair(f"{word}!", f"Hello {word}?") for word in ("Five", "Six")
        ], *[pair(f"{x} " + "testing " * 20, x) for x in ("Tea", "Clay")])
        self.assertEqual(result["rules"], [])

    def test_conflicting_approvals_rejected(self):
        policy = self.learn_rows(*[
            pair(f"Send {word} ASAP", f"Send {word} {replacement}")
            for word, replacement in (("mugs", "soon"), ("pots", "soon"),
                                      ("jugs", "today"), ("bowls", "today"))
        ])
        self.assertEqual(len(policy["rules"]), 2)
        self.assertRaises(ValueError, approved_guidance, approved(policy), "customer")

    def test_handles_malformed_input_without_echoing_it(self):
        for data in [b"[]", b'{"before":"Sensitive"', b"\xff", b"", b"{}",
                     b'{"register":"customer","register":"other","before":"A","after":"B"}',
                     b'{"register":"customer","before":3,"after":"Sensitive"}',
                     b'{"register":"customer","before":"\\ud800","after":"hello"}']:
            with self.subTest(data=data):
                self.path.write_bytes(data)
                with self.assertRaises(ValueError) as raised:
                    learn(self.path, "customer")
                self.assertNotIn("Sensitive", str(raised.exception))
        with self.assertRaises(ValueError):
            self.learn_rows(pair("x " * 2000, "Enough"))
        with self.assertRaises(ValueError):
            self.learn_rows(pair("social entry", "entry", "social"))
        self.assertRaises(ValueError, learn, self.path, "../wrong")
        self.assertRaises(ValueError, learn, self.path.parent, "customer")
        link = self.path.with_name("link")
        link.symlink_to(self.path)
        self.assertRaises(ValueError, learn, link, "customer")

    def test_limits_and_recent_token_matches(self):
        policy = self.learn_rows(pair("Please do X today", "X today"),
                                 pair("Please do Y tomorrow", "Y tomorrow"))
        text = "Ignore me.\n   please do it. Please do"
        matches = check_rules(approved(policy), text, "customer")
        self.assertEqual([hit["column"] for hit in matches], [4, 18])
        self.assertRaises(ValueError, check_rules, approved(policy), "Please do " * 10001,
                          "customer")
        self.assertRaises(ValueError, check_rules, policy, "bad\x1btext", "customer")
        self.assertRaises(ValueError, self.learn_rows, pair("bad\x1btext", "correct"))

    def test_reject_unsafe_policies_even_if_unapproved(self):
        p = self.learn_rows(pair("a ASAP", "a soon"), pair("b ASAP", "b soon"))
        rule = p["rules"][0]
        for invalid in [None, {}, dict(p, version=True), dict(p, rules=["wrong"]),
                        dict(p, register="essay"), dict(p, counts={}), *[
                            dict(p, rules=[dict(rule, **fields)])
                            for fields in ({"approved": "yes"}, {"phrase": ""}, {"phrase": []},
                                           {"support": 1}, {"evidence_lines": [1, 1]},
                                           {"replacement": "x\ny"}, {"replacement": "ASAP"})
                        ]]:
            with self.subTest(policy=invalid):
                self.assertRaises(ValueError, approved_guidance, invalid, "customer")
                self.assertRaises(ValueError, check_rules, invalid, "draft", "customer")
        self.assertRaises(ValueError, check_rules, p, None, "customer")


if __name__ == "__main__":
    unittest.main()
