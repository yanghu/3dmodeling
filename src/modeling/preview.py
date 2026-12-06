"""Headless 3D preview sheet renderer using Build123D tessellation + Matplotlib Agg."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

from build123d import Align, Box, Location, Part
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np


def _tessellate_mesh(part: Part, tolerance: float = 0.25) -> tuple[np.ndarray, np.ndarray]:
    """Return ``(vertices [N,3], triangles [M,3])`` from OpenCascade tessellation."""
    raw_verts, raw_tris = part.tessellate(tolerance=tolerance, angular_tolerance=0.15)
    verts = np.array([(v.X, v.Y, v.Z) for v in raw_verts], dtype=np.float64)
    tris = np.array(raw_tris, dtype=np.int32)
    return verts, tris


def _slice_y_half(part: Part) -> Part | None:
    """Slice ``part`` along ``Y = 0`` keeping ``Y >= 0`` for midplane cross-section."""
    bbox = part.bounding_box()
    if bbox.min.Y >= -0.1 or bbox.max.Y <= 0.1:
        return None
    pad = 20.0
    dx = (bbox.max.X - bbox.min.X) + 2.0 * pad
    dy = abs(bbox.min.Y) + pad
    dz = (bbox.max.Z - bbox.min.Z) + 2.0 * pad
    cutter = Location(
        ((bbox.min.X + bbox.max.X) / 2.0, -dy / 2.0, (bbox.min.Z + bbox.max.Z) / 2.0)
    ) * Box(dx, dy, dz, align=(Align.CENTER, Align.CENTER, Align.CENTER))
    try:
        sliced = part - cutter
        if sliced.is_valid and len(sliced.solids()) >= 1:
            return Part(sliced.wrapped)
    except Exception:
        return None
    return None


def _render_view(
    ax: plt.Axes,
    verts: np.ndarray,
    tris: np.ndarray,
    elev: float,
    azim: float,
    title: str,
    base_rgb: tuple[float, float, float] = (0.28, 0.56, 0.78),
    ortho: bool = True,
) -> None:
    """Render shaded triangle mesh onto a 3D Matplotlib axis."""
    tri_pts = verts[tris]  # (M, 3, 3)
    v0 = tri_pts[:, 0, :]
    v1 = tri_pts[:, 1, :]
    v2 = tri_pts[:, 2, :]
    normals = np.cross(v1 - v0, v2 - v0)
    norms = np.linalg.norm(normals, axis=1, keepdims=True)
    norms = np.where(norms < 1e-12, 1.0, norms)
    normals = normals / norms

    # Camera direction for key light slightly offset above/left of view axis
    el_r = np.radians(elev + 22.0)
    az_r = np.radians(azim - 28.0)
    key_light = np.array(
        [
            np.cos(el_r) * np.cos(az_r),
            np.cos(el_r) * np.sin(az_r),
            np.sin(el_r),
        ]
    )
    fill_light = np.array([-0.4, 0.5, 0.75])
    fill_light = fill_light / np.linalg.norm(fill_light)

    ndotl1 = np.clip(normals @ key_light, 0.0, 1.0)
    ndotl2 = np.clip(normals @ fill_light, 0.0, 1.0)
    intensity = np.clip(0.28 + 0.56 * ndotl1 + 0.18 * ndotl2, 0.18, 1.0)

    facecolors = np.empty((len(tris), 4), dtype=np.float64)
    facecolors[:, 0] = np.clip(base_rgb[0] * intensity, 0.0, 1.0)
    facecolors[:, 1] = np.clip(base_rgb[1] * intensity, 0.0, 1.0)
    facecolors[:, 2] = np.clip(base_rgb[2] * intensity, 0.0, 1.0)
    facecolors[:, 3] = 1.0

    collection = Poly3DCollection(
        tri_pts,
        facecolors=facecolors,
        edgecolors="none",
        linewidths=0.0,
        antialiased=False,
        zsort="average",
    )
    ax.add_collection3d(collection)

    mins = verts.min(axis=0)
    maxs = verts.max(axis=0)
    spans = np.maximum(maxs - mins, 1.0)
    pad = spans.max() * 0.06
    ax.set_xlim(mins[0] - pad, maxs[0] + pad)
    ax.set_ylim(mins[1] - pad, maxs[1] + pad)
    ax.set_zlim(mins[2] - pad, maxs[2] + pad)
    ax.set_box_aspect(spans + 2.0 * pad)

    if ortho:
        ax.set_proj_type("ortho")
    ax.view_init(elev=elev, azim=azim)
    ax.set_title(title, fontsize=11, fontweight="bold", pad=8)
    ax.set_xlabel("X (mm)", fontsize=8)
    ax.set_ylabel("Y (mm)", fontsize=8)
    ax.set_zlabel("Z (mm)", fontsize=8)
    ax.tick_params(labelsize=7)
    ax.grid(True, alpha=0.25)


def render_preview_sheet(part: Part, name: str, out_path: Path) -> Path:
    """Render a 2x2 engineering inspection PNG sheet for ``part``."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    verts, tris = _tessellate_mesh(part, tolerance=0.25)

    fig = plt.figure(figsize=(16, 12), dpi=100)
    bbox = part.bounding_box()
    vol_cm3 = part.volume / 1000.0
    fig.suptitle(
        f"{name}   |   Size: {bbox.size.X:.1f} × {bbox.size.Y:.1f} × {bbox.size.Z:.1f} mm   "
        f"|   Volume: {vol_cm3:.1f} cm³",
        fontsize=14,
        fontweight="bold",
        y=0.98,
    )

    ax1 = fig.add_subplot(2, 2, 1, projection="3d")
    _render_view(
        ax1,
        verts,
        tris,
        elev=25.0,
        azim=-50.0,
        title="Isometric View",
        base_rgb=(0.30, 0.58, 0.82),
        ortho=False,
    )

    ax2 = fig.add_subplot(2, 2, 2, projection="3d")
    _render_view(
        ax2,
        verts,
        tris,
        elev=-90.0,
        azim=-90.0,
        title="Bottom / Datum A View (Z = 0 Face)",
        base_rgb=(0.30, 0.65, 0.62),
        ortho=True,
    )

    ax3 = fig.add_subplot(2, 2, 3, projection="3d")
    _render_view(
        ax3,
        verts,
        tris,
        elev=0.0,
        azim=-90.0,
        title="Side Profile (XZ Plane)",
        base_rgb=(0.38, 0.58, 0.78),
        ortho=True,
    )

    ax4 = fig.add_subplot(2, 2, 4, projection="3d")
    sliced = _slice_y_half(part)
    if sliced is not None:
        s_verts, s_tris = _tessellate_mesh(sliced, tolerance=0.25)
        _render_view(
            ax4,
            s_verts,
            s_tris,
            elev=0.0,
            azim=-90.0,
            title="Midplane Cross-Section (Y >= 0 Cut at Y = 0)",
            base_rgb=(0.82, 0.52, 0.30),
            ortho=True,
        )
    else:
        _render_view(
            ax4,
            verts,
            tris,
            elev=90.0,
            azim=-90.0,
            title="Top View (+Z)",
            base_rgb=(0.82, 0.52, 0.30),
            ortho=True,
        )

    fig.tight_layout(rect=[0.0, 0.0, 1.0, 0.95])
    fig.savefig(out_path, dpi=100)
    plt.close(fig)
    return out_path
