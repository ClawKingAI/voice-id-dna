"""Exercise learning, explicit owner review and recovery on private files."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from voiceid import weekly
from voiceid.feedback import check_rules


class WeeklyTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name) / "desk"
        self.home.mkdir()
        self.source = self.home / "edits.jsonl"

    def add(self, *pairs, register="customer"):
        with self.source.open("a", encoding="utf-8") as f:
            for before, after in pairs:
                print(json.dumps(dict(register=register, before=before, after=after)), file=f)

    def run_once(self):
        return weekly.run(self.home, "customer")

    def repeated(self):
        self.add(("Utilize clay.", "Use clay."), ("Utilize paper.", "Use paper."))

    def vote(self, report, yes):
        return weekly.review(self.home, report["candidate_id"],
                             {r["id"]: yes for r in report["rules"]})

    def test_new_home_first_edit_and_no_input(self):
        report = self.run_once()
        self.assertIsNone(report["candidate_id"])
        self.assertEqual(weekly.active(self.home)["rules"], [])
        self.add(("Utilize something.", "Use something."))
        self.assertEqual(self.run_once()["rules"], [])
        self.assertRaises(ValueError, weekly.rollback, self.home)
        self.assertRaises(ValueError, weekly.run, self.home, "essay")
        self.assertRaises(ValueError, weekly.run, self.home, "bad/name")

    def test_two_weeks_approval_and_review_then_rollback(self):
        self.repeated()
        one = self.run_once()
        self.assertEqual(self.run_once(), one)
        self.assertEqual(len(one["rules"]), 1)
        self.assertEqual(weekly.active(self.home)["rules"], [])
        first = self.vote(one, True)
        self.assertEqual((first["approved"], first["rejected"]), (1, 0))
        self.assertTrue(check_rules(weekly.active(self.home), "Utilize paint.", "customer"))
        self.assertRaises(ValueError, self.vote, one, True)
        self.assertIsNone(self.run_once()["candidate_id"])
        self.add(("Kindly call us.", "Please call us."), ("Kindly wait here.", "Please wait here."))
        two = self.run_once()
        self.assertEqual(two["rules"][0]["phrase"], "Kindly")
        self.assertEqual(weekly.active(self.home), first["policy"])
        self.assertEqual(len(self.vote(two, True)["policy"]["rules"]), 2)
        result = weekly.rollback(self.home)
        self.assertEqual(result["revision"], 3)
        self.assertEqual(weekly.active(self.home), first["policy"])
        self.assertEqual(self.run_once()["rules"], [])
        self.assertEqual(weekly.rollback(self.home)["policy"]["rules"], [])
        self.assertRaises(ValueError, weekly.rollback, self.home)

    def test_complete_votes_required_and_rejection_needs_more_support(self):
        self.repeated()
        self.add(("Kindly call us.", "Please call us."), ("Kindly wait here.", "Please wait here."))
        report = self.run_once()
        votes = {r["id"]: r["phrase"] == "Utilize" for r in report["rules"]}
        self.assertEqual(len(votes), 2)
        first = next(iter(votes))
        for invalid in ({}, {first: True}, {**votes, "unknown": True}, {**votes, first: 1}):
            self.assertRaises(ValueError, weekly.review, self.home, report["candidate_id"], invalid)
        result = weekly.review(self.home, report["candidate_id"], votes)
        self.assertEqual(result["rejected"], 1)
        self.add(("Kindly wait here.", "Please wait here."))
        self.assertEqual(self.run_once()["rules"], [])
        self.add(("Kindly come inside.", "Please come inside."))
        next_report = self.run_once()
        self.assertEqual(next_report["rules"][0]["support"], 3)
        self.assertEqual(self.vote(next_report, False)["approved"], 0)
        self.assertEqual(self.run_once()["rules"], [])

    def test_stale_evidence_cannot_be_promoted(self):
        self.repeated()
        report = self.run_once()
        self.add(("Arrange a visit.", "Book a visit."))
        self.assertRaises(ValueError, self.vote, report, True)
        current = self.run_once()
        self.assertNotEqual(current["candidate_id"], report["candidate_id"])
        self.assertRaises(ValueError, self.vote, report, False)
        self.vote(current, True)
        self.source.write_text("", encoding="utf-8")
        self.assertRaises(ValueError, self.run_once)
        self.assertEqual(len(weekly.active(self.home)["rules"]), 1)

    def test_regression_blocks_only_the_conflicting_rule(self):
        self.add(("Try fresh chalk.", "Utilize fresh chalk."))
        self.repeated()
        report = self.run_once()
        self.assertEqual(report["rules"][0]["conflicts"], [1])
        self.assertRaises(ValueError, self.vote, report, True)
        self.assertEqual(self.vote(report, False)["rejected"], 1)
        self.assertEqual(weekly.active(self.home)["rules"], [])

    def test_later_conflict_warns_without_changing_policy(self):
        self.repeated()
        first = self.vote(self.run_once(), True)
        self.add(("Clay works.", "Utilize clay."))
        self.add(("Paper works.", "Utilize paper."), register="essay")
        self.assertEqual(self.run_once()["active_conflicts"], [{"phrase": "Utilize", "lines": [3]}])
        self.assertEqual(weekly.active(self.home), first["policy"])

    def test_modified_snapshot_and_symlinks_fail_closed(self):
        self.repeated()
        report = self.run_once()
        snapshot = self.home / "weekly.json"
        self.assertNotIn("clay", snapshot.read_text())
        snapshot.write_text(snapshot.read_text().replace("Utilize", "Modify"))
        self.assertRaises(ValueError, self.vote, report, True)
        snapshot.write_text("[]")
        self.assertRaises(ValueError, weekly.active, self.home)
        snapshot.unlink()
        if __import__("os").name != "nt":
            snapshot.symlink_to(self.source)
            self.assertRaises(ValueError, self.run_once)
            snapshot.unlink()
            self.source.unlink()
            self.source.symlink_to(self.home / ".weekly.lock")
            self.assertRaises(ValueError, self.run_once)

    def test_two_callers_cannot_mutate_concurrently(self):
        with weekly.locked(self.home):
            self.assertRaises(ValueError, self.run_once)
        self.assertIsNone(self.run_once()["candidate_id"])

    def test_corrections_are_atomic_and_invalidate_pending(self):
        self.repeated()
        report = self.run_once()
        for invalid in [("", "okay"), ("yes", None), ("ok", "\x00")]:
            data = self.source.read_bytes()
            self.assertRaises(ValueError, weekly.correct, self.home, "customer", *invalid)
            self.assertEqual(self.source.read_bytes(), data)
        self.assertRaises(ValueError, weekly.correct, self.home, "essay", "Try.", "Try again.")
        receipt = weekly.correct(self.home, "customer", "Utilize water.", "Use water.")
        self.assertEqual((receipt["line"], receipt["counts"]["pairs"]), (3, 3))
        self.assertNotIn("water", json.dumps(receipt))
        self.assertRaises(ValueError, self.vote, report, True)
        self.assertEqual(weekly.active(self.home)["rules"], [])
        new = self.run_once()
        self.assertEqual(new["rules"][0]["support"], 3)
        self.vote(new, True)
        weekly.correct(self.home, "customer", "Utilize water.", "Use water.")
        self.assertEqual(len(weekly.active(self.home)["rules"]), 1)
        self.assertIsNone(self.run_once()["candidate_id"])

    def test_correct_creates_private_directory_and_preserves_unterminated_record(self):
        home = self.home / "new"
        receipt = weekly.correct(home, "essay", "Hello there.", "Hello.")
        self.assertEqual(receipt["line"], 1)
        edits = home / "edits.jsonl"
        edits.write_bytes(edits.read_bytes().rstrip())
        self.assertEqual(weekly.correct(home, "essay", "Stay there.", "Stay.")["line"], 2)
        self.assertEqual(len(edits.read_text().splitlines()), 2)

    def test_review_replays_each_distinct_pair_within_one_register(self):
        self.repeated()
        self.repeated()
        self.add(("Nothing new.", "Nothing new."))
        self.add(("Utilize it.", "Use it."), register="essay")
        proposal = self.run_once()
        self.assertEqual(proposal["checked_finals"], 3)
        self.assertEqual(proposal["rules"][0]["before_lines"], [1, 2])
        review = self.vote(proposal, True)
        self.assertNotIn("before_lines", review["policy"]["rules"][0])
        self.assertIn("at_utc", json.loads((self.home / "weekly.json").read_text())["state"]["history"][0])

    def test_proposal_cannot_be_approved_in_an_identical_second_desk(self):
        self.repeated()
        second = self.home / "second"
        second.mkdir()
        (second / "edits.jsonl").write_bytes(self.source.read_bytes())
        first = self.run_once()
        report = weekly.run(second, "customer")
        self.assertEqual(first["rules"], report["rules"])
        self.assertNotEqual(first["candidate_id"], report["candidate_id"])
        self.assertRaises(ValueError, self.vote, report, True)

    def test_replacement_alternatives_require_a_single_choice(self):
        self.repeated()
        self.add(("Utilize oil.", "Apply oil."), ("Utilize glaze.", "Apply glaze."))
        report = self.run_once()
        self.assertEqual(len(report["rules"]), 2)
        self.assertRaises(ValueError, self.vote, report, True)
        self.assertEqual(weekly.active(self.home)["rules"], [])
        results = weekly.review(self.home, report["candidate_id"],
                                {r["id"]: r["replacement"] == "Apply" for r in report["rules"]})
        self.assertEqual(results["policy"]["rules"][0]["replacement"], "Apply")

    def test_owner_with_stale_revision_cannot_undo_a_newer_decision(self):
        self.repeated()
        self.vote(self.run_once(), True)
        self.add(("Kindly call us.", "Please call us."), ("Kindly wait here.", "Please wait here."))
        second = self.vote(self.run_once(), True)
        for stale in (1, True, "2"):
            self.assertRaises(ValueError, weekly.rollback, self.home, expected_revision=stale)
        self.assertEqual(weekly.active(self.home), second["policy"])
        result = weekly.rollback(self.home, expected_revision=2)
        self.assertEqual(result["revision"], 3)
        self.assertEqual(len(result["policy"]["rules"]), 1)

    def test_defer_is_opt_in_and_requires_an_explicit_vote_for_every_rule(self):
        self.repeated()
        report = self.run_once()
        cid = report["candidate_id"]
        rid = report["rules"][0]["id"]
        self.assertRaises(ValueError, weekly.review, self.home, cid, {rid: None})
        self.assertRaises(ValueError, weekly.review, self.home, cid, {rid: None}, allow_defer=1)
        for invalid in ({}, {"other": None}, {rid: 0}, {rid: "later"}):
            self.assertRaises(ValueError, weekly.review, self.home, cid, invalid, allow_defer=True)
        snapshot = (self.home / "weekly.json").read_bytes()
        result = weekly.review(self.home, cid, {rid: None}, allow_defer=True)
        self.assertEqual((result["deferred"], result["revision"]), (1, 0))
        self.assertEqual(self.run_once(), report)
        self.assertEqual((self.home / "weekly.json").read_bytes(), snapshot)
        self.assertEqual(self.vote(report, True)["deferred"], 0)

    def test_mix_accept_reject_and_defer_across_cycles(self):
        self.repeated()
        self.add(("Kindly call us.", "Please call us."), ("Kindly wait here.", "Please wait here."))
        self.add(("Commence now.", "Begin now."), ("Commence work.", "Begin work."))
        report = self.run_once()
        votes = {"Kindly": False, "Utilize": True, "Commence": None}
        decisions = {r["id"]: votes[r["phrase"]] for r in report["rules"]}
        cid = report["candidate_id"]
        result = weekly.review(self.home, cid, decisions, allow_defer=True)
        self.assertEqual((result["approved"], result["rejected"], result["deferred"]), (1, 1, 1))
        self.assertEqual([r["phrase"] for r in weekly.active(self.home)["rules"]], ["Utilize"])
        new = self.run_once()
        self.assertEqual([r["phrase"] for r in new["rules"]], ["Commence"])
        self.assertNotEqual(new["candidate_id"], cid)
        self.assertRaises(ValueError, weekly.review, self.home, cid, decisions, allow_defer=True)
        self.assertEqual(self.run_once(), new)
        weekly.rollback(self.home)
        self.assertEqual([r["phrase"] for r in self.run_once()["rules"]], ["Commence"])

    def test_can_defer_a_conflict_but_never_promote_it(self):
        self.repeated()
        self.add(("Use yellow.", "Utilize yellow."))
        report = self.run_once()
        rid = report["rules"][0]["id"]
        cid = report["candidate_id"]
        self.assertRaises(ValueError, weekly.review, self.home, cid, {rid: True}, allow_defer=True)
        self.assertEqual(weekly.review(self.home, cid, {rid: None}, allow_defer=True)["deferred"], 1)
        self.assertEqual(self.run_once(), report)
        self.assertEqual(weekly.active(self.home)["rules"], [])

    def test_snippets_are_limited_to_the_current_proposal_and_register(self):
        self.repeated()
        self.add(("Other text.", "Private wording."))
        self.add(("Utilize it.", "Use it."), register="social")
        report = self.run_once()
        cid = report["candidate_id"]
        rows = weekly.evidence(self.home, cid, {1, 2})
        self.assertEqual(rows[1]["before"], "Utilize clay.")
        self.assertEqual(rows[2]["after"], "Use paper.")
        for invalid in ([True], [1, 3], [4], [0], None):
            self.assertRaises(ValueError, weekly.evidence, self.home, cid, invalid)
        self.assertRaises(ValueError, weekly.evidence, self.home, None, [1])
        self.add(("Another.", "Fresh."))
        self.assertRaises(ValueError, weekly.evidence, self.home, cid, [1])
        self.vote(self.run_once(), True)
        self.assertRaises(ValueError, weekly.evidence, self.home, cid, [1])

    def test_snippets_can_show_reviewed_conflicts_without_a_pending_candidate(self):
        self.repeated()
        self.vote(self.run_once(), True)
        self.add(("Use chalk.", "Utilize chalk."))
        report = self.run_once()
        self.assertIsNone(report["candidate_id"])
        self.assertEqual(weekly.evidence(self.home, None, [3])[3]["after"], "Utilize chalk.")
        self.assertRaises(ValueError, weekly.evidence, self.home, None, [1])
        self.add(("Use oil.", "Utilize oil."))
        self.assertRaises(ValueError, weekly.evidence, self.home, None, [3])

    def test_deferred_alternative_reappears_after_rolling_back_its_competitor(self):
        self.repeated()
        self.add(("Utilize oil.", "Apply oil."), ("Utilize glaze.", "Apply glaze."))
        report = self.run_once()
        votes = {r["id"]: True if r["replacement"] == "Apply" else None for r in report["rules"]}
        result = weekly.review(self.home, report["candidate_id"], votes, allow_defer=True)
        self.assertEqual((result["approved"], result["deferred"]), (1, 1))
        self.assertFalse(self.run_once()["rules"])
        weekly.rollback(self.home)
        self.assertEqual([r["replacement"] for r in self.run_once()["rules"]], ["Use"])
