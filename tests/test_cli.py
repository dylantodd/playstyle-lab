import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run_cli(*args):
    return subprocess.run(
        [sys.executable, "-m", "playstyle", *args],
        cwd=ROOT, capture_output=True, text=True, timeout=10,
    )


class CommandTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "private file.json"

    def test_default_report(self):
        result = run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        for expected in ["Synthetic library", "example-1", "1,000 h", "85%", "50%", "Factorio", "95%"]:
            self.assertIn(expected, result.stdout)

    def test_json_is_machine_readable_and_keeps_full_precision(self):
        result = run_cli("--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertTrue(data["synthetic"])
        self.assertEqual(data["time_coverage"], 0.85)
        self.assertEqual(data["played"][0]["title"], "RimWorld")
        self.assertEqual(len(data["played"]), 4)

    def test_unknown_time_does_not_display_as_zero(self):
        data = {"schema_version": 1, "source": "steam", "synthetic": False,
                "games": [{"source_game_id": "1", "minutes": None}]}
        self.path.write_text(json.dumps(data), encoding="utf-8-sig")
        result = run_cli("--library", self.path)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Recorded time   Unavailable", result.stdout)
        self.assertIn("Catalog coverage: Unavailable", result.stdout)
        self.assertNotIn("Synthetic library", result.stdout)
        output = run_cli("--library", self.path, "--json")
        self.assertIsNone(json.loads(output.stdout)["title_coverage"])

    def test_control_characters_do_not_reach_the_terminal(self):
        data = {"schema_version": 1, "source": "steam", "synthetic": True,
                "games": [{"source_game_id": "1", "title": "A\x1b[2J\nB", "minutes": 61}]}
        self.path.write_text(json.dumps(data), encoding="utf-8")
        result = run_cli("--library", self.path)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("1 h 1 min", result.stdout)
        self.assertNotIn("\x1b", result.stdout)

    def test_unreadable_or_invalid_inputs_fail_without_leaking_paths_or_content(self):
        for raw in [None, b'{"secret":', b'{"secret":1, "secret":2}', b'[]', b'\xff']:
            with self.subTest(raw=raw):
                if raw is not None:
                    self.path.write_bytes(raw)
                result = run_cli("--catalog", self.path)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertIn("catalog", result.stderr)
                for sensitive in ["private file", "secret", "Traceback"]:
                    self.assertNotIn(sensitive, result.stderr)
