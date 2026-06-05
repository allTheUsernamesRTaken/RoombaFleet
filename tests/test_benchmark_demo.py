"""Tests for the small benchmark helpers."""

import csv
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from minimapd.benchmark import (  # noqa: E402
    DEFAULT_AGENT_COUNTS,
    FIELDNAMES,
    format_summary_table,
    run_sweep,
    summarize_by_config,
    write_csv,
)


def test_benchmark_sweep_writes_csv_rows():
    rows = run_sweep(
        timesteps=5,
        seeds=(1,),
        agent_counts=(5,),
        spawn_probabilities=(0.2,),
    )

    assert len(rows) == 1
    row = rows[0]
    assert set(row) == set(FIELDNAMES)
    assert row["timesteps"] == 5
    assert row["agent_count"] == 5
    assert row["spawn_probability"] == 0.2
    assert row["completed_tasks"] >= 0
    assert row["average_completion_time"] >= 0.0
    assert row["throughput"] >= 0.0
    assert row["runtime_seconds"] >= 0.0
    assert row["failed_plans"] >= 0
    assert row["replans"] >= 0

    with tempfile.TemporaryDirectory() as tmpdir:
        output_path = Path(tmpdir) / "nested" / "benchmark_results.csv"
        write_csv(rows, output_path)
        with output_path.open(newline="", encoding="utf-8") as handle:
            saved_rows = list(csv.DictReader(handle))

    assert len(saved_rows) == 1
    assert saved_rows[0]["agent_count"] == "5"


def test_default_benchmark_sweep_covers_required_agent_counts():
    rows = run_sweep(
        timesteps=1,
        seeds=(1,),
        spawn_probabilities=(0.1,),
    )

    assert {row["agent_count"] for row in rows} == set(DEFAULT_AGENT_COUNTS)
    assert set(DEFAULT_AGENT_COUNTS) == {5, 10, 20, 30}


def test_summary_table_is_readme_friendly():
    rows = [
        {
            "seed": 1,
            "agent_count": 5,
            "spawn_probability": 0.2,
            "timesteps": 5,
            "completed_tasks": 2,
            "average_completion_time": 4.0,
            "throughput": 0.4,
            "runtime_seconds": 0.02,
            "failed_plans": 1,
            "replans": 0,
        },
    ]

    table = format_summary_table(summarize_by_config(rows))

    assert "| agents | task rate |" in table
    assert "| 5 | 0.20 | 1 | 2.0 | 4.00 | 0.400 | 0.020 | 1.0 |" in table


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
