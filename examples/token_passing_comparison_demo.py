"""Compare static MAPF planning with online simplified Token Passing-style MAPD.

Run it with:

    python examples/token_passing_comparison_demo.py

The two sections solve different but related problems:

* static prioritized planning: every agent has one known start and goal;
* online pickup-and-delivery: tasks appear over time, and idle agents reserve
  pickup-delivery paths through a simplified Token Passing-style token.

This is an educational comparison, not a benchmark or a research claim.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from minimapd import (  # noqa: E402
    Agent,
    GridMap,
    RandomTaskGenerator,
    Simulator,
    detect_collisions,
    prioritized_planning,
)


WAREHOUSE = [
    "...........",
    ".###.###.#.",
    ".###.###.#.",
    "...........",
    ".###.###.#.",
    ".###.###.#.",
    "...........",
]


def section(title: str) -> None:
    print("\n" + "=" * 64)
    print(title)
    print("=" * 64)


def run_static_prioritized_planning(grid: GridMap) -> None:
    section("Static prioritized planning")
    agents = {
        1: ((0, 0), (0, 10)),
        2: ((0, 10), (0, 0)),
        3: ((6, 0), (6, 10)),
        4: ((3, 0), (3, 10)),
        5: ((0, 4), (6, 4)),
    }
    result = prioritized_planning(grid, agents)
    print(result.message)
    print(f"success           : {result.metrics['success']}")
    print(f"agents planned    : {result.metrics['num_agents']}")
    print(f"total path length : {result.metrics['total_path_length']}")
    print(f"makespan          : {result.metrics['makespan']}")
    print(f"collisions        : {len(detect_collisions(result.paths))}")


def run_online_token_passing_style(grid: GridMap) -> None:
    section("Online pickup-and-delivery: simplified Token Passing-style")
    start_cells = [(0, 0), (0, 10), (3, 0), (6, 0), (6, 10)]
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
        spawn_probability=0.2,
        seed=3,
    )

    sim = Simulator(grid, agents, task_generator)
    sim.run(50)
    metrics = sim.metrics()

    print("This is not full Token Passing; it is a simplified educational loop.")
    print(f"current timestep         : {metrics['current_timestep']}")
    print(f"completed tasks          : {metrics['completed_tasks']}")
    print(f"average service time     : {metrics['average_service_time']:.2f} timesteps")
    print(f"throughput per timestep  : {metrics['throughput']:.3f}")
    print(f"failed planning attempts : {metrics['failed_plans']}")
    print(f"replans                  : {metrics['replans']}")
    print(f"pending tasks            : {metrics['pending_tasks']}")


def main() -> None:
    grid = GridMap.from_ascii(WAREHOUSE)
    run_static_prioritized_planning(grid)
    run_online_token_passing_style(grid)


if __name__ == "__main__":
    main()
