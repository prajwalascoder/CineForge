"""Geometric checks on the same layouts used by the director and Blender."""

from collections import Counter
from itertools import pairwise
from math import dist, tau

import pytest
from shapely.geometry import Point, Polygon

from engine.renderer.stage.karst_layout import guide, point, section, shell, travel


def test_sweep_is_deterministic_connected_and_inward_facing():
    rings, sides = 56, 60
    vertices, faces = shell(37, rings, sides)
    assert (vertices, faces) == shell(37, rings, sides)
    assert vertices != shell(44, rings, sides)[0]
    assert len(vertices) == (rings + 1) * sides
    assert len(faces) == rings * sides
    edges = Counter()
    for face in faces:
        assert len(set(face)) == 4
        a, b, _, d = (vertices[i] for i in face)
        y, _, bed, roof = section(a[0])
        # Dot product of the yz components of (AB cross AD) with
        # the vector pointing into the air space at this station.
        ny = (b[2] - a[2]) * (d[0] - a[0])
        nz = (a[1] - b[1]) * (d[0] - a[0])
        assert ny * (y - a[1]) + nz * ((bed + roof) / 2 - a[2]) > 0
        edges.update(tuple(sorted(e)) for e in pairwise(face + (face[0],)))
    # Only the two portal loops are open. The longitudinal seam is welded.
    assert max(edges.values()) == 2
    assert sum(n == 1 for n in edges.values()) == 2 * sides
    with pytest.raises(ValueError):
        section(-0.1)


@pytest.mark.parametrize("seed", [0, 37, 155, 275, 2**31 - 1])
def test_sampled_helmet_tank_and_guide_clearance(seed):
    for i in range(61):
        u = i / 60
        # Test at the helmet and cylinder ends. Leave their true free space
        # to inspection of the evaluated scene and the animated mesh.
        for dx, radius in ((0.31, 0.295), (0.59, 0.238)):
            x = travel(u, 1.35)[0] + dx
            cross = Polygon(
                [
                    point(x, tau * j / 72, (seed % 360) * tau / 360)[1:]
                    for j in range(72)
                ]
            )
            assert cross.is_valid
            for level in (1.15, 1.35, 1.5):
                _, y, z = travel(u, level)
                assert cross.contains(Point(y, z).buffer(radius))
                assert cross.contains(Point(guide(x, level)[1:]))


def test_hand_can_follow_fixed_guideline_at_all_depths():
    for level in (1.15, 1.35, 1.5):
        start, end = guide(4, level), guide(16.6, level)
        for i in range(109):
            x, y, z = travel(i / 108, level)
            shoulder = x + 0.295, y - 0.17, z - 0.011
            for reach in (0.657 - 0.078, 0.657 + 0.078):
                hand = guide(x + reach, level)
                assert dist(hand, start) + dist(hand, end) == pytest.approx(
                    dist(start, end)
                )
                assert 0.02 < dist(shoulder, hand) < 0.58


def test_terrain_boundaries_match_across_tiles_and_detail_levels():
    from engine.renderer.stage.karst_layout import terrain_tiles

    def samples(n):
        heights = {}
        for tile, vertices, faces in terrain_tiles(37, n):
            assert len(faces) == n * n
            for x, y, z in vertices:
                assert heights.setdefault((x, y), z) == z
                if 0 <= x <= 28 and abs(y) < 7:
                    assert z < 0
        return heights

    low, high = samples(4), samples(8)
    assert len(high) > len(low) and max(high.values()) > 80
    assert all(high[key] == height for key, height in low.items())
