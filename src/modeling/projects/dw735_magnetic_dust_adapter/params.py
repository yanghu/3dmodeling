"""Parametric configuration for the DeWalt DW735 45-degree magnetic dust adapter."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from modeling.common.dewalt_dw735 import DW735CollarParams
from modeling.common.magnetic_interface import MagneticInterfaceParams


RIGHT_HAND_CLOCK_ANGLES_DEG: tuple[float, ...] = (135.0, 180.0, 225.0, 270.0)
LEFT_HAND_CLOCK_ANGLES_DEG: tuple[float, ...] = (90.0, 135.0, 180.0, 225.0)


@dataclass(frozen=True)
class DW735MagneticAdapterParams:
    """Complete parameter set for a 45-degree DW735-to-magnetic-interface adapter."""

    elbow_hand: Literal["right", "left"] = "right"
    bend_angle_deg: float = 45.0
    bend_radius: float = 80.0
    flange_taper_length: float = 15.0
    elbow_start_id: float = 78.0
    neck_wall_start: float = 4.0
    flange_root_fillet: float = 3.0
    interface: MagneticInterfaceParams = field(default_factory=MagneticInterfaceParams)
    collar: DW735CollarParams | None = None

    def __post_init__(self) -> None:
        if self.elbow_hand not in ("right", "left"):
            raise ValueError(f"elbow_hand must be 'right' or 'left', got {self.elbow_hand!r}")
        if not (0.0 < self.bend_angle_deg <= 90.0):
            raise ValueError("bend_angle_deg must be in (0, 90]")
        if self.bend_radius <= self.elbow_start_id / 2.0:
            raise ValueError("bend_radius must exceed elbow_start_id / 2")
        if self.flange_taper_length <= 0:
            raise ValueError("flange_taper_length must be positive")
        if self.neck_wall_start <= 0:
            raise ValueError("neck_wall_start must be positive")

        if self.collar is None:
            angles = (
                RIGHT_HAND_CLOCK_ANGLES_DEG
                if self.elbow_hand == "right"
                else LEFT_HAND_CLOCK_ANGLES_DEG
            )
            object.__setattr__(self, "collar", DW735CollarParams(clock_angles_deg=angles))

        if self.collar.inner_diameter > self.elbow_start_id:
            raise ValueError(
                "elbow_start_id must be >= collar.inner_diameter for smooth chip flow"
            )
        if self.elbow_start_id > self.interface.bore_diameter:
            raise ValueError(
                "interface.bore_diameter must be >= elbow_start_id"
            )
