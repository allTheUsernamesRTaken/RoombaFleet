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
    * task/agent  - lightweight MAPD task and agent state
    * token_passing - simplified Token Passing-style online MAPD planner
    * simulator   - a small online pickup-and-delivery loop

Planned (not built yet): animation and benchmarks. See README.md for the
honest status and limitations.
"""

from .grid import GridMap
from .astar import astar, manhattan
from .agent import AGENT_IDLE, AGENT_TO_DELIVERY, AGENT_TO_PICKUP, Agent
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
from .simulator import Simulator
from .task import TASK_ASSIGNED, TASK_AVAILABLE, TASK_COMPLETED, RandomTaskGenerator, Task
from .token_passing import SimplifiedTokenPassingPlanner, TokenReservationTable

__all__ = [
    "GridMap",
    "astar",
    "manhattan",
    "Agent",
    "AGENT_IDLE",
    "AGENT_TO_PICKUP",
    "AGENT_TO_DELIVERY",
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
    "Task",
    "RandomTaskGenerator",
    "TASK_AVAILABLE",
    "TASK_ASSIGNED",
    "TASK_COMPLETED",
    "SimplifiedTokenPassingPlanner",
    "TokenReservationTable",
    "Simulator",
]
__version__ = "0.1.0"
