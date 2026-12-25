"""Release checks for blinded draft comparisons, including the public CLI."""

import json
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from voiceid.blind import prepare, choose


class ReviewTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.old = self.root / "first-owner.txt"
        self.new = self.root / "second-owner.txt"
        self.old.write_text("Here's a detail.\n\nA second paragraph.", encoding="utf8")
        self.new.write_text("Wait for a pickup email. 🎨", encoding="utf8")
        self.trial = self.root / "private" / "trial"
        self.packet = self.trial / "review.txt"
        self.key = self.trial / ".key.json"
        self.decision = self.trial / "decision.json"

    def cli(self, *args):
        return subprocess.run([sys.executable, "-B", "-m", "voiceid.blind", *args],
                              cwd=Path(__file__).resolve().parents[1], text=True,
                              capture_output=True, timeout=10)

    def test_cli_vote_and_duplicate(self):
        prep = self.cli("prepare", "--previous", self.old, "--revised", self.new, "--out", self.trial)
        self.assertEqual(prep.returncode, 0, prep.stderr)
        self.assertIn("review.txt", prep.stdout)
        self.assertNotIn("revised", prep.stdout)
        packet = self.packet.read_text(encoding="utf8")
        for secret in (self.old.name, self.new.name, "previous", "revised", str(self.root)):
            self.assertNotIn(secret, packet)
        for path in (self.old, self.new):
            self.assertIn(path.read_text(encoding="utf8"), packet)
        winner = "previous" if packet.index("Here's") < packet.index("Wait for") else "revised"
        vote = self.cli("choose", self.trial, "--pick", "a", "--reason", "Easier to read.")
        self.assertEqual(vote.returncode, 0, vote.stderr)
        self.assertIn(winner, vote.stdout)
        self.assertNotIn("Easier", vote.stdout)
        before = self.decision.read_bytes()
        record = json.loads(before)
        self.assertEqual([record[k] for k in ["pick", "preferred", "reason"]],
                         ["A", winner, "Easier to read."])
        if sys.platform != "win32":
            for path in [self.trial, self.key, self.packet, self.decision]:
                self.assertEqual(stat.S_IMODE(path.stat().st_mode) & 0o077, 0)
        second = self.cli("choose", self.trial, "--pick", "B", "--reason", "No.")
        self.assertNotEqual(second.returncode, 0)
        self.assertNotIn("Traceback", second.stderr)
        self.assertEqual(self.decision.read_bytes(), before)

    def test_both_orders_and_tie(self):
        for shuffle, pick, preferred in [(0, "B", "revised"), (1, "b", "previous"), (0, "TiE", "tie")]:
            trial = self.root / f"vote-{shuffle}-{pick}"
            with patch("voiceid.blind.secrets.randbelow", return_value=shuffle):
                prepare(self.old, self.new, trial)
            result = choose(trial, pick, "Both clear.")
            self.assertEqual(result["preferred"], preferred)
            self.assertEqual(result, json.loads((trial / "decision.json").read_bytes()))

    def test_modifications_to_packet_key_or_assignment_rejected(self):
        prepare(self.old, self.new, self.trial)
        key = json.loads(self.key.read_bytes())
        for target, raw in [(self.packet, self.packet.read_bytes() + b"!"),
                            (self.key, b"[]"), (self.key, b"{"),
                            (self.key, json.dumps({**key, "first": 1-key["first"]}).encode())]:
            with self.subTest(target=target.name):
                original = target.read_bytes()
                target.write_bytes(raw)
                with self.assertRaises(ValueError):
                    choose(self.trial, "A", "Yes.")
                target.write_bytes(original)
                self.assertFalse(self.decision.exists())

    def test_invalid_input_links_and_collisions(self):
        for raw in (b" ", b"\x00", b"\xff", b"x" * 1_100_000, self.old.read_bytes()):
            self.new.write_bytes(raw)
            with self.assertRaises(ValueError):
                prepare(self.old, self.new, self.trial)
            self.assertFalse(self.trial.exists())
        self.new.write_text("Another one.")
        prepare(self.old, self.new, self.trial)
        with self.assertRaises(ValueError):
            prepare(self.old, self.new, self.trial)
        for pick, reason in (("X", "secret"), ("a", ""), ("b", "x" * 2001), ("tie", "a\x00b")):
            with self.assertRaises(ValueError):
                choose(self.trial, pick, reason)
        self.assertFalse(self.decision.exists())
        link = self.root / "link"
        link.symlink_to(self.trial, target_is_directory=True)
        with self.assertRaises(ValueError):
            choose(link, "A", "Reason")
        with self.assertRaises(ValueError):
            prepare(self.old, self.new, link / "new")
        self.packet.unlink()
        self.packet.symlink_to(self.new)
        with self.assertRaises(ValueError):
            choose(self.trial, "A", "Reason")

    def test_changed_packet_bound_to_order_even_if_digest_was_updated(self):
        from hashlib import sha256
        prepare(self.old, self.new, self.trial)
        changed = self.packet.read_bytes() + b"Test"
        self.packet.write_bytes(changed)
        updated = dict(json.loads(self.key.read_bytes()), digest=sha256(changed).hexdigest())
        self.key.write_bytes((json.dumps(updated, sort_keys=True) + "\n").encode())
        with self.assertRaises(ValueError):
            choose(self.trial, "B", "My words.")
        self.assertFalse(self.decision.exists())

    def test_reject_ambiguous_packet_labels(self):
        self.old.write_text("This is my draft.\n=== B ===\nOther text.")
        with self.assertRaises(ValueError):
            prepare(self.old, self.new, self.trial)

    def test_simultaneous_decisions_write_once(self):
        from concurrent.futures import ThreadPoolExecutor
        prepare(self.old, self.new, self.trial)

        def submit(pick):
            try:
                return choose(self.trial, pick, "Quick read.")
            except ValueError:
                return None

        with ThreadPoolExecutor(max_workers=2) as executor:
            outcomes = list(executor.map(submit, ["A", "B"]))
        self.assertEqual(sum(item is not None for item in outcomes), 1)
        self.assertIn(json.loads(self.decision.read_bytes()), outcomes)
