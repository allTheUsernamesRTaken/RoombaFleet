"""Run the MiniMAPD benchmark sweep.

Command:

    python examples/benchmark_demo.py

The script saves raw per-seed results to ``outputs/benchmark_results.csv`` and
prints a small Markdown table that can be copied into the README.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from minimapd.benchmark import (  # noqa: E402
    format_summary_table,
    run_sweep,
    summarize_by_config,
    write_csv,
)


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Run a small MiniMAPD benchmark sweep.")
    parser.add_argument(
        "--output",
        default="outputs/benchmark_results.csv",
        help="CSV path to write, relative to the repo root",
    )
    parser.add_argument(
        "--timesteps",
        type=int,
        default=10,
        help="simulation timesteps per trial",
    )
    return parser.parse_args(argv)


def main(argv=None) -> None:
    args = parse_args(argv)
    output_path = Path(args.output)
    if not output_path.is_absolute():
        output_path = REPO_ROOT / output_path

    rows = run_sweep(timesteps=args.timesteps)
    write_csv(rows, output_path)
    summary = summarize_by_config(rows)

    print("MiniMAPD benchmark summary")
    print("==========================")
    print()
    print(format_summary_table(summary))
    print()
    print(f"Wrote {len(rows)} raw rows to {output_path}")
    print()
    print("Notes:")
    print("- throughput = completed tasks / total timesteps")
    print("- average completion time = created-to-delivered time for completed tasks")
    print("- this is a small teaching benchmark, not a research-grade evaluation")


if __name__ == "__main__":
    main()
