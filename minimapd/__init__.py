"""MiniMAPD: a minimal multi-agent pickup-and-delivery warehouse simulator.

This is a small, student-built project for learning how multi-agent path
finding (MAPF) and multi-agent pickup-and-delivery (MAPD) ideas turn into
runnable experiment code. It is NOT research-grade and NOT a reproduction of
any paper.

Currently implemented:
    * GridMap     - the warehouse grid (free cells / obstacles) + ASCII rendering
    * astar       - single-agent shortest path on the grid (4-connected)
    * collisions  - multi-agent vertex/edge collision checks over time
    * planners    - prioritized planning baseline (space-time A*)

Planned (not built yet): tasks, agents, a Token-Passing-style MAPD loop,
animation, benchmarks. See README.md for the honest status and limitations.
"""

from .grid import GridMap
from .astar import astar, manhattan
from .collisions import (
    Collision,
    pad_paths,
    detect_vertex_collisions,
    detect_edge_collisions,
    detect_collisions,
    has_collision,
)
from .planners import (
    PlanResult,
    prioritized_planning,
    spacetime_astar,
    plan_metrics,
)

__all__ = [
    "GridMap",
    "astar",
    "manhattan",
    "Collision",
    "pad_paths",
    "detect_vertex_collisions",
    "detect_edge_collisions",
    "detect_collisions",
    "has_collision",
    "PlanResult",
    "prioritized_planning",
    "spacetime_astar",
    "plan_metrics",
]
__version__ = "0.1.0"
