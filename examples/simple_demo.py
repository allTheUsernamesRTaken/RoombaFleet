"""simple_demo.py -- run A* on a tiny warehouse map and print the result.

Run it with:

    python examples/simple_demo.py

It builds a small grid with "shelf" obstacles, plans a single-agent shortest
path with A*, prints the path coordinates, and draws an ASCII picture.
"""

# Allow running this file directly (``python examples/simple_demo.py``) without
# installing the package, by adding the repo root to the import path.
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from minimapd import GridMap, astar  # noqa: E402


def main() -> None:
    # A small 6x10 warehouse. '#' are shelves/obstacles, '.' are free aisles.
    warehouse = GridMap.from_ascii([
        "..........",
        ".####.###.",
        ".#......#.",
        ".#.####.#.",
        "...#......",
        ".###.####.",
    ])

    start = (0, 0)   # top-left corner
    goal = (5, 9)    # bottom-right corner

    print(f"Warehouse map: {warehouse!r}")
    print(warehouse.render())
    print(f"\nPlanning a path from start={start} to goal={goal} ...\n")

    path = astar(warehouse, start, goal)

    if path is None:
        print("No path found! (the goal is unreachable on this map)")
        return

    print(f"Path length: {len(path)} cells ({len(path) - 1} steps)")
    print("Path:", " -> ".join(str(c) for c in path))
    print("\nLegend:  # obstacle   . free   S start   G goal   * path\n")
    print(warehouse.render(path=path, start=start, goal=goal))


if __name__ == "__main__":
    main()
