"""Tests for the small MAPD simulator.

These are pytest-style functions and also run standalone:
``python tests/test_simulator.py``.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from minimapd import Agent, GridMap, RandomTaskGenerator, Simulator, Task  # noqa: E402
from minimapd.task import TASK_ASSIGNED, TASK_AVAILABLE, TASK_COMPLETED  # noqa: E402


def test_random_task_generator_creates_valid_task():
    generator = RandomTaskGenerator(
        pickup_cells=[(0, 0), (0, 1)],
        delivery_cells=[(1, 0), (1, 1)],
        spawn_probability=1.0,
        seed=1,
    )

    tasks = generator.generate(timestep=5, next_task_id=42)

    assert len(tasks) == 1
    task = tasks[0]
    assert task.task_id == 42
    assert task.created_time == 5
    assert task.status == TASK_AVAILABLE
    assert task.pickup in [(0, 0), (0, 1)]
    assert task.delivery in [(1, 0), (1, 1)]


def test_simulator_completes_one_manual_task():
    grid = GridMap.empty(3, 4)
    sim = Simulator(grid, [Agent(1, (0, 0))])
    sim.add_task(Task(1, pickup=(0, 1), delivery=(0, 3), created_time=0))

    sim.run(4)
    metrics = sim.metrics()

    assert metrics["completed_tasks"] == 1
    assert metrics["pending_tasks"] == 0
    assert metrics["failed_plans"] == 0
    assert sim.tasks[0].status == TASK_COMPLETED
    assert sim.tasks[0].assigned_time == 0
    assert sim.tasks[0].completed_time == 3
    assert sim.agents[1].current_location == (0, 3)
    assert sim.agents[1].status == "idle"


def test_simulator_metrics_are_sane_after_completion():
    grid = GridMap.empty(2, 3)
    sim = Simulator(grid, [Agent(1, (0, 0))])
    sim.add_task(Task(1, pickup=(0, 1), delivery=(1, 2), created_time=0))

    sim.run(4)
    metrics = sim.metrics()

    assert metrics["current_timestep"] == 4
    assert metrics["completed_tasks"] == 1
    assert metrics["average_completion_time"] == 3
    assert metrics["average_service_time"] == 3
    assert metrics["throughput"] == 0.25
    assert metrics["throughput_over_time"] == [0.0, 0.0, 1 / 3, 0.25]
    assert metrics["pending_tasks"] == 0
    assert metrics["failed_plans"] == 0
    assert metrics["replans"] == 0


def test_oldest_task_goes_to_nearest_idle_agent():
    grid = GridMap.empty(1, 7)
    sim = Simulator(grid, [Agent(1, (0, 0)), Agent(2, (0, 6))])
    old_task = Task(1, pickup=(0, 5), delivery=(0, 4), created_time=0)
    new_task = Task(2, pickup=(0, 1), delivery=(0, 2), created_time=1)
    sim.add_task(old_task)
    sim.add_task(new_task)

    sim.step()

    assert old_task.status == TASK_ASSIGNED
    assert new_task.status == TASK_ASSIGNED
    assert sim.agents[2].assigned_task is old_task
    assert sim.agents[1].assigned_task is new_task


def test_failed_plan_is_counted_and_task_stays_available():
    grid = GridMap.from_ascii([".#."])
    sim = Simulator(grid, [Agent(1, (0, 0))])
    task = Task(1, pickup=(0, 2), delivery=(0, 0), created_time=0)
    sim.add_task(task)

    sim.step()

    assert sim.metrics()["failed_plans"] == 1
    assert task.status == TASK_AVAILABLE
    assert sim.agents[1].assigned_task is None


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
