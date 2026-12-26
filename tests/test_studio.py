"""Exercise the same local workspace, review and draft paths as the studio."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from voiceid import studio, weekly


class StudioTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name) / "writer"
        self.demo = False
        self.register = "customer"

    def view(self):
        return studio.state(self.home, self.register, self.demo)

    def do(self, op, **body):
        return studio.action(self.home, self.register, self.demo, op, body, "writer")

    def pair(self, noun):
        self.do("correct", before=f"Utilize {noun}.", after=f"Use {noun}.")

    def propose(self):
        self.pair("paper")
        self.pair("cloth")
        self.do("refresh")
        return self.view()

    def vote(self, view, decision="approve", index=0):
        return self.do("review", id=view["queue"][index]["id"], decision=decision,
                       revision=view["revision"], candidate=view["candidate"])

    def test_blank_then_persistent_samples_and_private_guide(self):
        self.assertEqual(self.view()["profile"]["count"], 0)
        texts = ["Greetings from the clock tower.", "This bell rings at dawn."]
        self.do("import", samples=texts[:1])
        self.do("import", samples=texts)
        profile = self.view()["profile"]
        self.assertEqual(profile["count"], 2)
        self.assertEqual(profile["words"], 10)
        self.assertEqual(profile["samples"], texts)
        self.assertEqual(profile["strength"], "sparse")
        self.assertTrue(profile["signals"])
        self.assertIn("Writing guide", profile["guide"])
        self.assertNotIn("clock tower", profile["guide"])
        self.assertRaises(ValueError, self.do, "import", samples=texts)
        self.register = "essay"
        self.assertFalse(self.view()["profile"]["samples"])
        self.assertEqual(self.view()["contexts"][0]["count"], 2)
        self.do("import", samples=["> Exclude this quotation.\nJust me."])
        self.assertEqual(self.view()["profile"]["samples"], ["Just me."])

    def test_invalid_samples_atomic(self):
        for samples in [None, "", [], [""], ["..."], ["a", None], ["a", "b\x00"],
                        ["> not mine"], ["a" * 262145], ["a"] * 101]:
            with self.subTest(size=len(str(samples))):
                self.assertRaises(ValueError, self.do, "import", samples=samples)
        self.assertEqual(self.view()["profile"]["count"], 0)

    def test_recheck_after_another_person_approves_uses_the_new_revision(self):
        proposal = self.propose()
        text = "The kiln will open next Tuesday."
        prior = self.do("preview", text=text)
        self.vote(proposal)
        self.assertRaises(ValueError, self.do, "saveDraft", text=text,
                          checked=prior["text"], revision=prior["revision"])
        current = self.do("preview", text=text)
        self.assertEqual((current["revision"], current["approvedCount"]), (1, 1))
        saved = self.do("saveDraft", text=text, checked=current["text"], revision=current["revision"])
        self.assertEqual(saved["draft"]["revision"], 1)

    def test_demo_review_one_at_a_time_and_undo(self):
        self.demo = True
        first = self.view()
        self.assertEqual([c["count"] for c in first["contexts"]], [8, 8, 8, 8])
        self.assertEqual([r["support"] for r in first["queue"]], [3, 2])
        self.assertEqual(first["queue"][0]["evidence"], [1, 2, 3])
        self.assertEqual(first["edits"][0]["line"], 1)
        draft = "We’re excited to announce your cups are ready. Come at your earliest convenience."
        self.assertEqual(self.do("preview", text=draft), {"text": draft, "changes": [], "revision": 0, "approvedCount": 0})
        self.vote(first, "defer", 1)
        self.assertTrue(self.view()["queue"][1]["deferred"])
        self.assertEqual(self.view()["revision"], 0)
        self.vote(first)
        second = self.view()
        self.assertEqual(second["revision"], 1)
        self.assertTrue(second["canUndo"])
        self.assertTrue(second["queue"][0]["deferred"])
        self.assertEqual(self.do("preview", text=draft)["text"],
                         "Your cups are ready. Come at your earliest convenience.")
        self.assertRaises(ValueError, self.vote, first)
        self.assertRaises(ValueError, self.do, "undo", revision=0)
        self.vote(second)
        result = self.do("preview", text=draft)
        self.assertEqual(result["text"], "Your cups are ready. Come when you can.")
        self.assertEqual([change["count"] for change in result["changes"]], [1, 1])
        self.do("refresh")
        self.assertFalse(self.view()["queue"])
        self.assertEqual(len(self.view()["active"]), 2)
        self.do("undo", revision=2)
        self.assertEqual(len(self.view()["active"]), 1)
        self.do("undo", revision=3)
        self.assertFalse(self.view()["canUndo"])
        self.assertFalse(self.view()["active"])
        self.assertEqual(self.do("preview", text=draft)["text"], draft)
        self.do("reset")
        self.assertEqual(self.view()["revision"], 0)
        self.assertNotEqual(self.view()["candidate"], first["candidate"])

    def test_external_weekly_scan_and_direct_policy_compatibility(self):
        self.pair("paper")
        self.pair("cloth")
        dirty = self.view()
        self.assertTrue(dirty["dirty"])
        self.assertFalse(dirty["queue"])
        desk = studio.desk_path(self.home, self.register)
        report = weekly.run(desk, self.register)
        view = self.view()
        self.assertEqual(view["candidate"], report["candidate_id"])
        self.assertFalse(view["dirty"])
        self.vote(view)
        self.assertEqual(weekly.active(desk)["rules"][0]["replacement"], "Use")
        result = self.do("preview", text="Utilize ink. We utilize paper and reutilize cloth.")
        self.assertEqual(result["text"], "Use ink. We use paper and reutilize cloth.")
        self.assertEqual(result["changes"][0]["count"], 2)
        self.register = "social"
        self.assertFalse(self.view()["edits"])
        self.assertEqual(self.do("preview", text="Utilize ink.")["text"], "Utilize ink.")

    def test_bad_reviews_duplicates_and_pending_invalidation(self):
        first = self.propose()
        self.assertRaises(ValueError, self.vote, first, "accept")
        self.assertRaises(ValueError, self.vote, {**first, "candidate": ""})
        self.assertRaises(ValueError, self.vote, {**first, "revision": False})
        self.assertRaises(ValueError, self.vote, {**first, "queue": [{"id": "missing"}]})
        self.assertRaises(ValueError, self.pair, "paper")
        self.assertEqual(len(self.view()["edits"]), 2)
        self.pair("ink")
        self.assertFalse(self.view()["queue"])
        self.assertRaises(ValueError, self.vote, first)
        self.do("refresh")
        self.assertRaises(ValueError, self.vote, first)
        self.vote(self.view(), "reject")
        self.assertFalse(self.view()["queue"])
        self.assertFalse(self.view()["canUndo"])
        self.do("refresh")
        self.assertFalse(self.view()["active"])
        self.pair("clay")
        self.do("refresh")
        self.assertEqual(self.view()["queue"][0]["support"], 4)

    def test_conflicts_block_new_approval_and_warn_after_approval(self):
        self.propose()
        self.do("correct", before="Try a pen.", after="Utilize a pen.")
        self.do("refresh")
        pending = self.view()
        self.assertEqual(pending["queue"][0]["conflicts"], [3])
        self.assertRaises(ValueError, self.vote, pending)
        self.assertFalse(self.view()["active"])
        self.register = "social"
        self.vote(self.propose())
        self.do("correct", before="Try a pen.", after="Utilize a pen.")
        self.do("refresh")
        self.assertEqual(self.view()["active"][0]["conflicts"], [3])

    def test_invalid_operations_and_limits(self):
        for op, body in [("correct", {"before": "a", "after": "A"}),
                         ("correct", {"before": "a " * 1501, "after": "b"}),
                         ("correct", {"before": None, "after": "a"}),
                         ("preview", {"text": "a\x00"}), ("preview", {"text": None}),
                         ("preview", {"text": "   "}), ("unknown", {}), ("reset", {}),
                         ("undo", {}), ("erase", {"confirm": True})]:
            self.assertRaises(ValueError, self.do, op, **body)
        for name in ("../bad", [], "drafts", "/tmp", ""):
            self.assertRaises(ValueError, studio.state, self.home, name, False)
            self.assertRaises(ValueError, studio.desk_path, self.home, name)

    def test_private_erase_only_removes_owned_data(self):
        self.propose()
        other = self.home / "elsewhere"
        other.write_text("keep")
        self.assertRaises(ValueError, studio.state, self.home, self.register, True)
        self.assertRaises(ValueError, self.do, "erase", confirm="ERAS")
        self.assertEqual(len(self.view()["edits"]), 2)
        self.do("erase", confirm="ERASE")
        self.assertFalse(self.view()["edits"])
        self.assertEqual(other.read_text(), "keep")
        self.home = self.home.parent / "sample"
        self.demo = True
        self.assertRaises(ValueError, self.do, "erase", confirm="ERASE")

    def test_fail_closed_on_unsafe_or_unowned_folder(self):
        if os.name == "nt":
            self.skipTest("Symlink permission on Windows")
        self.home.mkdir()
        foreign = self.home / "foreign"
        foreign.mkdir()
        root = self.home / "studio"
        root.symlink_to(foreign, target_is_directory=True)
        self.assertRaises(ValueError, self.view)
        root.unlink()
        root.mkdir()
        (root / "valuable").write_text("unrelated")
        self.assertRaises(ValueError, self.do, "erase", confirm="ERASE")
        self.assertEqual((root / "valuable").read_text(), "unrelated")

    def test_portable_has_no_samples_or_other_registers(self):
        self.demo = True
        view = self.view()
        profile = view["profile"]
        self.assertEqual(sum(profile["sampleWords"]), profile["words"])
        for context in view["contexts"]:
            self.assertEqual(len(context["sampleWords"]), context["count"])
            self.assertEqual(sum(context["sampleWords"]), context["words"])
            if context["id"] == self.register:
                self.assertEqual(context["sampleWords"], profile["sampleWords"])
        portable = profile["portable"]
        self.assertEqual(list(portable["registers"]), ["customer"])
        self.assertEqual(portable["training"], 8)
        self.assertNotIn("order slip", json.dumps(portable))
        self.assertNotIn("order slip", profile["guide"])
        self.assertTrue(all(r["unit"] in {"%", "words"} for r in profile["signals"]))

    def test_preview_keeps_quotations_and_avoids_double_punctuation(self):
        self.demo = True
        self.vote(self.view())
        intro = "We're excited to announce"
        locked = f'“{intro} the firing.”\n> {intro} this.\n"{intro} that."'
        draft = f"{intro}, the firing is over.\n{locked}\n{intro} the ice is gone."
        result = self.do("preview", text=draft)
        self.assertEqual(result["text"], f"The firing is over.\n{locked}\nThe ice is gone.")
        self.assertEqual(result["changes"][0]["count"], 2)
        self.assertEqual(self.do("preview", text=locked), {"text": locked, "changes": [], "revision": 1, "approvedCount": 1})

    def test_preview_preserves_leading_quoted_apostrophes_and_contacts(self):
        self.vote(self.propose())
        locked = "‘Don’t utilize paper.’\nhttps://example.org/Utilize utilize@example.org"
        result = self.do("preview", text=f"{locked}\nUtilize ink.")
        self.assertEqual(result["text"], f"{locked}\nUse ink.")

    def test_review_does_not_trust_changed_evidence_on_disk(self):
        view = self.propose()
        path = studio.desk_path(self.home, self.register) / "edits.jsonl"
        path.write_text(path.read_text().replace("paper", "newspaper"))
        self.assertRaises(ValueError, self.vote, view)
        self.assertFalse(self.view()["active"])

    def test_corrupt_and_misplaced_files_do_not_leak(self):
        self.do("import", samples=["Some sample text."])
        desk = studio.desk_path(self.home, self.register)
        file = desk / "samples.jsonl"
        file.write_text(file.read_text().replace("customer", "essay"))
        self.assertRaises(ValueError, self.view)
        file.unlink()
        (desk / "edits.jsonl").write_text("oops")
        self.assertRaises(ValueError, self.view)
        (desk / "edits.jsonl").unlink()
        (desk / "deferred.json").write_text("oops")
        self.assertRaises(ValueError, self.view)
