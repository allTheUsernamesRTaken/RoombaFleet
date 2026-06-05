"""prioritized_demo.py -- prioritized planning for 5 agents on a small warehouse.

Run it with:

    python examples/prioritized_demo.py

It plans 5 agents one at a time (by priority), prints each agent's path, the
overall metrics, and double-checks with the collision module that the joint plan
really is conflict-free. Two of the agents are sent head-on down the same row to
show that the lower-priority one detours instead of swapping through the other.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from minimapd import GridMap, has_collision, prioritized_planning  # noqa: E402


def main() -> None:
    # A 7x7 warehouse with a regular pattern of shelf blocks. The even rows are
    # open aisles; the odd rows have shelves, so agents weave between rows.
    warehouse = GridMap.from_ascii([
        ".......",
        ".#.#.#.",
        ".......",
        ".#.#.#.",
        ".......",
        ".#.#.#.",
        ".......",
    ])

    # agent_id -> (start, goal). Agents 1 and 2 are a deliberate head-on pair
    # along the top row; agents 3 and 4 are another head-on pair along the
    # bottom row; agent 5 crosses the middle.
    agents = {
        1: ((0, 0), (0, 6)),
        2: ((0, 6), (0, 0)),
        3: ((6, 0), (6, 6)),
        4: ((6, 6), (6, 0)),
        5: ((0, 2), (6, 4)),
    }

    print("Warehouse map:")
    print(warehouse.render())
    print("\nAgents (planned in priority order 1..5):")
    for aid, (start, goal) in agents.items():
        print(f"  agent {aid}: start {start} -> goal {goal}")

    result = prioritized_planning(warehouse, agents)

    print("\n" + result.message)
    if not result.success:
        print("(No joint plan produced.)")
        return

    print("\nPaths (cell per timestep; repeated cells are 'wait' steps):")
    for aid, path in result.paths.items():
        print(f"  agent {aid} ({len(path) - 1} steps): {path}")

    m = result.metrics
    print("\nMetrics:")
    print(f"  success            : {m['success']}")
    print(f"  agents planned     : {m['num_agents']}")
    print(f"  total path length  : {m['total_path_length']}  (sum of each agent's moves)")
    print(f"  makespan           : {m['makespan']}  (latest arrival time)")

    # Independent sanity check using the collision module (different code path).
    collision_free = not has_collision(result.paths)
    print(f"\nCollision-free (verified by minimapd.collisions): {collision_free}")


if __name__ == "__main__":
    main()
