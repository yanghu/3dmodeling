"""Automated B-Rep geometric tests for DW735 bayonet collar and 45-degree adapters."""

from __future__ import annotations

import math
from pathlib import Path

from build123d import GeomType, import_step
import pytest

from modeling.common.dewalt_dw735 import DW735CollarParams, build_dw735_test_ring
from modeling.common.magnetic_interface import magnet_pocket_centers
from modeling.export import export_part_artifacts
from modeling.projects.dw735_magnetic_dust_adapter.model import (
    build_dw735_magnetic_adapter,
    compute_collar_frame,
)
from modeling.projects.dw735_magnetic_dust_adapter.params import DW735MagneticAdapterParams


def test_dw735_bayonet_test_ring() -> None:
    params = DW735CollarParams()
    ring = build_dw735_test_ring(params)
    assert ring.is_valid
    assert len(ring.solids()) == 1

    bbox = ring.bounding_box()
    assert bbox.min.Z == pytest.approx(0.0, abs=0.01)
    assert bbox.max.Z == pytest.approx(params.collar_length, abs=0.01)

    # Check ID = 71.20 mm (R = 35.60) and engagement OD = 78.80 mm (R = 39.40 < 80.2 mm)
    inner_cyls = [
        fc
        for fc in ring.faces()
        if fc.geom_type == GeomType.CYLINDER
        and abs(fc.radius - params.inner_diameter / 2.0) < 0.01
    ]
    outer_engagement_cyls = [
        fc
        for fc in ring.faces()
        if fc.geom_type == GeomType.CYLINDER
        and abs(fc.radius - params.outer_diameter / 2.0) < 0.01
    ]
    assert len(inner_cyls) >= 1
    assert len(outer_engagement_cyls) >= 1
    assert params.outer_diameter < 80.2

    # Check spring detent hole centered at Z = 7.875 mm, R = 3.375 mm at 180 deg (-X)
    spring_cyls = [
        fc
        for fc in ring.faces()
        if fc.geom_type == GeomType.CYLINDER
        and abs(fc.radius - params.spring_hole_diameter / 2.0) < 0.01
        and fc.center().X < -30.0
    ]
    assert len(spring_cyls) >= 1
    assert spring_cyls[0].center().Z == pytest.approx(params.spring_hole_z, abs=0.02)

    # Check J-slot locked end cylindrical wall centered at Z = 9.00 mm at 0 deg (+X)
    locked_end_cyls = [
        fc
        for fc in ring.faces()
        if fc.geom_type == GeomType.CYLINDER
        and abs(fc.radius - params.slot_width / 2.0) < 0.01
        and fc.center().X > 30.0
        and abs(fc.center().Z - params.slot_locked_z) < 0.1
    ]
    assert len(locked_end_cyls) >= 1


def test_angular_collision_and_housing_od_validation() -> None:
    with pytest.raises(ValueError, match="Angular collision"):
        DW735CollarParams(clock_angles_deg=(0.0, 180.0))

    with pytest.raises(ValueError, match="max_housing_od"):
        DW735CollarParams(wall_thickness=5.0)


@pytest.mark.parametrize("elbow_hand", ["right", "left"])
def test_full_adapters_right_and_left(elbow_hand: str) -> None:
    params = DW735MagneticAdapterParams(elbow_hand=elbow_hand)  # type: ignore[arg-type]
    adapter = build_dw735_magnetic_adapter(params)

    assert adapter.is_valid
    assert len(adapter.solids()) == 1

    bbox = adapter.bounding_box()
    assert bbox.min.Z == pytest.approx(0.0, abs=0.01)
    assert bbox.size.X <= 160.0
    assert bbox.size.Y <= 150.0
    assert bbox.size.Z <= 140.0

    # Verify all 6 single-magnet pocket bottoms at Z = +3.20 mm and PCD = 122 mm
    iface = params.interface
    expected_pocket_area = math.pi * (iface.magnet_pocket_diameter / 2.0) ** 2
    pocket_floors = [
        fc
        for fc in adapter.faces()
        if fc.geom_type == GeomType.PLANE
        and abs(fc.center().Z - iface.magnet_pocket_depth) < 0.01
        and abs(fc.area - expected_pocket_area) < 0.2
    ]
    assert len(pocket_floors) == 6

    # Under Rot(X=180), Y flips sign, which preserves the exact 6 symmetric (X, Y) centers
    expected_centers = sorted(
        magnet_pocket_centers(iface), key=lambda pt: (round(pt[0], 2), round(pt[1], 2))
    )
    actual_centers = sorted(
        ((fc.center().X, fc.center().Y) for fc in pocket_floors),
        key=lambda pt: (round(pt[0], 2), round(pt[1], 2)),
    )
    for (ax, ay), (ex, ey) in zip(actual_centers, expected_centers):
        assert ax == pytest.approx(ex, abs=0.01)
        assert ay == pytest.approx(ey, abs=0.01)

    # Verify annular seal groove floor at Z = +1.90 mm
    expected_groove_area = math.pi * (
        (iface.seal_od / 2.0) ** 2 - (iface.seal_id / 2.0) ** 2
    )
    groove_floors = [
        fc
        for fc in adapter.faces()
        if fc.geom_type == GeomType.PLANE
        and abs(fc.center().Z - iface.seal_depth) < 0.01
        and abs(fc.area - expected_groove_area) < 0.5
    ]
    assert len(groove_floors) == 1

    # Verify collar plane determinant == +1.0 (unmirrored proper rotation)
    collar_plane = compute_collar_frame(params)
    x, y, z = collar_plane.x_dir, collar_plane.y_dir, collar_plane.z_dir
    det = (
        x.X * (y.Y * z.Z - y.Z * z.Y)
        - x.Y * (y.X * z.Z - y.Z * z.X)
        + x.Z * (y.X * z.Y - y.Y * z.X)
    )
    assert det == pytest.approx(1.0, abs=1e-9)

    # Verify minimum clearance from flange back (Z = 8.0, outer R = 69.5)
    # to DW735 rear housing plane (4.0 mm behind collar rim along collar z_dir)
    rim = collar_plane.origin
    max_flange_r = iface.magnet_pcd / 2.0 + iface.flange_lobe_radius
    z_flange_back = iface.flange_thickness
    min_clearance = float("inf")
    for deg in range(0, 360, 5):
        rad = math.radians(deg)
        px = max_flange_r * math.cos(rad)
        py = max_flange_r * math.sin(rad)
        axial_dist_from_rim = (
            (px - rim.X) * z.X + (py - rim.Y) * z.Y + (z_flange_back - rim.Z) * z.Z
        )
        clearance_to_housing = axial_dist_from_rim - 4.0
        min_clearance = min(min_clearance, clearance_to_housing)
    assert min_clearance >= 25.0

    # Verify smooth internal duct bore (no horizontal ledge at Z=8.3 mm or Z=4..60 mm)
    internal_steps = [
        fc
        for fc in adapter.faces()
        if fc.geom_type == GeomType.PLANE
        and 4.0 < fc.center().Z < 60.0
        and abs(fc.normal_at(fc.center()).Z) > 0.95
        and not (
            abs(fc.center().Z - iface.flange_thickness) < 0.05
            and fc.area > 2000.0
        )
    ]
    assert len(internal_steps) == 0


def test_export_and_step_roundtrip(tmp_path: Path) -> None:
    params = DW735MagneticAdapterParams(elbow_hand="right")
    adapter = build_dw735_magnetic_adapter(params)

    summary = export_part_artifacts(adapter, "dw735_test", tmp_path)
    step_path = tmp_path / summary["files"]["step"]
    stl_path = tmp_path / summary["files"]["stl"]
    threemf_path = tmp_path / summary["files"]["3mf"]

    assert step_path.exists() and step_path.stat().st_size > 10_000
    assert stl_path.exists() and stl_path.stat().st_size > 10_000
    assert threemf_path.exists() and threemf_path.stat().st_size > 5_000

    reimported = import_step(step_path)
    assert reimported.is_valid
    assert len(reimported.solids()) == 1
    assert reimported.volume == pytest.approx(adapter.volume, rel=1e-3)
