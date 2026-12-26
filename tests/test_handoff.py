"""End-to-end local operations on fictional drafts and narrowly shared audiences."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase

from voiceid import access, server, studio


class Handoff(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        auth = access.Access(self.home)
        self.host = SimpleNamespace(home=self.home, access=auth)
        self.owner = auth.redeem(auth.create_owner_token())

    def call(self, who, op, **values):
        body = {"demo": False, "register": "executive", **values}
        return server.dispatch(self.host, who, op, body)

    def test_scoped_view_does_not_read_unrelated_samples(self):
        folder = self.home / "writing"
        studio.state(folder, "executive", False)
        wrong = studio.desk_path(folder, "essay")
        wrong.mkdir(exist_ok=True)
        (wrong / "samples.jsonl").write_text("unrelated malformed input")
        state = studio.state(folder, "executive", False, scoped=True)
        self.assertEqual([c["id"] for c in state["contexts"]], ["executive"])
        self.assertEqual(state["drafts"], [])

    def test_staff_checks_and_saves_owner_reads_and_removes(self):
        token = self.call(self.owner, "invite", role="staff", name="Rowan")["token"]
        guest = self.call("", "login", token=token)["session"]
        original = "Hold the shipment until the new relay passes inspection."
        pending = self.call(guest, "preview", text=original)
        self.assertEqual(self.call(self.owner, "state")["drafts"], [])
        saved = self.call(guest, "saveDraft", text=original, checked=pending["text"], revision=0)
        draft = saved["draft"]
        self.assertEqual(self.call(self.owner, "state")["drafts"], [draft])
        self.assertEqual(draft["original"], original)
        self.assertFalse(draft["byOwner"])
        self.assertEqual(self.call(self.owner, "state", demo=True)["drafts"], [])
        self.assertEqual(self.call(self.owner, "state", register="social")["drafts"], [])
        self.assertRaises(PermissionError, self.call, guest, "removeDraft", id=draft["id"])
        self.call(self.owner, "revoke", id=self.call(guest, "state")["user"]["id"])
        self.assertRaises(PermissionError, self.call, guest, "state")
        self.assertEqual(self.call(self.owner, "state")["drafts"], [draft])
        self.call(self.owner, "removeDraft", id=draft["id"])
        self.assertEqual(self.call(self.owner, "state")["drafts"], [])

    def test_owner_removes_one_piece_without_erasing_another_audience_or_an_edit(self):
        text, other = "The west kiln passed inspection.", "The north kiln still needs a switch."
        self.call(self.owner, "import", samples=[text,other])
        self.call(self.owner, "import", register="essay", samples=[text])
        self.call(self.owner, "correct", before="Utilize the cart.", after="Use the cart.")
        invitation = self.call(self.owner, "invite", role="editor", name="River")
        editor = self.call("", "login", token=invitation["token"])["session"]
        item = self.call(self.owner, "state")["profile"]["sampleIds"][0]
        self.assertRaises(PermissionError, self.call, editor, "removeSample", id=item)
        self.call(self.owner, "removeSample", id=item)
        state = self.call(editor, "state")
        self.assertEqual(state["profile"]["samples"], [other])
        self.assertEqual(len(state["edits"]), 1)
        self.assertEqual(self.call(self.owner, "state", register="essay")["profile"]["samples"], [text])
        self.assertRaises(ValueError, self.call, self.owner, "removeSample", id=item)
