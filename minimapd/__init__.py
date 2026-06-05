"""MiniMAPD: a minimal multi-agent pickup-and-delivery warehouse simulator.

This is a small, student-built project for learning how multi-agent path
finding (MAPF) and multi-agent pickup-and-delivery (MAPD) ideas turn into
runnable experiment code. It is NOT research-grade and NOT a reproduction of
any paper.

Currently implemented:
    * GridMap   - the warehouse grid (free cells / obstacles) + ASCII rendering
    * astar     - single-agent shortest path on the grid (4-connected)

Planned (not built yet): tasks, agents, collision checks, prioritized
planning, a Token-Passing-style MAPD loop, metrics, animation, benchmarks.
See README.md for the honest status and limitations.
"""

from .grid import GridMap
from .astar import astar, manhattan

__all__ = ["GridMap", "astar", "manhattan"]
__version__ = "0.1.0"
