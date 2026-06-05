"""Pickup-and-delivery tasks for the simple MAPD simulator.

A MAPD task has two endpoints: an agent first visits the pickup cell, then
continues to the delivery cell. Real MAPD systems often track richer task
metadata and endpoint rules; here we keep only the fields needed for a readable
online simulation.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import List, Optional, Sequence

from .grid import Cell


TASK_AVAILABLE = "available"
TASK_ASSIGNED = "assigned"
TASK_COMPLETED = "completed"


@dataclass
class Task:
    """A single pickup-and-delivery request."""

    task_id: int
    pickup: Cell
    delivery: Cell
    created_time: int
    assigned_time: Optional[int] = None
    completed_time: Optional[int] = None
    status: str = TASK_AVAILABLE

    def completion_time(self) -> Optional[int]:
        """How long the task spent in the system, if it is complete."""
        if self.completed_time is None:
            return None
        return self.completed_time - self.created_time


class RandomTaskGenerator:
    """Create random tasks from allowed pickup and delivery cells.

    The generator is intentionally small: every timestep has an independent
    chance to release a task. A seed gives reproducible demos and experiments.
    """

    def __init__(
        self,
        pickup_cells: Sequence[Cell],
        delivery_cells: Sequence[Cell],
        spawn_probability: float = 0.4,
        seed: Optional[int] = None,
    ):
        if not pickup_cells:
            raise ValueError("pickup_cells must not be empty")
        if not delivery_cells:
            raise ValueError("delivery_cells must not be empty")
        if not 0.0 <= spawn_probability <= 1.0:
            raise ValueError("spawn_probability must be between 0 and 1")

        self.pickup_cells = list(pickup_cells)
        self.delivery_cells = list(delivery_cells)
        self.spawn_probability = spawn_probability
        self.rng = random.Random(seed)

    def generate(self, timestep: int, next_task_id: int) -> List[Task]:
        """Return zero or one newly released task for this timestep."""
        if self.rng.random() > self.spawn_probability:
            return []

        pickup = self.rng.choice(self.pickup_cells)
        delivery = self.rng.choice(self.delivery_cells)

        # Avoid degenerate pickup==delivery tasks when the provided endpoint
        # sets overlap. If every delivery is the pickup, we accept the simple
        # task rather than looping forever.
        if len(self.delivery_cells) > 1:
            while delivery == pickup:
                delivery = self.rng.choice(self.delivery_cells)

        return [Task(next_task_id, pickup, delivery, timestep)]
