"""Synthetic measurement checks, separate from visual acceptance of actual takes."""

from types import SimpleNamespace as Record

import numpy as np
import pytest

from scripts.inspect_performance import movement, path_distance, planting


def test_stance_drift_skips_airborne_motion_and_keeps_support_endpoints():
    frames = list(range(8))
    steps = [(0.1, 0.3, 1, 0)]
    tread = np.zeros((len(frames), 2, 3))
    tread[2:4, :, 2] = 0.1
    tread[3:, :, 0] = 1
    tread[6, 1, 0] += 0.012
    tread[5, :, 2] = -0.002
    tread[7, :, 2] = 0.002
    result = planting(frames, 10, "L", steps, tread, tread[:, 0], 0)
    assert [s["frames"] for s in result["supports"]] == [[0, 1], [4, 7]]
    assert result["max_support_xy_drift_m"] == pytest.approx(0.012)
    assert result["frames_below_floor_over_1mm"] == [5]
    assert result["support_frames_above_floor_over_1mm"] == [7]


def test_finite_handhold_and_world_transform():
    spline = Record(
        type="POLY",
        points=[Record(co=Record(xyz=np.array(p))) for p in [(0, 0, 0), (1, 0, 0)]],
    )
    curve = Record(data=Record(splines=[spline]), matrix_world=np.diag([2, 1, 1]))
    distances = path_distance(np.array([[1.5, 0, 0.01], [2.1, 0, 0]]), curve)
    assert distances == pytest.approx([0.01, 0.1])


def test_velocity_and_turn_wrap():
    samples = np.array([[0, 0, 0], [1, 0, 0], [2, 0, 0]])
    stats = movement([0, 1, 2], 2, samples, np.radians([175, 179, -178]))
    assert stats["horizontal_speed_m_s"]["max"] == 2
    assert stats["yaw_change_degrees"] == pytest.approx(7)


def test_touching_one_side_is_distinct_from_grasp():
    import numpy as np

    from scripts.inspect_performance import angular_coverage

    a, b = np.array([0, 0, 0]), np.array([0, 0.1, 0])
    points = np.array(
        [[0.01, 0.02, 0], [0.01, 0.025, 0.001], [-0.01, 0.05, 0], [0, 0.08, -0.01]]
    )
    assert angular_coverage(points[:2], a, b, 0.01) < 10
    assert angular_coverage(points, a, b, 0.01) >= 180
    assert angular_coverage(points, a, b, 0.03) == 0


def test_support_polygon_has_signed_distance_to_edges_and_corners():
    from scripts.inspect_balance import margin

    contacts = [(0, 0), (2, 0), (2, 2), (0, 2), (1, 1), (0, 0)]
    assert margin(contacts, np.array([1.0, 1.0])) == pytest.approx(1)
    assert margin(contacts, np.array([0.0, 1.0])) == pytest.approx(0)
    assert margin(contacts, np.array([3.0, 3.0])) == pytest.approx(-np.sqrt(2))
    assert margin(contacts[:2], np.zeros(2)) is None
    assert margin([], np.zeros(2)) is None


def test_body_proxy_uses_volume_only_for_closed_geometry():
    from scripts.inspect_balance import centroid

    verts = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1], [2, 3, 5]]) + 10.0
    tris = np.array([[0, 2, 1], [0, 1, 3], [0, 3, 2], [1, 2, 3]])
    assert centroid(verts, tris, True) == pytest.approx([10.25] * 3)
    assert centroid(verts, tris[:1], False) == pytest.approx(
        [10 + 1 / 3, 10 + 1 / 3, 10]
    )
    with pytest.raises(ValueError):
        centroid(np.zeros_like(verts), tris, True)
