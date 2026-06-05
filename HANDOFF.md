# MiniMAPD - Handoff / Progress Doc

A handoff note for whoever (human or another Codex instance) continues this
project. Read this together with `README.md`. Last updated after the simplified
Token Passing-style MAPD loop and browser step-through viewer milestones.

---

## 1. What This Project Is

A minimal, student-built multi-agent pickup-and-delivery (MAPD) warehouse
simulator, inspired by the problem setting in "Lifelong Multi-Agent Path
Finding for Online Pickup and Delivery Tasks" (Hang Ma et al., AAMAS 2017).

Explicit non-goals:
- NOT a research-grade system, NOT a paper reproduction, NOT state-of-the-art.
- NO ROS, NO real-robot dependency, NO database, NO web framework, NO heavy
  dependencies.
- Keep everything simple, readable, reproducible, and honestly documented.
- Code should look student-written, not like a production framework. Comments
  should explain the algorithmic idea and simplifications.

The browser viewer is only a local debugging/educational visualizer for exported
JSON. Simulation and planning logic stay in Python.

Tech stack:
- Python 3.10+
- numpy
- pytest if available
- Plain HTML/CSS/JavaScript for the viewer
- matplotlib/pandas are listed for possible later milestones, but not required
  by the current viewer.

---

## 2. Current Status - What Works Today

| Module/File | Status | What it does |
| --- | --- | --- |
| `minimapd/grid.py` | done | `GridMap`: free/obstacle grid, ASCII construction/rendering, 4-connected neighbors, free-cell listing |
| `minimapd/astar.py` | done | Single-agent A* with Manhattan heuristic |
| `minimapd/collisions.py` | done | Vertex and edge-swap collision checks over timestep-indexed paths |
| `minimapd/planners.py` | done | Space-time A* and static prioritized planning baseline |
| `minimapd/task.py` | done | `Task` dataclass and `RandomTaskGenerator` |
| `minimapd/agent.py` | done | Lightweight `Agent` dataclass with location, assigned task, path, status |
| `minimapd/token_passing.py` | done | Simplified Token Passing-style planner with shared reservation token |
| `minimapd/simulator.py` | done | Online MAPD loop: generate tasks, token-plan for idle agents, move agents, complete tasks, record metrics |
| `examples/simple_demo.py` | done | Static A*/prioritized-planning demo with ASCII timeline |
| `examples/mapd_demo.py` | done | 50-step online pickup-and-delivery demo |
| `examples/token_passing_comparison_demo.py` | done | Static prioritized planning vs online simplified Token Passing-style MAPD comparison |
| `examples/export_simulation.py` | done | Exports `outputs/simulation.json` for the browser viewer |
| `viewer/` | done | Plain local HTML/CSS/JS step-through viewer using canvas |
| `outputs/simulation.json` | generated | Current exported demo timeline, 51 frames |
| `tests/*.py` | done | Standalone-runnable tests; current suite has 38 passing tests |

Verified most recently:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
# 38 passed
```

Also verified:
- `.\.venv\Scripts\python.exe examples\export_simulation.py`
  wrote `outputs/simulation.json`.
- `node --check viewer\app.js` passed.
- A temporary local HTTP server returned `200` for both
  `/viewer/index.html` and `/outputs/simulation.json`.

Note: the in-app browser runtime itself hit a Windows sandbox spawn issue during
verification, so no screenshot was captured. The static files and JSON responses
were checked successfully.

---

## 3. How To Run

From the project root `MiniMAPD/`:

```powershell
# Static MAPF demo
.\.venv\Scripts\python.exe examples\simple_demo.py

# Online MAPD demo
.\.venv\Scripts\python.exe examples\mapd_demo.py

# Static vs online comparison
.\.venv\Scripts\python.exe examples\token_passing_comparison_demo.py

# Export data for the browser viewer
.\.venv\Scripts\python.exe examples\export_simulation.py

# Tests
.\.venv\Scripts\python.exe -m pytest -q
```

Browser viewer:

```powershell
.\.venv\Scripts\python.exe examples\export_simulation.py
.\.venv\Scripts\python.exe -m http.server 8765 --bind 127.0.0.1
```

Then open:

```text
http://127.0.0.1:8765/viewer/index.html
```

You can also open `viewer/index.html` directly, but some browsers block
`fetch()` from `file://`. The viewer tries, in order:
1. `../outputs/simulation.json`
2. `viewer/sample_simulation.json`
3. an embedded sample object in `viewer/app.js`

Keep each test file standalone-runnable with an `if __name__ == "__main__":`
PASS/FAIL runner. That pattern already exists in the suite.

---

## 4. Key Conventions And Design Decisions

These choices are load-bearing; preserve them unless the user explicitly wants
to change project direction.

- Coordinates are `(row, col)` tuples. `row` grows downward, `col` grows right.
  Do not switch to `(x, y)`.
- Movement is 4-connected, unit step cost, no diagonals.
- Paths are lists of cells indexed by timestep: `path[t]` is where the agent is
  at time `t`.
- Once a path ends, collision checking and reservation logic assume the agent
  parks on the final cell.
- Only two MAPF collision types are modeled: vertex conflicts and edge-swap
  conflicts. There is no robot footprint, rotation, velocity, or following
  conflict model.
- Determinism matters. Existing planners sort IDs and use deterministic
  tie-breakers. New experiments should be reproducible with seeds.
- Keep docs honest. Do not call this full Token Passing, complete, optimal, or a
  reproduction of the MAPD paper.

---

## 5. How The Planning Pieces Work

### Static prioritized planning

`minimapd/planners.py` plans agents one at a time in priority order. Each new
agent runs `spacetime_astar`, avoiding already-planned higher-priority paths as
moving obstacles. It forbids:
- vertex conflict: two agents in the same cell at the same timestep,
- edge-swap conflict: agents traversing the same edge in opposite directions in
  the same timestep.

This is incomplete and suboptimal. A bad priority order can fail even when a
solution exists. That is expected and documented.

### Simplified Token Passing-style MAPD planner

`minimapd/token_passing.py` has two central classes:
- `TokenReservationTable`: shared token mapping `agent_id -> reserved path`
- `SimplifiedTokenPassingPlanner`: gives idle agents the token one at a time

When an agent is idle:
1. It receives the token.
2. It greedily selects an available task.
3. It plans `current -> pickup -> delivery` using `spacetime_astar`.
4. It avoids all other paths already stored in the token.
5. It writes its reserved path back to the token and releases it.

Agents without tasks reserve a one-cell wait path at their current location.
Because the planner treats the final path cell as parked forever, this means
"I am waiting here; do not route another agent through me."

Important simplifications compared with full MAPD Token Passing research:
- Greedy task assignment only.
- No endpoint classification or special endpoint reservation rules.
- No task stealing.
- No global replanning.
- No completeness or optimality guarantee.
- Failed planning attempts are counted, but there is no sophisticated repair.

### Simulator loop

`minimapd/simulator.py` owns the online loop:
1. Generate random tasks.
2. Let idle agents use the simplified Token Passing-style planner.
3. Move each agent one timestep along its current path.
4. Update pickup/delivery status and complete tasks.
5. Record metrics.

Metrics currently include:
- `completed_tasks`
- `average_completion_time`
- `average_service_time`
- `throughput`
- `throughput_over_time`
- `failed_plans`
- `replans` (currently always 0)
- `current_timestep`
- `pending_tasks`

---

## 6. Browser Viewer / Export Format

`examples/export_simulation.py` runs a Python simulation and writes:

```text
outputs/simulation.json
```

The JSON includes:
- `grid.width`, `grid.height`, `grid.obstacles`
- top-level `obstacles` for easy viewer access
- `agents`
- `tasks`
- `frames`
- `metrics`

Each frame includes:
- `timestep`
- `agent_positions`
- `agent_statuses`
- `active_tasks`
- `completed_task_count`
- `planned_paths`

`viewer/app.js` renders the data on an HTML canvas:
- shelves/obstacles
- agents with labels
- pickup/delivery markers
- optional planned paths
- timestep, completed task count, average service time
- agent/task side lists
- play, pause, step forward, step backward, reset, speed slider

This is deliberately not React, not a backend, and not a dashboard. It is a
local debugging and teaching tool.

---

## 7. Current Working Tree Notes

At the time this handoff was updated, the recent viewer/export work was not
committed. Expected changed/untracked files include:

- `README.md`
- `HANDOFF.md`
- `examples/export_simulation.py`
- `outputs/simulation.json`
- `tests/test_export_simulation.py`
- `viewer/index.html`
- `viewer/style.css`
- `viewer/app.js`
- `viewer/sample_simulation.json`

Earlier MAPD/token files may already be present but uncommitted depending on
when the next instance picks up:

- `minimapd/agent.py`
- `minimapd/task.py`
- `minimapd/simulator.py`
- `minimapd/token_passing.py`
- `tests/test_simulator.py`
- `tests/test_token_passing.py`
- `examples/mapd_demo.py`
- `examples/token_passing_comparison_demo.py`

Generated `__pycache__` files may appear modified after running Python. They are
test/run noise only; do not include them in meaningful changes.

---

## 8. Suggested Next Steps

Reasonable next milestones:

1. Add a lightweight benchmark script that sweeps seeds, task rates, and agent
   counts, then writes CSV results.
2. Add a matplotlib animation only if useful; the browser viewer may already be
   enough for educational debugging.
3. Add more simulator tests around collision-free token reservations over time.
4. Add a small README screenshot or GIF only after the viewer is visually
   checked in a real browser.
5. Consider cleaning up tracked bytecode if any `__pycache__` files are already
   in git, but do not mix that cleanup with feature work unless the user asks.

Do not add ROS, a web framework, a database, or a production-style architecture.
