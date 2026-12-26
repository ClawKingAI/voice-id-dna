"""Real local storage and independent account views of one A/B review."""

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from voiceid import trials

CUSTOM = {"kind": "custom", "brief": "Invite readers to the afternoon workshop.",
          "drafts": ["Doors open today.", "Come by today."],
          "names": ["First method", "Second method"]}


def vote(item, pick="A", reason="More specific."):
    reviews = {k: {"text": t, "publish": "as_is", "ms": 0}
               for k, t in item["drafts"].items()}
    return {"id": item["id"], "reviews": reviews, "pick": pick, "reason": reason}


class TrialsTest(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name) / "private"

    def view(self, actor="reader", demo=False, register="essay"):
        return trials.state(self.home, register, demo, actor)

    def send(self, data, actor="reader", op="vote", demo=False):
        return trials.action(self.home, "essay", demo, op, data, actor)

    def prepare(self, data=CUSTOM, actor="author", demo=False):
        return self.send(data, actor, "compare", demo)["id"]

    def test_review_reveal_follows_persistence_and_is_personal(self):
        self.assertEqual(self.view(), {"items": [], "voting": 0, "reviewed": 0})
        trial = self.prepare()
        before = self.view()
        item = before["items"][0]
        self.assertEqual(item["id"], trial)
        self.assertEqual(before["voting"], 1)
        self.assertEqual(item["kind"], "blind")
        self.assertIsNone(item["result"])
        self.assertNotIn("method", json.dumps(before))
        self.assertEqual(set(item), {"id", "brief", "kind", "self", "created", "drafts", "result"})
        self.assertEqual(self.view(), before)
        decision = vote(item)
        result = self.send(decision)["result"]
        self.assertEqual(self.view()["items"][0]["result"], result)
        self.assertEqual(self.view()["reviewed"], 1)
        self.assertEqual(result["reason"], decision["reason"])
        self.assertEqual(result["names"]["A"], CUSTOM["names"][CUSTOM["drafts"].index(item["drafts"]["A"])])
        self.assertEqual(result["stats"]["votes"], 1)
        self.assertNotIn("method", json.dumps(self.view("other")))
        self.assertNotIn(decision["reason"], json.dumps(self.view("other")))
        with self.assertRaisesRegex(ValueError, "already"):
            self.send({**decision, "pick": "B"})
        self.assertEqual(self.view()["items"][0]["result"]["pick"], "A")

    def test_randomized_pairs_balance_exposures_and_reorient_group_choices(self):
        self.prepare()
        self.view("author")
        a = self.view("r1")["items"][0]
        b = self.view("r2")["items"][0]
        self.assertEqual(a["drafts"]["A"], b["drafts"]["B"])
        self.assertEqual(a["drafts"]["B"], b["drafts"]["A"])
        self.send(vote(a, "A", "One reason."), "r1")
        result = self.send(vote(b, "B"), "r2")["result"]
        self.assertNotIn("One reason.", json.dumps(result))
        self.assertEqual(result["stats"]["B"]["picks"], 2)
        self.assertEqual(result["stats"]["B"]["as_is"], 2)
        self.assertEqual(self.view("r1")["items"][0]["result"]["stats"]["A"]["picks"], 2)

    def test_original_author_and_recognized_reviews_stay_apart(self):
        self.prepare()
        for actor in ("author", "recognizes"):
            item = self.view(actor)["items"][0]
            self.assertEqual(item["self"], actor == "author")
            result = self.send({**vote(item), "familiar": actor != "author"}, actor)["result"]
            self.assertTrue(result["excluded"])
            self.assertEqual(result["stats"]["votes"], 0)
        self.send(vote(self.view()["items"][0], "tie"))
        self.assertEqual(self.view("author")["items"][0]["result"]["stats"]["tie"], 1)
        self.assertEqual(self.view("author")["items"][0]["result"]["stats"]["votes"], 1)

    def test_word_effort_and_time_come_from_the_actual_pair(self):
        self.prepare()
        data = vote(self.view()["items"][0], "B")
        edited = {"publish": "edited", "text": "Please visit tomorrow.", "ms": 1700, "changed": 7}
        data["reviews"]["B"] = edited
        result = self.send(data)["result"]
        self.assertEqual(result["reviews"]["B"]["ms"], 1700)
        self.assertEqual(result["reviews"]["B"]["changed"], 3)
        self.assertEqual(result["reviews"]["A"]["changed"], 0)
        self.assertEqual(result["stats"]["B"]["edited"], 1)
        self.assertEqual(result["stats"]["B"]["median_words"], 3)
        self.assertEqual(result["stats"]["B"]["median_ms"], 1700)
        self.assertEqual(trials._diff("Sam arrived", "Sam just arrived")["added"], 1)
        self.assertEqual(trials._diff("He said so", "He said")["removed"], 1)
        self.assertEqual(trials._diff("It’s tea", "It’s me")["replaced"], 1)
        self.assertEqual(trials._diff("Good!", "Good.")["changed"], 0)

    def test_sample_is_marked_and_no_can_reject_both(self):
        self.prepare({"kind": "sample"})
        item = self.view()["items"][0]
        self.assertEqual(item["kind"], "sample")
        data = vote(item, "neither")
        for review in data["reviews"].values():
            review["publish"] = "no"
        stored = self.send(data)["result"]
        self.assertEqual(stored["pick"], "neither")
        self.assertTrue(stored["excluded"])
        self.assertEqual(stored["stats"]["votes"], 0)
        self.assertFalse((self.home / "edits.jsonl").exists())

    def test_scope_and_vote_validation_do_not_reveal_or_modify_trials(self):
        self.prepare()
        data = vote(self.view()["items"][0])
        self.assertEqual(self.view(demo=True)["items"], [])
        self.assertEqual(self.view(register="social")["items"], [])
        with self.assertRaises(ValueError):
            self.send(data, demo=True)
        for change in ({"reason": " "}, {"pick": "both"}, {"reviews": []},
                       {"id": "wrong"}, {"familiar": "true"}, {"pick": "neither"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.send({**data, **change})
        for change in ({"ms": True}, {"ms": -1}, {"ms": 1.3}, {"ms": 9999999999},
                       {"text": ""}, {"text": "Changed"}, {"publish": "edited"},
                       {"publish": "no"}, {"publish": "maybe"}):
            reviews = {**data["reviews"], "A": {**data["reviews"]["A"], **change}}
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.send({**data, "reviews": reviews})
        self.assertIsNone(self.view()["items"][0]["result"])
        with self.assertRaises(ValueError):
            self.send(data, "unassigned")
        with self.assertRaises(ValueError):
            self.send(data, op="admin")
        with self.assertRaises(ValueError):
            self.view(actor="")
        self.prepare(demo=True)
        demo = self.view(demo=True)["items"][0]
        self.assertTrue(self.send(vote(demo), demo=True)["result"]["excluded"])

    def test_invalid_pairs_and_empty_policy(self):
        for change in ({"brief": None}, {"kind": []}, {"names": ["x", "X"]},
                       {"drafts": ["hello"]}, {"drafts": ["A", " A "]}, {"drafts": ["u", "x\x01"]},
                       {"names": ["A", "v\nB"]}, {"drafts": ["test", "hi " * 1501]}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.prepare({**CUSTOM, **change})
        with self.assertRaisesRegex(ValueError, "change"):
            self.prepare({"kind": "policy", "brief": "Invite everyone.", "original": "Come today."})
        self.assertEqual(self.view()["items"], [])

    def test_policy_calls_real_approved_application_and_freezes_result(self):
        from voiceid import studio

        def act(op, **body):
            return studio.action(self.home, "essay", False, op, body, "author")

        for noun in ("paper", "cloth"):
            act("correct", before=f"Utilize {noun}.", after=f"Use {noun}.")
        act("refresh")
        report = studio.state(self.home, "essay", False)
        act("review", id=report["queue"][0]["id"], decision="approve",
            candidate=report["candidate"], revision=report["revision"])
        self.prepare({"kind": "policy", "brief": "Tea.", "original": "Utilize tea."})
        act("undo", revision=1)
        item = self.view()["items"][0]
        self.assertEqual(set(item["drafts"].values()), {"Utilize tea.", "Use tea."})
        revealed = self.send(vote(item))["result"]
        self.assertEqual(set(revealed["names"].values()), {"Original", "With approved edits"})

    def test_duplicate_simultaneous_votes_are_atomic(self):
        self.prepare()
        data = vote(self.view()["items"][0])
        def attempt(_):
            try:
                self.send(data)
                return True
            except ValueError as error:
                self.assertIn("already", str(error))
                return False
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sum(pool.map(attempt, range(2))), 1)
        self.assertEqual(self.view()["items"][0]["result"]["stats"]["votes"], 1)

    def test_unsafe_storage(self):
        self.home.mkdir()
        path = self.home / "trials.sqlite3"
        path.symlink_to(self.home / "elsewhere")
        with self.assertRaises(ValueError):
            self.prepare()
        self.assertFalse((self.home / "elsewhere").exists())
        path.unlink()
        path.write_bytes(b"bad file")
        with self.assertRaises(ValueError):
            self.view()


class ComparisonScreenTest(unittest.TestCase):
    def test_real_views_escape_fields_and_keep_other_choices_hidden(self):
        import shutil
        import subprocess
        if not shutil.which("node"):
            self.skipTest("Optional local check needs Node.js.")
        with TemporaryDirectory() as root:
            home = Path(root)
            custom = {**CUSTOM, "brief": "Hello <img src=bad>", "names": ["<script>hidden", "Studio"]}
            trials.action(home, "essay", False, "compare", custom, "author")
            pending = trials.state(home, "essay", False, "reviewer")
            answer = vote(pending["items"][0], reason='Sounds <b>good</b>.')
            trials.action(home, "essay", False, "vote", answer, "reviewer")
            done = trials.state(home, "essay", False, "reviewer")
            script = """
import fs from 'node:fs';
import assert from 'node:assert/strict';
const bytes = fs.readFileSync('studio/compare.js').toString('base64');
const {workspace} = await import('data:text/javascript;base64,'+bytes);
const [pending,done] = JSON.parse(fs.readFileSync(0, 'utf8'));
const esc = value => String(value).replaceAll('<','&lt;').replaceAll('>','&gt;');
const draw = (trials, allow=true) => workspace({esc, can:op=>op==='vote'||allow,
    state:{trials,active:[],user:{id:'reviewer'}}}, trials.items[0]?.id);
const blind = draw(pending, false);
assert.ok(!blind.includes('<img') && !blind.includes('hidden name') && !blind.includes('Try fictional sample'));
assert.ok(blind.includes('Would you publish') && blind.includes('Equally good'));
const revealed = draw(done);
assert.ok(!revealed.includes('<script>') && revealed.includes('&lt;script&gt;hidden'));
assert.ok(!revealed.includes('<b>good') && revealed.includes('&lt;b&gt;good'));
assert.ok(draw({items:[],voting:0,reviewed:0}).includes('Try fictional sample'));
"""
            result = subprocess.run(["node", "--input-type=module", "-e", script],
                                    cwd=Path(__file__).resolve().parents[1],
                                    input=json.dumps([pending, done]), text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr[-500:])
