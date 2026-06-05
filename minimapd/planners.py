"""Prioritized planning: a simple multi-agent path-finding baseline.

What is prioritized planning?
-----------------------------
Planning paths for many agents at once (so that none collide) is hard. A cheap,
popular *baseline* is to give the agents a fixed priority order and plan them
**one at a time**:

    1. Plan agent #1 ignoring everyone else (ordinary shortest path).
    2. Plan agent #2 treating agent #1's path as a set of moving obstacles it
       must avoid -- in space AND time.
    3. Plan agent #3 avoiding agents #1 and #2. ...and so on.

Each agent only ever has to avoid the *higher-priority* agents already planned,
so every step is just a single-agent search. The search has to reason about
*time*, though: "cell (3,4) is blocked at timestep 5" is different from "(3,4)
is blocked forever". That is why we use a **time-expanded (space-time) A***
whose states are ``(cell, timestep)`` and which allows a *wait* action (staying
put for a step) so an agent can pause to let a higher-priority agent pass.

Higher-priority agents are assumed to **park on their goal** once they arrive
and stay there forever (the standard pickup-and-delivery assumption), so their
goal cell is blocked for all later timesteps.

Why it's simple
---------------
Every agent's plan is a plain single-agent A*. There is no backtracking, no
search over priority orders, no constraint trees (that's CBS -- not implemented
here on purpose).

Why it can fail or be suboptimal
--------------------------------
* **Incomplete.** A bad priority order can make a solvable instance look
  unsolvable: a high-priority agent may park right on top of the only corridor a
  low-priority agent needs, leaving it no legal path. We then report failure --
  even though *some* ordering (or a smarter algorithm) might have worked.
* **Suboptimal.** Because early agents are totally selfish, the total path
  length is usually worse than the true optimum.

Despite that, it's fast, easy to read, and a sensible baseline to compare
against -- which is exactly what we want here.
"""

from __future__ import annotations

import heapq
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from .astar import manhattan
from .grid import Cell, GridMap

Paths = Dict[Any, List[Cell]]


# --------------------------------------------------------------------------- #
# Result + metrics
# --------------------------------------------------------------------------- #
def plan_metrics(paths: Paths, success: bool = True) -> Dict[str, Any]:
    """Summarize a set of planned paths.

    * ``total_path_length`` -- sum over agents of their number of moves
      (``len(path) - 1``); the classic MAPF "sum of costs".
    * ``makespan`` -- the latest arrival time, i.e. ``max(len(path) - 1)``.
    * ``num_agents`` -- how many agents have a path.
    * ``success`` -- whether planning as a whole succeeded.
    """
    if not paths:
        return {"success": success, "num_agents": 0, "total_path_length": 0, "makespan": 0}
    return {
        "success": success,
        "num_agents": len(paths),
        "total_path_length": sum(len(p) - 1 for p in paths.values()),
        "makespan": max(len(p) - 1 for p in paths.values()),
    }


@dataclass
class PlanResult:
    """The outcome of a prioritized-planning run.

    ``success`` says whether every agent got a path. ``paths`` holds the paths
    found so far (all agents on success; only the higher-priority ones on
    failure, which is handy for debugging). ``message`` is human-readable.
    """

    success: bool
    paths: Paths = field(default_factory=dict)
    message: str = ""

    @property
    def metrics(self) -> Dict[str, Any]:
        return plan_metrics(self.paths, self.success)


# --------------------------------------------------------------------------- #
# Reservation tables built from already-planned (higher-priority) agents
# --------------------------------------------------------------------------- #
def _build_reservations(higher_paths: List[List[Cell]]):
    """Turn higher-priority paths into "what is blocked, and when" tables.

    Returns ``(vertex_block, edge_block, horizon)`` where:

    * ``vertex_block[t]`` = set of cells occupied at timestep ``t``.
    * ``edge_block[t]``   = set of directed moves ``(from, to)`` taken between
      ``t`` and ``t+1`` (used to forbid the reverse move -- a swap).
    * ``horizon``         = the last timestep at which anything still moves.
      At/after ``horizon`` every higher agent is parked on its goal, so the
      blocked set is constant -- we reuse ``vertex_block[horizon]`` for all
      later timesteps.
    """
    if not higher_paths:
        return {}, {}, 0

    horizon = max(len(p) - 1 for p in higher_paths)
    vertex_block: Dict[int, set] = {}
    edge_block: Dict[int, set] = {}

    def cell_at(path: List[Cell], t: int) -> Cell:
        # Park on the goal once the path runs out.
        return path[t] if t < len(path) else path[-1]

    for t in range(horizon + 1):
        vertex_block[t] = {cell_at(p, t) for p in higher_paths}
    for t in range(horizon):
        moves = set()
        for p in higher_paths:
            a, b = cell_at(p, t), cell_at(p, t + 1)
            if a != b:
                moves.add((a, b))
        edge_block[t] = moves

    return vertex_block, edge_block, horizon


# --------------------------------------------------------------------------- #
# Time-expanded (space-time) A* for one agent
# --------------------------------------------------------------------------- #
def spacetime_astar(
    grid: GridMap,
    start: Cell,
    goal: Cell,
    higher_paths: List[List[Cell]],
) -> Optional[List[Cell]]:
    """Shortest path in time for one agent, avoiding the higher-priority paths.

    States are ``(cell, timestep)``. Each move advances time by one and costs
    one, including the *wait* move. Returns the path as a list of cells indexed
    by timestep (``path[t]`` is where the agent is at time ``t``), or ``None``
    if no conflict-free path exists within the time bound.
    """
    if not grid.is_free(start) or not grid.is_free(goal):
        return None

    vertex_block, edge_block, horizon = _build_reservations(higher_paths)

    def vertex_blocked(cell: Cell, t: int) -> bool:
        # Past the horizon, the world is static, so reuse the horizon snapshot.
        snapshot = t if t <= horizon else horizon
        return cell in vertex_block.get(snapshot, frozenset())

    def edge_blocked(frm: Cell, to: Cell, t: int) -> bool:
        # A swap: we go frm->to while a higher agent goes to->frm at the same step.
        return (to, frm) in edge_block.get(t, frozenset())

    def goal_is_a_safe_stop(t: int) -> bool:
        # We may only *finish* at the goal if it stays free for every later step
        # (otherwise a higher agent would later run into our parked agent).
        return all(not vertex_blocked(goal, tau) for tau in range(t, horizon + 1))

    # If another agent already sits on our start at t=0 we cannot even begin.
    if vertex_blocked(start, 0):
        return None

    # A finite time bound keeps the search terminating when no path exists. An
    # agent should never need to wait longer than "the world settling down" plus
    # a full traversal of the map, so this is a safe, generous cap.
    max_time = horizon + len(grid.free_cells()) + 1

    # Note: every path reaching (cell, t) has cost exactly t, so g == timestep
    # and we don't need a separate g-score table -- a visited set suffices.
    counter = 0
    open_heap: List[Tuple[int, int, Cell, int]] = [(manhattan(start, goal), counter, start, 0)]
    came_from: Dict[Tuple[Cell, int], Tuple[Cell, int]] = {}
    visited = set()

    while open_heap:
        _, _, cell, t = heapq.heappop(open_heap)
        if (cell, t) in visited:
            continue
        visited.add((cell, t))

        if cell == goal and goal_is_a_safe_stop(t):
            return _reconstruct(came_from, (cell, t))

        if t >= max_time:
            continue

        nt = t + 1
        for ncell in grid.neighbors(cell, allow_wait=True):
            if (ncell, nt) in visited:
                continue
            if vertex_blocked(ncell, nt):       # someone is on that cell then
                continue
            if edge_blocked(cell, ncell, t):     # would swap through someone
                continue
            # All routes into (ncell, nt) cost the same, so keep the first
            # predecessor we record (it gives a valid shortest path).
            if (ncell, nt) not in came_from:
                came_from[(ncell, nt)] = (cell, t)
            counter += 1
            heapq.heappush(open_heap, (nt + manhattan(ncell, goal), counter, ncell, nt))

    return None


def _reconstruct(came_from, state) -> List[Cell]:
    cells = [state[0]]
    while state in came_from:
        state = came_from[state]
        cells.append(state[0])
    cells.reverse()
    return cells


# --------------------------------------------------------------------------- #
# The prioritized planner
# --------------------------------------------------------------------------- #
def prioritized_planning(
    grid: GridMap,
    agents: Dict[Any, Tuple[Cell, Cell]],
    priority_order: Optional[List[Any]] = None,
) -> PlanResult:
    """Plan conflict-free paths for many agents, one at a time, by priority.

    Parameters
    ----------
    grid
        The warehouse map.
    agents
        ``agent_id -> (start_cell, goal_cell)``.
    priority_order
        The order to plan agents in (first = highest priority). Defaults to the
        order the agents appear in ``agents``. Changing this can turn a failure
        into a success and vice-versa -- prioritized planning is order-sensitive.

    Returns
    -------
    PlanResult
        On success, ``.paths`` maps every agent to a path and ``.success`` is
        True. On failure, ``.success`` is False and ``.message`` names the agent
        that got stuck.
    """
    order = list(priority_order) if priority_order is not None else list(agents.keys())

    planned: Paths = {}
    for agent_id in order:
        start, goal = agents[agent_id]
        path = spacetime_astar(grid, start, goal, list(planned.values()))
        if path is None:
            return PlanResult(
                success=False,
                paths=planned,
                message=(
                    f"Prioritized planning failed: agent {agent_id!r} has no conflict-free "
                    f"path from {start} to {goal} given the higher-priority agents "
                    f"{list(planned.keys())}. Try a different priority order or a "
                    f"more capable planner (e.g. CBS)."
                ),
            )
        planned[agent_id] = path

    return PlanResult(
        success=True,
        paths=planned,
        message=f"Planned {len(planned)} agents successfully.",
    )
