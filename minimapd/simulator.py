"""A tiny online MAPD simulator.

The loop is inspired by Token Passing, but heavily simplified for teaching:

1. random tasks appear over time,
2. idle agents take the oldest available tasks,
3. each assigned agent plans ``current -> pickup -> delivery``,
4. agents move one cell per timestep,
5. delivered tasks are marked complete,
6. simple metrics are recorded.

This is not a complete MAPD solver. It has no task stealing, no endpoint
reservation policy, no global replanning, and no proof of completeness. It is
just enough machinery to connect the static MAPF planner to online tasks.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from .agent import AGENT_IDLE, AGENT_TO_DELIVERY, AGENT_TO_PICKUP, Agent
from .astar import astar, manhattan
from .grid import Cell, GridMap
from .planners import spacetime_astar
from .task import TASK_ASSIGNED, TASK_AVAILABLE, TASK_COMPLETED, RandomTaskGenerator, Task


class Simulator:
    """Run a simple multi-agent pickup-and-delivery simulation."""

    def __init__(
        self,
        grid: GridMap,
        agents: List[Agent],
        task_generator: Optional[RandomTaskGenerator] = None,
    ):
        self.grid = grid
        self.agents: Dict[int, Agent] = {agent.agent_id: agent for agent in agents}
        self.task_generator = task_generator

        self.current_timestep = 0
        self.tasks: List[Task] = []
        self.completed_tasks: List[Task] = []
        self.failed_plans = 0
        self.replans = 0  # This toy simulator never replans after assignment.
        self.throughput_over_time: List[float] = []
        self._next_task_id = 1

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #
    def add_task(self, task: Task) -> None:
        """Manually add a task, useful for tests and small demos."""
        self.tasks.append(task)
        self._next_task_id = max(self._next_task_id, task.task_id + 1)

    def step(self) -> None:
        """Advance the world by one timestep."""
        self._generate_tasks()
        self._assign_idle_agents()
        self._move_agents()

        # Completing after movement means a one-step path finishes at t+1.
        self.current_timestep += 1
        self._mark_task_progress()
        self._record_metrics()

    def run(self, timesteps: int) -> None:
        """Run several timesteps in a row."""
        for _ in range(timesteps):
            self.step()

    def metrics(self) -> Dict[str, object]:
        """Return the current simulation metrics."""
        completion_times = [
            task.completion_time()
            for task in self.completed_tasks
            if task.completion_time() is not None
        ]
        average = sum(completion_times) / len(completion_times) if completion_times else 0.0
        throughput = (
            len(self.completed_tasks) / self.current_timestep
            if self.current_timestep > 0
            else 0.0
        )
        pending = [task for task in self.tasks if task.status != TASK_COMPLETED]
        return {
            "completed_tasks": len(self.completed_tasks),
            "average_completion_time": average,
            "throughput": throughput,
            "throughput_over_time": list(self.throughput_over_time),
            "failed_plans": self.failed_plans,
            "replans": self.replans,
            "current_timestep": self.current_timestep,
            "pending_tasks": len(pending),
        }

    # ------------------------------------------------------------------ #
    # One timestep of MAPD logic
    # ------------------------------------------------------------------ #
    def _generate_tasks(self) -> None:
        if self.task_generator is None:
            return
        new_tasks = self.task_generator.generate(self.current_timestep, self._next_task_id)
        self.tasks.extend(new_tasks)
        self._next_task_id += len(new_tasks)

    def _assign_idle_agents(self) -> None:
        """Assign oldest tasks, then plan paths in that same simple order."""
        available_tasks = sorted(
            [task for task in self.tasks if task.status == TASK_AVAILABLE],
            key=lambda task: (task.created_time, task.task_id),
        )
        idle_agents = sorted(
            [agent for agent in self.agents.values() if agent.status == AGENT_IDLE],
            key=lambda agent: agent.agent_id,
        )

        assignments: List[Tuple[Agent, Task]] = []
        for task in available_tasks:
            if not idle_agents:
                break
            agent = self._choose_agent_for_task(task, idle_agents)
            idle_agents.remove(agent)
            assignments.append((agent, task))

        if not assignments:
            return

        assigned_agent_ids = {agent.agent_id for agent, _ in assignments}
        higher_paths = self._active_paths()
        higher_paths.extend(
            [agent.remaining_path() for agent in self.agents.values()
             if agent.status == AGENT_IDLE and agent.agent_id not in assigned_agent_ids]
        )

        for agent, task in assignments:
            path = self._plan_path_for_task(agent, task, higher_paths)
            if path is None:
                self.failed_plans += 1
                higher_paths.append(agent.remaining_path())
                continue

            task.status = TASK_ASSIGNED
            task.assigned_time = self.current_timestep
            agent.assigned_task = task
            agent.current_path = path
            agent.status = (
                AGENT_TO_PICKUP
                if agent.current_location != task.pickup
                else AGENT_TO_DELIVERY
            )

            # Later assignments treat this new route as a moving obstacle.
            higher_paths.append(path)

    def _move_agents(self) -> None:
        for agent in sorted(self.agents.values(), key=lambda a: a.agent_id):
            if agent.status == AGENT_IDLE:
                continue
            if len(agent.current_path) > 1:
                agent.current_path = agent.current_path[1:]
                agent.current_location = agent.current_path[0]
            elif agent.current_path:
                agent.current_location = agent.current_path[0]

    def _mark_task_progress(self) -> None:
        for agent in sorted(self.agents.values(), key=lambda a: a.agent_id):
            task = agent.assigned_task
            if task is None:
                continue

            if agent.status == AGENT_TO_PICKUP and agent.current_location == task.pickup:
                agent.status = AGENT_TO_DELIVERY

            if agent.status == AGENT_TO_DELIVERY and agent.current_location == task.delivery:
                task.status = TASK_COMPLETED
                task.completed_time = self.current_timestep
                self.completed_tasks.append(task)

                agent.assigned_task = None
                agent.current_path = [agent.current_location]
                agent.status = AGENT_IDLE

    def _record_metrics(self) -> None:
        if self.current_timestep == 0:
            self.throughput_over_time.append(0.0)
        else:
            self.throughput_over_time.append(len(self.completed_tasks) / self.current_timestep)

    # ------------------------------------------------------------------ #
    # Planning helpers
    # ------------------------------------------------------------------ #
    def _choose_agent_for_task(self, task: Task, idle_agents: List[Agent]) -> Agent:
        """Nearest reachable idle agent gets the oldest task.

        "Reachable" is checked with plain A* and ignores other agents. That is
        a simplification: the real collision-aware plan may still fail later.
        """
        reachable = []
        for agent in idle_agents:
            to_pickup = astar(self.grid, agent.current_location, task.pickup)
            to_delivery = astar(self.grid, task.pickup, task.delivery)
            if to_pickup is not None and to_delivery is not None:
                reachable.append((manhattan(agent.current_location, task.pickup), agent.agent_id, agent))

        if reachable:
            reachable.sort(key=lambda item: (item[0], item[1]))
            return reachable[0][2]

        # If reachability is not straightforward, fall back to the first idle
        # agent so the simulator stays simple and deterministic.
        return idle_agents[0]

    def _plan_path_for_task(
        self,
        agent: Agent,
        task: Task,
        higher_paths: List[List[Cell]],
    ) -> Optional[List[Cell]]:
        """Plan ``agent -> pickup -> delivery`` against higher-priority paths."""
        to_pickup = spacetime_astar(
            self.grid,
            agent.current_location,
            task.pickup,
            higher_paths,
        )
        if to_pickup is None:
            return None

        pickup_arrival = len(to_pickup) - 1
        shifted_higher_paths = [self._path_from_time(path, pickup_arrival) for path in higher_paths]
        to_delivery = spacetime_astar(
            self.grid,
            task.pickup,
            task.delivery,
            shifted_higher_paths,
        )
        if to_delivery is None:
            return None

        return to_pickup + to_delivery[1:]

    def _active_paths(self) -> List[List[Cell]]:
        """Remaining paths for agents that are already moving."""
        paths = []
        for agent in self.agents.values():
            if agent.status != AGENT_IDLE:
                paths.append(agent.remaining_path())
        return paths

    @staticmethod
    def _path_from_time(path: List[Cell], offset: int) -> List[Cell]:
        """Return another agent's path as seen after ``offset`` timesteps."""
        if not path:
            return []
        if offset < len(path):
            return path[offset:]
        return [path[-1]]
