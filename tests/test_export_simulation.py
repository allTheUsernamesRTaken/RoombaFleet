"""Tests for the browser-viewer simulation export format."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from examples.export_simulation import build_export  # noqa: E402


def test_export_contains_viewer_contract():
    data = build_export(timesteps=3)

    assert data["grid"]["width"] > 0
    assert data["grid"]["height"] > 0
    assert isinstance(data["obstacles"], list)
    assert data["agents"]
    assert "tasks" in data
    assert len(data["frames"]) == 4
    assert "metrics" in data

    frame = data["frames"][0]
    assert "timestep" in frame
    assert "agent_positions" in frame
    assert "agent_statuses" in frame
    assert "active_tasks" in frame
    assert "completed_task_count" in frame
    assert "planned_paths" in frame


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
