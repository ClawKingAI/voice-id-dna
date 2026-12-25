"""Generate local schedules. Planning never installs or runs the job."""

from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import plistlib
import secrets
import shlex
import stat
import sys

from . import feedback, weekly

_DAYS = ('sunday', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday')
_STATUS = 'weekly-status.json'
_SCHEMA = 'voiceid.weekly.status.v1'
_UNSAFE = 'Use an existing, owner-controlled directory without links or shared write access.'


def _location(home):
    if os.name != 'posix':
        raise ValueError('Schedules require macOS or Linux.')
    if not isinstance(home, Path) or '..' in home.parts:
        raise ValueError(_UNSAFE)
    path = home.absolute()
    if not str(path).isprintable() or path == Path(path.anchor):
        raise ValueError(_UNSAFE)
    return path


def _check_members(fd):
    for name in (_STATUS, 'weekly.json', 'edits.jsonl', '.weekly.lock'):
        try:
            info = os.stat(name, dir_fd=fd, follow_symlinks=False)
        except FileNotFoundError:
            continue
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                or info.st_uid != os.getuid() or info.st_mode & 0o022):
            raise ValueError(_UNSAFE)
        if name == _STATUS:
            mode = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
            with os.fdopen(os.open(name, mode, dir_fd=fd), 'rb') as status:
                try:
                    saved = json.loads(status.read(2049))
                except (ValueError, RecursionError):
                    saved = None
            if not isinstance(saved, dict) or saved.get('schema') != _SCHEMA or info.st_size > 2048:
                raise ValueError('Move the unrelated weekly-status.json file before scheduling.')


@contextmanager
def _directory(home):
    """Walk components without following symlinks and keep the directory pinned."""
    path = _location(home)
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open(path.anchor, flags)
    try:
        for part in path.parts[1:]:
            child = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = child
        info = os.fstat(fd)
        if info.st_uid != os.getuid() or info.st_mode & 0o022:
            raise ValueError(_UNSAFE)
        _check_members(fd)
        yield fd
    except OSError:
        raise ValueError(_UNSAFE) from None
    finally:
        os.close(fd)


def _command(home, register):
    interpreter = Path(sys.executable)
    runner = Path(__file__).resolve().with_name('runner.py')
    if (not interpreter.is_absolute() or not interpreter.is_file()
            or not os.access(interpreter, os.X_OK) or runner.is_symlink() or not runner.is_file()):
        raise ValueError('Select a stable Python installation and a trusted checkout.')
    args = [str(interpreter), '-I', '-S', '-B', str(runner), str(home), register]
    if any(not arg.isprintable() or r'\%' in arg for arg in args):
        raise ValueError('Unsupported control characters or backslash-percent in a path.')
    return args


def plan(home: Path, register: str, day: str = 'monday', hour: int = 9) -> dict:
    """Return a launchd property list and a user crontab line for the same job."""
    feedback._register(register)
    if not isinstance(day, str) or day.lower() not in _DAYS or type(hour) is not int or not 0 <= hour <= 23:
        raise ValueError('Use a full weekday name and an hour from 0 to 23.')
    home = _location(home)
    with _directory(home):
        args = _command(home, register)
    weekday = _DAYS.index(day.lower())
    label = 'local.voiceid.weekly.' + sha256(os.fsencode(home)).hexdigest()[:16]
    config = {
        'Label': label,
        'ProgramArguments': args,
        'StartCalendarInterval': {'Weekday': weekday, 'Hour': hour, 'Minute': 0},
        'Umask': 0o077,
    }
    command = shlex.join(args).replace('%', r'\%')
    cron = f'0 {hour} * * {weekday} {command} >/dev/null 2>&1\n'
    return {'label': label, 'plist': plistlib.dumps(config).decode('utf-8'), 'cron': cron}


def _receipt(fd, report):
    summary = {
        'schema': _SCHEMA,
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'ok': report is not None,
        'pending': len(report['rules']) if report is not None else None,
        'checked_finals': report['checked_finals'] if report is not None else None,
        'active_conflicts': len(report['active_conflicts']) if report is not None else None,
        'revision': report['revision'] if report is not None else None,
    }
    name = '.weekly-status-' + secrets.token_hex(16)
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW
    out = os.open(name, flags, 0o600, dir_fd=fd)
    try:
        with os.fdopen(out, 'w', encoding='utf-8') as stream:
            print(json.dumps(summary, sort_keys=True), file=stream)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, _STATUS, src_dir_fd=fd, dst_dir_fd=fd)
    except BaseException:
        os.unlink(name, dir_fd=fd)
        raise


def execute(home: Path, register: str) -> bool:
    """For the standalone process only. Pin the working folder during review."""
    feedback._register(register)
    with _directory(home) as fd:
        previous = os.open('.', os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fchdir(fd)
            try:
                report = weekly.run(Path('.'), register)
            except (ValueError, OSError):
                report = None
            _receipt(fd, report)
            return report is not None
        finally:
            os.fchdir(previous)
            os.close(previous)
