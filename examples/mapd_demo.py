"""mapd_demo.py -- a tiny online pickup-and-delivery simulation.

Run it with:

    python examples/mapd_demo.py

This extends the static MAPF demo into MAPD using a simplified Token
Passing-style loop. Tasks appear over time, idle agents receive a shared token,
and each chosen route is reserved before the next idle agent plans.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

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


def main() -> None:
    grid = GridMap.from_ascii(WAREHOUSE)

    start_cells = [(0, 0), (0, 10), (3, 0), (6, 0), (6, 10)]
    agents = [Agent(agent_id + 1, cell) for agent_id, cell in enumerate(start_cells)]

    # Pickup/dropoff points are allowed free cells in a few aisle columns. They
    # avoid the initial agent parking cells so the demo starts uncluttered.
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
    print("MiniMAPD online pickup-and-delivery demo")
    print("=" * 48)
    print(f"current timestep        : {metrics['current_timestep']}")
    print(f"completed tasks         : {metrics['completed_tasks']}")
    print(f"average service time    : {metrics['average_service_time']:.2f} timesteps")
    print(f"throughput              : {metrics['throughput']:.3f} tasks/timestep")
    print(f"failed plans            : {metrics['failed_plans']}")
    print(f"replans                 : {metrics['replans']}")

    print("\ncurrent agent positions:")
    for agent in sorted(sim.agents.values(), key=lambda a: a.agent_id):
        task_id = agent.assigned_task.task_id if agent.assigned_task else None
        print(
            f"  agent {agent.agent_id}: {agent.current_location}, "
            f"status={agent.status}, task={task_id}"
        )

    pending = [task for task in sim.tasks if task.status != "completed"]
    print(f"\npending tasks ({len(pending)}):")
    for task in pending[:10]:
        print(
            f"  task {task.task_id}: {task.pickup} -> {task.delivery}, "
            f"created={task.created_time}, status={task.status}"
        )
    if len(pending) > 10:
        print(f"  ... {len(pending) - 10} more")

    print("\nthroughput over time:")
    print("  " + ", ".join(f"{x:.2f}" for x in metrics["throughput_over_time"]))


if __name__ == "__main__":
    main()
