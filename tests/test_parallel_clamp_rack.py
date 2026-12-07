"""Automated B-Rep geometric tests for the 4-slot parallel clamp wall rack."""

from __future__ import annotations

import math
from pathlib import Path

from build123d import GeomType, import_step
import pytest

from modeling.export import export_part_artifacts
from modeling.projects.parallel_clamp_rack.model import build_parallel_clamp_rack
from modeling.projects.parallel_clamp_rack.params import ParallelClampRackParams


def test_default_4slot_rack_geometry() -> None:
    params = ParallelClampRackParams()
    rack = build_parallel_clamp_rack(params)

    assert rack.is_valid
    assert len(rack.solids()) == 1

    bbox = rack.bounding_box()
    assert bbox.min.Z == pytest.approx(0.0, abs=0.01)
    assert bbox.max.Z == pytest.approx(params.total_depth, abs=0.01)
    assert bbox.min.Y == pytest.approx(0.0, abs=0.01)
    assert bbox.max.Y == pytest.approx(params.height, abs=0.01)
    assert bbox.min.X == pytest.approx(-params.total_width / 2.0, abs=0.01)
    assert bbox.max.X == pytest.approx(params.total_width / 2.0, abs=0.01)
    assert bbox.size.X == pytest.approx(208.74, abs=0.01)
    # Must fit easily on a 256x256 mm build plate
    assert bbox.size.X <= 256.0
    assert bbox.size.Y <= 256.0

    # Verify all 8 vertical slot wall faces and preserved 11.11 mm width / 49.21 mm pitch
    slot_wall_xs: list[float] = []
    for xc in params.slot_centers_x:
        for sign in (-1.0, 1.0):
            target_x = xc + sign * params.slot_width / 2.0
            matching = [
                fc
                for fc in rack.faces()
                if fc.geom_type == GeomType.PLANE
                and abs(fc.center().X - target_x) < 0.02
                and abs(abs(fc.normal_at(fc.center()).X) - 1.0) < 1e-3
                and fc.center().Z > params.backplate_thickness
            ]
            assert len(matching) >= 1
            slot_wall_xs.append(target_x)

    for i in range(params.slot_count):
        width = slot_wall_xs[2 * i + 1] - slot_wall_xs[2 * i]
        assert width == pytest.approx(11.11, abs=0.01)
    for i in range(params.slot_count - 1):
        pitch = params.slot_centers_x[i + 1] - params.slot_centers_x[i]
        assert pitch == pytest.approx(49.21, abs=0.01)

    # Verify flat 0-degree horizontal top shelf faces at Y = shelf_top_y across all 5 ribs
    top_shelf_faces = [
        fc
        for fc in rack.faces()
        if fc.geom_type == GeomType.PLANE
        and abs(fc.center().Y - params.shelf_top_y) < 0.02
        and fc.normal_at(fc.center()).Y > 0.999
        and fc.center().Z > params.backplate_thickness
    ]
    assert len(top_shelf_faces) == params.slot_count + 1

    # Verify all 6 hybrid combo mounting screw holes (counterbore + 82-deg countersink + through)
    r_through = params.screw_through_diameter / 2.0
    r_csink = params.screw_countersink_diameter / 2.0
    r_cb = params.screw_counterbore_diameter / 2.0
    expected_cb_z = params.backplate_thickness - params.screw_counterbore_depth
    expected_cone_bottom_z = expected_cb_z - params.screw_countersink_depth
    expected_cb_area = math.pi * (r_cb**2 - r_csink**2)
    expected_cone_nz = math.sin(math.radians(params.screw_countersink_angle_deg / 2.0))

    through_cyls = [
        fc
        for fc in rack.faces()
        if fc.geom_type == GeomType.CYLINDER
        and abs(fc.radius - r_through) < 0.02
        and fc.center().Z < expected_cone_bottom_z + 0.05
    ]
    csink_cones = [
        fc
        for fc in rack.faces()
        if fc.geom_type == GeomType.CONE
        and expected_cone_bottom_z - 0.05 < fc.center().Z < expected_cb_z + 0.05
        and abs(abs(fc.normal_at(fc.center()).Z) - expected_cone_nz) < 0.03
    ]
    cbore_cyls = [
        fc
        for fc in rack.faces()
        if fc.geom_type == GeomType.CYLINDER
        and abs(fc.radius - r_cb) < 0.02
        and fc.center().Z > expected_cb_z - 0.05
    ]
    cbore_floors = [
        fc
        for fc in rack.faces()
        if fc.geom_type == GeomType.PLANE
        and abs(fc.center().Z - expected_cb_z) < 0.02
        and abs(fc.area - expected_cb_area) < 0.5
    ]
    assert len(through_cyls) == 6
    assert len(csink_cones) == 6
    assert len(cbore_cyls) == 6
    assert len(cbore_floors) == 6

    actual_hole_centers = sorted(
        ((fc.center().X, fc.center().Y) for fc in cbore_floors),
        key=lambda pt: (round(pt[0], 2), round(pt[1], 2)),
    )
    expected_hole_centers = sorted(
        params.screw_centers_xy,
        key=lambda pt: (round(pt[0], 2), round(pt[1], 2)),
    )
    for (ax, ay), (ex, ey) in zip(actual_hole_centers, expected_hole_centers):
        assert ax == pytest.approx(ex, abs=0.01)
        assert ay == pytest.approx(ey, abs=0.01)

    # Verify 45-degree entry chamfer faces exist along slot mouths
    chamfer_faces = [
        fc
        for fc in rack.faces()
        if fc.geom_type == GeomType.PLANE
        and fc.center().Z > params.backplate_thickness
        and abs(abs(fc.normal_at(fc.center()).X) - math.sqrt(0.5)) < 0.05
    ]
    assert len(chamfer_faces) >= 2 * params.slot_count

    # Verify 3.0 mm root fillet cylindrical faces exist at shelf top and ramp start roots
    root_fillets = [
        fc
        for fc in rack.faces()
        if fc.geom_type == GeomType.CYLINDER
        and abs(fc.radius - params.root_fillet_radius) < 0.02
        and abs(fc.center().Z - params.backplate_thickness) < params.root_fillet_radius + 0.5
        and (
            abs(fc.center().Y - params.ramp_start_y) < params.root_fillet_radius + 0.5
            or abs(fc.center().Y - params.shelf_top_y) < params.root_fillet_radius + 0.5
        )
    ]
    assert len(root_fillets) >= 2 * (params.slot_count + 1)

    # Verify single flat bed contact face at Z = 0
    bottom_faces = [
        fc
        for fc in rack.faces()
        if fc.geom_type == GeomType.PLANE
        and abs(fc.center().Z) < 0.01
        and fc.normal_at(fc.center()).Z < -0.999
    ]
    assert len(bottom_faces) == 1


@pytest.mark.parametrize("slot_count", [3, 5])
def test_parametric_slot_counts(slot_count: int) -> None:
    params = ParallelClampRackParams(slot_count=slot_count, include_center_screws=False)
    rack = build_parallel_clamp_rack(params)
    assert rack.is_valid
    assert len(rack.solids()) == 1

    bbox = rack.bounding_box()
    assert bbox.size.X == pytest.approx(params.total_width, abs=0.02)
    for i in range(slot_count - 1):
        assert params.slot_centers_x[i + 1] - params.slot_centers_x[i] == pytest.approx(
            49.21, abs=0.01
        )


def test_params_validation() -> None:
    with pytest.raises(ValueError, match="slot_count"):
        ParallelClampRackParams(slot_count=0)

    with pytest.raises(ValueError, match="screw_counterbore_depth"):
        ParallelClampRackParams(screw_counterbore_depth=10.5)

    with pytest.raises(ValueError, match="countersink depth"):
        ParallelClampRackParams(screw_counterbore_depth=8.0)

    with pytest.raises(ValueError, match="Y coordinates"):
        ParallelClampRackParams(ramp_start_y=130.0, shelf_top_y=125.9)


def test_export_and_step_roundtrip(tmp_path: Path) -> None:
    rack = build_parallel_clamp_rack(ParallelClampRackParams())
    summary = export_part_artifacts(rack, "parallel_clamp_rack_4slot", tmp_path)

    step_path = tmp_path / summary["files"]["step"]
    stl_path = tmp_path / summary["files"]["stl"]
    threemf_path = tmp_path / summary["files"]["3mf"]

    assert step_path.exists() and step_path.stat().st_size > 10_000
    assert stl_path.exists() and stl_path.stat().st_size > 10_000
    assert threemf_path.exists() and threemf_path.stat().st_size > 5_000

    reimported = import_step(step_path)
    assert reimported.is_valid
    assert len(reimported.solids()) == 1
    assert reimported.volume == pytest.approx(rack.volume, rel=1e-3)
