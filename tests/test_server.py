import http.client
import json
import tempfile
import threading
import unittest
from datetime import datetime
from pathlib import Path

from voiceid.server import make_server, week, check_due


class StudioServerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name) / "workspace"
        self.server = make_server(self.home, 0)
        self.addCleanup(self.server.server_close)
        self.thread = threading.Thread(target=self.server.serve_forever, args=(.02,), daemon=True)
        self.thread.start()
        self.addCleanup(self.server.shutdown)
        self.origin = self.server.origin
        self.token = self.server.access.create_owner_token()
        self.owner = self.login(self.token)

    def request(self, path, method="GET", payload=None, **headers):
        conn = http.client.HTTPConnection(*self.server.server_address, timeout=10)
        try:
            conn.request(method, path, payload, headers)
            response = conn.getresponse()
            self.assertIn("no-store", response.getheader("Cache-Control"))
            return response.status, response.read()
        finally:
            conn.close()

    def post(self, op, user="", code=200, **kwargs):
        status, data = self.request("/api/"+op, "POST", json.dumps(dict(
            {"register": "customer", "demo": True}, **kwargs)), **{
            "Content-Type": "application/json", "Origin": self.origin, "X-Studio": user})
        self.assertEqual(status, code, (op, data[:200]))
        return json.loads(data)

    def login(self, token):
        return self.post("login", token=token)["session"]

    def test_boundaries(self):
        for path in "/", "/review", "/studio/main.js", "/media/mark.svg":
            self.assertEqual(self.request(path)[0], 200, path)
        for path in "/../examples/edits.jsonl", "/studio/../voiceid/studio.py", "/api/state":
            self.assertEqual(self.request(path)[0], 404)
        self.assertEqual(self.request("/", Host="elsewhere.local")[0], 403)
        self.assertEqual(self.request("/api/login", "POST", "{}")[0], 403)
        self.assertEqual(self.request("/api/login", "POST", "{}", Origin=self.origin)[0], 400)
        self.post("login", token=self.token, code=403)
        self.post("state", code=403)
        self.post("state", self.owner, register="../", code=400)
        self.post("state", self.owner, demo=1, code=400)
        self.post("unlisted", self.owner, code=403)

    def test_roles_and_actual_learning(self):
        state = self.post("state", self.owner)
        rule = next(r for r in state["queue"] if r["kind"] == "remove")
        data = dict(id=rule["id"], candidate=state["candidate"],
                    revision=state["revision"], decision="approve")
        invite = self.post("invite", self.owner, role="editor", name="Kim")
        editor = self.login(invite["token"])
        self.post("review", editor, role="owner", code=403, **data)
        self.post("advise", editor, **data)
        self.assertEqual(self.post("state", self.owner)["advice"][0]["name"], "Kim")
        self.post("review", self.owner, **data)
        self.post("review", self.owner, code=400, **data)
        original = "We're excited to announce the wheel is fixed."
        preview = self.post("preview", editor, text=original)
        self.assertEqual(preview["text"], "The wheel is fixed.")
        self.assertEqual(self.post("preview", editor, text=original, register="essay")["text"], original)
        self.post("undo", self.owner, revision=self.post("state", self.owner)["revision"])
        self.assertEqual(self.post("preview", editor, text=original)["text"], original)
        member = self.post("state", editor)["user"]
        self.post("revoke", self.owner, id=member["id"])
        self.post("state", editor, code=403)
        self.post("reset", self.owner)
        self.assertFalse(self.post("state", self.owner)["advice"])

    def test_personal_space_and_vote(self):
        self.assertFalse(self.post("state", self.owner, demo=False)["profile"]["count"])
        self.post("import", self.owner, demo=False, samples=["The clay was almost dry. I poured another cup of water."])
        self.assertEqual(self.post("state", self.owner, demo=False)["profile"]["count"], 1)
        trial = self.post("compare", self.owner, kind="sample")
        item = self.post("state", self.owner)["trials"]["items"][0]
        self.post("vote", self.owner, id=trial["id"], pick="neither", reason="Both need a date",
                  reviews={k:dict(publish="no", text=item["drafts"][k], ms=1000) for k in "AB"})
        self.assertEqual(self.post("state", self.owner)["trials"]["reviewed"], 1)
        self.post("erase", self.owner, demo=False, confirm="ERASE")
        self.assertFalse(self.post("state", self.owner, demo=False)["profile"]["count"])
        self.assertEqual(self.post("state", self.owner)["trials"]["reviewed"], 1)
        self.post("logout", self.owner)
        self.post("state", self.owner, code=403)

    def test_folder_path_visible_to_owner_only(self):
        location = self.post("state", self.owner, demo=False)["storagePath"]
        self.assertEqual(Path(location).expanduser(), self.home / "writing")
        staff = self.login(self.post("invite", self.owner, role="staff", name="Dana")["token"])
        state = self.post("state", staff, demo=False)
        self.assertIsNone(state.get("storagePath"))
        self.assertNotIn(str(self.home), json.dumps(state))

    def test_monday_check(self):
        self.assertEqual(week(datetime(2026, 12, 28, 8, 59)), "2026-12-21")
        self.assertEqual(week(datetime(2026, 12, 28, 9)), "2026-12-28")
        self.post("state", self.owner, demo=False)
        for subject in ("The mug", "The kiln"):
            self.post("correct", self.owner, demo=False,
                      before=subject+" is ready at your earliest convenience.",
                      after=subject+" is ready when you can.")
        check_due(self.home / "writing", datetime(2027, 1, 4, 9))
        state = self.post("state", self.owner, demo=False)
        self.assertEqual(len(state["queue"]), 1)
        self.assertFalse(state["active"])
