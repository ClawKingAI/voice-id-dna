"""Build a fresh application runtime with only source and fictional fixtures."""

from pathlib import Path
import platform
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile
import uuid

_REQUIRED = {
    "voiceid/server.py", "voiceid/__init__.py", "studio/index.html",
    "media/mark.svg", "examples/edits.jsonl", "examples/studio.jsonl",
}
_ALLOWED = {
    "voiceid": r"[a-zA-Z_][a-zA-Z_0-9]*\.py",
    "studio": r"[a-zA-Z0-9_-]+\.(?:css|js|html)",
    "media": r"mark\.svg",
    "examples": r"(?:edits|studio)\.jsonl",
}


def check_dependencies(root: Path, paths: set[str]) -> None:
    """Check the static links and ES module imports used by this studio."""
    html = (root / "studio/index.html").read_text(encoding="utf-8")
    required = set(re.findall(r"""(?:href|src)=["']/(studio/[^"']+)["']""", html))
    for relative in paths:
        if relative.endswith(".js"):
            script = (root / relative).read_text(encoding="utf-8")
            modules = re.findall(r"""(?:from|import)\s*["']\./([^"']+\.js)["']""", script)
            required.update("studio/" + module for module in modules)
    if missing := required - paths:
        raise ValueError("Missing studio assets. Restore " + ", ".join(sorted(missing)))


def copy_runtime(root: Path, runtime: Path) -> None:
    paths = set()
    for folder, pattern in _ALLOWED.items():
        source = root / folder
        if source.is_symlink() or not source.is_dir():
            raise ValueError(f"Expected a source directory for {folder}")
        for path in source.iterdir():
            if not re.fullmatch(pattern, path.name):
                continue
            if path.is_symlink() or not path.is_file():
                raise ValueError("The application requires regular files")
            paths.add(path.relative_to(root).as_posix())
    if not _REQUIRED <= paths or not {".js", ".css"} <= {Path(p).suffix for p in paths}:
        raise ValueError("The app source is incomplete. Restore the full source folder.")
    check_dependencies(root, paths)
    runtime.mkdir()
    for relative in sorted(paths):
        target = runtime / relative
        target.parent.mkdir(exist_ok=True)
        shutil.copyfile(root / relative, target)


def install(staged: Path, target: Path) -> None:
    """Swap just our verified app. Leave data and any unrelated app alone."""
    if target.is_symlink():
        raise ValueError("Choose a destination without a linked app.")
    if not target.exists():
        staged.rename(target)
        return
    info = target / "Contents/Info.plist"
    if not info.is_file() or plistlib.loads(info.read_bytes()).get("CFBundleIdentifier") != "local.voiceiddna.studio":
        raise ValueError("A different app already uses this name. Choose a different folder.")
    verify(target)
    # LocalStudio holds a shared lock on this same file until its server exits.
    import fcntl
    with info.open("rb") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("Voice ID DNA is already open. Quit it before installing an update.")
            return
        replace(staged, target)


def replace(staged: Path, target: Path) -> None:
    previous = target.with_name(".VoiceID-" + uuid.uuid4().hex)
    target.rename(previous)
    try:
        staged.rename(target)
    except BaseException:
        previous.rename(target)
        raise
    shutil.rmtree(previous)


def verify(app: Path, *, staged: bool = False) -> None:
    # A sync provider may attach FinderInfo after installation. Check the signed
    # code and sealed resources in place. Require strict validation before moving.
    cmd = ["/usr/bin/codesign", "--verify", "--deep"]
    if staged:
        cmd.append("--strict")
    subprocess.run([*cmd, app], check=True)


def icon(source: Path, scratch: Path, output: Path) -> None:
    if source.is_symlink() or not source.is_file():
        raise ValueError("Restore the original application icon.")
    icons = scratch / "VoiceID.iconset"
    icons.mkdir()
    for size in (16, 32, 128, 256, 512):
        for factor, suffix in ((1, ""), (2, "@2x")):
            dest = icons / f"icon_{size}x{size}{suffix}.png"
            subprocess.run(["/usr/bin/sips", "-Z", str(size * factor), source, "--out", dest],
                           check=True, stdout=subprocess.DEVNULL)
    subprocess.run(["/usr/bin/iconutil", "-c", "icns", icons, "-o", output], check=True)


def build(destination: Path) -> None:
    root = Path(__file__).resolve().parents[1]
    mac = root / "macos"
    destination.mkdir(mode=0o700, parents=True, exist_ok=True)
    # Sign before Finder or sync services decorate a new bundle in Documents.
    # The replacement must stay on the same volume for an atomic rename.
    system_temp = Path(tempfile.gettempdir())
    scratch = system_temp if system_temp.stat().st_dev == destination.stat().st_dev else destination
    with tempfile.TemporaryDirectory(prefix=".voice-build-", dir=scratch) as tmp:
        stage = Path(tmp)
        app = stage / "Voice ID DNA.app"
        contents = app / "Contents"
        binary = contents / "MacOS/VoiceID"
        binary.parent.mkdir(parents=True)
        resources = contents / "Resources"
        resources.mkdir()
        copy_runtime(root, resources / "Runtime")
        icon(root / "media/mark.png", stage, resources / "VoiceID.icns")
        shutil.copyfile(mac / "Info.plist.in", contents / "Info.plist")
        subprocess.run(["/usr/bin/plutil", "-lint", "-s", contents / "Info.plist"], check=True)
        swift = ["/usr/bin/xcrun", "swiftc", "-target", platform.machine() + "-apple-macosx13.0"]
        subprocess.run([*swift, "-parse-as-library", "-O", *sorted(mac.glob("*.swift")), "-o", binary],
                       check=True)
        subprocess.run(["/usr/bin/codesign", "--sign", "-", "--timestamp=none", app], check=True)
        verify(app, staged=True)
        subprocess.run([binary, "--self-test"], check=True, timeout=55)
        install(app, destination / app.name)
        verify(destination / app.name)


if __name__ == "__main__":
    try:
        build(Path(sys.argv[1]).absolute())
    except (OSError, ValueError, subprocess.SubprocessError, plistlib.InvalidFileException) as exc:
        sys.exit(f"Could not build Voice ID DNA. {exc}")
