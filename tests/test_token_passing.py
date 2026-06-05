"""Tests for the simplified Token Passing-style planner.

These tests focus on the explicit token/reservation table. They also run
standalone with ``python tests/test_token_passing.py``.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from minimapd import (  # noqa: E402
    Agent,
    GridMap,
    SimplifiedTokenPassingPlanner,
    Task,
    detect_collisions,
)
from minimapd.task import TASK_ASSIGNED, TASK_AVAILABLE  # noqa: E402


def test_idle_agents_without_tasks_reserve_safe_waits():
    grid = GridMap.empty(2, 3)
    agents = {
        1: Agent(1, (0, 0)),
        2: Agent(2, (1, 2)),
    }
    planner = SimplifiedTokenPassingPlanner(grid)

    failures = planner.plan_for_idle_agents(agents, tasks=[], timestep=0)

    assert failures == 0
    assert planner.token.paths == {
        1: [(0, 0)],
        2: [(1, 2)],
    }


def test_token_paths_for_two_assigned_agents_are_collision_free():
    grid = GridMap.empty(3, 4)
    agents = {
        1: Agent(1, (0, 0)),
        2: Agent(2, (2, 3)),
    }
    tasks = [
        Task(1, pickup=(0, 1), delivery=(0, 3), created_time=0),
        Task(2, pickup=(2, 2), delivery=(2, 0), created_time=0),
    ]
    planner = SimplifiedTokenPassingPlanner(grid)

    failures = planner.plan_for_idle_agents(agents, tasks, timestep=0)

    assert failures == 0
    assert all(task.status == TASK_ASSIGNED for task in tasks)
    assert set(planner.token.paths) == {1, 2}
    assert detect_collisions(planner.token.paths) == []


def test_failed_token_plan_leaves_task_available():
    grid = GridMap.from_ascii([".#."])
    agents = {1: Agent(1, (0, 0))}
    task = Task(1, pickup=(0, 2), delivery=(0, 0), created_time=0)
    planner = SimplifiedTokenPassingPlanner(grid)

    failures = planner.plan_for_idle_agents(agents, [task], timestep=0)

    assert failures == 1
    assert planner.failed_planning_attempts == 1
    assert task.status == TASK_AVAILABLE
    assert agents[1].assigned_task is None
    assert planner.token.paths[1] == [(0, 0)]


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
