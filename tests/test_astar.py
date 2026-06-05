"""Tests for the A* planner and the GridMap basics.

These are written as plain pytest functions, but the file is also runnable on
its own (``python tests/test_astar.py``) so you can check things even before
``pip install pytest``.
"""

import os
import sys

# Make ``import minimapd`` work whether you run pytest from the repo root or run
# this file directly.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from minimapd import GridMap, astar, manhattan  # noqa: E402


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def is_valid_path(grid, path, start, goal):
    """A path is valid if it goes start..goal over free, 4-connected cells."""
    if not path:
        return False
    if path[0] != start or path[-1] != goal:
        return False
    for cell in path:
        if not grid.is_free(cell):
            return False
    for a, b in zip(path, path[1:]):
        if manhattan(a, b) != 1:  # consecutive cells must be adjacent
            return False
    return True


# --------------------------------------------------------------------------- #
# Tests
# --------------------------------------------------------------------------- #
def test_start_equals_goal_returns_single_cell():
    grid = GridMap.empty(5, 5)
    assert astar(grid, (2, 2), (2, 2)) == [(2, 2)]


def test_straight_line_on_empty_grid():
    grid = GridMap.empty(1, 5)
    path = astar(grid, (0, 0), (0, 4))
    assert path == [(0, 0), (0, 1), (0, 2), (0, 3), (0, 4)]


def test_path_length_is_manhattan_optimal_on_empty_grid():
    # With no obstacles, the optimal number of steps is the Manhattan distance.
    grid = GridMap.empty(8, 8)
    start, goal = (0, 0), (7, 5)
    path = astar(grid, start, goal)
    assert path is not None
    assert len(path) - 1 == manhattan(start, goal)
    assert is_valid_path(grid, path, start, goal)


def test_path_routes_around_obstacles():
    # A wall with a single gap forces a detour; the path must stay valid and
    # must not cross any '#'.
    grid = GridMap.from_ascii([
        ".....",
        "####.",
        ".....",
    ])
    start, goal = (0, 0), (2, 0)
    path = astar(grid, start, goal)
    assert path is not None
    assert is_valid_path(grid, path, start, goal)
    # The only way through is via the gap at column 4 on the wall row.
    assert (1, 4) in path


def test_no_path_when_goal_walled_off():
    # The goal sits in a fully enclosed pocket -> unreachable.
    grid = GridMap.from_ascii([
        ".....",
        ".###.",
        ".#G#.",
        ".###.",
        ".....",
    ])
    assert astar(grid, (0, 0), (2, 2)) is None


def test_start_or_goal_on_obstacle_returns_none():
    grid = GridMap.from_ascii([
        "...",
        ".#.",
        "...",
    ])
    assert astar(grid, (1, 1), (0, 0)) is None   # start on obstacle
    assert astar(grid, (0, 0), (1, 1)) is None   # goal on obstacle


def test_out_of_bounds_endpoints_return_none():
    grid = GridMap.empty(3, 3)
    assert astar(grid, (-1, 0), (2, 2)) is None
    assert astar(grid, (0, 0), (3, 3)) is None


def test_path_never_passes_through_obstacles():
    # Explicit check for requirement #5: not one cell of the path may be a '#'.
    grid = GridMap.from_ascii([
        "..........",
        ".####.###.",
        ".#......#.",
        ".#.####.#.",
        "...#......",
        ".###.####.",
    ])
    path = astar(grid, (0, 0), (5, 9))
    assert path is not None
    assert all(grid.is_free(cell) for cell in path)
    assert all(grid.grid[cell] == GridMap.FREE for cell in path)


def test_path_uses_only_adjacent_moves():
    # Explicit check for requirement #6: every step moves exactly one cell in
    # one of the four directions (Manhattan distance 1 between consecutive
    # cells -- no jumps, no diagonals).
    grid = GridMap.from_ascii([
        "......",
        "..##..",
        "..##..",
        "......",
    ])
    path = astar(grid, (0, 0), (3, 5))
    assert path is not None
    for a, b in zip(path, path[1:]):
        assert manhattan(a, b) == 1


def test_wait_action_does_not_change_optimal_path_length():
    # Enabling the wait action must not change the answer in the timeless
    # single-agent search: waiting can never shorten an optimal path.
    grid = GridMap.from_ascii([
        ".....",
        ".###.",
        ".....",
    ])
    start, goal = (0, 0), (2, 4)
    without_wait = astar(grid, start, goal, allow_wait=False)
    with_wait = astar(grid, start, goal, allow_wait=True)
    assert without_wait is not None and with_wait is not None
    assert len(with_wait) == len(without_wait)
    assert is_valid_path(grid, with_wait, start, goal)


def test_neighbors_wait_action_is_opt_in():
    grid = GridMap.empty(3, 3)
    assert (1, 1) not in grid.neighbors((1, 1))                    # default: no wait
    assert (1, 1) in grid.neighbors((1, 1), allow_wait=True)       # opt-in: wait present


def test_render_shows_all_glyph_types():
    grid = GridMap.from_ascii([
        "...",
        ".#.",
        "...",
    ])
    start, goal = (0, 0), (2, 2)
    path = astar(grid, start, goal)
    picture = grid.render(path=path, start=start, goal=goal)
    assert GridMap.GLYPH_OBSTACLE in picture   # obstacle
    assert GridMap.GLYPH_FREE in picture       # at least one empty cell
    assert GridMap.GLYPH_START in picture      # start
    assert GridMap.GLYPH_GOAL in picture       # goal
    assert GridMap.GLYPH_PATH in picture       # path cell(s) between endpoints
    # The rendered picture is a rectangle matching the grid's dimensions.
    rows = picture.split("\n")
    assert len(rows) == grid.n_rows
    assert all(len(row) == grid.n_cols for row in rows)


def test_neighbors_are_4_connected_and_free():
    grid = GridMap.from_ascii([
        "...",
        ".#.",
        "...",
    ])
    # A corner cell has exactly two free 4-connected neighbors.
    assert set(grid.neighbors((0, 0))) == {(0, 1), (1, 0)}
    # The top-middle cell borders the central obstacle (1,1), so that neighbor
    # is excluded; only the two top corners remain free.
    assert set(grid.neighbors((0, 1))) == {(0, 0), (0, 2)}


# --------------------------------------------------------------------------- #
# Standalone runner (so you can run this without pytest installed)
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
