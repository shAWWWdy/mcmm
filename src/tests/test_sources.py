import json
import unittest
from unittest.mock import patch, MagicMock

from mcmm.utils.sources import parse_search_output, get_versions


class ParseSearchOutputTest(unittest.TestCase):
    def test_empty(self):
        out = parse_search_output({"hits": [], "total_hits": 0}, suitable=False)
        self.assertIn("Nothing found", out)

    def test_basic(self):
        hits = {
            "hits": [{
                "title": "Sodium",
                "slug": "sodium",
                "environment": ["client_only"],
                "display_categories": ["fabric", "optimization"],
                "versions": ["1.16.5", "1.20.1", "1.21.1"],
            }],
            "total_hits": 1,
        }
        out = parse_search_output(hits, suitable=False)
        self.assertIn("Sodium", out)
        self.assertIn("sodium", out)
        self.assertIn("1 shown", out)

    def test_suitable_mode(self):
        hits = {"hits": [{
            "title": "Sodium", "slug": "sodium",
            "environment": ["client_only"],
            "display_categories": [], "versions": [],
        }], "total_hits": 1}
        out = parse_search_output(hits, suitable=True)
        self.assertIn("Sodium", out)
        self.assertNotIn("Versions", out)

    def test_no_versions_fallback(self):
        hits = {"hits": [{
            "title": "X", "slug": "x", "environment": ["*"],
            "display_categories": [], "versions": ["22w42a"],  # не цифры
        }], "total_hits": 1}
        out = parse_search_output(hits, suitable=False)
        self.assertIn("X", out)


class GetVersionsTest(unittest.TestCase):
    @patch("mcmm.utils.sources.__get")
    def test_params_encoded(self, mock_get):
        mock_get.return_value = []
        get_versions("sodium", "1.21.1", "fabric")
        mock_get.assert_called_once()
        args = mock_get.call_args
        self.assertIn("/project/sodium/version", args[0][0])
        params = args[0][1]
        self.assertEqual(params["loaders"], '["fabric"]')
        self.assertEqual(params["game_versions"], '["1.21.1"]')