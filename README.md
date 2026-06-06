# MiniMAPD: A Small MAPD Simulator Inspired by a Roomba Hackathon

MiniMAPD is a small Python simulator for grid-based multi-agent pickup-and-delivery
(MAPD). I built it after a hackathon project with friends where we tried to make Roombas patrol for phones (It moves around and find people on their phones).

The original idea was to bring multiple Roombas and coordinate their movement.
That did not work very well during the hackathon, and we ended up
falling back to a one-Roomba implementation.

I did more research on this later, and I found out there was quite a bit to this and I started reading more about multi-agent path finding (MAPF) and MAPD.

I am still early in undergrad, so this is nothing new - it is a learning project built so I can better understand MAPD research.

I wanted to get past the high-level idea of "robots plan paths and avoid each other" and see what happens when the code runs timestep by timestep. MAPD is a good setting for this because agents receive pickup-and-delivery tasks over time, similar to warehouse robots or other coordinated robot fleets.

Since I only had access to one physical robot, simulation was the practical way to study the multi-robot part of the problem. MiniMAPD focuses on the core pieces I wanted to understand, mainly:

- grid maps with obstacles
- shortest-path planning
- collision checking,
- reservations over time,
- online task generation,
- simple task assignment,
- metrics and visualization.

## Research Context

This project is inspired by lifelong MAPF and online pickup-and-delivery work, especially MAPD settings where robots continually receive tasks and must avoid collisions while staying productive.

The implementation is loosely motivated by Token Passing-style approaches for lifelong MAPD, but it is intentionally much smaller. I used it to learn the structure of the problem, not to claim a complete reproduction or a proof-backed result.

## Features

- Grid warehouse maps with obstacles.
- Single-agent A*.
- Vertex and edge-swap collision checking.
- Prioritized planning.
- Simplified Token Passing-style MAPD loop.
- Online random task generation.
- Metrics for completed tasks, service time, throughput, failed plans, and
  replans.
- Terminal animation and GIF export.
- Browser step-through viewer for exported simulations.
- Benchmark CSV output.

## Algorithms Implemented

### A*

A* plans a shortest path for one agent on a 4-connected grid. It uses Manhattan distance as the heuristic and treats obstacles as blocked cells. This version is
simple and timeless unless it is used through the space-time planner.

### Prioritized Planning

Prioritized planning plans agents one at a time in a fixed order. Each new agent plans around the paths already reserved by higher-priority agents.

This is useful as a baseline because it is easy to inspect, but the agent order matters a lot. It can fail even when a solution exists, and it can produce inefficient paths because early agents do not consider the needs of later agents.

### Simplified Token Passing-Style MAPD

The MAPD loop keeps a shared reservation token containing planned paths. Idle
agents receive tasks greedily, then plan pickup-to-delivery paths while avoiding
reserved cells and edge swaps. The simulator advances one timestep at a time, and
new tasks can appear online.

This is only Token Passing-style. It does not implement the full original
algorithm, endpoint logic, or proof-backed guarantees.

I made these simplifications specifically:

- Greedy task assignment.
- Simplified endpoint handling.
- No robot dynamics.
- No kinematics, acceleration, turning cost, or localization noise.
- No full proof of completeness or optimality.
- Not a complete reproduction of the original MAPD algorithm.

## How To Run

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Run the basic demo:

```bash
python examples/simple_demo.py
```

Save an animation:

```bash
python examples/simple_demo.py --animate --save outputs/demo.gif
```

Run the online MAPD demo:

```bash
python examples/mapd_demo.py
```

Export a simulation for the browser viewer:

```bash
python examples/export_simulation.py
```

Then open:

```text
viewer/index.html
```

Run the benchmark sweep:

```bash
python examples/benchmark_demo.py
```

Run tests:

```bash
python -m pytest -q
```

## Results

These numbers come from `outputs/benchmark_results.csv`. They are small example runs, not a serious evaluation. Each row averages two seeds, 40 timesteps, on the small built-in warehouse map.

| Agents | Spawn probability | Avg completed tasks | Avg throughput | Avg completion time | Avg failed plans |
| ------ | ----------------- | ------------------- | -------------- | ------------------- | ---------------- |
| 5      | 0.20              | 4.0                 | 0.100          | 18.75               | 7.5              |
| 5      | 0.45              | 7.0                 | 0.175          | 17.44               | 27.0             |
| 10     | 0.20              | 4.0                 | 0.100          | 18.75               | 35.0             |
| 10     | 0.45              | 8.0                 | 0.200          | 16.50               | 90.0             |
| 20     | 0.20              | 4.0                 | 0.100          | 18.67               | 83.5             |
| 20     | 0.45              | 7.5                 | 0.188          | 16.29               | 261.5            |
| 30     | 0.20              | 4.0                 | 0.100          | 18.67               | 133.5            |
| 30     | 0.45              | 7.5                 | 0.188          | 16.29               | 417.5            |

Throughput is completed tasks per timestep. Average completion time is measured from task creation to delivery, only for completed tasks.

## Notes

Throughput improves with more agents at first, especially when more tasks are available. But after that, more agents also mean more reservations and more blocked routes.

In the small warehouse map, extra agents can increase failed plans faster than they increase completed tasks. This was one of the most useful things for me to see visually: "more robots" is not automatically better once congestion and coordination limits show up.

Prioritized planning is sensitive to agent ordering. A different order can make the same instance easier, worse, or impossible for this baseline.

## Limitations

The map model is simple: grid cells, static obstacles, unit-time moves, and 4-connected motion. There are no continuous robot dynamics or real sensing errors.

Task assignment is greedy. It does not solve a global assignment problem and does not optimize workload balance.

The simplified MAPD planner uses reservations, but not the full endpoint and parking logic from the original Token Passing setting. It has no completeness or optimality proof.

The benchmark is small. It is useful for checking behavior and producing rough comparisons, not for making strong claims.

## Possible Things to do in the future:

- Conflict-Based Search (CBS).
- ECBS.
- PIBT.
- MovingAI benchmark maps.
- Better task allocation.
- Better endpoint handling.
- Larger benchmark scripts with cleaner experiment configs.
- A real-robot single-agent demo using my Roomba.
- A better bridge between the simulator and physical robot constraints.
