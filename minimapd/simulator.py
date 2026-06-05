"""A tiny online MAPD simulator.

The loop uses a simplified Token Passing-style planner:

1. random tasks appear over time,
2. idle agents receive a shared token one at a time,
3. each assigned agent plans ``current -> pickup -> delivery``,
4. agents move one cell per timestep,
5. delivered tasks are marked complete,
6. simple metrics are recorded.

This is not full Token Passing and not a complete MAPD solver. It has no task
stealing, no endpoint reservation policy, no global replanning, and no proof of
completeness. It is just enough machinery to connect the static MAPF planner to
online tasks.
"""

from __future__ import annotations

from typing import Dict, List, Optional

from .agent import AGENT_IDLE, AGENT_TO_DELIVERY, AGENT_TO_PICKUP, Agent
from .grid import GridMap
from .task import TASK_COMPLETED, RandomTaskGenerator, Task
from .token_passing import SimplifiedTokenPassingPlanner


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
        self.token_planner = SimplifiedTokenPassingPlanner(grid)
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
            "average_service_time": average,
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
        """Let idle agents use the simplified Token Passing-style planner."""
        failures = self.token_planner.plan_for_idle_agents(
            self.agents,
            self.tasks,
            self.current_timestep,
        )
        self.failed_plans += failures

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
