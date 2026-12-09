import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from diskrep import main


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "cache").mkdir()
        (self.root / "cache" / "blob.bin").write_bytes(b"z" * 2048)

    def tearDown(self):
        self.tmp.cleanup()

    def test_table_output(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main([str(self.root), "--top", "5"])
        self.assertEqual(code, 0)
        self.assertIn("cache", out.getvalue())

    def test_json_output(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main([str(self.root), "--json"])
        self.assertEqual(code, 0)
        self.assertIn('"name": "cache"', out.getvalue())

    def test_snapshot_file_is_written(self):
        db = self.root / "snapshot.sqlite"
        with contextlib.redirect_stdout(io.StringIO()):
            code = main([str(self.root), "--db", str(db)])
        self.assertEqual(code, 0)
        self.assertTrue(db.exists())

    def test_missing_root_exits_one(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code = main([str(self.root / "absent")])
        self.assertEqual(code, 1)
        self.assertIn("not a directory", err.getvalue())

    def test_zero_top_exits_two(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code = main([str(self.root), "--top", "0"])
        self.assertEqual(code, 2)
        self.assertIn("positive integer", err.getvalue())


if __name__ == "__main__":
    unittest.main()
