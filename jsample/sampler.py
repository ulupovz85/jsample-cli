"""Deterministic sampling helpers for JSONL datasets."""

import json
import random
from collections import Counter
from pathlib import Path


class SampleError(ValueError):
    """Raised when a dataset cannot be read or sampled."""


def iter_records(path):
    """Yield parsed objects from a JSONL file, skipping blank lines."""
    source = Path(path)
    if not source.exists():
        raise SampleError(f"missing dataset: {source}")
    with source.open("r", encoding="utf-8") as handle:
        for number, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError as exc:
                raise SampleError(f"line {number}: {exc.msg}") from exc


def label_of(record, field="label"):
    """Return the balance label for a record, defaulting to unlabeled."""
    value = record.get(field)
    if value is None:
        return "unlabeled"
    return str(value)


def reservoir_sample(records, n, seed):
    """Draw n records in a single pass with a fixed seed."""
    if n < 0:
        raise SampleError("sample size must be zero or greater")
    rng = random.Random(seed)
    reservoir = []
    for index, record in enumerate(records):
        if index < n:
            reservoir.append(record)
            continue
        swap = rng.randint(0, index)
        if swap < n:
            reservoir[swap] = record
    return reservoir


def label_counts(records, field="label"):
    """Count records per label and return the result sorted by name."""
    counter = Counter(label_of(record, field) for record in records)
    return dict(sorted(counter.items()))


def balance_report(records, field="label"):
    """Build totals, per label counts and shares for a sample."""
    counts = label_counts(records, field)
    total = sum(counts.values())
    if total == 0:
        return {"total": 0, "labels": {}}
    shares = {name: round(count / total, 4) for name, count in counts.items()}
    return {"total": total, "labels": counts, "shares": shares}


def split_records(records, ratio, seed):
    """Shuffle with the seed and cut the list into train and test parts."""
    if not 0 < ratio < 1:
        raise SampleError("ratio must be between 0 and 1")
    rng = random.Random(seed)
    shuffled = list(records)
    rng.shuffle(shuffled)
    cut = int(len(shuffled) * ratio)
    return shuffled[:cut], shuffled[cut:]


def write_jsonl(path, records):
    """Write records to a JSONL file and return how many were written."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, sort_keys=True) + "\n")
    return len(records)
