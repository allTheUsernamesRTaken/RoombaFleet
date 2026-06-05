"""Small benchmark helpers for the MiniMAPD simulator.

This is intentionally a light teaching benchmark. It runs a few reproducible
simulations, saves the raw rows to CSV, and prints a compact table that is easy
to paste into a README. It is not a research evaluation: the map is tiny, tasks
come from a simple random generator, and the planner is the simplified
Token Passing-style baseline used by the rest of this project.
"""

from __future__ import annotations

import csv
import time
from collections import defaultdict
from pathlib import Path
from typing import Dict, Iterable, List

from .agent import Agent
from .grid import Cell, GridMap
from .simulator import Simulator
from .task import RandomTaskGenerator


# A deliberately open teaching map. Earlier demos use shelf bottlenecks; for a
# benchmark with up to 30 parked agents, too many narrow aisles make this simple
# token planner spend most of its time proving routes impossible. The open map
# keeps the experiment fast while still exercising task assignment and planning.
BENCHMARK_WAREHOUSE = [
    "..........",
    "..........",
    "..........",
    "..........",
    "..........",
    "..........",
    "..........",
]

DEFAULT_AGENT_COUNTS = (5, 10, 20, 30)
DEFAULT_SPAWN_PROBABILITIES = (0.20, 0.45)
DEFAULT_SEEDS = (1, 2)

FIELDNAMES = [
    "seed",
    "agent_count",
    "spawn_probability",
    "timesteps",
    "completed_tasks",
    "average_completion_time",
    "throughput",
    "runtime_seconds",
    "failed_plans",
    "replans",
]


def choose_start_cells(grid: GridMap, agent_count: int) -> List[Cell]:
    """Pick deterministic starting cells around the perimeter."""
    preferred = [
        cell for cell in grid.free_cells()
        if cell[0] in (0, grid.n_rows - 1) or cell[1] in (0, grid.n_cols - 1)
    ]
    if agent_count > len(preferred):
        raise ValueError(f"benchmark map only has {len(preferred)} preferred starts")
    return preferred[:agent_count]


def build_simulator(agent_count: int, spawn_probability: float, seed: int) -> Simulator:
    """Create one reproducible simulator for a benchmark trial."""
    grid = GridMap.from_ascii(BENCHMARK_WAREHOUSE)
    start_cells = choose_start_cells(grid, agent_count)
    agents = [Agent(agent_id + 1, cell) for agent_id, cell in enumerate(start_cells)]

    # Task endpoints live away from the preferred parking cells. Throughput is
    # useful because it says how many requests finish per timestep; completion
    # time is useful because it says how long finished tasks waited in the
    # system. Looking at both is better than only counting completed tasks.
    pickup_cells = [
        cell for cell in grid.free_cells()
        if cell not in start_cells and cell[0] in (1, 2) and cell[1] in (2, 3, 4)
    ]
    delivery_cells = [
        cell for cell in grid.free_cells()
        if cell not in start_cells and cell[0] in (1, 2) and cell[1] in (5, 6, 7)
    ]
    task_generator = RandomTaskGenerator(
        pickup_cells=pickup_cells,
        delivery_cells=delivery_cells,
        spawn_probability=spawn_probability,
        seed=seed,
    )
    return Simulator(grid, agents, task_generator)


def run_trial(agent_count: int, spawn_probability: float, seed: int, timesteps: int) -> Dict[str, object]:
    """Run one simulation and return one CSV-ready row.

    Metric meanings:
    * completed_tasks: how many pickup-delivery requests finished.
    * average_completion_time: mean created-to-completed time for finished tasks.
    * throughput: completed_tasks / total timesteps.
    * runtime_seconds: wall-clock Python time spent running this trial.
    * failed_plans: how often the simplified planner could not find a route.
    * replans: kept for comparison; this toy simulator currently does none.
    """
    sim = build_simulator(agent_count, spawn_probability, seed)
    started = time.perf_counter()
    sim.run(timesteps)
    runtime_seconds = time.perf_counter() - started

    metrics = sim.metrics()
    return {
        "seed": seed,
        "agent_count": agent_count,
        "spawn_probability": spawn_probability,
        "timesteps": timesteps,
        "completed_tasks": metrics["completed_tasks"],
        "average_completion_time": round(metrics["average_completion_time"], 3),
        "throughput": round(metrics["throughput"], 4),
        "runtime_seconds": round(runtime_seconds, 4),
        "failed_plans": metrics["failed_plans"],
        "replans": metrics["replans"],
    }


def run_sweep(
    timesteps: int = 10,
    seeds: Iterable[int] = DEFAULT_SEEDS,
    agent_counts: Iterable[int] = DEFAULT_AGENT_COUNTS,
    spawn_probabilities: Iterable[float] = DEFAULT_SPAWN_PROBABILITIES,
) -> List[Dict[str, object]]:
    """Run a small sweep over seeds, fleet sizes, and task generation rates."""
    rows: List[Dict[str, object]] = []
    for agent_count in agent_counts:
        for spawn_probability in spawn_probabilities:
            for seed in seeds:
                rows.append(run_trial(agent_count, spawn_probability, seed, timesteps))
    return rows


def write_csv(rows: List[Dict[str, object]], output_path: Path) -> None:
    """Write raw benchmark rows, creating ``outputs/`` if it does not exist."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)


def summarize_by_config(rows: List[Dict[str, object]]) -> List[Dict[str, object]]:
    """Average repeated seeds for each (agent_count, spawn_probability)."""
    groups = defaultdict(list)
    for row in rows:
        key = (row["agent_count"], row["spawn_probability"])
        groups[key].append(row)

    summary = []
    for (agent_count, spawn_probability), group in sorted(groups.items()):
        n = len(group)
        summary.append({
            "agents": agent_count,
            "task_rate": spawn_probability,
            "seeds": n,
            "avg_completed": sum(row["completed_tasks"] for row in group) / n,
            "avg_completion_time": sum(row["average_completion_time"] for row in group) / n,
            "avg_throughput": sum(row["throughput"] for row in group) / n,
            "avg_runtime_seconds": sum(row["runtime_seconds"] for row in group) / n,
            "avg_failed_plans": sum(row["failed_plans"] for row in group) / n,
        })
    return summary


def format_summary_table(summary_rows: List[Dict[str, object]]) -> str:
    """Return a small README-friendly Markdown table."""
    lines = [
        "| agents | task rate | seeds | completed | avg completion | throughput | runtime (s) | failed plans |",
        "| ------ | --------- | ----- | --------- | -------------- | ---------- | ----------- | ------------ |",
    ]
    for row in summary_rows:
        lines.append(
            "| {agents} | {task_rate:.2f} | {seeds} | {avg_completed:.1f} | "
            "{avg_completion_time:.2f} | {avg_throughput:.3f} | "
            "{avg_runtime_seconds:.3f} | {avg_failed_plans:.1f} |".format(**row)
        )
    return "\n".join(lines)
