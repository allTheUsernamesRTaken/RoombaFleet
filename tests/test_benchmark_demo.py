"""Tests for the small benchmark example."""

import csv
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from examples.benchmark_demo import FIELDNAMES, run_sweep, write_csv  # noqa: E402


def test_benchmark_sweep_writes_csv_rows():
    rows = run_sweep(
        timesteps=5,
        seeds=(1,),
        agent_counts=(2,),
        spawn_probabilities=(0.2,),
    )

    assert len(rows) == 1
    row = rows[0]
    assert set(row) == set(FIELDNAMES)
    assert row["timesteps"] == 5
    assert row["agent_count"] == 2
    assert row["spawn_probability"] == 0.2
    assert row["completed_tasks"] >= 0
    assert row["throughput"] >= 0.0

    with tempfile.TemporaryDirectory() as tmpdir:
        output_path = Path(tmpdir) / "nested" / "benchmark_results.csv"
        write_csv(rows, output_path)
        with output_path.open(newline="", encoding="utf-8") as handle:
            saved_rows = list(csv.DictReader(handle))

    assert len(saved_rows) == 1
    assert saved_rows[0]["agent_count"] == "2"


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failures = 0
    for test in tests:
        try:
            test()
            print(f"PASS  {test.__name__}")
        except AssertionError as exc:
            failures += 1
            print(f"FAIL  {test.__name__}: {exc}")
    print(f"\n{len(tests) - failures}/{len(tests)} tests passed.")
    sys.exit(1 if failures else 0)
