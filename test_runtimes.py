"""Offline checks for the runtime defaults and package checklist."""

import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import install


class RuntimeTests(unittest.TestCase):
    def dry_run(self, selected):
        output = io.StringIO()
        with patch.object(install, "DRY_RUN", True), redirect_stdout(output), patch.object(
            install.subprocess, "Popen", side_effect=AssertionError("dry run started a process")
        ):
            install.install_runtimes(selected)
        return output.getvalue()

    def test_default_runtimes(self):
        commands = self.dry_run({"uv"})
        self.assertIn("nvm install 24", commands)
        self.assertIn("corepack install --global pnpm@10.33.2", commands)
        self.assertIn("uv python install 3.14 --default", commands)

    def test_deselecting_uv_skips_only_python(self):
        commands = self.dry_run(set())
        self.assertIn("nvm install 24", commands)
        self.assertIn("corepack install --global pnpm@10.33.2", commands)
        self.assertNotIn("uv python", commands)

    def test_package_menu_defaults_to_gh_without_graphite(self):
        with patch.object(install.sys.stdin, "isatty", return_value=True), patch.object(
            install.sys.stdout, "isatty", return_value=True
        ), patch.object(install.curses, "wrapper") as menu:
            install.install_choices(skip_skills=True)
        options = menu.call_args.args[2]
        self.assertIn("uv", options)
        self.assertIn("gh", menu.call_args.args[3])
        self.assertFalse({"graphite", "withgraphite/tap/graphite"}.intersection(options))

    def test_wrong_runtime_fails_verification(self):
        versions = ["/bin", "v24.12.0", "11.7.0", "10.33.2", "uv 0.13.8", "Python 3.15.2"]
        with (
            patch.object(install.subprocess, "check_output", side_effect=versions),
            patch.object(install.shutil, "which", return_value="/bin/example"),
            redirect_stdout(io.StringIO()),
            self.assertRaisesRegex(SystemExit, "python3"),
        ):
            install.verify_runtimes({"uv"})
