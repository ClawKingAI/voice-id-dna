"""The local Studio. No network listeners outside loopback, no external services."""
import argparse
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import sys
from threading import Lock, Thread
import time

from . import access, studio, trials, weekly

ROOT = Path(__file__).resolve().parents[1]
REGISTERS = tuple(studio.CONTEXTS)
ROUTES = ("", "home", "import", "profile", "edit", "review", "draft", "compare", "team", "privacy")
LIMIT = 8 * 1024 * 1024
MIME = {".html": "text/html", ".css": "text/css", ".js": "text/javascript", ".svg": "image/svg+xml"}


def default_home():
    if sys.platform == "darwin":
        return Path.home() / "Library/Application Support/Voice ID DNA/Studio"
    return Path.home() / ".voice-id-dna/studio"


def week(now):
    """Most recent Monday at 09:00 local time."""
    prior = now - timedelta(hours=9)
    return (prior.date() - timedelta(days=prior.weekday())).isoformat()


def check_due(home, now):
    due = week(now)
    receipt = home / "last-week"
    if receipt.is_file() and receipt.read_text() >= due:
        return
    home.mkdir(mode=0o700, exist_ok=True, parents=True)
    for register in REGISTERS:
        if (studio.desk_path(home, register) / "edits.jsonl").is_file():
            studio.action(home, register, False, "refresh", {}, "weekly")
    with weekly._stage(receipt, due.encode()):
        pass


def records(home, register, event=None):
    path = home / (register + ".jsonl")
    if event:
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event) + "\n")
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle][-100:][::-1]


def reset_aux(home):
    for name in ["trials.sqlite3", "trials.sqlite3-wal", "trials.sqlite3-shm",
                 "trials.sqlite3-journal", "last-week", *(r+".jsonl" for r in REGISTERS)]:
        (home / name).unlink(missing_ok=True)


def dispatch(server, session, op, body):
    auth = server.access
    if op == "login":
        active = auth.redeem(body.get("token", ""))
        identity = auth.user(active)
        if identity["role"] == "owner":
            return {"session": active}
        return {"session": active, "demo": identity["demo"], "register": identity["register"]}
    user = auth.authorize(session, op)
    if op == "logout":
        auth.logout(session)
        return {}
    if op == "members":
        return {"members": auth.members(session)}
    if op == "invite":
        return auth.invitation(session, body.get("name"), body.get("role"),
                               demo=body.get("demo"), register=body.get("register"))
    if op == "revoke":
        auth.revoke(session, body.get("id"))
        return {}
    demo, reg = body.get("demo"), body.get("register")
    if type(demo) is not bool or reg not in REGISTERS:
        raise ValueError("Select a workspace and audience.")
    if user["role"] != "owner" and (demo is not user["demo"] or reg != user["register"]):
        raise PermissionError("Use the workspace and audience on your invitation.")
    home = server.home / ("example" if demo else "writing")
    if home.is_symlink():
        raise ValueError("Choose a private local folder.")
    home.mkdir(mode=0o700, exist_ok=True)
    return workspace(server, user, home, reg, demo, op, body)


def workspace(server, user, home, reg, demo, op, body):
    actor = user["id"]
    if op in ("compare", "vote"):
        return trials.action(home, reg, demo, op, body, actor)
    if op in ("state", "advise"):
        scoped = user["role"] != "owner"
        if not demo and not scoped:
            check_due(home, datetime.now())
        data = studio.state(home, reg, demo, scoped=scoped)
        if op == "state":
            history = records(home, reg)
            folder = str(home.relative_to(Path.home())) if server.home == default_home() else "Custom local folder / "+home.name
            path = home.absolute()
            if path.is_relative_to(Path.home()):
                path = Path("~") / path.relative_to(Path.home())
            return dict(data, user=user, demo=demo, register=reg, location=folder,
                        storagePath=str(path) if user["role"] == "owner" else None,
                        permissions=access.allowed(user["role"]), history=history,
                        advice=[r for r in history if r["op"] == "advise" and r["candidate"] == data["candidate"]],
                        trials=trials.state(home, reg, demo, actor))
        if (not any(r["id"] == body.get("id") for r in data["queue"])
                or body.get("candidate") != data["candidate"]
                or body.get("decision") not in ("approve", "reject", "defer")):
            raise ValueError("Reload to review the current proposal.")
        result = {}
    else:
        result = studio.action(home, reg, demo, op, body, actor)
    if op in ("advise", "review", "undo", "correct"):
        event = {key: str(body.get(key, ""))[:180] for key in ("candidate", "id", "decision")}
        records(home, reg, dict(event, name=user["name"], role=user["role"], op=op,
                                time=datetime.now().isoformat(timespec="minutes")))
    if op in ("erase", "reset"):
        server.access.workspace_cleared(demo)
        reset_aux(home)
    return result


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # Keep browser requests and private writing out of terminal logs.

    def reply(self, status, data, mime="application/json"):
        if isinstance(data, dict):
            data = json.dumps(data, ensure_ascii=True, allow_nan=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime+"; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Content-Security-Policy", "default-src 'self'; base-uri 'none'; "
                         "object-src 'none'; frame-ancestors 'none'; form-action 'none'; "
                         "img-src 'self' data:; style-src 'self'; connect-src 'self'")
        self.end_headers()
        self.wfile.write(data)

    def permitted(self):
        return self.headers.get_all("Host") == [self.server.origin[7:]]

    def do_GET(self):
        if not self.permitted():
            return self.reply(403, {})
        url = self.path.split("?", 1)[0]
        path = self.server.files.get(url)
        if not path or path.is_symlink() or not path.is_file() or path.parent.is_symlink():
            return self.reply(404, {})
        self.reply(200, path.read_bytes(), MIME[path.suffix])

    def payload(self):
        length = int(self.headers.get("Content-Length", "-1"))
        if (self.headers.get_content_type() != "application/json" or not 0 < length <= LIMIT
                or self.headers.get("Transfer-Encoding")):
            raise ValueError
        data = json.loads(self.rfile.read(length).decode("utf8"))
        if type(data) is not dict:
            raise ValueError
        return data

    def do_POST(self):
        if not self.permitted() or self.headers.get_all("Origin") != [self.server.origin]:
            return self.reply(403, {"error": "Use this device’s Studio window."})
        if not self.path.startswith("/api/"):
            return self.reply(404, {})
        try:
            body = self.payload()
        except (ValueError, RecursionError):
            return self.reply(400, {"error": "Send a valid request under 8 MiB."})
        try:
            session = self.headers.get("X-Studio", "")
            with self.server.lock:
                response = dispatch(self.server, session, self.path[5:], body)
        except PermissionError:
            return self.reply(403, {"error": "Access denied. Check your role or sign in again."})
        except (UnicodeError, TypeError, KeyError, RecursionError, OverflowError):
            return self.reply(400, {"error": "Check your selections and text."})
        except ValueError as error:
            return self.reply(400, {"error": str(error) or "Check the input."})
        except Exception:
            return self.reply(500, {"error": "Could not read or save the local workspace. Check the data folder."})
        self.reply(200, response)


def make_server(home, port):
    if home.is_symlink() or home.resolve().is_relative_to(ROOT):
        raise ValueError("Use a separate local folder outside the source tree.")
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    if os.name == "posix" and (home.stat().st_mode & 0o077 or home.stat().st_uid != os.getuid()):
        raise ValueError("Use an owner-only local folder.")
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.origin = "http://127.0.0.1:" + str(server.server_port)
    server.home, server.access, server.lock = home, access.Access(home), Lock()
    assets = ROOT / "studio"
    server.files = {"/"+page: assets / "index.html" for page in ROUTES}
    server.files["/media/mark.svg"] = ROOT / "media/mark.svg"
    for name in ("main.js", "start.js", "visual.js", "base.css", "profile.css", "profile.js",
                 "desks.js", "desks.css", "compare.js", "compare.css", "team.js", "team.css"):
        server.files["/studio/"+name] = assets / name
    return server


def monitor(server, pid):
    minute = None
    while True:
        if pid and pid != os.getppid():
            server.shutdown()
            return
        now = datetime.now()
        if now.minute != minute:
            minute = now.minute
            try:
                with server.lock:
                    folder = server.home / "writing"
                    if folder.is_dir() and not folder.is_symlink():
                        check_due(folder, now)
            except (OSError, ValueError):
                print("Weekly check paused. Open Studio to review the local workspace.", file=sys.stderr)
        time.sleep(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--data-dir", type=Path, default=default_home())
    parser.add_argument("--url-file", type=Path)
    parser.add_argument("--parent-pid", type=int)
    options = parser.parse_args()
    os.umask(0o077)
    with make_server(options.data_dir, options.port) as server, weekly.locked(server.home):
        url = server.origin + "/#" + server.access.create_owner_token()
        if options.url_file:
            with options.url_file.open("x") as output:
                output.write(url)
        else:
            print("Open this one-time owner link on this computer. Keep it private.", flush=True)
            print(url, flush=True)
        Thread(target=monitor, args=(server, options.parent_pid), daemon=True).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
