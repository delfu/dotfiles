"""Offline tests for the skills installer."""

import curses
import hashlib
import io
import json
import os
import shlex
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import install

from . import restore


class ChecklistTests(unittest.TestCase):
    def choose(self, *keys, **options):
        screen = Mock()
        screen.getmaxyx.return_value = (8, 80)
        screen.getch.side_effect = keys
        with (
            patch.object(sys.stdin, "isatty", return_value=True),
            patch.object(sys.stdout, "isatty", return_value=True),
            patch.object(curses, "wrapper", lambda fn, *args: fn(screen, *args)),
        ):
            return install.install_choices(**options)

    def test_skill_defaults(self):
        _, _, skills = self.choose(10, 10)
        self.assertEqual(skills, restore.GUIDES | restore.SHORTCUTS | {restore.SUPPORT})
        _, _, local = self.choose(10, 10, dotfiles_only=True)
        self.assertEqual(local, restore.SHORTCUTS)

    def test_skip_or_clear_also_skips_links(self):
        skipped = self.choose(ord("a"), ord("a"), 10, skip_skills=True)
        cleared = self.choose(10, ord("a"), 10)
        for _, selected, skills in (skipped, cleared):
            self.assertNotIn("agents/skills", selected)
            self.assertFalse(skills)

    def test_one_ecc_toggle_controls_the_whole_bundle(self):
        for local_only in (False, True):
            with self.subTest(dotfiles_only=local_only):
                _, _, skills = self.choose(10, ord(" "), 10, dotfiles_only=local_only)
                self.assertEqual(skills, {"unslop-pr"})
                self.assertEqual(len(restore.choices(local_only)), 2 if local_only else 3)

    def test_choose_visualize_alone(self):
        _, _, skills = self.choose(ord("a"), curses.KEY_DOWN, ord(" "), 10, editor="vim")
        self.assertEqual(skills, {"visualize-studio"})

    def test_cancel_second_menu(self):
        with self.assertRaises(SystemExit) as stop:
            self.choose(10, ord("q"))
        self.assertEqual(stop.exception.code, 0)


@patch.dict(os.environ, {"CODEX_HOME": ""})
class RestoreTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="skills test ")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.skills = self.home / ".agents/skills"

    def test_dry_run_and_empty_selection_create_nothing(self):
        with patch.object(restore, "build_skills", side_effect=AssertionError):
            restore.install(self.home, dry_run=True, selected={"ecc-plan"})
            restore.install(self.home, dry_run=False, selected=set())
        self.assertEqual(list(self.home.iterdir()), [])

    def assert_only_skill(self, name):
        self.assertFalse((self.home / ".codex").exists())
        self.assertEqual(list(self.skills.parent.iterdir()), [self.skills])
        self.assertEqual(list(self.skills.iterdir()), [self.skills / name])
        self.assertTrue((self.skills / name / "SKILL.md").is_file())

    def test_shortcut_needs_no_downloads(self):
        with patch.object(restore, "fetch", side_effect=AssertionError), patch.object(
            restore.subprocess, "run", side_effect=AssertionError
        ):
            restore.install(self.home, dry_run=False, selected={"ecc-plan"})
        self.assert_only_skill("ecc-plan")

    def test_visualize_alone_skips_ecc(self):
        def fixture(folder, repo, revision, checksum, dest):
            dest.mkdir(parents=True)
            (dest / "SKILL.md").write_text("Visualize")

        with patch.object(restore, "fetch", side_effect=fixture) as fetch, patch.object(
            restore.shutil, "which", return_value="/bin/tool"
        ), patch.object(restore.subprocess, "check_output", side_effect=["24", "10.0"]), patch.object(
            restore.subprocess, "run"
        ):
            restore.install(self.home, dry_run=False, selected={"visualize-studio"})
        fetch.assert_called_once()
        self.assertEqual(fetch.call_args.args[1], "Aaryan1524/Visualize")
        self.assert_only_skill("visualize-studio")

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
        previous = self.skills / "ecc-plan/SKILL.md"
        previous.parent.mkdir()
        previous.write_text("previous plan")

        def fixture(folder, repo, revision, checksum, dest):
            guide = dest / "skills/coding-standards/SKILL.md"
            guide.parent.mkdir(parents=True)
            guide.write_text("# Coding standards\nFixture text")

        selected = {"ecc-coding-standards", "ecc-plan", restore.SUPPORT}
        with patch.object(restore, "fetch", side_effect=fixture) as fetch, patch.object(
            restore.subprocess, "run", side_effect=AssertionError
        ):
            for _ in range(2):
                restore.install(self.home, dry_run=False, selected=selected)
            self.assertEqual(fetch.call_count, 2)
            self.assertEqual(fetch.call_args.args[1], "WorldFlowAI/everything-claude-code")
        self.assertEqual(settings.read_text(), "# personal")
        self.assertEqual(other.read_text(), "local")
        self.assertEqual((codex / "AGENTS.md").read_text(), "original")
        self.assertTrue((codex / "agents/ecc-planner.toml").exists())
        self.assertTrue((self.skills / "ecc-plan/SKILL.md").is_file())
        self.assertIn("Fixture text", (self.skills / "ecc-coding-standards/SKILL.md").read_text())
        self.assertEqual(set(os.listdir(self.skills)), {"work", "ecc-plan", "ecc-coding-standards"})
        backups = list((self.home / ".agents").glob(".previous-*"))
        self.assertEqual(len(backups), 1)
        self.assertEqual((backups[0] / "skills-ecc-plan/SKILL.md").read_text(), "previous plan")

    def test_migrate_standard_hook_to_uv_without_replacing_custom_commands(self):
        path = self.home / "hooks.json"
        script = self.home / "hooks/ecc-checks.py"
        python = self.home / ".local/bin/python3"
        original = restore.hook_config(path, "/opt/homebrew/bin/python3", script)
        path.write_text(original)
        updated = restore.hook_config(path, python, script)
        self.assertIn(str(python), updated)
        path.write_text(updated)
        self.assertIsNone(restore.hook_config(path, python, script))
        path.write_text(original.replace("-I -S", "-S"))
        with self.assertRaises(ValueError):
            restore.hook_config(path, python, script)
