"""Automated B-Rep geometric tests for the shared magnetic host interface."""

from __future__ import annotations

import math

from build123d import GeomType
import pytest

from modeling.common.magnetic_interface import (
    MagneticInterfaceParams,
    build_flange_2d_profile,
    build_magnetic_flange,
    build_magnetic_test_coupon,
    magnet_pocket_centers,
)


def test_standalone_flange_is_valid_single_solid() -> None:
    params = MagneticInterfaceParams()
    flange = build_magnetic_flange(params)
    assert flange.is_valid
    assert len(flange.solids()) == 1

    bbox = flange.bounding_box()
    assert bbox.max.Z == pytest.approx(0.0, abs=1e-4)
    assert bbox.min.Z == pytest.approx(-params.flange_thickness, abs=1e-4)


def test_broad_flange_footprint_and_pocket_wall_margin() -> None:
    params = MagneticInterfaceParams()
    profile = build_flange_2d_profile(params)
    ring_area = profile.area - math.pi * (params.bore_diameter / 2.0) ** 2
    assert ring_area >= 6500.0

    # Verify minimum radial wall outside every straight magnet pocket (R=6.05) >= 2.0 mm
    r_straight = params.magnet_pocket_diameter / 2.0
    for cx, cy in magnet_pocket_centers(params):
        min_wall = float("inf")
        for edge in profile.outer_wire().edges():
            for i in range(41):
                pt = edge.position_at(i / 40.0)
                min_wall = min(min_wall, math.hypot(pt.X - cx, pt.Y - cy) - r_straight)
        assert min_wall >= 2.0


def test_six_magnet_pockets_geometry() -> None:
    params = MagneticInterfaceParams()
    flange = build_magnetic_flange(params)

    expected_area = math.pi * (params.magnet_pocket_diameter / 2.0) ** 2
    pocket_floors = [
        fc
        for fc in flange.faces()
        if fc.geom_type == GeomType.PLANE
        and abs(fc.center().Z - (-params.magnet_pocket_depth)) < 0.01
        and abs(fc.area - expected_area) < 0.2
    ]
    assert len(pocket_floors) == 6

    expected_centers = magnet_pocket_centers(params)
    actual_centers = sorted(
        ((fc.center().X, fc.center().Y) for fc in pocket_floors),
        key=lambda pt: (round(pt[0], 2), round(pt[1], 2)),
    )
    expected_sorted = sorted(
        expected_centers, key=lambda pt: (round(pt[0], 2), round(pt[1], 2))
    )
    for (ax, ay), (ex, ey) in zip(actual_centers, expected_sorted):
        assert ax == pytest.approx(ex, abs=0.01)
        assert ay == pytest.approx(ey, abs=0.01)
        assert math.hypot(ax, ay) == pytest.approx(params.magnet_pcd / 2.0, abs=0.01)

    # Confirm 0-degree clocking datum at (+61, 0)
    assert any(
        abs(ax - 61.0) < 0.01 and abs(ay) < 0.01 for ax, ay in actual_centers
    )

    # Confirm cylindrical pocket walls: R = 6.05 mm and straight height = 2.70 mm
    pocket_cyls = [
        fc
        for fc in flange.faces()
        if fc.geom_type == GeomType.CYLINDER
        and abs(fc.radius - params.magnet_pocket_diameter / 2.0) < 0.01
    ]
    assert len(pocket_cyls) == 6
    expected_straight_h = params.magnet_pocket_depth - params.magnet_entry_chamfer
    for cyl in pocket_cyls:
        assert cyl.bounding_box().size.Z == pytest.approx(expected_straight_h, abs=0.02)


def test_annular_seal_groove_geometry() -> None:
    params = MagneticInterfaceParams()
    flange = build_magnetic_flange(params)

    expected_groove_area = math.pi * (
        (params.seal_od / 2.0) ** 2 - (params.seal_id / 2.0) ** 2
    )
    groove_floors = [
        fc
        for fc in flange.faces()
        if fc.geom_type == GeomType.PLANE
        and abs(fc.center().Z - (-params.seal_depth)) < 0.01
        and abs(fc.area - expected_groove_area) < 0.5
    ]
    assert len(groove_floors) == 1

    inner_cyls = [
        fc
        for fc in flange.faces()
        if fc.geom_type == GeomType.CYLINDER
        and abs(fc.radius - params.seal_id / 2.0) < 0.01
        and math.hypot(fc.center().X, fc.center().Y) < params.seal_id / 2.0 + 1.0
    ]
    outer_cyls = [
        fc
        for fc in flange.faces()
        if fc.geom_type == GeomType.CYLINDER
        and abs(fc.radius - params.seal_od / 2.0) < 0.01
        and math.hypot(fc.center().X, fc.center().Y) < params.seal_od / 2.0 + 1.0
    ]
    assert len(inner_cyls) >= 1
    assert len(outer_cyls) >= 1
    expected_straight_groove = params.seal_depth - params.seal_entry_chamfer
    assert inner_cyls[0].bounding_box().size.Z == pytest.approx(
        expected_straight_groove, abs=0.02
    )
    assert outer_cyls[0].bounding_box().size.Z == pytest.approx(
        expected_straight_groove, abs=0.02
    )


def test_double_magnet_depth_parameterization() -> None:
    params = MagneticInterfaceParams(magnet_pocket_depth=6.20, flange_thickness=10.0)
    flange = build_magnetic_flange(params)
    assert flange.is_valid
    assert len(flange.solids()) == 1

    expected_area = math.pi * (params.magnet_pocket_diameter / 2.0) ** 2
    pocket_floors = [
        fc
        for fc in flange.faces()
        if fc.geom_type == GeomType.PLANE
        and abs(fc.center().Z - (-6.20)) < 0.01
        and abs(fc.area - expected_area) < 0.2
    ]
    assert len(pocket_floors) == 6

    pocket_cyls = [
        fc
        for fc in flange.faces()
        if fc.geom_type == GeomType.CYLINDER
        and abs(fc.radius - params.magnet_pocket_diameter / 2.0) < 0.01
    ]
    assert len(pocket_cyls) == 6
    for cyl in pocket_cyls:
        assert cyl.bounding_box().size.Z == pytest.approx(5.70, abs=0.02)


def test_magnetic_pocket_test_coupon() -> None:
    params = MagneticInterfaceParams()
    coupon = build_magnetic_test_coupon(params)
    assert coupon.is_valid
    assert len(coupon.solids()) == 1

    bbox = coupon.bounding_box()
    assert bbox.min.Z == pytest.approx(0.0, abs=0.01)
    assert bbox.max.Z == pytest.approx(params.flange_thickness, abs=0.01)
    assert bbox.size.X < 80.0
    assert bbox.size.Y < 95.0

    expected_area = math.pi * (params.magnet_pocket_diameter / 2.0) ** 2
    pocket_floors = [
        fc
        for fc in coupon.faces()
        if fc.geom_type == GeomType.PLANE
        and abs(fc.center().Z - params.magnet_pocket_depth) < 0.01
        and abs(fc.area - expected_area) < 0.2
    ]
    assert len(pocket_floors) == 2

    centers = [(fc.center().X, fc.center().Y) for fc in pocket_floors]
    for cx, cy in centers:
        assert math.hypot(cx, cy) == pytest.approx(params.magnet_pcd / 2.0, abs=0.01)

    dist = math.hypot(centers[0][0] - centers[1][0], centers[0][1] - centers[1][1])
    # Chord length for 60 deg on radius 61 mm equals 61.0 mm
    assert dist == pytest.approx(params.magnet_pcd / 2.0, abs=0.02)

    groove_floors = [
        fc
        for fc in coupon.faces()
        if fc.geom_type == GeomType.PLANE
        and abs(fc.center().Z - params.seal_depth) < 0.01
        and fc.area > 50.0
    ]
    assert len(groove_floors) == 1
