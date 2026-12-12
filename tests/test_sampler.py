import tempfile
import unittest
from pathlib import Path

from jsample.sampler import (
    SampleError,
    balance_report,
    iter_records,
    label_counts,
    reservoir_sample,
    split_records,
    write_jsonl,
)
from jsample.store import connect, label_histogram, recent_runs, record_run


def make_records(count, labels=("cat", "dog")):
    return [{"id": i, "label": labels[i % len(labels)]} for i in range(count)]


class ReservoirSampleTest(unittest.TestCase):
    def test_same_seed_same_sample(self):
        records = make_records(50)
        self.assertEqual(
            reservoir_sample(records, 10, 42),
            reservoir_sample(records, 10, 42),
        )

    def test_different_seed_changes_sample(self):
        records = make_records(60)
        self.assertNotEqual(
            reservoir_sample(records, 12, 1),
            reservoir_sample(records, 12, 2),
        )

    def test_sample_capped_by_available(self):
        self.assertEqual(len(reservoir_sample(make_records(5), 20, 7)), 5)

    def test_negative_size_is_rejected(self):
        with self.assertRaises(SampleError):
            reservoir_sample(make_records(3), -1, 0)


class BalanceReportTest(unittest.TestCase):
    def test_counts_and_shares(self):
        report = balance_report(make_records(10))
        self.assertEqual(report["total"], 10)
        self.assertEqual(report["labels"], {"cat": 5, "dog": 5})
        self.assertEqual(report["shares"]["cat"], 0.5)

    def test_missing_label_field(self):
        counts = label_counts([{"id": 1}, {"id": 2, "label": "cat"}])
        self.assertEqual(counts, {"cat": 1, "unlabeled": 1})

    def test_empty_input(self):
        self.assertEqual(balance_report([]), {"total": 0, "labels": {}})


class SplitTest(unittest.TestCase):
    def test_split_sizes(self):
        train, test = split_records(make_records(20), 0.75, 3)
        self.assertEqual(len(train), 15)
        self.assertEqual(len(test), 5)

    def test_split_rejects_bad_ratio(self):
        with self.assertRaises(SampleError):
            split_records(make_records(4), 1.5, 0)


class FileTest(unittest.TestCase):
    def test_round_trip(self):
        records = make_records(6)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.jsonl"
            self.assertEqual(write_jsonl(path, records), 6)
            self.assertEqual(list(iter_records(path)), records)

    def test_bad_line_reports_number(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "broken.jsonl"
            path.write_text('{"id": 1}\nnot json\n', encoding="utf-8")
            with self.assertRaises(SampleError) as ctx:
                list(iter_records(path))
            self.assertIn("line 2", str(ctx.exception))

    def test_missing_file(self):
        with self.assertRaises(SampleError):
            list(iter_records("/nonexistent/nope.jsonl"))


class StoreTest(unittest.TestCase):
    def test_run_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            conn = connect(Path(tmp) / "runs.sqlite")
            try:
                run_id = record_run(conn, "data.jsonl", 42, 4, make_records(4))
                self.assertEqual(label_histogram(conn, run_id), {"cat": 2, "dog": 2})
                self.assertEqual(recent_runs(conn)[0]["seed"], 42)
            finally:
                conn.close()
