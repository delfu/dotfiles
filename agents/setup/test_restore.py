"""Offline tests for the opt-in skills installer."""

import hashlib
import io
import json
import os
import shlex
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from . import restore


class RestoreTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="skills test ")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)

    def test_dry_run_creates_nothing(self):
        with patch.object(restore, "build_skills", side_effect=AssertionError):
            restore.install(self.home, dry_run=True)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_bad_download_cannot_extract_files(self):
        archive = self.home / "source.tar.gz"
        with tarfile.open(archive, "w:gz") as bundle:
            entry = tarfile.TarInfo("root/../outside")
            entry.size = 1
            bundle.addfile(entry, io.BytesIO(b"x"))
        with self.assertRaisesRegex(ValueError, "checksum"):
            restore.unpack(archive, self.home / "out", "wrong")
        with self.assertRaisesRegex(ValueError, "Invalid archive"):
            restore.unpack(archive, self.home / "out", hashlib.sha256(archive.read_bytes()).hexdigest())
        self.assertFalse((self.home / "outside").exists())

    def test_hook_is_quoted_and_appended_once(self):
        path = self.home / "hooks.json"
        existing = {"matcher": "Bash", "hooks": [{"command": "true", "type": "command"}]}
        path.write_text(json.dumps({"hooks": {"PostToolUse": [existing]}, "description": "custom"}))
        helper = self.home / "hooks/ecc-checks.py"
        result = restore.hook_config(path, "python3", helper)
        config = json.loads(result)
        self.assertEqual(config["description"], "custom")
        first, second = config["hooks"]["PostToolUse"]
        self.assertEqual(first, existing)
        self.assertEqual(second["matcher"], "^apply_patch$")
        self.assertEqual(shlex.split(second["hooks"][0]["command"])[-1], str(helper))
        path.write_text(result)
        self.assertIsNone(restore.hook_config(path, "python3", helper))

    def test_restore_preserves_local_files_and_skips_visualize(self):
        codex = self.home / ".codex"
        codex.mkdir()
        other = self.home / ".agents/skills/work/SKILL.md"
        other.parent.mkdir(parents=True)
        other.write_text("local")
        settings = codex / "config.toml"
        settings.write_text("# personal")
        (codex / "AGENTS.md").write_text("original")

        def fixture(source, skills):
            (skills / "ecc-test").mkdir(parents=True)
            (skills / "ecc-test/SKILL.md").write_text("fixture")

        with patch.dict(os.environ, {"CODEX_HOME": str(codex)}), patch.object(
            restore.ecc, "build", side_effect=fixture
        ), patch.object(restore, "fetch") as fetch, patch.object(
            restore.subprocess, "run", side_effect=AssertionError
        ):
            for _ in range(2):
                restore.install(self.home, dry_run=False, visualize=False)
            self.assertEqual(fetch.call_count, 2)
            self.assertEqual(fetch.call_args.args[1], "WorldFlowAI/everything-claude-code")
        self.assertEqual(settings.read_text(), "# personal")
        self.assertEqual(other.read_text(), "local")
        self.assertTrue((codex / "AGENTS.md").is_symlink())
        self.assertIn("Automatic skill selection", (codex / "AGENTS.md").read_text())
        self.assertTrue((codex / "agents/ecc-planner.toml").exists())
        self.assertTrue((self.home / ".agents/skills/ecc-plan/SKILL.md").is_file())
        self.assertFalse((self.home / ".agents/skills/visualize-studio").exists())
        backups = list((self.home / ".agents").glob(".previous-*"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(next(backups[0].iterdir()).read_text(), "original")
