import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock
import urllib.error

from mcmm.utils.installers import download_file


class DownloadFileTest(unittest.TestCase):
    def _mock_response(self, content: bytes, url: str = "https://x/f.jar",
                       status: int = 200, headers: dict | None = None):
        resp = MagicMock()
        resp.read.side_effect = [content, b""]
        resp.headers.get.return_value = str(len(content))
        resp.__enter__ = lambda s: s
        resp.__exit__ = lambda s, *a: None
        return resp

    def test_basic_download(self):
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td) / "out.jar"
            content = b"fake jar content"
            with patch("mcmm.utils.installers.urllib.request.urlopen",
                       return_value=self._mock_response(content)):
                ok = download_file("https://x/f.jar", dest)
            self.assertTrue(ok)
            self.assertTrue(dest.exists())
            self.assertEqual(dest.read_bytes(), content)
            self.assertFalse((Path(td) / "out.jar.part").exists())

    def test_hash_mismatch(self):
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td) / "out.jar"
            with patch("mcmm.utils.installers.urllib.request.urlopen",
                       return_value=self._mock_response(b"content")):
                ok = download_file("https://x/f.jar", dest,
                                   sha512="0" * 128)
            self.assertFalse(ok)
            self.assertFalse(dest.exists())

    def test_http_error(self):
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td) / "out.jar"
            err = urllib.error.HTTPError("https://x", 404, "Not Found",
                                          {}, None)
            with patch("mcmm.utils.installers.urllib.request.urlopen",
                       side_effect=err):
                ok = download_file("https://x/f.jar", dest)
            self.assertFalse(ok)
            self.assertFalse(dest.exists())

    def test_hook_called(self):
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td) / "out.jar"
            content = b"x" * 1000
            calls = []
            def hook(n):
                calls.append(n)
            with patch("mcmm.utils.installers.urllib.request.urlopen",
                       return_value=self._mock_response(content)):
                download_file("https://x/f.jar", dest, hook=hook)
            self.assertGreater(len(calls), 0)
            self.assertEqual(sum(calls), len(content))