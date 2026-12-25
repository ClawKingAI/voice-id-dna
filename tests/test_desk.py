"""A private editorial session driven by real text and decisions."""
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from voiceid import desk, weekly
from voiceid.feedback import check_rules


class DeskTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name) / "local"

    def session(self, *keys):
        out = io.StringIO()
        with patch("sys.stdin", io.StringIO("\n".join(keys) + "\n")), redirect_stdout(out):
            desk.open_desk(self.home, "customer")
        return out.getvalue()

    def proposals(self):
        for noun in ("clay", "glaze"):
            weekly.correct(self.home, "customer", f"Kindly send {noun}.", f"Please send {noun}.")

    def test_real_pipe_approve_view_and_undo(self):
        steps = ["1", "p", "Kindly send clay.", "Please send clay.", "save",
                 "1", "p", "Kindly send glaze.", "Please send glaze.", "save",
                 "2", "a", "apply", "3", "q"]
        command = [sys.executable, "-m", "voiceid", "desk", str(self.home),
                   "--register", "customer"]
        result = subprocess.run(command, input="\n".join(steps) + "\n", capture_output=True,
                                text=True, cwd=Path(__file__).resolve().parents[1], timeout=10,
                                check=True)
        self.assertIn('Prefer "Please" to "Kindly"', result.stdout)
        self.assertNotIn("\x1b", result.stdout)
        self.assertIn("Choose\n", result.stdout)
        active = weekly.active(self.home)
        self.assertEqual(len(check_rules(active, "Kindly send tea.", "customer")), 1)
        self.session("4", "", "q")
        self.assertEqual(weekly.active(self.home), active)
        self.session("4", "undo", "q")
        self.assertEqual(weekly.active(self.home)["rules"], [])

    def test_blank_wrong_defer_or_eof_never_approves(self):
        self.proposals()
        for keys in [("2", ""), ("2", "d"), ("2", "unexpected"), ("2", "a"),
                     ("2", "a", "yes"), ("2", "a", "")]:
            with self.subTest(keys=keys):
                self.session(*keys)
                self.assertEqual(weekly.active(self.home)["rules"], [])
                self.assertEqual(len(weekly.run(self.home, "customer")["rules"]), 1)

    def test_rejection_and_no_pending(self):
        self.proposals()
        out = self.session("2", "r", "apply", "2", "3", "4", "undo", "q")
        self.assertIn("No new suggestions", out)
        self.assertIn("No active preferences", out)
        self.assertIn("No earlier approval", out)
        self.assertEqual(weekly.active(self.home)["rules"], [])
        self.assertEqual(weekly.run(self.home, "customer")["rules"], [])

    def test_abort_pair_and_malformed_input(self):
        self.session("bad", "1", "other", "1", "p", "before", "after", "no",
                     "1", "p", "before", "before", "save", "1", "p", "new")
        self.assertFalse((self.home / "edits.jsonl").exists())
        out = self.session("1", "p", "red\x1b[2J", "blue", "save", "q")
        self.assertNotIn("\x1b", out)
        self.assertFalse((self.home / "edits.jsonl").exists())

    def test_file_preview_and_errors(self):
        first = self.home.parent / "before.txt"
        second = self.home.parent / "after.txt"
        first.write_text("Before\n" + "clay " * 150, encoding="utf-8")
        second.write_text("After\nnew text", encoding="utf-8")
        link = self.home.parent / "link"
        link.symlink_to(first)
        self.session("1", "f", str(first), str(second), "save", "q")
        stored = (self.home / "edits.jsonl").read_text(encoding="utf-8")
        self.assertEqual(json.loads(stored)["before"], first.read_text(encoding="utf-8"))
        self.session("1", "f", str(link), str(second), "save", "q")
        self.assertEqual((self.home / "edits.jsonl").read_text(encoding="utf-8"), stored)
        second.write_bytes(b"\xff")
        self.session("1", "f", str(first), str(second), "save", "q")
        self.assertEqual((self.home / "edits.jsonl").read_text(encoding="utf-8"), stored)

    def test_bad_file_paths_and_limits(self):
        bad = self.home.parent / "oversize"
        bad.write_bytes(b"x" * (256 * 1024 + 1))
        self.assertIn("256 KiB", self.session("1", "f", str(bad), "q"))
        self.session("1", "f", "~unknown_user_who_does_not_exist/test", "q")
        self.assertFalse((self.home / "edits.jsonl").exists())

    def test_conflicting_and_active_alerts(self):
        self.proposals()
        weekly.correct(self.home, "customer", "Send mugs.", "Kindly send mugs.")
        out = self.session("2", "a", "apply", "q")
        self.assertIn("conflict", out.lower())
        self.assertEqual(weekly.active(self.home)["rules"], [])
        self.session("2", "r", "apply", "q")
        self.assertEqual(weekly.run(self.home, "customer")["rules"], [])

    def test_existing_approval_conflict_and_safe_output(self):
        self.proposals()
        self.session("2", "a", "apply", "q")
        weekly.correct(self.home, "customer", "Send mugs.", "Kindly send mugs.")
        out = self.session("2", "q")
        self.assertIn("Kindly", out)
        self.assertIn("Kindly send mugs.", out)
        self.assertIn("conflict", out.lower())
        self.assertNotIn("\u202e", desk._safe("one\u202etwo"))
        self.assertNotIn("\x1b", desk._safe("\x1b[2J"))

    def test_mixed_session_applies_only_confirmed_choices(self):
        for noun in ("tea", "clay"):
            weekly.correct(self.home, "customer", f"Kindly send {noun}. Act fast. Cheers!",
                           f"Please send {noun}. Act soon. Thanks!")
        original = weekly.run(self.home, "customer")
        self.assertEqual(len(original["rules"]), 3)
        cancel = self.session("2", "a", "d", "r", "", "q")
        self.assertIn("No choices saved", cancel)
        self.assertEqual(weekly.run(self.home, "customer"), original)
        out = self.session("2", "a", "d", "r", "apply", "q")
        self.assertIn("1 approved · 1 rejected · 1 deferred", out)
        self.assertIn("1 pending", out)
        self.assertIn("Kindly send tea. Act fast.", out)
        self.assertIn("Please send tea. Act soon.", out)
        self.assertEqual(weekly.active(self.home)["rules"][0]["phrase"],
                         original["rules"][0]["phrase"])
        remaining = weekly.run(self.home, "customer")["rules"]
        self.assertEqual([r["id"] for r in remaining], [original["rules"][1]["id"]])
        self.session("2", "a", "apply", "q")
        self.assertEqual(len(weekly.active(self.home)["rules"]), 2)

    def test_cancel_all_or_defer_all_creates_no_revision(self):
        for obj in ("mug", "bowl"):
            weekly.correct(self.home, "customer", f"Kindly ship the {obj} soon.",
                           f"Please ship the {obj} now.")
        for keys in (("a", "", "apply"), ("d", "d"), ("a", "x", "apply")):
            self.session("2", *keys, "q")
            report = weekly.run(self.home, "customer")
            self.assertEqual(report["revision"], 0)
            self.assertEqual(len(report["rules"]), 2)

    def test_snippets_focus_on_actual_edit_and_are_bounded(self):
        for obj in ("slip", "glaze", "mug"):
            start = "PrivateLead " + "long text " * 15
            end = " more text" * 15 + " PrivateTail"
            weekly.correct(self.home, "customer", start + f"Kindly ship {obj}." + end,
                           start + f"Ship {obj}." + end)
        out = self.session("2", "d", "q")
        self.assertIn("Kindly ship slip.", out)
        self.assertIn("Ship slip.", out)
        self.assertIn("Line 1", out)
        self.assertNotIn("PrivateLead", out)
        self.assertNotIn("PrivateTail", out)
        self.assertNotIn("ship mug", out)

    def test_conflicts_include_bounded_source_pair_on_review_only(self):
        self.proposals()
        weekly.correct(self.home, "customer", "Send the cobalt jar.",
                       "Kindly send the cobalt jar.\u202e")
        self.assertNotIn("cobalt", self.session("q"))
        out = self.session("2", "d", "q")
        self.assertIn("Line 3", out)
        self.assertIn("Send the cobalt jar.", out)
        self.assertIn("Kindly send the cobalt jar.", out)
        self.assertNotIn("\u202e", out)

    def test_alternative_explained_and_recovered_after_undo(self):
        self.proposals()
        for noun in ("mugs", "plates"):
            weekly.correct(self.home, "customer", f"Kindly send {noun}.",
                           f"Now send {noun}.")
        out = self.session("2", "d", "a", "apply", "q")
        self.assertIn("deferred alternative", out)
        self.assertEqual(weekly.run(self.home, "customer")["rules"], [])
        self.session("4", "undo", "q")
        self.assertEqual(len(weekly.run(self.home, "customer")["rules"]), 1)

    def test_tty_color_and_no_color(self):
        class TTY(io.StringIO):
            def isatty(self):
                return True

        for environment, expected in [({"TERM": "xterm"}, True), ({"NO_COLOR": "1"}, False)]:
            out = TTY()
            with patch.dict(os.environ, environment, clear=True), patch("sys.stdin", io.StringIO("q\n")):
                with redirect_stdout(out):
                    desk.open_desk(self.home, "customer")
            self.assertEqual("\x1b[" in out.getvalue(), expected)


if __name__ == "__main__":
    unittest.main()
