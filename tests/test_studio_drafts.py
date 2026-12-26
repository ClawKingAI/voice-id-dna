"""Local handoff from one reviewer to another in one audience."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

from voiceid import studio, studio_drafts as drafts, studio_learning


class DraftTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.desk = studio.desk_path(self.home, "customer")
        self.body = dict(text="Bring clay.", checked="Bring clay.", revision=0)

    def test_preview_is_transient_save_is_explicit_and_scoped(self):
        self.assertEqual(studio_learning.preview(self.desk, self.body["text"])["text"], "Bring clay.")
        self.assertEqual(drafts.read(self.desk), [])
        saved = drafts.save(self.desk, {**self.body, "edited": "Bring red clay.", "byOwner": True},
                            "reviewer")["draft"]
        self.assertEqual(saved["original"], "Bring clay.")
        self.assertEqual(saved["checked"], "Bring clay.")
        self.assertEqual(saved["edited"], "Bring red clay.")
        self.assertFalse(saved["byOwner"])
        self.assertEqual(drafts.read(self.desk), [saved])
        self.assertEqual(drafts.read(self.desk.parent / "essay"), [])
        self.assertEqual(drafts.read(self.home / "other" / "customer"), [])
        self.assertEqual(studio_learning.read(self.desk)["edits"], [])
        if os.name == "posix":
            self.assertFalse((self.desk / "drafts.json").stat().st_mode & 0o077)

    def test_two_versions_newest_first_then_targeted_removal(self):
        first = drafts.save(self.desk, self.body, "owner")["draft"]
        self.assertTrue(first["byOwner"])
        self.assertIsNone(first["edited"])
        with self.assertRaisesRegex(ValueError, "already"):
            drafts.save(self.desk, {**self.body, "edited": first["checked"]}, "owner")
        second = drafts.save(self.desk, {**self.body, "edited": "Find clay."}, "reviewer")["draft"]
        self.assertNotEqual(first["id"], second["id"])
        self.assertEqual(drafts.read(self.desk), [second, first])
        drafts.remove(self.desk, first["id"])
        for invalid in [None, True, "../file", first["id"], []]:
            self.assertRaises(ValueError, drafts.remove, self.desk, invalid)
        self.assertEqual(drafts.read(self.desk), [second])
        drafts.remove(self.desk, second["id"])
        self.assertFalse(drafts.read(self.desk))

    def test_recompute_from_preferences_reject_stale_but_keep_historical_versions(self):
        state = studio.state(self.home, "customer", True)
        change = next(item for item in state["queue"] if item["new"])
        before = "Begin at your earliest convenience."
        original = dict(text=before, checked=before, revision=0)
        saved = drafts.save(self.desk, original, "owner")["draft"]
        studio_learning.review(self.desk, dict(id=change["id"], decision="approve",
                                               revision=state["revision"], candidate=state["candidate"]))
        new = studio_learning.preview(self.desk, before)["text"]
        self.assertNotEqual(new, before)
        for stale in [original, {**original, "revision": 1}, {**original, "checked": new}]:
            self.assertRaisesRegex(ValueError, "again", drafts.save, self.desk, stale, "reviewer")
        actual = drafts.save(self.desk, {**original, "revision": 1, "checked": new}, "owner")["draft"]
        self.assertEqual(actual["checked"], new)
        self.assertEqual(drafts.read(self.desk), [actual, saved])

    def test_invalid_and_full_leave_saved_drafts_intact(self):
        first = drafts.save(self.desk, self.body, "owner")["draft"]
        for invalid in [{"checked": "Invented"}, {"revision": False}, {"edited": ["bad"]},
                        {"text": " "}, {"edited": "a\x00"}, {"edited": "x" * 262145}]:
            self.assertRaises(ValueError, drafts.save, self.desk, {**self.body, **invalid}, "owner")
        with mock.patch.object(drafts, "MAX_DRAFTS", 1):
            self.assertRaisesRegex(ValueError, "full", drafts.save, self.desk,
                                   {**self.body, "edited": "More clay."}, "owner")
        with mock.patch.object(drafts, "MAX_BYTES", 300):
            self.assertRaises(ValueError, drafts.save, self.desk,
                              {**self.body, "edited": "a" * 300}, "owner")
        self.assertEqual(drafts.read(self.desk), [first])

    def test_refuse_linked_or_damaged_store(self):
        self.desk.mkdir(parents=True)
        path = self.desk / "drafts.json"
        for corrupt in [b"{", b"{}", b"[{}]", b"[1]"]:
            path.write_bytes(corrupt)
            self.assertRaises(ValueError, drafts.read, self.desk)
            self.assertRaises(ValueError, drafts.save, self.desk, self.body, "owner")
            self.assertEqual(path.read_bytes(), corrupt)
        path.unlink()
        target = self.home / "target"
        target.write_bytes(b"[]")
        path.symlink_to(target)
        self.assertRaises(ValueError, drafts.read, self.desk)
        self.assertRaises(ValueError, drafts.save, self.desk, self.body, "owner")
        self.assertRaises(ValueError, drafts.remove, self.desk, "invalid")
        self.assertEqual(target.read_bytes(), b"[]")
