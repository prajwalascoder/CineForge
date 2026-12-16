"""Numerical tests for source UV diagnostics. No render or rights approval."""

import numpy as np
import pytest

from engine.assets.fidelity import model_gaps
from engine.core.models import Asset
from engine.renderer import uv_metrics

P = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]], dtype=np.float64)
T = P[:, :2].copy()


def report(points=P, tex=T, transform=None, slots=None):
    indices = np.arange(len(points), dtype=np.int32).reshape((-1, 3))
    return uv_metrics.measure_uv(
        points,
        tex,
        indices,
        indices,
        np.zeros(len(indices), dtype=np.int32) if slots is None else np.asarray(slots),
        np.eye(3) if transform is None else transform,
    )


def test_mirror_tiling_rotation_and_translation_preserve_relative_metric():
    rot = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]])
    result = report(P + 10, T * [-8, 8] + 11, rot * 0.7)
    assert result.max_area_factor == pytest.approx(1)
    assert result.max_anisotropy == pytest.approx(1)
    assert result.issue("Mirror") is None


def test_stretch_matches_principal_values_for_nonorthogonal_triangles():
    rng = np.random.default_rng(313)
    for _ in range(20):
        xyz = rng.normal(size=(3, 3))
        uv = rng.normal(size=(3, 2))
        source = (xyz[1:] - xyz[0]).T
        # Independent tangent-space projection using a pseudoinverse.
        jacobian = (uv[1:] - uv[0]).T @ np.linalg.pinv(source)
        high, low = np.linalg.svd(jacobian, compute_uv=False)
        assert report(xyz, uv).max_anisotropy == pytest.approx(high / low)


def test_nonuniform_source_transform_and_illustration_policy():
    measured = report(transform=np.diag([12, 1, 1]))
    assert measured.max_anisotropy == pytest.approx(12)
    assert measured.stretched_fraction == 1
    assert "peak 12x" in measured.issue("Sheet")
    assert measured.issue("Sheet", distortion=False) is None
    compensated = report(tex=T * [12, 1], transform=np.diag([12, 1, 1]))
    assert compensated.issue("Sheet") is None


def test_relative_area_uses_per_material_reference_and_world_area(monkeypatch):
    monkeypatch.setattr(uv_metrics, "BATCH", 1)
    xyz = np.vstack([P, P + 2])
    tex = np.vstack([T, T * 32])
    combined = report(xyz, tex)
    assert combined.max_area_factor == pytest.approx(32)
    assert combined.uneven_fraction == 1
    assert combined.stretched_fraction == 0
    assert "area variation" in combined.issue("Body")
    assert report(xyz, tex, slots=[0, 4]).issue("Body") is None
    tiny = report(np.vstack([P, P * 0.01]), np.vstack([T, T * [13, 1]]))
    assert tiny.stretched_fraction == pytest.approx(0.0001 / 1.0001)
    assert tiny.issue("Micro detail") is None


@pytest.mark.parametrize("value", [0, np.inf, np.nan])
def test_invalid_uv_evidence_survives_study_mode(value):
    uv = T.copy()
    uv[2, 1] = value
    result = report(tex=uv)
    assert result.degenerate == 1
    assert result.stretched_fraction == 0
    assert result.issue("Panel", distortion=False)
    assert report(P * 0).invalid_surface == 1


def test_per_corner_coordinates_allow_seam_and_different_material_slots():
    xyz = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]])
    vertices = np.array([[0, 1, 2], [2, 3, 0]])
    loops = np.arange(6).reshape(2, 3)
    uv = xyz[vertices, :2].copy()
    uv[1] += 4
    result = uv_metrics.measure_uv(
        xyz, uv.reshape(6, 2), vertices, loops, np.array([0, 0]), np.eye(3)
    )
    assert result.triangles == 2 and result.issue("Seam") is None


def test_preflight_surfaces_measured_issue_without_overwriting_prior_review():
    asset = Asset(
        id="study",
        name="Unit test",
        source="Local",
        category="model",
        license="Original",
        location="fixture.glb",
        checksum="content",
        approved=True,
        production_class="approved",
        reviewed_checksum="content",
        production_note="Test fixture",
        quality="hero",
        dimensions=[1, 1, 1],
        polygons=1000,
        materials=["wood"],
        material_quality="mapped",
        attribution="Test fixture",
        commercial_use="allowed",
        redistribution="restricted",
        uv_status="valid",
        texture_sizes={"wood": (2048, 2048)},
    )
    assert model_gaps(asset, "hero", 1024) == []
    asset.geometry_issues = [report(tex=T * [24, 1]).issue("Armrest")]
    restored = Asset.model_validate_json(asset.model_dump_json())
    gaps = model_gaps(restored, "hero", 1024)
    assert len(gaps) == 1 and "Armrest" in gaps[0] and "24x" in gaps[0]
    assert restored.approved and restored.production_class == "approved"
    restored.geometry_issues.append("unassigned source material")
    assert len(model_gaps(restored, "hero", 1024)) == 2
