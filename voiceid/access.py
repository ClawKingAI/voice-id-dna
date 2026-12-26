"""Process-local sign-in for a studio on a trusted computer.

Only the local launcher issues owner codes. The web server shares one Access
instance across requests and checks the session before every operation.
Restarting the studio discards all sign-in codes and sessions.
"""

from dataclasses import dataclass, replace
from hashlib import sha256
from pathlib import Path
import secrets
from threading import RLock
import time

from .studio import CONTEXTS


CODE_SECONDS = 15 * 60
SESSION_SECONDS = 8 * 60 * 60

_STAFF = frozenset({"state", "preview", "correct", "vote", "logout", "saveDraft"})
_EDITOR = _STAFF | {"compare", "import", "refresh", "advise"}
_APPROVER = _EDITOR | {"review", "undo"}
_PERMISSIONS = {
    "staff": _STAFF,
    "editor": _EDITOR,
    "creator": _APPROVER,
    "executive": _APPROVER,
    "owner": _APPROVER | {"reset", "erase", "invite", "revoke", "members", "removeDraft", "removeSample"},
}


def allowed(role: str) -> list[str]:
    """Expose a fresh list for presenting the same rules enforced on the server."""
    return sorted(_PERMISSIONS.get(role, ())) if isinstance(role, str) else []


def _digest(value: str) -> bytes:
    # token_urlsafe(32) yields 43 ASCII characters without padding.
    if not isinstance(value, str) or len(value) != 43 or not value.isascii():
        raise PermissionError("Sign in with a valid code.")
    return sha256(value.encode("ascii")).digest()


@dataclass(frozen=True)
class _Grant:
    id: str
    name: str
    role: str
    expires: float
    demo: bool | None = None
    register: str | None = None

    def identity(self) -> dict:
        user = {"id": self.id, "name": self.name, "role": self.role}
        if self.role == "owner":
            return user
        return {**user, "demo": self.demo, "register": self.register}


class Access:
    """Keep only digests and temporary identities. No credentials go to disk."""

    def __init__(self, home: Path):
        self.home = home
        self._lock = RLock()
        self._codes: dict[bytes, _Grant] = {}
        self._sessions: dict[bytes, _Grant] = {}

    def _prune(self) -> None:
        now = time.time()
        self._codes = {key: g for key, g in self._codes.items() if g.expires > now}
        self._sessions = {key: g for key, g in self._sessions.items() if g.expires > now}

    def _issue(self, member_id: str, name: str, role: str,
               demo: bool | None = None, register: str | None = None) -> str:
        code = secrets.token_urlsafe(32)
        grant = _Grant(member_id, name, role, time.time() + CODE_SECONDS, demo, register)
        self._codes = {**self._codes, _digest(code): grant}
        return code

    def create_owner_token(self) -> str:
        """Launcher only. Replace any outstanding owner code without ending sessions."""
        with self._lock:
            self._prune()
            self._codes = {key: g for key, g in self._codes.items() if g.id != "owner"}
            return self._issue("owner", "Owner", "owner")

    def redeem(self, token: str) -> str:
        with self._lock:
            self._prune()
            key = _digest(token)
            grant = self._codes.get(key)
            if grant is None:
                raise PermissionError("Sign in with a valid code.")
            session = secrets.token_urlsafe(32)
            active = replace(grant, expires=time.time() + SESSION_SECONDS)
            self._codes = {k: g for k, g in self._codes.items() if k != key}
            self._sessions = {**self._sessions, _digest(session): active}
            return session

    def user(self, session: str) -> dict:
        with self._lock:
            self._prune()
            grant = self._sessions.get(_digest(session))
            if grant is None:
                raise PermissionError("Sign in again to continue.")
            return grant.identity()

    def authorize(self, session: str, op: str) -> dict:
        user = self.user(session)
        if not isinstance(op, str) or op not in _PERMISSIONS[user["role"]]:
            raise PermissionError("This operation is unavailable for your role.")
        return user

    def members(self, session: str) -> list[dict]:
        """Show the owner once, even when multiple owner sessions are active."""
        with self._lock:
            owner = self.authorize(session, "members")
            active = [{**g.identity(), "status": "active"}
                      for g in self._sessions.values() if g.id != "owner"]
            pending = [{**g.identity(), "status": "pending"}
                       for g in self._codes.values() if g.id != "owner"]
            return [{**owner, "status": "active"}, *active, *pending]

    def invite(self, session: str, name: str, role: str, *, demo=True, register="customer") -> str:
        """The original local helper defaults to just the example customer audience."""
        return self.invitation(session, name, role, demo=demo, register=register)["token"]

    def invitation(self, session: str, name: str, role: str, *, demo: bool, register: str) -> dict:
        """Issue a single-use code and a distinct, non-secret revocation handle."""
        with self._lock:
            self.authorize(session, "invite")
            if not isinstance(role, str) or role == "owner" or role not in _PERMISSIONS:
                raise ValueError("Choose creator, executive, editor or staff.")
            if not isinstance(name, str) or not name.isprintable() or not 1 <= len(name.strip()) <= 80:
                raise ValueError("Use a display name of 1 to 80 printable characters.")
            if type(demo) is not bool or not isinstance(register, str) or register not in CONTEXTS:
                raise ValueError("Select one workspace and audience.")
            member_id = secrets.token_hex(16)
            return {"id": member_id, "token": self._issue(member_id, name.strip(), role, demo, register)}

    def revoke(self, session: str, id: str) -> None:
        with self._lock:
            self.authorize(session, "revoke")
            grants = (*self._codes.values(), *self._sessions.values())
            if not isinstance(id, str) or id == "owner" or not any(g.id == id for g in grants):
                raise ValueError("Choose an invited member.")
            self._codes = {k: g for k, g in self._codes.items() if g.id != id}
            self._sessions = {k: g for k, g in self._sessions.items() if g.id != id}

    def workspace_cleared(self, demo: bool) -> None:
        """Host callback after an authorized reset. Owner grants have no workspace."""
        if type(demo) is not bool:
            raise ValueError("Select one workspace.")
        with self._lock:
            self._codes = {k: g for k, g in self._codes.items() if g.demo is not demo}
            self._sessions = {k: g for k, g in self._sessions.items() if g.demo is not demo}

    def logout(self, session: str) -> None:
        with self._lock:
            self.authorize(session, "logout")
            key = _digest(session)
            self._sessions = {k: g for k, g in self._sessions.items() if k != key}
