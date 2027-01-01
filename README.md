# jsample-cli

`jsample` draws a reproducible random sample from a JSONL dataset, reports
label balance, and can keep a run history in sqlite. Log archives that grow by
a few hundred thousand lines a day are the usual input.

## Quick start

```
python -m jsample.cli data.jsonl --n 500 --seed 42
```

From a clone, the console script does the same job:

```
git clone https://github.com/ulupovz85/jsample-cli
cd jsample-cli
python -m pip install --editable .
jsample data.jsonl --n 500 --seed 42
```

## Determinism

The same file, `--n` and `--seed` always produce the same sample, so a split
can be recreated on another machine without shipping the sampled file.

## Flags

| Flag | Default | Meaning |
| --- | --- | --- |
| `source` | required | input `.jsonl` file, one object per line |
| `--n` | `100` | records to keep, capped by the file size |
| `--seed` | `0` | seed for the reservoir sampler and the split shuffle |
| `--field` | `label` | key used for balance counting, missing keys count as `unlabeled` |
| `--split` | unset | train ratio such as `0.8`, writes `<name>.train.jsonl` and `<name>.test.jsonl` |
| `--out` | unset | write the sampled records to this path |
| `--store` | unset | sqlite file that keeps one row per run plus the sampled payloads |
| `--json` | off | print the report as JSON instead of the summary |

## Output

The default report is one line per label with counts and shares:

```
$ jsample data.jsonl --n 500 --seed 42
sampled 500 of 48211 records
  error: 211 (42.20%)
  info: 198 (39.60%)
  warn: 91 (18.20%)
```

`--json` prints the same numbers for scripts:

```
{
  "available": 48211,
  "total": 500,
  "labels": {"error": 211, "info": 198, "warn": 91},
  "shares": {"error": 0.422, "info": 0.396, "warn": 0.182}
}
```

## Exit codes

- `0` sample written and report printed
- `2` unreadable input, bad JSON on a line, or a negative `--n`

## Tests

```
python -m unittest discover -s tests -v
```

The suite uses temp files and the stdlib only, so it runs offline.
