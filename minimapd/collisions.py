"""Multi-agent collision checking over time.

In multi-agent path finding we don't just want each agent's path to avoid
obstacles -- the agents must also avoid *each other* as they move in lockstep,
one step per timestep. There are two classic ways two agents can conflict on a
4-connected grid:

1. **Vertex collision** -- both agents sit on the SAME cell at the SAME
   timestep ``t``. (They'd physically overlap.)

2. **Edge / swap collision** -- between timesteps ``t`` and ``t+1`` one agent
   goes ``x -> y`` while another goes ``y -> x``. They'd pass through each other
   by swapping cells along the same edge.

These two are the standard MAPF conflict types. We deliberately do NOT model
fancier ones (e.g. agents with physical size/footprint, "following" conflicts,
or robots that can rotate). That keeps the checker small and easy to read.

Path padding
------------
Agents finish their paths at different times. The usual MAPD assumption is that
once an agent reaches the end of its path it simply *waits there* (parks at its
goal). So before checking, we pad every path with copies of its last cell until
all paths have the same length. This is why an agent resting on its goal can
still collide with a later-arriving agent.

These functions are intentionally independent of the planner: they take only
``paths`` (a dict ``agent_id -> [cell, cell, ...]``) so the simulator, the
planners, and the benchmark code can all reuse them.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass
from typing import Any, Dict, List, Tuple

Cell = Tuple[int, int]
Paths = Dict[Any, List[Cell]]


@dataclass(frozen=True)
class Collision:
    """A single detected conflict between two agents.

    Attributes
    ----------
    kind
        ``"vertex"`` or ``"edge"``.
    timestep
        For a vertex collision: the timestep at which both agents share a cell.
        For an edge collision: the departure step ``t`` of the swap (the agents
        swap between ``t`` and ``t + 1``).
    agents
        The two agent ids involved, as a tuple.
    location
        Vertex collision: the single shared cell ``(r, c)``.
        Edge collision: the swapped edge as a pair of cells ``((r, c), (r, c))``
        (the two endpoints, in sorted order).
    """

    kind: str
    timestep: int
    agents: Tuple[Any, Any]
    location: Any


# --------------------------------------------------------------------------- #
# Path padding
# --------------------------------------------------------------------------- #
def pad_paths(paths: Paths) -> Paths:
    """Pad every path to the same length by repeating its final cell.

    Models "an agent waits at its goal once finished". Returns a new dict; the
    input is not modified. Empty input returns an empty dict.
    """
    if not paths:
        return {}

    makespan = max(len(p) for p in paths.values())
    padded: Paths = {}
    for agent, path in paths.items():
        if not path:
            raise ValueError(f"agent {agent!r} has an empty path; every agent needs at least a start cell")
        last = path[-1]
        padded[agent] = list(path) + [last] * (makespan - len(path))
    return padded


def _makespan(padded: Paths) -> int:
    """Number of timesteps in an already-padded set of paths (0 if empty)."""
    if not padded:
        return 0
    return len(next(iter(padded.values())))


# --------------------------------------------------------------------------- #
# Vertex collisions
# --------------------------------------------------------------------------- #
def detect_vertex_collisions(paths: Paths) -> List[Collision]:
    """All vertex collisions: two agents on the same cell at the same timestep.

    Idea: for each timestep, group agents by the cell they occupy. Any cell
    holding more than one agent is a conflict; we emit one ``Collision`` per
    pair sharing that cell (so a 3-way pile-up yields all three pairs).
    """
    padded = pad_paths(paths)
    collisions: List[Collision] = []

    for t in range(_makespan(padded)):
        by_cell: Dict[Cell, List[Any]] = {}
        for agent in sorted(padded):  # sorted -> deterministic, reproducible output
            cell = padded[agent][t]
            by_cell.setdefault(cell, []).append(agent)

        for cell, agents_here in by_cell.items():
            if len(agents_here) > 1:
                for a, b in itertools.combinations(agents_here, 2):
                    collisions.append(Collision("vertex", t, (a, b), cell))

    return collisions


# --------------------------------------------------------------------------- #
# Edge / swap collisions
# --------------------------------------------------------------------------- #
def detect_edge_collisions(paths: Paths) -> List[Collision]:
    """All edge (swap) collisions: A goes x->y while B goes y->x at the same step.

    Idea: for each step t->t+1, record every agent's directed move
    ``(from_cell, to_cell)``. A swap exists when some agent's move is the exact
    reverse of another's. Agents that stay put (``from == to``) can't swap, so
    we skip them.
    """
    padded = pad_paths(paths)
    collisions: List[Collision] = []
    makespan = _makespan(padded)

    for t in range(makespan - 1):
        # Map each directed move to the agent making it. If two agents make the
        # same move (x->y) that's a vertex collision at t+1, handled elsewhere;
        # here we only care about reversed moves.
        movers: Dict[Tuple[Cell, Cell], Any] = {}
        for agent in sorted(padded):
            frm, to = padded[agent][t], padded[agent][t + 1]
            if frm != to:
                movers[(frm, to)] = agent

        already_reported = set()
        for (frm, to), agent in movers.items():
            other = movers.get((to, frm))  # is anyone doing the reverse move?
            if other is None:
                continue
            pair = frozenset((agent, other))
            if pair in already_reported:
                continue  # a swap is symmetric; report it once
            already_reported.add(pair)
            edge = tuple(sorted((frm, to)))
            collisions.append(Collision("edge", t, tuple(sorted((agent, other))), edge))

    return collisions


# --------------------------------------------------------------------------- #
# Combined helpers
# --------------------------------------------------------------------------- #
def detect_collisions(paths: Paths) -> List[Collision]:
    """All collisions (vertex + edge), sorted by timestep then kind."""
    all_collisions = detect_vertex_collisions(paths) + detect_edge_collisions(paths)
    all_collisions.sort(key=lambda c: (c.timestep, c.kind))
    return all_collisions


def has_collision(paths: Paths) -> bool:
    """True if the set of paths contains any vertex or edge collision."""
    # Vertex check first because it's the most common and lets us bail early.
    return bool(detect_vertex_collisions(paths)) or bool(detect_edge_collisions(paths))
