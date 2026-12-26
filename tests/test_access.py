"""Exercise local sign-in, authorization and member removal without a web server."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from voiceid.access import Access, allowed


class AccessTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.home = Path(directory.name)
        self.access = Access(self.home)
        self.owner = self.access.redeem(self.access.create_owner_token())

    def login(self, role, name="Robin"):
        return self.access.redeem(self.access.invite(self.owner, name, role))

    def test_exact_permissions_and_unknown_operations(self):
        staff = {"state", "preview", "correct", "vote", "logout", "saveDraft"}
        editor = staff | {"compare", "import", "refresh", "advise"}
        approver = editor | {"review", "undo"}
        owner = approver | {"reset", "erase", "invite", "revoke", "members", "removeDraft", "removeSample"}
        for role, expected in (("owner", owner), ("creator", approver), ("executive", approver),
                               ("editor", editor), ("staff", staff)):
            session = self.owner if role == "owner" else self.login(role, f"Test {role}")
            self.assertEqual(allowed(role), sorted(expected))
            for op in owner | {"unknown", "Owner", "", "logout ", "REVIEW"}:
                with self.subTest(role=role, op=op):
                    if op in expected:
                        self.assertEqual(self.access.authorize(session, op), self.access.user(session))
                        self.assertEqual(self.access.user(session)["role"], role)
                    else:
                        with self.assertRaises(PermissionError):
                            self.access.authorize(session, op)
        for role in ("OWNER", "admin", None, []):
            self.assertEqual(allowed(role), [])

    def test_role_cannot_be_chosen_by_the_client(self):
        session = self.login("staff")
        user = self.access.user(session)
        user.update(self.access.user(self.owner))
        allowed("staff").append("erase")
        self.access.members(self.owner)[1]["role"] = "owner"
        self.assertEqual(self.access.user(session)["role"], "staff")
        with self.assertRaises(PermissionError):
            self.access.authorize(session, "erase")
        with self.assertRaises(PermissionError):
            self.access.members(session)
        with self.assertRaises(PermissionError):
            self.access.invite(session, "Friend", "creator")
        with self.assertRaises(PermissionError):
            self.access.revoke(session, self.access.user(session)["id"])
        self.assertEqual(len(self.access.members(self.owner)), 2)

    def test_owner_rotation_and_single_use(self):
        first = self.access.create_owner_token()
        latest = self.access.create_owner_token()
        with self.assertRaises(PermissionError):
            self.access.redeem(first)
        session = self.access.redeem(latest)
        self.assertNotEqual(session, latest)
        self.assertEqual(self.access.user(session), {"id": "owner", "name": "Owner", "role": "owner"})
        with self.assertRaises(PermissionError):
            self.access.redeem(latest)
        self.assertEqual(len(self.access.members(session)), 1)
        self.access.logout(session)
        with self.assertRaises(PermissionError):
            self.access.user(session)
        self.assertEqual(self.access.user(self.owner)["role"], "owner")

    def test_unique_exchange_even_for_concurrent_requests(self):
        code = self.access.invite(self.owner, "Casey", "editor")

        def attempt(_):
            try:
                return self.access.redeem(code)
            except PermissionError:
                return None

        with ThreadPoolExecutor(max_workers=8) as pool:
            sessions = list(filter(None, pool.map(attempt, range(24))))
        self.assertEqual(len(sessions), 1)
        self.assertEqual(self.access.user(sessions[0])["role"], "editor")

    def test_code_is_not_a_session_and_metadata_is_not_a_credential(self):
        invite = self.access.invite(self.owner, "  Jo Lee ", "staff")
        owner, pending = self.access.members(self.owner)
        self.assertEqual(owner["status"], "active")
        self.assertEqual(pending, {"id": pending["id"], "name": "Jo Lee",
                                   "role": "staff", "status": "pending",
                                   "demo": True, "register": "customer"})
        self.assertRegex(invite, r"^[A-Za-z0-9_-]{43}$")
        self.assertNotIn(invite, repr(vars(self.access)))
        for invalid in (invite, owner["id"], pending["id"], "owner", pending,
                        None, ["owner"], "", "x" * 20000, "€" * 43):
            with self.assertRaises(PermissionError):
                self.access.authorize(invalid, "state")
            if invalid != invite:
                with self.assertRaises(PermissionError):
                    self.access.redeem(invalid)
        session = self.access.redeem(invite)
        self.assertNotIn(session, repr(vars(self.access)))
        with self.assertRaises(PermissionError):
            self.access.redeem(session)
        with self.assertRaises(PermissionError):
            self.access.authorize(session, ["state"])
        self.assertEqual(self.access.members(self.owner)[1], {**pending, "status": "active"})

    def test_invite_scope_survives_exchange_and_rejects_invalid_selections(self):
        for demo, register in [(1, "essay"), ("false", "essay"), (None, "essay"),
                               (False, None), (False, ["essay"]), (True, "all")]:
            with self.assertRaises(ValueError):
                self.access.invite(self.owner, "Drew", "staff", demo=demo, register=register)
        self.assertEqual(len(self.access.members(self.owner)), 1)
        code = self.access.invite(self.owner, "Drew", "editor", demo=False, register="executive")
        pending = self.access.members(self.owner)[1]
        self.assertEqual((pending["demo"], pending["register"]), (False, "executive"))
        session = self.access.redeem(code)
        self.access.user(session).update(demo=True, register="essay")
        active = self.access.members(self.owner)[1]
        self.assertEqual(active, {**pending, "status": "active"})
        self.assertEqual({**self.access.user(session), "status": "active"}, active)

    def test_revoke_before_and_after_exchange(self):
        stale = self.access.invite(self.owner, "Rae", "executive")
        old_id = self.access.members(self.owner)[1]["id"]
        self.access.revoke(self.owner, old_id)
        with self.assertRaises(PermissionError):
            self.access.redeem(stale)
        session = self.login("executive", "Rae")
        current_id = self.access.user(session)["id"]
        self.assertNotEqual(old_id, current_id)
        for invalid in (old_id, "owner", None, [], "", "unknown"):
            with self.assertRaises(ValueError):
                self.access.revoke(self.owner, invalid)
        self.assertEqual(self.access.authorize(session, "review")["name"], "Rae")
        self.access.revoke(self.owner, current_id)
        with self.assertRaises(PermissionError):
            self.access.authorize(session, "review")
        self.assertEqual(len(self.access.members(self.owner)), 1)

    def test_logout_drops_member_and_cannot_reuse_invitation(self):
        code = self.access.invite(self.owner, "Taylor", "creator")
        session = self.access.redeem(code)
        self.access.logout(session)
        with self.assertRaises(PermissionError):
            self.access.user(session)
        with self.assertRaises(PermissionError):
            self.access.redeem(code)
        self.assertEqual(len(self.access.members(self.owner)), 1)

    def test_restart_invalidates_sessions_and_invites_without_writing_secrets(self):
        session = self.login("creator")
        code = self.access.invite(self.owner, "Alex", "editor")
        other = Access(self.home)
        for sid in (self.owner, session):
            with self.assertRaises(PermissionError):
                other.user(sid)
        with self.assertRaises(PermissionError):
            other.redeem(code)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_expiry_is_absolute_even_if_recently_active(self):
        with patch("voiceid.access.time.time", return_value=100) as now:
            access = Access(self.home)
            owner = access.redeem(access.create_owner_token())
            pending = access.invite(owner, "Kit", "creator")
            unused = access.create_owner_token()
            now.return_value += 15 * 60
            for code in (pending, unused):
                with self.assertRaises(PermissionError):
                    access.redeem(code)
            self.assertEqual(len(access.members(owner)), 1)
            now.return_value = 100 + 8 * 3600 - 1
            self.assertEqual(access.authorize(owner, "preview")["role"], "owner")
            now.return_value += 1
            with self.assertRaises(PermissionError):
                access.user(owner)

    def test_invitation_inputs_and_owner_boundary(self):
        for role in ("owner", "admin", "STAFF", None, ["creator"]):
            with self.assertRaises(ValueError):
                self.access.invite(self.owner, "Robin", role)
        for name in ("", "  ", "A" * 81, "A\nB", "A\0B", "A\u202e", None, []):
            with self.assertRaises(ValueError):
                self.access.invite(self.owner, name, "editor")
        self.assertEqual(len(self.access.members(self.owner)), 1)
        self.assertEqual(self.access.user(self.login("staff", "Joël O’Neill"))["name"], "Joël O’Neill")
