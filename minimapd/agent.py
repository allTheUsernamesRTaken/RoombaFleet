"""Agent state for the simple MAPD simulator.

Agents are deliberately plain dataclasses. The simulator mutates these fields
as time advances: assign a task, follow a precomputed path, then become idle
again at the delivery location.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from .grid import Cell
from .task import Task


AGENT_IDLE = "idle"
AGENT_TO_PICKUP = "to_pickup"
AGENT_TO_DELIVERY = "to_delivery"


@dataclass
class Agent:
    """A lightweight moving agent."""

    agent_id: int
    current_location: Cell
    assigned_task: Optional[Task] = None
    current_path: List[Cell] = field(default_factory=list)
    status: str = AGENT_IDLE

    def remaining_path(self) -> List[Cell]:
        """Path from now onward, always including the current cell."""
        return self.current_path if self.current_path else [self.current_location]
