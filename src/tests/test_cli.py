import tempfile
import unittest
from pathlib import Path

from click.testing import CliRunner
from mcmm.__main__ import cli
from unittest.mock import patch


class CliSmokeTest(unittest.TestCase):
    def setUp(self):
        self.runner = CliRunner()

    def test_help(self):
        r = self.runner.invoke(cli, ["--help"])
        self.assertEqual(r.exit_code, 0)
        self.assertIn("MCMM", r.output)

    def test_version(self):
        r = self.runner.invoke(cli, ["--version"])
        self.assertEqual(r.exit_code, 0)
        self.assertIn("mcmm", r.output)

    def test_dir_missing(self):
        r = self.runner.invoke(cli, ["dir", "--dir", "/nonexistent"])
        self.assertNotEqual(r.exit_code, 0)

    def test_list_empty(self):
        with tempfile.TemporaryDirectory() as td:
            mods = Path(td) / "mods"
            mods.mkdir()
            with patch("mcmm.__main__.find_mods_dir", return_value=str(mods)):
                r = self.runner.invoke(cli, ["list", "--dir", td])
            self.assertEqual(r.exit_code, 0)

    def test_list_raw(self):
        with tempfile.TemporaryDirectory() as td:
            mods = Path(td) / "mods"
            mods.mkdir()
            (mods / "a.jar").write_bytes(b"x")

            with patch("mcmm.__main__.find_mods_dir", return_value=str(mods)):
                r = self.runner.invoke(cli, ["list", "--raw", "--dir", td])
            self.assertEqual(r.exit_code, 0)
            self.assertIn("a.jar", r.output)


    def test_install_requires_target_or_r(self):
        with tempfile.TemporaryDirectory() as td:
            mods = Path(td) / "mods"
            mods.mkdir()
            r = self.runner.invoke(cli, ["install", "--dir", td])
            # должен либо попросить target, либо выйти с ошибкой
            self.assertIn(r.exit_code, (0, 2))

    def test_uninstall_missing(self):
        with tempfile.TemporaryDirectory() as td:
            mods = Path(td) / "mods"
            mods.mkdir()
            r = self.runner.invoke(cli, ["uninstall", "nonexistent", "--dir", td])
            self.assertEqual(r.exit_code, 0)
            self.assertIn("Could not find", r.output)


if __name__ == "__main__":
    unittest.main()