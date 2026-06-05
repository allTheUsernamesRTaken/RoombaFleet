# MiniMAPD — Handoff / Progress Doc

A handoff note for whoever (human or another Claude Code instance) continues this
project. Read this together with `README.md`. Last updated after the static
multi-agent planning milestone.

---

## 1. What this project is

A **minimal, student-built** multi-agent pickup-and-delivery (MAPD) warehouse
simulator, inspired by the problem setting in *"Lifelong Multi-Agent Path
Finding for Online Pickup and Delivery Tasks"* (Hang Ma et al., AAMAS 2017).

**Explicit non-goals** (these are commitments — do not violate them):
- NOT a research-grade system, NOT a paper reproduction, NOT state-of-the-art.
- NO web app, NO ROS, NO real-robot dependency, NO heavy dependencies.
- Keep everything **simple, readable, reproducible, and honestly documented**.
- Code should look student-written, not like a production framework. Comments
  should explain the *algorithmic idea* and *any simplifications*.

The audience is robotics / multi-agent-planning professors evaluating whether
the author can read a paper, implement baselines, run experiments, visualize,
and document limitations honestly.

Tech stack: Python 3.10+, numpy, matplotlib, pandas (only where needed), pytest
(optional). Nothing else.

---

## 2. Current status — what works today

| Module | Status | What it does |
| ------ | ------ | ------------ |
| `minimapd/grid.py` | done | `GridMap`: free/obstacle grid, `from_ascii`, `empty`, `neighbors` (4-connected, optional `allow_wait`), `free_cells`, ASCII `render(path, start, goal)` with glyph constants |
| `minimapd/astar.py` | done | `astar(grid, start, goal, allow_wait=False)` single-agent shortest path; `manhattan` heuristic |
| `minimapd/collisions.py` | done | `Collision` dataclass; `pad_paths`; `detect_vertex_collisions`; `detect_edge_collisions`; `detect_collisions`; `has_collision` |
| `minimapd/planners.py` | done | `spacetime_astar` (time-expanded A* avoiding reservations); `prioritized_planning` -> `PlanResult`; `plan_metrics` |
| `examples/simple_demo.py` | done | End-to-end tour: A* -> prioritized planning (5 agents) -> collision check -> metrics -> ASCII timeline animation |
| `tests/test_astar.py` | done | 13 tests |
| `tests/test_collisions.py` | done | 11 tests |
| `tests/test_planners.py` | done | 6 tests |

**All 30 tests pass.** The demo runs without crashing.

### Not built yet (the remaining roadmap)
- `minimapd/task.py` — pickup-and-delivery task: a pickup cell + a delivery cell.
- `minimapd/agent.py` — agent state (id, location, current task, carrying?).
- `minimapd/simulator.py` — the **simplified Token-Passing-style MAPD loop**:
  tasks arrive over time, idle agents claim them, the planner routes agents,
  the world steps forward. This is the central remaining piece.
- `minimapd/visualize.py` — matplotlib animation (the current demo only does
  ASCII; this adds a real figure/animation).
- `minimapd/benchmark.py` + `examples/benchmark_demo.py` — sweep parameters
  (#agents, map, #tasks), collect metrics into a pandas DataFrame / CSV.
- `tests/test_collisions.py` exists; consider `test_simulator.py` later.

---

## 3. How to run

From the project root `MiniMAPD/`:

```bash
# Demo (the best overview of everything working)
python examples/simple_demo.py

# Tests — pytest is OPTIONAL. Each test file has a built-in standalone runner.
python tests/test_astar.py
python tests/test_collisions.py
python tests/test_planners.py

# If pytest is installed:
python -m pytest -q
```

> NOTE: pytest is **not currently installed** in the dev environment, which is
> why every test file ends with an `if __name__ == "__main__":` block that runs
> its `test_*` functions and prints PASS/FAIL. Keep that pattern for new test
> files so the suite works without pytest.

The repo is **not a git repository yet**. If you want history, `git init` and add
a `.gitignore` for `__pycache__/` and `*.pyc`.

---

## 4. Key conventions & design decisions (read before editing)

These choices are load-bearing; new code should follow them.

- **Coordinates are `(row, col)` tuples.** `row` grows down, `col` grows right —
  matches ASCII printing. Used everywhere. Don't switch to `(x, y)`.
- **Movement is 4-connected**, unit step cost, no diagonals.
- **`wait` action**: staying in place for one step. Off by default in plain
  `astar` (it can never help a timeless single-agent search). It is essential
  in `spacetime_astar`, which always uses `allow_wait=True`.
- **Paths are lists of cells indexed by timestep**: `path[t]` = where the agent
  is at time `t`. `path[0]` is the start, `path[-1]` is the goal. `len(path)-1`
  = number of moves = that agent's cost.
- **"Park at goal" assumption**: once an agent finishes, it waits on its goal
  forever. `pad_paths` implements this by repeating the last cell; reservation
  tables in `planners.py` block a finished agent's goal cell for all later `t`.
- **Two collision types only** (standard MAPF): *vertex* (same cell, same step)
  and *edge/swap* (A: x->y while B: y->x). We deliberately do NOT model agent
  size/footprint, rotation, or "following" conflicts.
- **Determinism / reproducibility**: planners and detectors iterate agents in
  sorted order and use an insertion-counter tie-breaker in heaps. Keep new code
  deterministic so experiments reproduce.
- **`metrics`**: `total_path_length` = sum of `len(path)-1` (sum of costs);
  `makespan` = `max(len(path)-1)` (latest arrival). `plan_metrics(paths,
  success)` is the single source of truth — reuse it in the benchmark.
- **Honesty in docs**: every module docstring states the simplifications. The
  README "Honest limitations" section must stay accurate as features land.

### How prioritized planning works (the current planner)
Agents are planned one at a time in a fixed priority order. Each new agent runs
`spacetime_astar`, treating already-planned (higher-priority) agents as moving
obstacles via reservation tables (`_build_reservations`):
- `vertex_block[t]` = cells occupied at time `t`,
- `edge_block[t]` = directed moves `(from,to)` taken between `t` and `t+1` (used
  to forbid the reverse move = a swap),
- `horizon` = last timestep anything moves; past it the world is static and we
  reuse the `horizon` snapshot.

It is **incomplete** (a bad priority order can make a solvable instance fail —
e.g. a high-priority agent parking on the only corridor a low-priority agent
needs) and **suboptimal** (early agents are selfish). On failure it returns
`PlanResult(success=False, ...)` with a message naming the stuck agent. This is
expected and documented — do not try to make it "always succeed".

---

## 5. Suggested next step (recommended order)

The natural next milestone is the **MAPD loop**, which is what ties this to the
paper's online pickup-and-delivery setting:

1. `task.py`: a `Task` (pickup cell, delivery cell, release time). Maybe a
   helper to generate random tasks on free cells.
2. `agent.py`: lightweight agent state (id, current cell, assigned task,
   phase = going-to-pickup / going-to-delivery / idle).
3. `simulator.py`: a **simplified Token-Passing** loop:
   - tasks enter an open pool at their release time,
   - idle agents claim a task (e.g. nearest available pickup),
   - call the existing planner to route claimed agents (reuse
     `spacetime_astar` / prioritized planning — do NOT rewrite path search),
   - step the world one timestep; when an agent reaches a pickup then delivery,
     complete the task and free the agent,
   - record metrics: throughput (tasks/timestep), avg service time, makespan.
   Keep it a clear loop; cite which simplifications differ from real Token
   Passing (e.g. no reservation of "endpoints", simpler task assignment).
4. Then `visualize.py` (matplotlib) and `benchmark.py` (pandas -> CSV).

Reuse existing modules aggressively; the collision checker is the cross-check
for any new planner output.

---

## 6. Gotchas

- Windows + PowerShell environment. Use `python` (Python 3.11 is installed).
- `numpy`, `matplotlib`, `pandas` are installed; **`pytest` is not**.
- `GridMap.grid` is a numpy array indexed `grid[row, col]` (0=free, 1=obstacle).
- `spacetime_astar` has a finite time bound (`horizon + #free_cells + 1`) so it
  terminates and returns `None` when no conflict-free path exists — don't remove
  that bound or it can loop on unsolvable instances.
- Keep each test file runnable standalone (the `__main__` PASS/FAIL runner).
