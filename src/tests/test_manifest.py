import tempfile
import unittest
from pathlib import Path

from mcmm.utils.manifest import (
    FIELDS, EMPTY, _cell, read_manifest, write_manifest, sha512_of
)
from tests.test_detectors import _make_jar
import json


class CellTest(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(_cell(None), EMPTY)
        self.assertEqual(_cell(""), EMPTY)
        self.assertEqual(_cell("undefined"), EMPTY)
        self.assertEqual(_cell("Undefined"), EMPTY)

    def test_tab_stripping(self):
        self.assertEqual(_cell("foo\tbar"), "foo bar")
        self.assertEqual(_cell("foo\nbar"), "foo bar")

    def test_normal(self):
        self.assertEqual(_cell("sodium"), "sodium")


class ManifestRoundTripTest(unittest.TestCase):
    def test_write_and_read(self):
        with tempfile.TemporaryDirectory() as td:
            mods_dir = Path(td) / "mods"
            mods_dir.mkdir()
            _make_jar(mods_dir / "sodium.jar", {
                "fabric.mod.json": json.dumps({
                    "id": "sodium", "name": "Sodium",
                    "version": "0.9.4", "environment": "*"
                }).encode()
            })
            out = Path(td) / "reqs.txt"
            n = write_manifest(str(mods_dir), out, "fabric", "26.2")
            self.assertEqual(n, 1)

            instance, rows = read_manifest(out)
            self.assertEqual(instance["loader"], "fabric")
            self.assertEqual(instance["mc"], "26.2")
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["id"], "sodium")
            self.assertEqual(rows[0]["file"], "sodium.jar")
            self.assertEqual(rows[0]["sha512"], sha512_of(mods_dir / "sodium.jar"))

    def test_malformed_line_skipped(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad.txt"
            p.write_text("# mcmm requirements v1\n# instance\t-\t-\n# " + "\t".join(FIELDS)
                         + "\nshort\tline\n", encoding="utf-8")
            _, rows = read_manifest(p)
            self.assertEqual(rows, [])


class Sha512Test(unittest.TestCase):
    def test_deterministic(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "x.bin"
            p.write_bytes(b"hello world")
            a = sha512_of(p)
            b = sha512_of(p)
            self.assertEqual(a, b)
            self.assertEqual(len(a), 128)  # sha512 hex