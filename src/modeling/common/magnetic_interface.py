"""Reusable magnetic dust-collection host interface (Single Source of Truth).

Geometry and coordinate conventions strictly follow ``docs/specs/magnetic_interface.md``:
- Flow axis centerline at ``X = 0, Y = 0``.
- Datum A (flat mating face) at ``Z = 0`` with outward normal ``+Z``.
- Flange body extends in ``-Z`` from ``Z = 0`` to ``Z = -flange_thickness``.
- Clocking datum: Magnet pocket #0 centered at ``(+magnet_pcd / 2, 0)``.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Iterable

from build123d import (
    Align,
    Axis,
    Circle,
    Cone,
    Cylinder,
    Face,
    Location,
    Part,
    Plane,
    PolarLocations,
    Polygon,
    Rot,
    Solid,
    chamfer,
    extrude,
    fillet,
    revolve,
)


@dataclass(frozen=True)
class MagneticInterfaceParams:
    """Parametric dimensions (mm / deg) for the 6-magnet host interface."""

    magnet_count: int = 6
    magnet_pcd: float = 122.0
    magnet_pocket_diameter: float = 12.10
    magnet_pocket_depth: float = 3.20  # Single 12x3 mm magnet + 0.20 mm axial clearance
    magnet_entry_chamfer: float = 0.50
    seal_id: float = 96.90
    seal_od: float = 105.20
    seal_depth: float = 1.90
    seal_entry_chamfer: float = 0.50
    bore_diameter: float = 90.00
    flange_thickness: float = 7.00
    flange_base_radius: float = 62.00
    flange_lobe_center_radius: float = 49.00
    flange_lobe_radius: float = 20.50
    flange_lobe_blend_radius: float = 30.0
    outer_edge_chamfer: float = 0.30
    clocking_angle_deg: float = 0.0

    @property
    def flange_outer_radius(self) -> float:
        return max(
            self.flange_base_radius,
            self.flange_lobe_center_radius + self.flange_lobe_radius,
        )

    def __post_init__(self) -> None:
        if self.magnet_count < 3:
            raise ValueError(f"magnet_count must be >= 3, got {self.magnet_count}")
        if self.magnet_pcd <= 0:
            raise ValueError("magnet_pcd must be positive")
        if self.magnet_pocket_diameter <= 0:
            raise ValueError("magnet_pocket_diameter must be positive")
        if self.magnet_pocket_depth <= self.magnet_entry_chamfer:
            raise ValueError("magnet_pocket_depth must exceed magnet_entry_chamfer")
        if self.flange_thickness <= self.magnet_pocket_depth:
            raise ValueError(
                f"flange_thickness ({self.flange_thickness}) must exceed "
                f"magnet_pocket_depth ({self.magnet_pocket_depth})"
            )
        if self.seal_id <= self.bore_diameter:
            raise ValueError("seal_id must exceed bore_diameter")
        if self.seal_od <= self.seal_id:
            raise ValueError("seal_od must exceed seal_id")
        if self.seal_depth <= self.seal_entry_chamfer:
            raise ValueError("seal_depth must exceed seal_entry_chamfer")
        if self.flange_base_radius <= self.seal_od / 2.0 + self.seal_entry_chamfer:
            raise ValueError(
                "flange_base_radius must leave solid material outside the seal groove"
            )
        if self.flange_lobe_center_radius < 0 or self.flange_lobe_radius <= 0:
            raise ValueError(
                "flange_lobe_center_radius must be >= 0 and flange_lobe_radius must be positive"
            )
        pocket_outer_r = (
            self.magnet_pcd / 2.0
            + self.magnet_pocket_diameter / 2.0
            + self.magnet_entry_chamfer
        )
        lobe_outer_r = self.flange_outer_radius
        if lobe_outer_r <= pocket_outer_r + 0.5:
            raise ValueError(
                "flange_outer_radius must provide >= 0.5 mm wall around magnet pocket entry"
            )


def magnet_pocket_centers(params: MagneticInterfaceParams) -> list[tuple[float, float]]:
    """Return (X, Y) coordinates of all magnet pockets in canonical interface frame."""
    radius = params.magnet_pcd / 2.0
    centers: list[tuple[float, float]] = []
    for idx in range(params.magnet_count):
        angle_rad = math.radians(
            params.clocking_angle_deg + idx * (360.0 / params.magnet_count)
        )
        centers.append((radius * math.cos(angle_rad), radius * math.sin(angle_rad)))
    return centers


def build_flange_2d_profile(params: MagneticInterfaceParams) -> Face:
    """Build the 2D outer 6-lobed flange silhouette centered at (0, 0)."""
    profile = Circle(params.flange_base_radius)
    for loc in PolarLocations(
        radius=params.flange_lobe_center_radius,
        count=params.magnet_count,
        start_angle=params.clocking_angle_deg,
    ):
        profile = profile + (loc * Circle(params.flange_lobe_radius))

    concave_verts = [
        v
        for v in profile.vertices()
        if abs(math.hypot(v.X, v.Y) - params.flange_base_radius) < 0.2
    ]
    if concave_verts and params.flange_lobe_blend_radius > 0:
        profile = fillet(concave_verts, radius=params.flange_lobe_blend_radius)

    faces = profile.faces()
    if len(faces) != 1:
        raise RuntimeError(f"Expected 1 flange profile face, got {len(faces)}")
    return faces[0]


def build_magnetic_flange_blank(params: MagneticInterfaceParams) -> Part:
    """Build the solid 6-lobed flange blank without bore, pockets, or seal groove.

    Spans ``Z in [-flange_thickness, 0]`` with Datum A at ``Z = 0`` (+Z outward).
    """
    profile = build_flange_2d_profile(params)
    blank = extrude(profile, amount=-params.flange_thickness)

    if params.outer_edge_chamfer > 0:
        top_edges = blank.edges().filter_by(lambda e: abs(e.center().Z) < 1e-4)
        if top_edges:
            blank = chamfer(top_edges, length=params.outer_edge_chamfer)

    return Part(blank.wrapped)


def build_magnet_pocket_cutter(
    params: MagneticInterfaceParams,
    extra_top: float = 1.0,
) -> Part:
    """Build a single blind magnet pocket cutter in Datum A frame (Z = 0 is mating face)."""
    r_straight = params.magnet_pocket_diameter / 2.0
    c = params.magnet_entry_chamfer

    cyl = Location((0.0, 0.0, -params.magnet_pocket_depth)) * Cylinder(
        radius=r_straight,
        height=params.magnet_pocket_depth + extra_top,
        align=(Align.CENTER, Align.CENTER, Align.MIN),
    )

    if c > 0:
        cone = Location((0.0, 0.0, -c)) * Cone(
            bottom_radius=r_straight,
            top_radius=r_straight + c + extra_top,
            height=c + extra_top,
            align=(Align.CENTER, Align.CENTER, Align.MIN),
        )
        cutter = cyl + cone
    else:
        cutter = cyl

    return Part(cutter.wrapped)


def build_seal_groove_cutter(
    params: MagneticInterfaceParams,
    extra_top: float = 1.0,
) -> Part:
    """Build the concentric annular seal-groove cutter in Datum A frame."""
    r_in = params.seal_id / 2.0
    r_out = params.seal_od / 2.0
    c = params.seal_entry_chamfer
    d = params.seal_depth

    pts = [
        (r_in - c - extra_top, extra_top),
        (r_in, -c),
        (r_in, -d),
        (r_out, -d),
        (r_out, -c),
        (r_out + c + extra_top, extra_top),
    ]
    groove_face = Plane.XZ * Polygon(*pts)
    cutter = revolve(groove_face, axis=Axis.Z, revolution_arc=360.0)
    return Part(cutter.wrapped)


def build_magnetic_interface_cutters(
    params: MagneticInterfaceParams,
    pocket_indices: Iterable[int] | None = None,
) -> list[Solid]:
    """Return all magnet pocket cutters + seal groove cutter in canonical Datum A frame."""
    pocket_cutter = build_magnet_pocket_cutter(params)
    all_indices = (
        list(range(params.magnet_count))
        if pocket_indices is None
        else list(pocket_indices)
    )
    radius = params.magnet_pcd / 2.0
    cutters: list[Solid] = []
    for idx in all_indices:
        angle_deg = params.clocking_angle_deg + idx * (360.0 / params.magnet_count)
        placed = Location((0.0, 0.0, 0.0), (0.0, 0.0, angle_deg)) * Location(
            (radius, 0.0, 0.0)
        ) * pocket_cutter
        cutters.extend(placed.solids())

    seal_cutter = build_seal_groove_cutter(params)
    cutters.extend(seal_cutter.solids())
    return cutters


def cut_magnetic_interface_features(
    part: Part,
    params: MagneticInterfaceParams,
    location: Location | None = None,
    pocket_indices: Iterable[int] | None = None,
) -> Part:
    """Subtract magnet pockets and annular seal groove from ``part`` at ``location``."""
    loc = Location() if location is None else location
    result = part
    for cutter in build_magnetic_interface_cutters(params, pocket_indices=pocket_indices):
        result = result - (loc * cutter)
    return Part(result.wrapped)


def build_magnetic_flange(params: MagneticInterfaceParams) -> Part:
    """Build a standalone complete magnetic host flange with bore, pockets, and seal groove."""
    blank = build_magnetic_flange_blank(params)
    bore = Location((0.0, 0.0, -params.flange_thickness - 1.0)) * Cylinder(
        radius=params.bore_diameter / 2.0,
        height=params.flange_thickness + 2.0,
        align=(Align.CENTER, Align.CENTER, Align.MIN),
    )
    flange = Part((blank - bore).wrapped)
    return cut_magnetic_interface_features(flange, params)


def build_magnetic_test_coupon(
    params: MagneticInterfaceParams,
    sector_margin_deg: float = 22.0,
    corner_fillet_radius: float = 2.5,
) -> Part:
    """Build a compact 2-pocket + seal-groove fit-test coupon oriented for printing.

    Contains pockets #0 (0 deg) and #1 (60 deg) at exact PCD/depth plus the intervening
    annular seal groove and inner bore wall. Datum A sits flat on ``Z = 0`` facing ``-Z``,
    matching the full elbow's print orientation.
    """
    angle_step = 360.0 / params.magnet_count
    theta_start = params.clocking_angle_deg - sector_margin_deg
    theta_end = params.clocking_angle_deg + angle_step + sector_margin_deg
    theta_mid = 0.5 * (theta_start + theta_end)
    r_inner = params.bore_diameter / 2.0
    r_outer = params.flange_outer_radius + 25.0

    wedge = Polygon(
        (0.0, 0.0),
        (
            r_outer * math.cos(math.radians(theta_start)),
            r_outer * math.sin(math.radians(theta_start)),
        ),
        (
            1.5 * r_outer * math.cos(math.radians(theta_mid)),
            1.5 * r_outer * math.sin(math.radians(theta_mid)),
        ),
        (
            r_outer * math.cos(math.radians(theta_end)),
            r_outer * math.sin(math.radians(theta_end)),
        ),
    )

    flange_2d = build_flange_2d_profile(params)
    coupon_2d = (flange_2d & wedge) - Circle(r_inner)
    coupon_solid = Part(
        extrude(coupon_2d.faces()[0], amount=-params.flange_thickness).wrapped
    )

    if corner_fillet_radius > 0:
        corner_edges = [
            e
            for e in coupon_solid.edges()
            if abs(e.center().Z + params.flange_thickness / 2.0) < 0.2
            and e.length > params.flange_thickness - 0.5
            and any(
                abs(
                    ((math.degrees(math.atan2(e.center().Y, e.center().X)) - a + 180.0) % 360.0)
                    - 180.0
                )
                < 0.5
                for a in (theta_start, theta_end)
            )
        ]
        if corner_edges:
            coupon_solid = Part(fillet(corner_edges, radius=corner_fillet_radius).wrapped)

    coupon = cut_magnetic_interface_features(
        coupon_solid,
        params,
        pocket_indices=(0, 1),
    )

    if params.outer_edge_chamfer > 0:
        top_outer_edges = coupon.edges().filter_by(
            lambda e: abs(e.center().Z) < 1e-4
            and math.hypot(e.center().X, e.center().Y) > params.seal_od / 2.0 + 1.5
        )
        if top_outer_edges:
            coupon = Part(chamfer(top_outer_edges, length=params.outer_edge_chamfer).wrapped)

    # Flip so Datum A lies flat on build plate Z = 0 facing -Z, matching full adapter print
    return Part((Rot(X=180) * coupon).wrapped)
