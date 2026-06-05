"""Single-agent A* shortest path on the warehouse grid.

The algorithmic idea (A*)
-------------------------
A* explores the grid like Dijkstra's algorithm but is "guided" toward the goal
by a heuristic. For every cell it tracks:

    g(cell)  = cost of the best known path from start to this cell
    h(cell)  = heuristic estimate of the remaining cost to the goal
    f(cell)  = g(cell) + h(cell)   <- priority in the open set

We always expand the open cell with the smallest f. If the heuristic never
*overestimates* the true remaining cost (it is "admissible"), A* is guaranteed
to return a shortest path.

Here movement is 4-connected with unit step cost, so the Manhattan distance
``|dr| + |dc|`` is an admissible (in fact perfect-on-an-empty-grid) heuristic.

Simplifications (on purpose)
----------------------------
* Single agent only -- there is no notion of time or of other agents here.
  Multi-agent collision avoidance is layered on top later (separate module).
* No diagonal moves. Step cost is always 1.
* A ``wait`` action (staying in the current cell) is supported behind an
  ``allow_wait`` flag, but it is OFF by default. See ``astar`` for why: in this
  timeless single-agent setting waiting can never shorten a path, so it is only
  meaningful once we move to time-expanded (space-time) planning later on.
"""

from __future__ import annotations

import heapq
from typing import Dict, List, Optional, Tuple

from .grid import Cell, GridMap


def manhattan(a: Cell, b: Cell) -> int:
    """Manhattan distance between two cells -- our A* heuristic."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def astar(
    grid_map: GridMap,
    start: Cell,
    goal: Cell,
    allow_wait: bool = False,
) -> Optional[List[Cell]]:
    """Find a shortest 4-connected path from ``start`` to ``goal``.

    Parameters
    ----------
    grid_map, start, goal
        The map and the two endpoints (``(row, col)`` tuples).
    allow_wait
        If True, "stay in the current cell" is offered as an extra move. This
        is a hook for **later** time-expanded / multi-agent planning, where an
        agent sometimes has to wait for another to pass. In the current
        timeless single-agent search it has NO effect on the result: waiting
        costs 1 step but makes no spatial progress, so it can never beat simply
        moving, and A* will never choose it on an optimal path. Off by default.

    Returns
    -------
    list[Cell]
        Cells from start to goal **inclusive**, e.g. ``[start, ..., goal]``.
        If ``start == goal`` the result is just ``[start]``.
    None
        If no path exists (goal walled off), or if start/goal is an obstacle
        or lies outside the grid.

    The returned list is a valid walk: consecutive cells are 4-connected
    neighbors and every cell is free.
    """
    # Reject impossible endpoints up front. A path cannot start or end on an
    # obstacle or off the map.
    if not grid_map.is_free(start) or not grid_map.is_free(goal):
        return None

    # Trivial case: already at the goal. Callers rely on getting [start] back
    # rather than an empty list or None.
    if start == goal:
        return [start]

    # The open set is a priority queue ordered by f = g + h. We push tuples of
    # (f, tie_breaker, cell). The integer ``counter`` is a tie-breaker so the
    # heap never has to compare two ``cell`` tuples when their f values are
    # equal -- this keeps ordering deterministic (and therefore reproducible).
    counter = 0
    open_heap: List[Tuple[int, int, Cell]] = [(manhattan(start, goal), counter, start)]

    came_from: Dict[Cell, Cell] = {}        # cell -> the cell we reached it from
    g_score: Dict[Cell, int] = {start: 0}   # best known cost from start to cell

    while open_heap:
        _, _, current = heapq.heappop(open_heap)

        if current == goal:
            return _reconstruct_path(came_from, current)

        # A cell can sit in the heap more than once (we never remove stale
        # entries). If we have already found a cheaper way here since this entry
        # was pushed, skip the stale copy.
        current_g = g_score[current]

        for neighbor in grid_map.neighbors(current, allow_wait=allow_wait):
            tentative_g = current_g + 1  # unit step cost
            # Relax: keep this neighbor only if it's the first or a cheaper path.
            if tentative_g < g_score.get(neighbor, float("inf")):
                came_from[neighbor] = current
                g_score[neighbor] = tentative_g
                f = tentative_g + manhattan(neighbor, goal)
                counter += 1
                heapq.heappush(open_heap, (f, counter, neighbor))

    # Open set drained without reaching the goal -> unreachable.
    return None


def _reconstruct_path(came_from: Dict[Cell, Cell], current: Cell) -> List[Cell]:
    """Walk the ``came_from`` chain back to the start, then reverse it."""
    path = [current]
    while current in came_from:
        current = came_from[current]
        path.append(current)
    path.reverse()
    return path
