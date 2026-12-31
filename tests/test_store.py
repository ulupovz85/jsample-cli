import tempfile
import unittest
from pathlib import Path

from jsample.store import connect, label_histogram, recent_runs, record_run


def records(count):
    return [{"id": i, "label": "cat" if i % 2 == 0 else "dog"} for i in range(count)]


class StoreHistoryTest(unittest.TestCase):
    def test_histogram_matches_sample(self):
        with tempfile.TemporaryDirectory() as tmp:
            conn = connect(Path(tmp) / "runs.sqlite")
            try:
                run_id = record_run(conn, "data.jsonl", 42, 6, records(6))
                self.assertEqual(label_histogram(conn, run_id), {"cat": 3, "dog": 3})
            finally:
                conn.close()

    def test_recent_runs_newest_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            conn = connect(Path(tmp) / "runs.sqlite")
            try:
                record_run(conn, "first.jsonl", 1, 2, records(2))
                record_run(conn, "second.jsonl", 2, 4, records(4))
                runs = recent_runs(conn)
                self.assertEqual([row["source"] for row in runs], ["second.jsonl", "first.jsonl"])
                self.assertEqual(runs[0]["kept"], 4)
            finally:
                conn.close()
