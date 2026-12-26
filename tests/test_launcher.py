"""The local Mac app must not inherit a writer's files from the checkout."""

import os
import tempfile
import unittest
from pathlib import Path

from macos.package import copy_runtime


class MacBundleTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.source = Path(temp.name) / "source"
        self.runtime = Path(temp.name) / "runtime"
        self.files = {
            "voiceid/server.py", "voiceid/__init__.py", "studio/index.html",
            "studio/main.js", "studio/main.css", "media/mark.svg",
            "examples/edits.jsonl", "examples/studio.jsonl",
        }
        for relative in self.files | {
            "examples/private.jsonl", "examples/brief.json", "studio/notes.txt",
            "studio/debug.local.js", "studio/.secret.js", "voiceid/__pycache__/cli.pyc",
            "private/writing.txt", "voiceid/profile.json", "media/personal.svg",
        }:
            path = self.source / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("Example", encoding="utf-8")

    def test_exact_public_resources(self):
        copy_runtime(self.source, self.runtime)
        actual = {str(p.relative_to(self.runtime)) for p in self.runtime.rglob("*") if p.is_file()}
        self.assertEqual(actual, self.files)

    def test_missing_studio_prevents_build(self):
        (self.source / "studio/index.html").unlink()
        with self.assertRaises(ValueError):
            copy_runtime(self.source, self.runtime)
        self.assertFalse(self.runtime.exists())

    def test_symlinked_module_refused(self):
        (self.source / "voiceid/leak.py").symlink_to(self.source / "private/writing.txt")
        with self.assertRaises(ValueError):
            copy_runtime(self.source, self.runtime)

    def test_symlinked_folder_refused(self):
        (self.source / "studio").rename(self.source / "real")
        (self.source / "studio").symlink_to(self.source / "real", target_is_directory=True)
        with self.assertRaises(ValueError):
            copy_runtime(self.source, self.runtime)

    def test_missing_stylesheet_refused(self):
        (self.source / "studio/index.html").write_text('<link href="/studio/missing.css">')
        with self.assertRaises(ValueError):
            copy_runtime(self.source, self.runtime)

    def test_missing_script_dependency_refused(self):
        (self.source / "studio/main.js").write_text("import {read} from './missing.js'")
        with self.assertRaises(ValueError):
            copy_runtime(self.source, self.runtime)

    def test_never_merge_stale_files(self):
        self.runtime.mkdir()
        with self.assertRaises(FileExistsError):
            copy_runtime(self.source, self.runtime)


class InstallerTests(unittest.TestCase):
    def test_existing_unknown_folder_survives(self):
        from macos.package import install
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "Voice ID DNA.app"
            target.mkdir()
            staged = Path(tmp) / "staged"
            staged.mkdir()
            with self.assertRaises(ValueError):
                install(staged, target)
            self.assertTrue(target.exists())
            self.assertTrue(staged.exists())

    def test_first_install(self):
        from macos.package import install
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "Voice ID DNA.app"
            staged = Path(tmp) / "staged"
            staged.mkdir()
            install(staged, target)
            self.assertTrue(target.exists())
            self.assertFalse(staged.exists())

    @unittest.skipUnless(os.name == "posix", "POSIX file lock")
    def test_update_leaves_running_app_alone(self):
        import fcntl
        import plistlib
        from unittest.mock import patch
        from macos.package import install
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "Voice ID DNA.app"
            info = target / "Contents/Info.plist"
            info.parent.mkdir(parents=True)
            info.write_bytes(plistlib.dumps({"CFBundleIdentifier": "local.voiceiddna.studio"}))
            staged = Path(tmp) / "staged"
            staged.mkdir()
            with patch("macos.package.verify"), patch("builtins.print"), info.open("rb") as active:
                fcntl.flock(active, fcntl.LOCK_SH | fcntl.LOCK_NB)
                install(staged, target)
                self.assertTrue(info.exists())
                self.assertTrue(staged.exists())
            with patch("macos.package.verify"):
                install(staged, target)
                self.assertFalse(info.exists())
                self.assertFalse(staged.exists())
