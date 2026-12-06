"""Export helpers for STEP, STL, 3MF, and build manifests."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from build123d import Mesher, Part, Unit, export_step, export_stl


def export_part_artifacts(
    part: Part,
    name: str,
    out_dir: Path,
    stl_tolerance: float = 0.05,
    angular_tolerance: float = 0.1,
) -> dict[str, Any]:
    """Export ``part`` to STEP, STL, and 3MF inside ``out_dir`` and return summary stats."""
    out_dir.mkdir(parents=True, exist_ok=True)

    step_path = out_dir / f"{name}.step"
    stl_path = out_dir / f"{name}.stl"
    threemf_path = out_dir / f"{name}.3mf"

    if not export_step(part, step_path):
        raise RuntimeError(f"Failed to export STEP for {name}")
    if not export_stl(
        part,
        stl_path,
        tolerance=stl_tolerance,
        angular_tolerance=angular_tolerance,
    ):
        raise RuntimeError(f"Failed to export STL for {name}")

    mesher = Mesher(unit=Unit.MM)
    mesher.add_shape(
        part,
        linear_deflection=stl_tolerance,
        angular_deflection=angular_tolerance,
        part_number=name,
    )
    mesher.write(threemf_path)
    if not threemf_path.exists() or threemf_path.stat().st_size == 0:
        raise RuntimeError(f"Failed to export 3MF for {name}")

    bbox = part.bounding_box()
    volume_cm3 = part.volume / 1000.0
    # PETG density ~1.27 g/cm^3; 4-perimeter + 20% gyroid print typically ~80% of solid volume
    solid_petg_g = volume_cm3 * 1.27

    return {
        "name": name,
        "is_valid": bool(part.is_valid),
        "solid_count": len(part.solids()),
        "volume_cm3": round(volume_cm3, 2),
        "estimated_mass_g": {
            "solid_petg_100pct": round(solid_petg_g, 1),
            "printed_petg_typical": round(solid_petg_g * 0.80, 1),
        },
        "bbox_mm": {
            "min": [round(bbox.min.X, 3), round(bbox.min.Y, 3), round(bbox.min.Z, 3)],
            "max": [round(bbox.max.X, 3), round(bbox.max.Y, 3), round(bbox.max.Z, 3)],
            "size": [round(bbox.size.X, 3), round(bbox.size.Y, 3), round(bbox.size.Z, 3)],
        },
        "files": {
            "step": step_path.name,
            "stl": stl_path.name,
            "3mf": threemf_path.name,
        },
    }


def write_manifest(
    out_dir: Path,
    parts_summary: list[dict[str, Any]],
    metadata: dict[str, Any] | None = None,
) -> Path:
    """Write ``manifest.json`` describing all exported parts and parameters."""
    manifest_path = out_dir / "manifest.json"
    payload = {
        "parts": parts_summary,
        "metadata": metadata or {},
    }
    manifest_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return manifest_path
