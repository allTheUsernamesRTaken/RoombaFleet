"""Tests for the multi-agent collision checker.

Like the A* tests, these are pytest functions but the file also runs on its own
(``python tests/test_collisions.py``) so you can check it without pytest.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from minimapd.collisions import (  # noqa: E402
    detect_collisions,
    detect_edge_collisions,
    detect_vertex_collisions,
    has_collision,
    pad_paths,
)


# --------------------------------------------------------------------------- #
# No collision
# --------------------------------------------------------------------------- #
def test_no_collision_on_disjoint_paths():
    paths = {
        "a": [(0, 0), (0, 1), (0, 2)],
        "b": [(2, 0), (2, 1), (2, 2)],  # a whole row away, same timing
    }
    assert detect_collisions(paths) == []
    assert has_collision(paths) is False


def test_single_agent_never_collides():
    assert has_collision({"a": [(0, 0), (0, 1)]}) is False
    assert has_collision({}) is False  # no agents at all


def test_crossing_at_different_times_is_not_a_collision():
    # Both visit (1, 1) but at different timesteps -> fine.
    paths = {
        "a": [(1, 0), (1, 1), (1, 2)],          # at (1,1) on t=1
        "b": [(0, 1), (0, 1), (0, 1), (1, 1)],  # at (1,1) on t=3
    }
    assert has_collision(paths) is False


# --------------------------------------------------------------------------- #
# Vertex collision
# --------------------------------------------------------------------------- #
def test_vertex_collision_detected():
    paths = {
        "a": [(0, 0), (1, 1), (2, 2)],
        "b": [(0, 2), (1, 1), (2, 0)],  # both at (1,1) on timestep 1
    }
    vcs = detect_vertex_collisions(paths)
    assert len(vcs) == 1
    c = vcs[0]
    assert c.kind == "vertex"
    assert c.timestep == 1
    assert set(c.agents) == {"a", "b"}
    assert c.location == (1, 1)
    assert has_collision(paths) is True


def test_three_way_vertex_pileup_reports_all_pairs():
    paths = {
        "a": [(0, 0), (1, 1)],
        "b": [(0, 2), (1, 1)],
        "c": [(2, 1), (1, 1)],  # all three meet at (1,1) on t=1
    }
    vcs = detect_vertex_collisions(paths)
    pairs = {frozenset(c.agents) for c in vcs}
    assert pairs == {frozenset({"a", "b"}), frozenset({"a", "c"}), frozenset({"b", "c"})}


# --------------------------------------------------------------------------- #
# Edge-swap collision
# --------------------------------------------------------------------------- #
def test_edge_swap_collision_detected():
    # a: (0,0) -> (0,1)    b: (0,1) -> (0,0)    they swap across the same edge.
    paths = {
        "a": [(0, 0), (0, 1)],
        "b": [(0, 1), (0, 0)],
    }
    ecs = detect_edge_collisions(paths)
    assert len(ecs) == 1
    c = ecs[0]
    assert c.kind == "edge"
    assert c.timestep == 0
    assert set(c.agents) == {"a", "b"}
    assert c.location == ((0, 0), (0, 1))  # endpoints, sorted
    assert has_collision(paths) is True


def test_following_is_not_an_edge_collision():
    # b trails one cell behind a, moving the same direction. b steps into the
    # cell a just vacated -- that's "following", not a swap, so it's allowed.
    paths = {
        "a": [(0, 1), (0, 2), (0, 3)],
        "b": [(0, 0), (0, 1), (0, 2)],
    }
    assert detect_edge_collisions(paths) == []
    assert has_collision(paths) is False


# --------------------------------------------------------------------------- #
# Collision caused by an agent waiting at its goal (path padding)
# --------------------------------------------------------------------------- #
def test_waiting_at_goal_causes_collision_via_padding():
    # a finishes early at (0,1) and parks there. b arrives at (0,1) at t=2.
    # After padding a -> [(0,0),(0,1),(0,1)], so both sit on (0,1) at t=2.
    paths = {
        "a": [(0, 0), (0, 1)],
        "b": [(0, 3), (0, 2), (0, 1)],
    }
    vcs = detect_vertex_collisions(paths)
    assert len(vcs) == 1
    assert vcs[0].timestep == 2
    assert vcs[0].location == (0, 1)
    assert set(vcs[0].agents) == {"a", "b"}


# --------------------------------------------------------------------------- #
# Different path lengths / padding behavior
# --------------------------------------------------------------------------- #
def test_pad_paths_equalizes_lengths():
    paths = {
        "a": [(0, 0), (0, 1), (0, 2), (0, 3)],
        "b": [(5, 5)],
        "c": [(1, 0), (1, 1)],
    }
    padded = pad_paths(paths)
    lengths = {len(p) for p in padded.values()}
    assert lengths == {4}                 # all padded up to the longest path
    assert padded["b"] == [(5, 5)] * 4    # short agent waits at its only cell
    assert padded["c"][-1] == (1, 1)      # padded with its final cell


def test_pad_paths_does_not_mutate_input():
    paths = {"a": [(0, 0)], "b": [(1, 0), (1, 1)]}
    pad_paths(paths)
    assert paths == {"a": [(0, 0)], "b": [(1, 0), (1, 1)]}


def test_different_length_paths_with_no_collision():
    paths = {
        "a": [(0, 0), (0, 1), (0, 2), (0, 3)],
        "b": [(3, 0)],  # parks far away the whole time
    }
    assert has_collision(paths) is False


# --------------------------------------------------------------------------- #
# Standalone runner (works without pytest installed)
# --------------------------------------------------------------------------- #
if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failures = 0
    for test in tests:
        try:
            test()
            print(f"PASS  {test.__name__}")
        except AssertionError as exc:
            failures += 1
            print(f"FAIL  {test.__name__}: {exc}")
    print(f"\n{len(tests) - failures}/{len(tests)} tests passed.")
    sys.exit(1 if failures else 0)
