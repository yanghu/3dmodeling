"""Parametric configuration for the 4-clamp parallel clamp wall rack."""

from __future__ import annotations

from dataclasses import dataclass
import math


@dataclass(frozen=True)
class ParallelClampRackParams:
    """All dimensions in millimeters (mm) for the parallel clamp wall rack."""

    slot_count: int = 4
    slot_width: float = 11.11
    middle_rib_width: float = 38.10
    outer_rib_width: float = 25.00
    height: float = 177.80
    backplate_thickness: float = 12.70
    shelf_depth: float = 50.80
    ramp_start_y: float = 52.40
    ramp_end_y: float = 99.50
    shelf_top_y: float = 125.90

    slot_entry_chamfer: float = 2.50
    root_fillet_radius: float = 3.00
    outer_corner_fillet: float = 3.00

    screw_through_diameter: float = 4.80
    screw_countersink_diameter: float = 8.60
    screw_countersink_angle_deg: float = 82.0
    screw_counterbore_diameter: float = 13.50
    screw_counterbore_depth: float = 5.00
    screw_counterbore_chamfer: float = 0.50
    screw_bottom_y: float = 25.40
    screw_top_y: float = 152.40
    include_center_screws: bool = True

    def __post_init__(self) -> None:
        if self.slot_count < 1:
            raise ValueError(f"slot_count must be >= 1, got {self.slot_count}")
        for name in (
            "slot_width",
            "middle_rib_width",
            "outer_rib_width",
            "height",
            "backplate_thickness",
            "shelf_depth",
            "screw_through_diameter",
            "screw_countersink_diameter",
            "screw_counterbore_diameter",
            "screw_counterbore_depth",
        ):
            if getattr(self, name) <= 0.0:
                raise ValueError(f"{name} must be positive, got {getattr(self, name)}")

        if not (
            0.0
            < self.screw_bottom_y
            < self.ramp_start_y
            < self.ramp_end_y
            < self.shelf_top_y
            < self.screw_top_y
            < self.height
        ):
            raise ValueError(
                "Y coordinates must satisfy "
                "0 < screw_bottom_y < ramp_start_y < ramp_end_y < shelf_top_y < screw_top_y < height"
            )

        if not (30.0 <= self.screw_countersink_angle_deg <= 150.0):
            raise ValueError(
                f"screw_countersink_angle_deg must be in [30, 150], got {self.screw_countersink_angle_deg}"
            )
        if not (
            self.screw_through_diameter
            < self.screw_countersink_diameter
            < self.screw_counterbore_diameter
        ):
            raise ValueError(
                "Screw diameters must satisfy "
                "screw_through_diameter < screw_countersink_diameter < screw_counterbore_diameter"
            )
        if self.screw_counterbore_depth > self.backplate_thickness - 3.0:
            raise ValueError(
                "screw_counterbore_depth must leave at least 3.0 mm solid backing"
            )
        if (
            self.backplate_thickness
            - self.screw_counterbore_depth
            - self.screw_countersink_depth
            < 3.0
        ):
            raise ValueError(
                "Combined screw_counterbore_depth and countersink depth must leave at least 3.0 mm solid backing"
            )
        if self.screw_counterbore_chamfer < 0.0:
            raise ValueError("screw_counterbore_chamfer must be non-negative")
        if self.outer_rib_width < self.screw_counterbore_diameter + 4.0:
            raise ValueError(
                "outer_rib_width must provide at least 2.0 mm margin around counterbore"
            )

        if self.slot_entry_chamfer < 0.0:
            raise ValueError("slot_entry_chamfer must be non-negative")
        if 2.0 * self.slot_entry_chamfer >= self.middle_rib_width - 4.0:
            raise ValueError(
                "2 * slot_entry_chamfer must leave at least 4.0 mm flat rib face"
            )
        if self.slot_entry_chamfer >= self.outer_rib_width - 4.0:
            raise ValueError(
                "slot_entry_chamfer must leave at least 4.0 mm flat outer rib face"
            )

        if self.root_fillet_radius < 0.0:
            raise ValueError("root_fillet_radius must be non-negative")
        if self.outer_corner_fillet < 0.0:
            raise ValueError("outer_corner_fillet must be non-negative")

        cb_r = self.screw_counterbore_diameter / 2.0
        if self.root_fillet_radius >= (self.ramp_start_y - self.screw_bottom_y - cb_r):
            raise ValueError("root_fillet_radius overlaps bottom screw counterbores")
        if self.root_fillet_radius >= (self.screw_top_y - self.shelf_top_y - cb_r):
            raise ValueError("root_fillet_radius overlaps top screw counterbores")

    @property
    def screw_countersink_depth(self) -> float:
        """Axial height of the 82-degree countersink cone (mm)."""
        if self.screw_countersink_diameter <= self.screw_through_diameter:
            return 0.0
        half_angle = math.radians(self.screw_countersink_angle_deg / 2.0)
        return ((self.screw_countersink_diameter - self.screw_through_diameter) / 2.0) / math.tan(
            half_angle
        )

    @property
    def slot_pitch(self) -> float:
        """Center-to-center spacing between adjacent clamp slots (mm)."""
        return self.slot_width + self.middle_rib_width

    @property
    def total_width(self) -> float:
        """Overall rack width along X (mm)."""
        return (
            self.slot_count * self.slot_width
            + (self.slot_count - 1) * self.middle_rib_width
            + 2.0 * self.outer_rib_width
        )

    @property
    def total_depth(self) -> float:
        """Overall rack depth along Z from wall face to front shelf face (mm)."""
        return self.backplate_thickness + self.shelf_depth

    @property
    def slot_centers_x(self) -> tuple[float, ...]:
        """Symmetric X coordinates for every clamp bar slot center (mm)."""
        half = (self.slot_count - 1) / 2.0
        return tuple((i - half) * self.slot_pitch for i in range(self.slot_count))

    @property
    def screw_centers_xy(self) -> tuple[tuple[float, float], ...]:
        """Mounting screw (X, Y) coordinates symmetric about X = 0 (mm)."""
        x_outer = self.total_width / 2.0 - self.outer_rib_width / 2.0
        x_cols = (-x_outer, 0.0, x_outer) if self.include_center_screws else (-x_outer, x_outer)
        y_rows = (self.screw_bottom_y, self.screw_top_y)
        return tuple((x, y) for x in x_cols for y in y_rows)
