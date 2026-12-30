import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path

from mcmm.utils.detectors import read_mod_meta, listfunc


def _make_jar(path: Path, entries: dict[str, bytes]) -> None:
    with zipfile.ZipFile(path, "w") as z:
        for name, content in entries.items():
            z.writestr(name, content)


class ReadModMetaFabricTest(unittest.TestCase):
    def test_basic(self):
        with tempfile.TemporaryDirectory() as td:
            jar = Path(td) / "sodium.jar"
            _make_jar(jar, {
                "fabric.mod.json": json.dumps({
                    "id": "sodium",
                    "name": "Sodium",
                    "version": "mc26.2-0.9.4-fabric",
                    "depends": {"minecraft": ">=1.20"},
                    "environment": "client",
                }).encode()
            })
            meta = read_mod_meta(str(jar))
            self.assertEqual(meta["id"], "sodium")
            self.assertEqual(meta["name"], "Sodium")
            self.assertEqual(meta["loader"], "fabric")
            self.assertEqual(meta["side"], "client")
            self.assertEqual(meta["mc"], ">=1.20")


class ReadModMetaForgeTest(unittest.TestCase):
    def test_basic(self):
        with tempfile.TemporaryDirectory() as td:
            jar = Path(td) / "create.jar"
            _make_jar(jar, {
                "META-INF/mods.toml": b"""
[[mods]]
modId = "create"
displayName = "Create"
version = "6.0.10+mc1.21.1"

[dependencies.create]
modId = "minecraft"
versionRange = "[1.21.1]"
side = "BOTH"
"""
            })
            meta = read_mod_meta(str(jar))
            self.assertEqual(meta["id"], "create")
            self.assertEqual(meta["loader"], "forge")
            self.assertEqual(meta["side"], "both")

    def test_placeholder_version(self):
        with tempfile.TemporaryDirectory() as td:
            jar = Path(td) / "x.jar"
            _make_jar(jar, {
                "META-INF/mods.toml": b'[[mods]]\nmodId = "x"\nversion = "${file.jarVersion}"\n',
                "META-INF/MANIFEST.MF": b"Manifest-Version: 1.0\nImplementation-Version: 1.2.3\n",
            })
            meta = read_mod_meta(str(jar))
            self.assertEqual(meta["version"], "1.2.3")

    def test_missing_modid(self):
        with tempfile.TemporaryDirectory() as td:
            jar = Path(td) / "broken.jar"
            _make_jar(jar, {"META-INF/mods.toml": b"[[mods]]\nversion = \"1.0\"\n"})
            meta = read_mod_meta(str(jar))
            self.assertEqual(meta["id"], "Undefined")


class ReadModMetaMcmodTest(unittest.TestCase):
    def test_legacy(self):
        with tempfile.TemporaryDirectory() as td:
            jar = Path(td) / "legacy.jar"
            _make_jar(jar, {
                "mcmod.info": json.dumps({
                    "modList": [{"modid": "legacy", "name": "Legacy",
                                 "version": "1.0", "mcversion": "1.7.10"}]
                }).encode()
            })
            meta = read_mod_meta(str(jar))
            self.assertEqual(meta["id"], "legacy")
            self.assertEqual(meta["loader"], "forge")


class ReadModMetaFallbackTest(unittest.TestCase):
    def test_unknown_jar(self):
        with tempfile.TemporaryDirectory() as td:
            jar = Path(td) / "unknown.jar"
            _make_jar(jar, {"README.txt": b"not a mod"})
            meta = read_mod_meta(str(jar))
            self.assertEqual(meta["id"], "Undefined")
            self.assertEqual(meta["loader"], "Undefined")

    def test_bad_zip(self):
        with tempfile.TemporaryDirectory() as td:
            jar = Path(td) / "corrupt.jar"
            jar.write_bytes(b"not a zip")
            meta = read_mod_meta(str(jar))
            self.assertEqual(meta["id"], "Undefined")


class ListfuncTest(unittest.TestCase):
    def test_empty_dir(self):
        with tempfile.TemporaryDirectory() as td:
            rows = listfunc(td)
            self.assertEqual(rows, [])

        def test_basic(self):
            with tempfile.TemporaryDirectory() as td:
                jar = Path(td) / "create.jar"
                _make_jar(jar, {
                    "META-INF/mods.toml": b"""
    [[mods]]
    modId = "create"
    displayName = "Create"
    version = "6.0.10+mc1.21.1"

    [[dependencies.create]]
    modId = "minecraft"
    versionRange = "[1.21.1]"
    side = "BOTH"
    """
                })
                meta = read_mod_meta(str(jar))
                self.assertEqual(meta["id"], "create")
                self.assertEqual(meta["loader"], "forge")
                self.assertEqual(meta["side"], "both")