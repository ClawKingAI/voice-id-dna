"""A single saved piece can be removed without deleting other work."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from voiceid import studio_profile as profiles, weekly


class RemoveSampleTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name) / "essay"
        self.first = "A red leaf fell."
        self.second = "The green branches bent in the wind."
        profiles.append(self.folder, [self.first, self.second])

    def view(self):
        return profiles.describe(profiles.read(self.folder), "essay")

    def test_remove_by_identity_rebuilds_the_evidence_and_guide(self):
        first, second = self.view()["sampleIds"]
        profiles.append(self.folder, ["Two cats watched."])
        self.assertEqual(self.view()["sampleIds"][:2], [first, second])
        profiles.remove(self.folder, first)
        view = self.view()
        self.assertEqual(view["samples"], [self.second, "Two cats watched."])
        self.assertEqual(view["sampleIds"][0], second)
        self.assertEqual(view["words"], 10)
        self.assertEqual(view["portable"]["training"], 2)
        self.assertNotIn(first, str(view["portable"]))
        self.assertNotIn(second, str(view["portable"]))
        self.assertNotIn(self.first, (self.folder / "samples.jsonl").read_text())

    def test_stale_id_cannot_remove_another_piece_or_a_reimport(self):
        first = self.view()["sampleIds"][0]
        profiles.remove(self.folder, first)
        profiles.append(self.folder, [self.first])
        current = self.view()
        for invalid in [first, 0, None, "s00001", "", [], {}]:
            with self.subTest(value=invalid):
                self.assertRaises(ValueError, profiles.remove, self.folder, invalid)
        self.assertEqual(self.view(), current)

    def test_removing_the_last_visible_sample_preserves_held_out_writing_and_edits(self):
        reserved = dict(text="Reserve this story.", register="essay", role="holdout")
        profiles.save(self.folder, [profiles.read(self.folder)[0], reserved])
        edits = self.folder / "edits.jsonl"
        edits.write_text("Saved separately.")
        profiles.remove(self.folder, self.view()["sampleIds"][0])
        self.assertEqual(self.view()["sampleIds"], [])
        self.assertIsNone(self.view()["portable"])
        self.assertEqual(self.view()["guide"], "")
        self.assertEqual(profiles.read(self.folder)[0]["text"], reserved["text"])
        self.assertEqual(edits.read_text(), "Saved separately.")

    def test_old_collections_are_readable_without_a_migration_write(self):
        path = self.folder / "samples.jsonl"
        original = weekly._encoded({"text": self.first, "register": "essay"}) + b"\n"
        path.write_bytes(original)
        sample_id = self.view()["sampleIds"][0]
        self.assertEqual(self.view()["sampleIds"], [sample_id])
        self.assertEqual(path.read_bytes(), original)
        profiles.remove(self.folder, sample_id)
        self.assertEqual(self.view()["count"], 0)

    def test_a_changed_source_needs_fresh_confirmation(self):
        stale = self.view()["sampleIds"][0]
        path = self.folder / "samples.jsonl"
        path.write_text(path.read_text().replace(self.first, "The gray clouds parted."))
        self.assertRaises(ValueError, profiles.remove, self.folder, stale)
        self.assertEqual(self.view()["samples"], ["The gray clouds parted.", self.second])

    def test_malformed_or_ignored_rows_are_never_discarded_on_removal(self):
        target = self.view()["sampleIds"][0]
        path = self.folder / "samples.jsonl"
        original = path.read_bytes() + b'{"text":""}\n'
        path.write_bytes(original)
        self.assertRaises(ValueError, profiles.remove, self.folder, target)
        self.assertEqual(path.read_bytes(), original)
