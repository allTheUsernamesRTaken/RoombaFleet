"""Tests for the prioritized planning baseline.

pytest functions that also run standalone: ``python tests/test_planners.py``.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from minimapd import GridMap, has_collision, manhattan  # noqa: E402
from minimapd.planners import plan_metrics, prioritized_planning  # noqa: E402


# --------------------------------------------------------------------------- #
# The headline property: prioritized planning avoids a head-on swap
# --------------------------------------------------------------------------- #
def test_avoids_simple_head_on_swap():
    # A 2x3 grid. If both agents took their straight-line shortest paths along
    # row 0 they would swap through each other (an edge collision). Prioritized
    # planning must route the lower-priority agent around via row 1.
    grid = GridMap.from_ascii([
        "...",
        "...",
    ])
    agents = {
        "A": ((0, 0), (0, 2)),
        "B": ((0, 2), (0, 0)),
    }
    result = prioritized_planning(grid, agents, priority_order=["A", "B"])

    assert result.success
    # The joint plan is genuinely conflict-free (checked by the other module).
    assert has_collision(result.paths) is False
    # The high-priority agent keeps its straight-line optimal path.
    assert result.paths["A"] == [(0, 0), (0, 1), (0, 2)]
    # The low-priority agent had to detour, so it takes more than the 2 steps
    # the straight line would have cost, and it must leave row 0 at some point.
    b_path = result.paths["B"]
    assert len(b_path) - 1 > manhattan((0, 2), (0, 0))
    assert any(cell[0] == 1 for cell in b_path)  # used the row-1 detour


# --------------------------------------------------------------------------- #
# Single agent should behave like ordinary shortest path
# --------------------------------------------------------------------------- #
def test_single_agent_is_just_shortest_path():
    grid = GridMap.empty(4, 5)
    result = prioritized_planning(grid, {"solo": ((0, 0), (3, 4))})
    assert result.success
    path = result.paths["solo"]
    assert path[0] == (0, 0) and path[-1] == (3, 4)
    assert len(path) - 1 == manhattan((0, 0), (3, 4))  # no detour needed


# --------------------------------------------------------------------------- #
# Metrics
# --------------------------------------------------------------------------- #
def test_metrics_report_length_makespan_and_count():
    grid = GridMap.empty(3, 6)
    agents = {
        "x": ((0, 0), (0, 5)),  # 5 moves
        "y": ((2, 0), (2, 3)),  # 3 moves, far from x so no interaction
    }
    result = prioritized_planning(grid, agents)
    m = result.metrics

    assert m["success"] is True
    assert m["num_agents"] == 2
    assert m["makespan"] == 5                 # the longer of the two paths
    assert m["total_path_length"] == 5 + 3    # sum of costs

    # plan_metrics is reusable on any paths dict (e.g. from benchmark code).
    assert plan_metrics(result.paths) == m


def test_metrics_on_empty_plan():
    assert plan_metrics({}) == {
        "success": True,
        "num_agents": 0,
        "total_path_length": 0,
        "makespan": 0,
    }


# --------------------------------------------------------------------------- #
# Failure: clear message, success flag False, partial paths returned
# --------------------------------------------------------------------------- #
def test_failure_when_no_conflict_free_path_exists():
    # A 1x2 corridor. A goes (0,0)->(0,1) and then parks on (0,1). B starts on
    # (0,1) and wants (0,0): it can't swap past A, can't wait (A lands on it),
    # and has nowhere else to go -> prioritized planning fails.
    grid = GridMap.from_ascii([".."])
    agents = {
        "A": ((0, 0), (0, 1)),
        "B": ((0, 1), (0, 0)),
    }
    result = prioritized_planning(grid, agents, priority_order=["A", "B"])

    assert result.success is False
    assert "B" in result.message              # names the stuck agent
    assert "A" in result.paths                # higher-priority agent was planned
    assert "B" not in result.paths            # the failing agent has no path
    assert result.metrics["success"] is False


# --------------------------------------------------------------------------- #
# Priority order matters (order-sensitivity of the baseline)
# --------------------------------------------------------------------------- #
def test_priority_order_is_respected():
    # Whichever agent is first keeps the cheap straight-line path; the other
    # detours. Swapping the order swaps which one pays the detour cost.
    grid = GridMap.from_ascii([
        "...",
        "...",
    ])
    agents = {
        "A": ((0, 0), (0, 2)),
        "B": ((0, 2), (0, 0)),
    }
    a_first = prioritized_planning(grid, agents, priority_order=["A", "B"])
    b_first = prioritized_planning(grid, agents, priority_order=["B", "A"])

    assert a_first.success and b_first.success
    # A is cheapest when it has priority; B is cheapest when it has priority.
    assert len(a_first.paths["A"]) < len(a_first.paths["B"])
    assert len(b_first.paths["B"]) < len(b_first.paths["A"])


# --------------------------------------------------------------------------- #
# Standalone runner (no pytest needed)
# --------------------------------------------------------------------------- #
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
