"""4-clamp parallel clamp wall rack — flush single-piece plate for 256x256 mm printers.

Print orientation:
- Backplate wall-mounting face sits flat on ``Z = 0`` (100% support-free).
- ``X`` is symmetric about ``0`` (center rib and optional center stud screws at ``X = 0``).
- ``Y`` runs from ``0`` (bottom edge) to ``height`` (top edge).
"""

from __future__ import annotations

from dataclasses import asdict

from build123d import (
    Align,
    Axis,
    Box,
    Face,
    Line,
    Location,
    Part,
    Plane,
    Wire,
    chamfer,
    extrude,
    fillet,
    revolve,
)

from modeling.projects.parallel_clamp_rack.params import ParallelClampRackParams


def _build_backplate(params: ParallelClampRackParams) -> Part:
    """Create the backplate with optional vertical outer corner fillets."""
    w = params.total_width
    h = params.height
    t_bp = params.backplate_thickness

    plate = Box(w, h, t_bp, align=(Align.CENTER, Align.MIN, Align.MIN))
    if params.outer_corner_fillet > 0.0:
        corner_edges = [
            e
            for e in plate.edges()
            if abs(e.bounding_box().size.Z - t_bp) < 0.05
            and abs(abs(e.center().X) - w / 2.0) < 0.05
            and (
                abs(e.center().Y) < 0.05
                or abs(e.center().Y - h) < 0.05
            )
        ]
        if len(corner_edges) != 4:
            raise RuntimeError(f"Expected 4 outer corner edges, found {len(corner_edges)}")
        plate = fillet(corner_edges, radius=params.outer_corner_fillet)
    return Part(plate.wrapped)


def _build_rib_envelope(params: ParallelClampRackParams) -> Part:
    """Extrude the full-width ramp + shelf rib profile fused slightly into backplate."""
    w = params.total_width
    t_bp = params.backplate_thickness
    total_z = params.total_depth
    embed = 0.5  # ensures clean boolean overlap with backplate front face

    yz_plane = Plane(
        origin=(0.0, 0.0, 0.0),
        x_dir=(0.0, 1.0, 0.0),
        z_dir=(1.0, 0.0, 0.0),
    )
    pts = [
        (params.ramp_start_y, t_bp - embed),
        (params.ramp_start_y, t_bp),
        (params.ramp_end_y, total_z),
        (params.shelf_top_y, total_z),
        (params.shelf_top_y, t_bp - embed),
    ]
    edges = [Line(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts))]
    profile = yz_plane * Face(Wire(edges))
    rib_solid = extrude(profile, amount=w / 2.0, both=True)
    return Part(rib_solid.wrapped)


def _apply_slot_entry_chamfers(body: Part, params: ParallelClampRackParams) -> Part:
    """Apply 45-degree lead-in chamfers along all slot entry mouths before root fillets."""
    c = params.slot_entry_chamfer
    if c <= 0.0:
        return body

    t_bp = params.backplate_thickness
    half_slot = params.slot_width / 2.0
    wall_xs = [xc + sign * half_slot for xc in params.slot_centers_x for sign in (-1.0, 1.0)]

    mouth_edges = [
        e
        for e in body.edges()
        if any(abs(e.center().X - wx) < 0.05 for wx in wall_xs)
        and abs(e.start_point().X - e.end_point().X) < 0.05
        and not (abs(e.start_point().Z - t_bp) < 0.05 and abs(e.end_point().Z - t_bp) < 0.05)
    ]
    expected_edges = 3 * 2 * params.slot_count
    if len(mouth_edges) != expected_edges:
        raise RuntimeError(
            f"Expected {expected_edges} slot mouth edges, found {len(mouth_edges)}"
        )

    chamfered = Part(chamfer(mouth_edges, length=c).wrapped)
    if not chamfered.is_valid or len(chamfered.solids()) != 1:
        raise RuntimeError("Failed to apply slot entry chamfers as a valid single solid")
    return chamfered


def _apply_root_fillets(body: Part, params: ParallelClampRackParams) -> Part:
    """Fillet the concave rib-to-backplate root lines after slot chamfering."""
    if params.root_fillet_radius <= 0.0:
        return body

    t_bp = params.backplate_thickness
    root_edges = [
        e
        for e in body.edges()
        if abs(e.center().Z - t_bp) < 0.05
        and (
            abs(e.center().Y - params.ramp_start_y) < 0.05
            or abs(e.center().Y - params.shelf_top_y) < 0.05
        )
        and abs(e.start_point().Y - e.end_point().Y) < 0.05
        and e.length > 10.0
    ]
    expected_edges = 2 * (params.slot_count + 1)
    if len(root_edges) != expected_edges:
        raise RuntimeError(
            f"Expected {expected_edges} rib root edges, found {len(root_edges)}"
        )
    return Part(fillet(root_edges, radius=params.root_fillet_radius).wrapped)


def _build_combo_hole_cutter(params: ParallelClampRackParams) -> Part:
    """Build a revolved cutter for the combo counterbore + 82-degree countersink + rim chamfer."""
    t_bp = params.backplate_thickness
    r_through = params.screw_through_diameter / 2.0
    r_csink = params.screw_countersink_diameter / 2.0
    r_cb = params.screw_counterbore_diameter / 2.0
    z_cb_floor = t_bp - params.screw_counterbore_depth
    z_cone_bottom = z_cb_floor - params.screw_countersink_depth
    cb_chamfer = params.screw_counterbore_chamfer

    pts: list[tuple[float, float]] = [
        (0.0, -1.0),
        (r_through, -1.0),
        (r_through, z_cone_bottom),
        (r_csink, z_cb_floor),
        (r_cb, z_cb_floor),
    ]
    if cb_chamfer > 0.0:
        pts.extend(
            [
                (r_cb, t_bp - cb_chamfer),
                (r_cb + cb_chamfer + 1.0, t_bp + 1.0),
                (0.0, t_bp + 1.0),
            ]
        )
    else:
        pts.extend(
            [
                (r_cb, t_bp + 1.0),
                (0.0, t_bp + 1.0),
            ]
        )

    edges = [Line(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts))]
    face = Face(Wire(edges))
    return Part(revolve(Plane.XZ * face, axis=Axis.Z, revolution_arc=360.0).wrapped)


def _cut_mounting_holes(body: Part, params: ParallelClampRackParams) -> Part:
    """Cut hybrid counterbored + 82-degree countersunk wall-mounting screw holes."""
    cutter_template = _build_combo_hole_cutter(params)
    for sx, sy in params.screw_centers_xy:
        body = body - (Location((sx, sy, 0.0)) * cutter_template)
    return Part(body.wrapped)


def build_parallel_clamp_rack(params: ParallelClampRackParams) -> Part:
    """Build the single-piece parallel clamp wall rack flat on ``Z = 0``."""
    backplate = _build_backplate(params)
    ribs = _build_rib_envelope(params)
    body = Part((backplate + ribs).wrapped)

    # Cut clamp bar slots from Z = backplate_thickness upward so slot floors stay crisp
    t_bp = params.backplate_thickness
    slot_cut_z = params.shelf_depth + 4.0
    for xc in params.slot_centers_x:
        cutter = Location((xc, params.height / 2.0, t_bp)) * Box(
            params.slot_width,
            params.height + 2.0,
            slot_cut_z,
            align=(Align.CENTER, Align.CENTER, Align.MIN),
        )
        body = Part((body - cutter).wrapped)

    body = _apply_slot_entry_chamfers(body, params)
    body = _apply_root_fillets(body, params)
    body = _cut_mounting_holes(body, params)

    if not body.is_valid or len(body.solids()) != 1:
        raise RuntimeError(
            f"Built rack is invalid: is_valid={body.is_valid}, solids={len(body.solids())}"
        )
    return body


def build_all() -> dict[str, Part]:
    """Return mapping of artifact basename -> Part."""
    return {
        "parallel_clamp_rack_4slot": build_parallel_clamp_rack(ParallelClampRackParams())
    }


def get_metadata() -> dict[str, object]:
    """Return serializable metadata for manifest.json."""
    params = ParallelClampRackParams()
    return {
        "project": "parallel_clamp_rack",
        "source_reference": "Expanded & optimized from 3-clamp 7x7x2.5 in STL",
        "derived_dimensions_mm": {
            "total_width": round(params.total_width, 3),
            "height": round(params.height, 3),
            "total_depth": round(params.total_depth, 3),
            "slot_pitch": round(params.slot_pitch, 3),
            "slot_centers_x": [round(x, 3) for x in params.slot_centers_x],
            "screw_centers_xy": [[round(x, 3), round(y, 3)] for x, y in params.screw_centers_xy],
        },
        "params": asdict(params),
    }
