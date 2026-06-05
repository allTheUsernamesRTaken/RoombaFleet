"""Simplified Token Passing-style planning for online MAPD.

This module is an educational implementation inspired by Token Passing ideas
from MAPD research. It is not the full Token Passing algorithm from the papers
and does not claim completeness or optimality.

The main idea is a shared *token*: a small reservation table containing each
agent's currently planned path. When an idle agent gets the token, it chooses a
task, plans a pickup-and-delivery route while avoiding the paths already in the
token, writes its new path back into the token, and releases it.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional

from .agent import AGENT_IDLE, AGENT_TO_DELIVERY, AGENT_TO_PICKUP, Agent
from .astar import astar, manhattan
from .grid import Cell, GridMap
from .planners import spacetime_astar
from .task import TASK_ASSIGNED, TASK_AVAILABLE, Task


@dataclass
class TokenReservationTable:
    """The shared token: agent id -> reserved future path.

    Each path is indexed from the simulator's current timestep. For example,
    ``path[0]`` is where the agent is now and ``path[1]`` is where it plans to
    be next. The space-time A* planner treats these paths as moving obstacles,
    including the common MAPF edge-swap rule: another agent may not move A->B
    while a reserved path moves B->A.

    Agents with no task still reserve ``[current_location]``. Because the
    planner assumes a path parks on its last cell forever, that one-cell path
    means "I am safely waiting here; do not plan through me."
    """

    paths: Dict[int, List[Cell]] = field(default_factory=dict)

    def sync_from_agents(self, agents: Iterable[Agent]) -> None:
        """Refresh reservations from the agents' current remaining paths."""
        for agent in agents:
            self.paths[agent.agent_id] = list(agent.remaining_path())

    def reserve_path(self, agent_id: int, path: List[Cell]) -> None:
        """Write a planned path into the shared token."""
        self.paths[agent_id] = list(path)

    def reserve_wait(self, agent: Agent) -> None:
        """Reserve a safe wait for an idle or blocked agent."""
        self.paths[agent.agent_id] = [agent.current_location]

    def other_paths(self, agent_id: int) -> List[List[Cell]]:
        """All reservations except the agent currently holding the token."""
        return [path for aid, path in self.paths.items() if aid != agent_id]


class SimplifiedTokenPassingPlanner:
    """Greedy online planner using a shared token/reservation table.

    This differs from full MAPD Token Passing implementations in several
    important ways:

    * task choice is just nearest-available greedy assignment,
    * there is no endpoint classification or parking policy,
    * failed plans are counted but not repaired by a global strategy,
    * assigned agents keep their route; this simulator does not do task stealing
      or search over alternative task/agent schedules.

    The goal is readability: one agent at a time updates the token, and the
    existing space-time A* handles vertex and edge-swap avoidance.
    """

    def __init__(self, grid: GridMap):
        self.grid = grid
        self.token = TokenReservationTable()
        self.failed_planning_attempts = 0
        self.replans = 0

    def plan_for_idle_agents(
        self,
        agents: Dict[int, Agent],
        tasks: List[Task],
        timestep: int,
    ) -> int:
        """Give the token to each idle agent once.

        Returns the number of failed planning attempts made during this call.
        """
        self.token.sync_from_agents(agents.values())
        failures_before = self.failed_planning_attempts

        for agent in sorted(agents.values(), key=lambda a: a.agent_id):
            if agent.status != AGENT_IDLE:
                continue

            task = self._choose_task(agent, tasks)
            if task is None:
                self.token.reserve_wait(agent)
                continue

            path = self._plan_path_for_task(agent, task)
            if path is None:
                self.failed_planning_attempts += 1
                self.token.reserve_wait(agent)
                continue

            task.status = TASK_ASSIGNED
            task.assigned_time = timestep
            agent.assigned_task = task
            agent.current_path = path
            agent.status = (
                AGENT_TO_PICKUP
                if agent.current_location != task.pickup
                else AGENT_TO_DELIVERY
            )
            self.token.reserve_path(agent.agent_id, path)

        return self.failed_planning_attempts - failures_before

    def _choose_task(self, agent: Agent, tasks: List[Task]) -> Optional[Task]:
        """Choose a task greedily: nearest pickup, then oldest release time."""
        available = [task for task in tasks if task.status == TASK_AVAILABLE]
        if not available:
            return None

        reachable = []
        for task in available:
            to_pickup = astar(self.grid, agent.current_location, task.pickup)
            to_delivery = astar(self.grid, task.pickup, task.delivery)
            if to_pickup is not None and to_delivery is not None:
                reachable.append((
                    manhattan(agent.current_location, task.pickup),
                    task.created_time,
                    task.task_id,
                    task,
                ))

        if reachable:
            reachable.sort(key=lambda item: item[:3])
            return reachable[0][3]

        # If plain reachability is unclear, try the oldest task anyway. The
        # collision-aware planner may still fail, and that failure is recorded.
        return min(available, key=lambda task: (task.created_time, task.task_id))

    def _plan_path_for_task(self, agent: Agent, task: Task) -> Optional[List[Cell]]:
        """Plan ``current -> pickup -> delivery`` against token reservations."""
        other_paths = self.token.other_paths(agent.agent_id)
        to_pickup = spacetime_astar(
            self.grid,
            agent.current_location,
            task.pickup,
            other_paths,
        )
        if to_pickup is None:
            return None

        pickup_arrival = len(to_pickup) - 1
        shifted_other_paths = [
            self._path_from_time(path, pickup_arrival)
            for path in other_paths
        ]
        to_delivery = spacetime_astar(
            self.grid,
            task.pickup,
            task.delivery,
            shifted_other_paths,
        )
        if to_delivery is None:
            return None

        return to_pickup + to_delivery[1:]

    @staticmethod
    def _path_from_time(path: List[Cell], offset: int) -> List[Cell]:
        """View an existing reservation after ``offset`` timesteps."""
        if not path:
            return []
        if offset < len(path):
            return path[offset:]
        return [path[-1]]
