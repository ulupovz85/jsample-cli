"""jsample: deterministic sampling for JSONL datasets."""

from .sampler import (
    SampleError,
    balance_report,
    iter_records,
    label_counts,
    reservoir_sample,
    split_records,
    write_jsonl,
)

__version__ = "0.2.0"

__all__ = [
    "SampleError",
    "balance_report",
    "iter_records",
    "label_counts",
    "reservoir_sample",
    "split_records",
    "write_jsonl",
]
