import importlib.util
import tempfile
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location("injury_server", Path(__file__).parents[1] / "server.py")
server = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(server)


class MetricsTests(unittest.TestCase):
    def test_default_ppr_scoring(self):
        stats = {
            "passing_yards": 250, "passing_tds": 2, "interceptions": 1,
            "rushing_yards": 20, "rushing_tds": 1, "receptions": 5,
            "receiving_yards": 60, "receiving_tds": 1,
            "rushing_fumbles_lost": 1,
        }
        self.assertAlmostEqual(server.points_for(stats, {}), 30.0)

    def test_custom_half_ppr_and_passing_td(self):
        stats = {"passing_yards": 300, "passing_tds": 3, "receptions": 4, "receiving_yards": 40}
        scoring = {"pass_yd": 0.04, "pass_td": 6, "rec": 0.5, "rec_yd": 0.1}
        self.assertAlmostEqual(server.points_for(stats, scoring), 27.0)

    def test_percentile_ties_are_midranked(self):
        self.assertEqual(server.percentile([1, 2, 2, 3], 2), 50.0)

    def test_positions_are_normalized(self):
        self.assertEqual(server.position_key("DEF"), "DST")
        self.assertEqual(server.position_key("RB"), "RB")
        self.assertEqual(server.position_key("OL"), "OTHER")

    def test_cache_respects_configured_directory(self):
        old_cache = server.CACHE
        try:
            with tempfile.TemporaryDirectory() as tmp:
                server.CACHE = Path(tmp)
                raw = b"test-source"
                original_fetch = server.fetch
                server.fetch = lambda url: raw
                try:
                    self.assertEqual(server.cached("fixture.csv", "https://example.invalid/data", 60), raw)
                    self.assertEqual((Path(tmp) / "fixture.csv").read_bytes(), raw)
                finally:
                    server.fetch = original_fetch
        finally:
            server.CACHE = old_cache


if __name__ == "__main__":
    unittest.main()
