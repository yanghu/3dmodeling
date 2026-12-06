"""Reusable DeWalt DW735 / DW735X dust-shroud bayonet collar geometry.

Mates directly onto the DW735 rear chip-ejection shroud stub (OEM 5140010-00,
nominally 71.0 mm OD), replacing the stock 4-inch adapter (5140011-48).

Canonical collar coordinate convention:
- Flow axis centerline at ``X = 0, Y = 0``.
- Open planer-facing rim lies at ``Z = 0``; collar body extends along ``+Z``
  to ``Z = collar_length``.
- Looking from ``+Z`` toward ``Z = 0`` (standing behind the planer looking forward):
  installing pushes the collar onto the planer (``-Z``) and twists **clockwise**
  (``-slot_twist_angle_deg`` around ``+Z``) to cam the fixed pin into the locked
  end of the J-slot and engage the opposing spring-loaded lock button.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
import math

from build123d import (
    Align,
    Axis,
    Box,
    Cone,
    Cylinder,
    Location,
    Part,
    Plane,
    Polygon,
    Rectangle,
    Solid,
    loft,
    revolve,
)


@dataclass(frozen=True)
class DW735CollarParams:
    """Parametric dimensions (mm / deg) for the DW735 bayonet collar."""

    inner_diameter: float = 71.20
    wall_thickness: float = 3.80
    collar_length: float = 18.00
    rim_inner_chamfer: float = 0.50
    rim_outer_chamfer: float = 0.60
    spring_hole_z: float = 7.875
    spring_hole_diameter: float = 6.75
    slot_width: float = 6.50
    slot_entry_z: float = 7.50
    slot_locked_z: float = 9.00
    slot_twist_angle_deg: float = 14.50
    clock_angles_deg: tuple[float, ...] = (135.0, 180.0, 225.0, 270.0)
    max_housing_od: float = 79.80
    min_feature_gap_deg: float = 8.0

    @property
    def outer_diameter(self) -> float:
        return self.inner_diameter + 2.0 * self.wall_thickness

    def __post_init__(self) -> None:
        if self.inner_diameter <= 0 or self.wall_thickness <= 0:
            raise ValueError("inner_diameter and wall_thickness must be positive")
        if self.outer_diameter > self.max_housing_od:
            raise ValueError(
                f"collar outer_diameter ({self.outer_diameter:.2f} mm) exceeds "
                f"max_housing_od ({self.max_housing_od:.2f} mm) — would rub yellow shroud"
            )
        if self.collar_length < self.slot_locked_z + self.slot_width / 2.0 + 1.0:
            raise ValueError("collar_length is too short for locked J-slot clearance")
        if self.slot_width <= 0 or self.spring_hole_diameter <= 0:
            raise ValueError("slot_width and spring_hole_diameter must be positive")
        if self.slot_twist_angle_deg <= 0:
            raise ValueError("slot_twist_angle_deg must be positive")
        if not self.clock_angles_deg:
            raise ValueError("clock_angles_deg must contain at least one angle")
        self._validate_angular_clearances()

    def _validate_angular_clearances(self) -> None:
        r_mean = self.inner_diameter / 2.0 + self.wall_thickness / 2.0
        half_slot_deg = math.degrees((self.slot_width / 2.0) / r_mean)
        half_pin_deg = math.degrees((self.spring_hole_diameter / 2.0) / r_mean)

        # Each entry produces an arc interval (center_deg, half_span_deg, label)
        intervals: list[tuple[float, float, str]] = []
        for idx, lock_deg in enumerate(self.clock_angles_deg):
            entry_deg = lock_deg - self.slot_twist_angle_deg
            slot_center = (entry_deg + lock_deg) / 2.0
            slot_half_span = self.slot_twist_angle_deg / 2.0 + half_slot_deg
            intervals.append((slot_center % 360.0, slot_half_span, f"slot@{lock_deg:.1f}"))

            spring_deg = (lock_deg + 180.0) % 360.0
            intervals.append((spring_deg, half_pin_deg, f"spring@{spring_deg:.1f}"))

        for i in range(len(intervals)):
            c1, h1, name1 = intervals[i]
            for j in range(i + 1, len(intervals)):
                c2, h2, name2 = intervals[j]
                delta = abs(((c1 - c2 + 180.0) % 360.0) - 180.0)
                gap = delta - (h1 + h2)
                if gap < self.min_feature_gap_deg:
                    raise ValueError(
                        f"Angular collision/thin wall between {name1} and {name2}: "
                        f"gap={gap:.2f} deg < min_feature_gap_deg={self.min_feature_gap_deg:.2f} deg"
                    )


def _radial_cylinder(
    angle_deg: float,
    z_pos: float,
    diameter: float,
    r_start: float,
    r_end: float,
) -> Solid:
    """Create a radial cylinder from ``r_start`` to ``r_end`` at ``(angle_deg, z_pos)``."""
    length = r_end - r_start
    th = math.radians(angle_deg)
    plane = Plane(
        origin=(r_start * math.cos(th), r_start * math.sin(th), z_pos),
        x_dir=(-math.sin(th), math.cos(th), 0.0),
        z_dir=(math.cos(th), math.sin(th), 0.0),
    )
    cyl = plane.location * Cylinder(
        radius=diameter / 2.0,
        height=length,
        align=(Align.CENTER, Align.CENTER, Align.MIN),
    )
    return cyl.solids()[0]


def _build_single_j_slot_cutter(params: DW735CollarParams, lock_angle_deg: float) -> Part:
    """Build one complete J-slot cutter (vertical entry + ramped cam + rounded ends)."""
    r_in = params.inner_diameter / 2.0
    r_out = params.outer_diameter / 2.0
    r_start = r_in - 3.0
    r_end = r_out + 3.0
    radial_depth = r_end - r_start
    r_mid = (r_start + r_end) / 2.0

    entry_angle_deg = lock_angle_deg - params.slot_twist_angle_deg
    dz = params.slot_locked_z - params.slot_entry_z
    r_mean = (r_in + r_out) / 2.0
    arc_len = r_mean * math.radians(params.slot_twist_angle_deg)
    ramp_angle = math.atan2(abs(dz), arc_len)
    axial_height = params.slot_width / math.cos(ramp_angle)

    # 1. Vertical axial entry leg (Z = -1.0 .. slot_entry_z)
    entry_box = (
        Location((0.0, 0.0, 0.0), (0.0, 0.0, entry_angle_deg))
        * Location((r_mid, 0.0, -1.0))
        * Box(
            radial_depth,
            params.slot_width,
            params.slot_entry_z + 1.0,
            align=(Align.CENTER, Align.CENTER, Align.MIN),
        )
    )

    # 2. Ramped circumferential cam leg across 5 radial planes
    frames = []
    for i in range(5):
        t = i / 4.0
        th = math.radians(entry_angle_deg + t * params.slot_twist_angle_deg)
        z = params.slot_entry_z + t * dz
        p = Plane(
            origin=(r_mid * math.cos(th), r_mid * math.sin(th), z),
            x_dir=(math.cos(th), math.sin(th), 0.0),
            z_dir=(-math.sin(th), math.cos(th), 0.0),
        )
        frames.append(p * Rectangle(radial_depth, axial_height))
    ramp_solid = loft(frames, ruled=False)

    # 3. Cylindrical end caps at corner and locked end
    corner_cap = _radial_cylinder(
        entry_angle_deg, params.slot_entry_z, params.slot_width, r_start, r_end
    )
    locked_cap = _radial_cylinder(
        lock_angle_deg, params.slot_locked_z, params.slot_width, r_start, r_end
    )

    combined = entry_box + ramp_solid + corner_cap + locked_cap
    return Part(combined.wrapped)


def build_dw735_rim_chamfer_cutters(params: DW735CollarParams) -> list[Solid]:
    """Build revolved inner/outer 45-degree lead-in chamfer cutters at collar ``Z = 0``."""
    cutters: list[Solid] = []
    r_in = params.inner_diameter / 2.0
    r_out = params.outer_diameter / 2.0

    if params.rim_inner_chamfer > 0:
        c_in = params.rim_inner_chamfer
        inner_cone = Location((0.0, 0.0, -1.0)) * Cone(
            bottom_radius=r_in + c_in + 1.0,
            top_radius=r_in,
            height=c_in + 1.0,
            align=(Align.CENTER, Align.CENTER, Align.MIN),
        )
        cutters.extend(inner_cone.solids())

    if params.rim_outer_chamfer > 0:
        c_out = params.rim_outer_chamfer
        pts = [
            (r_out - c_out, 0.0),
            (r_out, c_out),
            (r_out + 1.5, c_out),
            (r_out + 1.5, -1.0),
            (r_out - c_out - 1.0, -1.0),
        ]
        outer_trim = revolve(Plane.XZ * Polygon(*pts), axis=Axis.Z, revolution_arc=360.0)
        cutters.extend(outer_trim.solids())

    return cutters


def build_dw735_collar_cutters(
    params: DW735CollarParams,
    include_rim_chamfers: bool = True,
) -> list[Solid]:
    """Build all J-slot, spring-detent hole, and optional rim-chamfer cutters."""
    r_start = params.inner_diameter / 2.0 - 3.0
    r_end = params.outer_diameter / 2.0 + 3.0

    cutters: list[Solid] = []
    for lock_angle_deg in params.clock_angles_deg:
        slot = _build_single_j_slot_cutter(params, lock_angle_deg)
        cutters.extend(slot.solids())

        spring_angle_deg = (lock_angle_deg + 180.0) % 360.0
        spring_hole = _radial_cylinder(
            spring_angle_deg,
            params.spring_hole_z,
            params.spring_hole_diameter,
            r_start,
            r_end,
        )
        cutters.append(spring_hole)

    if include_rim_chamfers:
        cutters.extend(build_dw735_rim_chamfer_cutters(params))

    return cutters


def cut_dw735_collar_features(
    part: Part,
    params: DW735CollarParams,
    location: Location | None = None,
    include_rim_chamfers: bool = True,
) -> Part:
    """Subtract DW735 J-slots, spring holes, and rim chamfers from ``part``."""
    loc = Location() if location is None else location
    result = part
    for cutter in build_dw735_collar_cutters(
        params, include_rim_chamfers=include_rim_chamfers
    ):
        result = result - (loc * cutter)
    return Part(result.wrapped)


def build_dw735_test_ring(
    params: DW735CollarParams | None = None,
    grip_od: float = 84.0,
    grip_z_start: float = 14.0,
) -> Part:
    """Build a standalone ~15-minute bayonet fit-test ring printed flat on ``Z = 0``.

    Contains 1 J-slot (locked at 0 deg) and 1 opposing spring detent hole (at 180 deg).
    Adds a 45-degree flared grip lip only above ``Z = 11.4 mm`` so the lower housing
    engagement zone keeps exact ``outer_diameter <= max_housing_od`` clearance.
    """
    base = DW735CollarParams() if params is None else params
    single = replace(base, clock_angles_deg=(0.0,))

    r_in = single.inner_diameter / 2.0
    r_out = single.outer_diameter / 2.0
    r_grip = grip_od / 2.0
    flare_height = r_grip - r_out
    flare_z_start = grip_z_start - flare_height

    if flare_z_start <= 6.0:
        raise ValueError("grip_z_start is too low and encroaches on housing clearance zone")

    profile_pts = [
        (r_in, 0.0),
        (r_out, 0.0),
        (r_out, flare_z_start),
        (r_grip, grip_z_start),
        (r_grip, single.collar_length),
        (r_in, single.collar_length),
    ]
    ring = revolve(Plane.XZ * Polygon(*profile_pts), axis=Axis.Z, revolution_arc=360.0)
    return cut_dw735_collar_features(Part(ring.wrapped), single, include_rim_chamfers=True)
