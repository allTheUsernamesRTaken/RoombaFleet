# MiniMAPD

A **minimal, student-built** multi-agent pickup-and-delivery (MAPD) warehouse
simulator, written to help me understand how multi-agent path-finding ideas
turn into runnable experiment code.

It is inspired by the problem setting in *"Lifelong Multi-Agent Path Finding
for Online Pickup and Delivery Tasks"* (Hang Ma, Jiaoyang Li, T. K. Satish
Kumar, Sven Koenig). **This is not a reproduction of that paper and not a novel
algorithm.** It is a learning project: simple baselines, small experiments,
honest limitations.

## Why this exists

I have robotics/software experience from FRC and personal coding projects, but
I only have one physical robot at home. Multi-robot coordination needs *many*
agents and *reproducible* experiments, so I'm studying the problem in
simulation instead.

## Status

This repo is being built in milestones. **Implemented so far:**

| Module | What it does |
| ------ | ------------ |
| `minimapd/grid.py` | `GridMap` warehouse grid (free cells / obstacles), ASCII rendering, neighbor queries |
| `minimapd/astar.py` | Single-agent A* shortest path (4-connected, Manhattan heuristic) |
| `minimapd/collisions.py` | Multi-agent vertex/edge collision checks over time, with path padding |
| `minimapd/planners.py` | Prioritized planning baseline + time-expanded (space-time) A* + metrics |
| `minimapd/task.py` | Pickup-and-delivery task definition + random task generator |
| `minimapd/agent.py` | Lightweight agent state for the simulator |
| `minimapd/token_passing.py` | Simplified Token Passing-style planner with a shared reservation token |
| `minimapd/simulator.py` | Simple online MAPD loop: generate, token-plan, move, complete, collect metrics |
| `minimapd/benchmark.py` | Reusable small benchmark sweep logic and CSV/table helpers |
| `examples/export_simulation.py` | Exports a simulation timeline to `outputs/simulation.json` for the browser viewer |
| `examples/simple_demo.py` | End-to-end tour: A*, prioritized planning (5 agents), collision check, metrics, ASCII/GIF timeline |
| `examples/mapd_demo.py` | 50-timestep pickup-and-delivery demo with 5 agents |
| `examples/token_passing_comparison_demo.py` | Side-by-side static MAPF vs online simplified Token Passing-style MAPD demo |
| `examples/benchmark_demo.py` | Runs a quick benchmark sweep and writes `outputs/benchmark_results.csv` |
| `viewer/` | Plain HTML/CSS/JavaScript step-through visualizer for exported simulation JSON |
| `tests/test_astar.py` | Unit tests for A* and the grid |
| `tests/test_collisions.py` | Unit tests for the collision checker |
| `tests/test_planners.py` | Unit tests for prioritized planning (incl. head-on swap avoidance) |
| `tests/test_simulator.py` | Unit tests for task generation, assignment, completion, and failed-plan counting |
| `tests/test_token_passing.py` | Unit tests for token reservations, safe waiting, and failed token plans |
| `tests/test_export_simulation.py` | Unit test for the visualizer export JSON contract |

```
minimapd/
  __init__.py
  grid.py          # done
  astar.py         # done
  task.py          # done: pickup/delivery task definition + generator
  agent.py         # done: agent state
  collisions.py    # done: vertex/edge collision checks over time
  planners.py      # done: prioritized planning baseline (space-time A*)
  token_passing.py # done: simplified Token Passing-style reservation planner
  simulator.py     # done: simple MAPD loop using the token planner
  benchmark.py     # done: small experiment runner -> CSV/table
examples/
  simple_demo.py     # done (A* + prioritized planning + collisions + metrics + viz)
  mapd_demo.py       # done (simplified Token Passing-style pickup-and-delivery)
  token_passing_comparison_demo.py # done (static MAPF vs online MAPD)
  export_simulation.py # done (writes outputs/simulation.json)
  benchmark_demo.py  # done (writes outputs/benchmark_results.csv)
viewer/
  index.html       # done: local step-through viewer
  style.css        # done
  app.js           # done
  sample_simulation.json # done: fallback sample data
tests/
  test_astar.py    # done
  test_collisions.py # done
  test_planners.py # done
  test_simulator.py # done
  test_token_passing.py # done
  test_export_simulation.py # done
README.md
requirements.txt
```

## Setup

```bash
python -m pip install -r requirements.txt
```

(Only `numpy` is needed for the parts implemented so far; `matplotlib`,
`pandas`, and `pytest` support animation, CSV analysis, and the test suite.)

## Run the demo

```bash
python examples/simple_demo.py
```

It runs five short sections: (1) A* for one agent (with an `S`/`G`/`*`/`#`/`.`
ASCII picture), (2) prioritized planning for 5 agents, (3) a collision check on
the joint plan, (4) total-path-length and makespan metrics, and (5) a
step-by-step ASCII "animation" of the agents moving without colliding.

To also save the timeline as a small GIF:

```bash
python examples/simple_demo.py --animate --save outputs/demo.gif
```

For the online simplified Token Passing-style pickup-and-delivery loop:

```bash
python examples/mapd_demo.py
```

It runs 50 timesteps with 5 agents and prints completed tasks, average service
time, throughput, current agent positions, pending tasks, failed plans, and
replans.

To compare static prioritized planning with online pickup-and-delivery:

```bash
python examples/token_passing_comparison_demo.py
```

To run the small benchmark sweep:

```bash
python examples/benchmark_demo.py
```

It varies random seeds, agent counts (5, 10, 20, 30), and task generation
rates. It writes raw rows to `outputs/benchmark_results.csv` and prints a small
summary table. Throughput means completed tasks per timestep; average
completion time means how long finished tasks spent from creation to delivery.

## Browser step-through viewer

This is a lightweight debugging/educational viewer, not a production dashboard.
The simulation still runs in Python; the browser only visualizes exported JSON.

1. Export a simulation from the repo root:

```bash
python examples/export_simulation.py
```

2. Open `viewer/index.html` in a browser.

3. Use play, pause, step forward, step backward, reset, and the speed slider to
   inspect the simulation timeline.

The viewer tries to load `outputs/simulation.json` first. It also includes
`viewer/sample_simulation.json` and an embedded sample so the page still works
when a browser blocks local JSON loading from `file://`.

## Run the tests

With pytest:

```bash
python -m pytest -q
```

Or, without installing pytest, run the test file directly (it has a built-in
runner):

```bash
python tests/test_astar.py
```

## Coordinate convention

Cells are `(row, col)` integer tuples. `row` grows downward, `col` grows to the
right, which matches how the ASCII map is printed. Movement is **4-connected**
(up/down/left/right) with unit step cost; no diagonals.

## Honest limitations

- The plain `astar` is **single-agent and timeless**. Multi-agent avoidance
  lives in `planners.spacetime_astar` (states are `(cell, timestep)`), which the
  prioritized planner uses.
- **Prioritized planning is a baseline, not a solver.** It plans agents one at a
  time in a fixed priority order, so it is *incomplete* (a bad order can make a
  solvable instance fail) and *suboptimal* (early agents are selfish). CBS and
  other complete/optimal methods are intentionally **not** implemented.
- The MAPD simulator uses a **simplified Token Passing-style** planner. A shared
  token stores current reserved paths, idle agents update the token one at a
  time, and space-time A* avoids vertex and edge-swap collisions against those
  reservations. This is not full Token Passing, not complete, and not optimal.
  It does not do endpoint management, task stealing, global replanning, or a
  proof-backed parking policy.
- Obstacles are fully blocking. We don't model shelves you can drive under but
  not stop on.
- A `wait` action exists only as an opt-in hook (`astar(..., allow_wait=True)`)
  for later time-expanded planning; it has no effect on the current timeless
  single-agent search and is off by default.
- This is a teaching/learning implementation. It is **not** optimized, **not**
  research-grade, and makes no state-of-the-art claims.

## Reference

Hang Ma, Jiaoyang Li, T. K. Satish Kumar, Sven Koenig.
*"Lifelong Multi-Agent Path Finding for Online Pickup and Delivery Tasks."*
AAMAS 2017.
