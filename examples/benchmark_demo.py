"""Run a tiny deterministic MiniMAPD benchmark sweep and write CSV results.

Run from the repo root:

    python examples/benchmark_demo.py

The output defaults to ``outputs/benchmark_results.csv``. This is an
educational smoke benchmark, not a research comparison.
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
from pathlib import Path
from typing import Iterable, List

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from minimapd import Agent, GridMap, RandomTaskGenerator, Simulator  # noqa: E402


WAREHOUSE = [
    "...........",
    ".###.###.#.",
    ".###.###.#.",
    "...........",
    ".###.###.#.",
    ".###.###.#.",
    "...........",
]

START_CELLS = [(0, 0), (0, 10), (3, 0), (6, 0), (6, 10)]

FIELDNAMES = [
    "seed",
    "agent_count",
    "spawn_probability",
    "timesteps",
    "completed_tasks",
    "pending_tasks",
    "failed_plans",
    "average_service_time",
    "throughput",
]


def build_simulator(agent_count: int, spawn_probability: float, seed: int) -> Simulator:
    """Create one reproducible benchmark simulator."""
    if agent_count < 1 or agent_count > len(START_CELLS):
        raise ValueError(f"agent_count must be between 1 and {len(START_CELLS)}")

    grid = GridMap.from_ascii(WAREHOUSE)
    start_cells = START_CELLS[:agent_count]
    agents = [Agent(agent_id + 1, cell) for agent_id, cell in enumerate(start_cells)]

    pickup_cells = [
        cell for cell in grid.free_cells()
        if cell not in start_cells and cell[1] in (2, 5, 8)
    ]
    delivery_cells = [
        cell for cell in grid.free_cells()
        if cell not in start_cells and cell[1] in (3, 6, 9)
    ]
    task_generator = RandomTaskGenerator(
        pickup_cells,
        delivery_cells,
        spawn_probability=spawn_probability,
        seed=seed,
    )
    return Simulator(grid, agents, task_generator)


def run_trial(agent_count: int, spawn_probability: float, seed: int, timesteps: int) -> dict:
    """Run one benchmark configuration and return a CSV-ready row."""
    sim = build_simulator(agent_count, spawn_probability, seed)
    sim.run(timesteps)
    metrics = sim.metrics()
    return {
        "seed": seed,
        "agent_count": agent_count,
        "spawn_probability": spawn_probability,
        "timesteps": timesteps,
        "completed_tasks": metrics["completed_tasks"],
        "pending_tasks": metrics["pending_tasks"],
        "failed_plans": metrics["failed_plans"],
        "average_service_time": round(metrics["average_service_time"], 3),
        "throughput": round(metrics["throughput"], 4),
    }


def run_sweep(
    timesteps: int = 50,
    seeds: Iterable[int] = (1, 2, 3),
    agent_counts: Iterable[int] = (2, 5),
    spawn_probabilities: Iterable[float] = (0.1, 0.2, 0.35),
) -> List[dict]:
    """Run a small sweep over seeds, agent counts, and task rates."""
    rows = []
    for agent_count in agent_counts:
        for spawn_probability in spawn_probabilities:
            for seed in seeds:
                rows.append(run_trial(agent_count, spawn_probability, seed, timesteps))
    return rows


def write_csv(rows: List[dict], output_path: Path) -> None:
    """Write benchmark rows, creating the output directory if needed."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Run a tiny MiniMAPD benchmark sweep.")
    parser.add_argument(
        "--output",
        default="outputs/benchmark_results.csv",
        help="CSV path to write, relative to the repo root",
    )
    parser.add_argument("--timesteps", type=int, default=50)
    return parser.parse_args(argv)


def main(argv=None) -> None:
    args = parse_args(argv)
    output_path = Path(args.output)
    if not output_path.is_absolute():
        output_path = REPO_ROOT / output_path

    rows = run_sweep(timesteps=args.timesteps)
    write_csv(rows, output_path)

    best = max(rows, key=lambda row: row["throughput"])
    print(f"Wrote {len(rows)} benchmark rows to {output_path}")
    print(
        "Best throughput: "
        f"{best['throughput']:.4f} tasks/timestep "
        f"(agents={best['agent_count']}, spawn={best['spawn_probability']}, seed={best['seed']})"
    )


if __name__ == "__main__":
    main()
