"""Command line entry point for the jsample tool."""

import argparse
import json
import sys
from pathlib import Path

from .sampler import (
    balance_report,
    iter_records,
    reservoir_sample,
    split_records,
    write_jsonl,
)
from .store import connect, label_histogram, record_run


def build_parser():
    parser = argparse.ArgumentParser(
        prog="jsample",
        description="Sample JSONL datasets with a fixed seed and report label balance.",
    )
    parser.add_argument("source", help="path to the input .jsonl file")
    parser.add_argument("--n", type=int, default=100, help="number of records to sample")
    parser.add_argument("--seed", type=int, default=0, help="seed for the random generator")
    parser.add_argument("--field", default="label", help="record key used for balance reporting")
    parser.add_argument("--split", type=float, default=None, help="write a train/test split with this train ratio")
    parser.add_argument("--out", default=None, help="write the sample to this .jsonl file")
    parser.add_argument("--store", default=None, help="sqlite file used to keep a run history")
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    return parser


def run(argv=None):
    args = build_parser().parse_args(argv)
    records = list(iter_records(args.source))
    sample = reservoir_sample(records, args.n, args.seed)
    report = balance_report(sample, args.field)
    report["source"] = str(args.source)
    report["requested"] = args.n
    report["available"] = len(records)
    if args.out:
        write_jsonl(args.out, sample)
        report["out"] = str(args.out)
    if args.split is not None:
        train, test = split_records(sample, args.split, args.seed)
        base = Path(args.out) if args.out else Path(args.source).with_suffix("")
        train_path = base.with_name(base.stem + ".train.jsonl")
        test_path = base.with_name(base.stem + ".test.jsonl")
        write_jsonl(train_path, train)
        write_jsonl(test_path, test)
        report["train"] = {"path": str(train_path), "count": len(train)}
        report["test"] = {"path": str(test_path), "count": len(test)}
    if args.store:
        conn = connect(args.store)
        try:
            run_id = record_run(conn, args.source, args.seed, args.n, sample, args.field)
            report["run_id"] = run_id
            report["stored"] = label_histogram(conn, run_id)
        finally:
            conn.close()
    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        shares = report.get("shares", {})
        print(f"sampled {report['total']} of {report['available']} records")
        for label, count in report.get("labels", {}).items():
            print(f"  {label}: {count} ({shares.get(label, 0.0):.2%})")
    return 0


def main():
    try:
        return run()
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
