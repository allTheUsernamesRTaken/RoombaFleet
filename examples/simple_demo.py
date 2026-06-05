"""simple_demo.py -- an end-to-end tour of MiniMAPD's static planning pieces.

Run it with:

    python examples/simple_demo.py

It walks through, in order:

    1. A*                  -- a single agent's shortest path around shelves.
    2. Prioritized planning -- 5 agents planned one-at-a-time by priority.
    3. Collision checking   -- proving the joint plan has no conflicts.
    4. Metrics              -- total path length and makespan.
    5. ASCII visualization  -- a step-by-step "animation" of the agents moving.

Everything here is deliberately small and printed to the terminal so you can
follow exactly what each module does. Nothing is research-grade; see README.md.
"""

import argparse
import os
import sys
from pathlib import Path

# Let the file run directly without installing the package.
REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from minimapd import (  # noqa: E402
    GridMap,
    astar,
    detect_collisions,
    has_collision,
    pad_paths,
    prioritized_planning,
)


# A small warehouse: rows 0/3/6 are open aisles; the '#' blocks are shelves.
# Vertical travel happens through the open columns (0, 4, 8, 10).
WAREHOUSE = [
    "...........",
    ".###.###.#.",
    ".###.###.#.",
    "...........",
    ".###.###.#.",
    ".###.###.#.",
    "...........",
]


def section(title: str) -> None:
    """Print a labeled divider so the five parts are easy to tell apart."""
    print("\n" + "=" * 64)
    print(title)
    print("=" * 64)


def render_timeline(grid: GridMap, paths) -> None:
    """ASCII 'animation': one frame per timestep with each agent's id drawn in.

    Shorter paths are padded so every agent is shown waiting at its goal once it
    arrives (see minimapd.collisions.pad_paths). If two agents ever landed on the
    same cell we'd draw an 'X' -- but a correct plan never does.
    """
    padded = pad_paths(paths)
    makespan = max(len(p) for p in padded.values())

    for t in range(makespan):
        # Start each frame from the raw obstacle map, then stamp in the agents.
        chars = [list(row) for row in grid.render().splitlines()]
        for agent_id, path in padded.items():
            r, c = path[t]
            chars[r][c] = "X" if chars[r][c].isdigit() else str(agent_id)
        print(f"\n  t = {t}")
        for row in chars:
            print("   " + "".join(row))


def save_timeline_gif(grid: GridMap, paths, save_path: Path, fps: int = 2) -> None:
    """Save the same timeline as a small matplotlib GIF."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt  # noqa: E402
    from matplotlib.animation import FuncAnimation, PillowWriter  # noqa: E402
    from matplotlib.colors import ListedColormap  # noqa: E402

    padded = pad_paths(paths)
    makespan = max(len(p) for p in padded.values())
    colors = {
        1: "#2f6fbb",
        2: "#d1495b",
        3: "#2a9d8f",
        4: "#f4a261",
        5: "#7b2cbf",
    }

    fig, ax = plt.subplots(figsize=(grid.n_cols * 0.45, grid.n_rows * 0.45))

    def draw_frame(t: int):
        ax.clear()
        ax.imshow(
            grid.grid,
            cmap=ListedColormap(["#fbfbfb", "#333333"]),
            vmin=0,
            vmax=1,
        )
        ax.set_title(f"MiniMAPD static plan, t={t}", fontsize=10)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_xticks([x - 0.5 for x in range(1, grid.n_cols)], minor=True)
        ax.set_yticks([y - 0.5 for y in range(1, grid.n_rows)], minor=True)
        ax.grid(which="minor", color="#dddddd", linewidth=0.6)

        for agent_id, path in padded.items():
            r, c = path[t]
            color = colors.get(agent_id, "#555555")
            ax.scatter(c, r, s=260, color=color, edgecolor="white", linewidth=1.2)
            ax.text(
                c,
                r,
                str(agent_id),
                ha="center",
                va="center",
                color="white",
                fontsize=9,
                weight="bold",
            )
        return []

    animation = FuncAnimation(fig, draw_frame, frames=makespan, interval=1000 // fps)
    save_path.parent.mkdir(parents=True, exist_ok=True)
    animation.save(save_path, writer=PillowWriter(fps=fps))
    plt.close(fig)


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Run the MiniMAPD static planning demo.")
    parser.add_argument(
        "--animate",
        action="store_true",
        help="also render the timeline as a GIF",
    )
    parser.add_argument(
        "--save",
        default=None,
        help="GIF path to write when --animate is used, relative to the repo root",
    )
    return parser.parse_args(argv)


def main(argv=None) -> None:
    args = parse_args(argv)
    grid = GridMap.from_ascii(WAREHOUSE)

    # ---------------------------------------------------------------- #
    # 1. A* for a single agent
    # ---------------------------------------------------------------- #
    section("1. A* -- single-agent shortest path")
    start, goal = (0, 0), (6, 8)
    path = astar(grid, start, goal)
    print(f"Planning one agent from {start} to {goal} ...\n")
    print("Legend:  # shelf   . free   S start   G goal   * path\n")
    print(grid.render(path=path, start=start, goal=goal))
    print(f"\nPath length: {len(path) - 1} steps")

    # ---------------------------------------------------------------- #
    # 2. Prioritized planning for 5 agents
    # ---------------------------------------------------------------- #
    section("2. Prioritized planning -- 5 agents")
    # agent_id -> (start, goal). Agents 1 & 2 are sent head-on along the top
    # aisle to show the lower-priority one yielding instead of colliding.
    agents = {
        1: ((0, 0), (0, 10)),
        2: ((0, 10), (0, 0)),
        3: ((6, 0), (6, 10)),
        4: ((3, 0), (3, 10)),
        5: ((0, 4), (6, 4)),
    }
    print("Agents are planned one at a time, in priority order 1..5.")
    print("Each new agent must avoid the higher-priority agents already placed.\n")
    for aid, (s, g) in agents.items():
        print(f"  agent {aid}: start {s} -> goal {g}")

    result = prioritized_planning(grid, agents)
    print("\n" + result.message)
    if not result.success:
        print("No joint plan produced -- try a different priority order.")
        return

    print("\nResulting paths (one cell per timestep; repeats are 'wait' steps):")
    for aid, p in result.paths.items():
        print(f"  agent {aid} ({len(p) - 1} steps): {p}")

    # ---------------------------------------------------------------- #
    # 3. Collision checking on the resulting paths
    # ---------------------------------------------------------------- #
    section("3. Collision checking")
    collisions = detect_collisions(result.paths)
    print("We re-check the joint plan with the collision module (independent of")
    print("the planner) as a sanity check that no two agents conflict.\n")
    if has_collision(result.paths):
        print(f"Collisions detected ({len(collisions)}):")
        for c in collisions:
            print(f"  {c}")
    else:
        print("No collisions detected -- the plan is conflict-free.")

    # ---------------------------------------------------------------- #
    # 4. Metrics
    # ---------------------------------------------------------------- #
    section("4. Metrics")
    m = result.metrics
    print(f"  agents planned     : {m['num_agents']}")
    print(f"  total path length  : {m['total_path_length']}  (sum of every agent's moves)")
    print(f"  makespan           : {m['makespan']}  (timestep the last agent arrives)")
    print(f"  planning succeeded : {m['success']}")

    # ---------------------------------------------------------------- #
    # 5. ASCII visualization
    # ---------------------------------------------------------------- #
    section("5. ASCII visualization (step-by-step)")
    print("Each frame is the warehouse at one timestep; digits are agent ids.")
    render_timeline(grid, result.paths)

    if args.animate:
        save_path = Path(args.save or "outputs/demo.gif")
        if not save_path.is_absolute():
            save_path = REPO_ROOT / save_path
        save_timeline_gif(grid, result.paths, save_path)
        print(f"\nSaved animation to {save_path}")


if __name__ == "__main__":
    main()
