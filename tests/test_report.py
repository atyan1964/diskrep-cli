import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from report import format_bytes, load_snapshot, scan, top_entries, write_snapshot


class FormatBytesTest(unittest.TestCase):
    def test_zero(self):
        self.assertEqual(format_bytes(0), "0 B")

    def test_kib(self):
        self.assertEqual(format_bytes(2048), "2.0 KiB")

    def test_mib(self):
        self.assertEqual(format_bytes(3 * 1024 * 1024), "3.0 MiB")


class ScanTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "alpha").mkdir()
        (self.root / "alpha" / "a.bin").write_bytes(b"x" * 4096)
        (self.root / "beta").mkdir()
        (self.root / "beta" / "nested").mkdir()
        (self.root / "beta" / "nested" / "b.bin").write_bytes(b"y" * 1024)
        (self.root / "loose.txt").write_text("not a directory")

    def tearDown(self):
        self.tmp.cleanup()

    def test_sorted_largest_first(self):
        entries = scan(self.root)
        self.assertEqual([item["name"] for item in entries], ["alpha", "beta"])
        self.assertEqual(entries[0]["bytes"], 4096)
        self.assertEqual(entries[0]["files"], 1)

    def test_min_bytes_filters_small_dirs(self):
        entries = scan(self.root, min_bytes=2048)
        self.assertEqual([item["name"] for item in entries], ["alpha"])

    def test_plain_files_are_ignored(self):
        names = [item["name"] for item in scan(self.root)]
        self.assertNotIn("loose.txt", names)

    def test_top_entries_rejects_zero(self):
        with self.assertRaises(ValueError):
            top_entries([], 0)
        self.assertEqual(len(top_entries(scan(self.root), 1)), 1)

    def test_snapshot_round_trip(self):
        db = self.root / "usage.db"
        entries = scan(self.root)
        write_snapshot(db, self.root, entries)
        self.assertEqual(load_snapshot(db, self.root), entries)


if __name__ == "__main__":
    unittest.main()
