"""The warehouse grid map.

Coordinate convention
---------------------
We use ``(row, col)`` integer tuples for every cell, where ``row`` grows
downward and ``col`` grows to the right. This matches how the grid is printed
to the terminal (row = line number, col = character position), which keeps the
ASCII rendering easy to reason about.

    (0,0) (0,1) (0,2) ...
    (1,0) (1,1) (1,2) ...
    ...

A cell is either FREE (an agent may stand there / pass through) or an OBSTACLE
(a shelf or wall, never traversable). In a real warehouse you would also model
shelves you can drive *under* but not *stop on*; we keep it simple here and
treat every obstacle as fully blocking.
"""

from __future__ import annotations

from typing import Iterable, List, Optional, Sequence, Tuple

import numpy as np

Cell = Tuple[int, int]  # (row, col)


class GridMap:
    """A 2D warehouse grid of free cells and obstacles.

    Internally the map is a numpy array of ints where 0 == free and
    1 == obstacle. We keep the array private-ish (``self.grid``) and expose
    small helper methods so the rest of the code never has to remember the
    encoding.
    """

    FREE = 0
    OBSTACLE = 1

    # Glyphs used by ``render``. Kept in one place so the legend and the
    # drawing code can never drift apart.
    GLYPH_FREE = "."
    GLYPH_OBSTACLE = "#"
    GLYPH_START = "S"
    GLYPH_GOAL = "G"
    GLYPH_PATH = "*"

    def __init__(self, grid: Sequence[Sequence[int]]):
        # Copy into a numpy array so callers can't mutate our internals by
        # accident, and so we get cheap shape/bounds handling.
        self.grid = np.array(grid, dtype=int)
        if self.grid.ndim != 2:
            raise ValueError("grid must be 2D (a list of equal-length rows)")
        self.n_rows, self.n_cols = self.grid.shape

    # ------------------------------------------------------------------ #
    # Construction helpers
    # ------------------------------------------------------------------ #
    @classmethod
    def from_ascii(cls, lines: Iterable[str], obstacle_char: str = "#") -> "GridMap":
        """Build a map from an ASCII drawing.

        Any character equal to ``obstacle_char`` becomes an obstacle; every
        other character becomes a free cell. This is the most convenient way
        to hand-author a small warehouse in a demo or test::

            GridMap.from_ascii([
                "......",
                ".##.#.",
                "....#.",
            ])
        """
        rows: List[List[int]] = []
        for line in lines:
            rows.append([cls.OBSTACLE if ch == obstacle_char else cls.FREE for ch in line])
        widths = {len(r) for r in rows}
        if len(widths) > 1:
            raise ValueError(f"all ASCII rows must have the same length, got widths {sorted(widths)}")
        return cls(rows)

    @classmethod
    def empty(cls, n_rows: int, n_cols: int) -> "GridMap":
        """An obstacle-free map of the given size (handy for tests)."""
        return cls(np.zeros((n_rows, n_cols), dtype=int))

    # ------------------------------------------------------------------ #
    # Queries
    # ------------------------------------------------------------------ #
    def in_bounds(self, cell: Cell) -> bool:
        r, c = cell
        return 0 <= r < self.n_rows and 0 <= c < self.n_cols

    def is_free(self, cell: Cell) -> bool:
        """True if the cell is inside the grid AND not an obstacle."""
        return self.in_bounds(cell) and self.grid[cell] == self.FREE

    def neighbors(self, cell: Cell, allow_wait: bool = False) -> List[Cell]:
        """The free successors of ``cell``.

        Movement is 4-connected: up, down, left, right -- no diagonals. Only
        free, in-bounds cells are returned.

        If ``allow_wait`` is True, ``cell`` itself is appended as a successor:
        the "wait" action of staying put for one step. We keep it off by
        default because it is only useful for time-expanded planning (an agent
        pausing to let another pass). In the single-agent search it makes no
        difference -- see ``astar`` for the explanation -- but having the hook
        here means the same neighbor function can be reused later.
        """
        r, c = cell
        candidates = [(r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)]
        result = [n for n in candidates if self.is_free(n)]
        if allow_wait and self.is_free(cell):
            result.append(cell)
        return result

    def free_cells(self) -> List[Cell]:
        """Every free cell, in row-major order (useful for placing agents)."""
        return [(int(r), int(c)) for r, c in zip(*np.where(self.grid == self.FREE))]

    # ------------------------------------------------------------------ #
    # ASCII rendering
    # ------------------------------------------------------------------ #
    def render(
        self,
        path: Optional[Sequence[Cell]] = None,
        start: Optional[Cell] = None,
        goal: Optional[Cell] = None,
    ) -> str:
        """Return a printable ASCII picture of the map.

        Legend:
            ``#`` obstacle      ``.`` free cell
            ``S`` start         ``G`` goal
            ``*`` path cell (between start and goal)

        ``start``/``goal`` are drawn on top of the path so they stay visible.
        If you pass a ``path`` but no explicit start/goal, the path's endpoints
        are used automatically.
        """
        # Start from the raw obstacle/free picture.
        chars = [
            [self.GLYPH_OBSTACLE if self.grid[r, c] == self.OBSTACLE else self.GLYPH_FREE
             for c in range(self.n_cols)]
            for r in range(self.n_rows)
        ]

        path = list(path) if path is not None else []
        if path:
            if start is None:
                start = path[0]
            if goal is None:
                goal = path[-1]
            for cell in path:
                if self.in_bounds(cell):
                    r, c = cell
                    chars[r][c] = self.GLYPH_PATH

        # Draw endpoints last so they overwrite the path markers and stay
        # visible. Goal is drawn after start, so if start == goal you see 'G'.
        if start is not None and self.in_bounds(start):
            chars[start[0]][start[1]] = self.GLYPH_START
        if goal is not None and self.in_bounds(goal):
            chars[goal[0]][goal[1]] = self.GLYPH_GOAL

        return "\n".join("".join(row) for row in chars)

    def __repr__(self) -> str:
        n_obstacles = int(np.count_nonzero(self.grid == self.OBSTACLE))
        return f"GridMap({self.n_rows}x{self.n_cols}, {n_obstacles} obstacles)"
