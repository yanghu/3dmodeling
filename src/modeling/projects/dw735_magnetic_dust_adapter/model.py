"""Build123D CAD model builder for the DeWalt DW735 45-degree magnetic dust adapter.

All parts are output in **print-ready orientation**:
- Magnetic interface Datum A sits flat on ``Z = 0`` (outward normal ``-Z``).
- The elbow duct rises along ``+Z`` and bends 45 degrees toward ``+X``.
- Test coupons also sit flat on ``Z = 0``.
"""

from __future__ import annotations

from dataclasses import asdict
import math

from build123d import (
    Align,
    Axis,
    Circle,
    Cone,
    Cylinder,
    Face,
    Line,
    Location,
    Part,
    Plane,
    ThreePointArc,
    Wire,
    loft,
    revolve,
)

from modeling.common.dewalt_dw735 import (
    DW735CollarParams,
    build_dw735_test_ring,
    cut_dw735_collar_features,
)
from modeling.common.magnetic_interface import (
    MagneticInterfaceParams,
    build_magnetic_flange_blank,
    build_magnetic_test_coupon,
    cut_magnetic_interface_features,
)
from modeling.projects.dw735_magnetic_dust_adapter.params import DW735MagneticAdapterParams


def compute_collar_frame(params: DW735MagneticAdapterParams) -> Plane:
    """Return the canonical DW735 collar Plane in print-ready world coordinates.

    Origin is at the open planer-mating rim center ``P_rim``.
    ``z_dir`` points from the rim INTO the adapter (matching canonical collar ``+Z``).
    ``x_dir`` points toward the magnetic flange side of the bend (``+x_c = RIGHT``),
    and ``y_dir = z_dir x x_dir = (0, -1, 0)`` guarantees ``det = +1`` (no mirror).
    """
    assert params.collar is not None
    phi = math.radians(params.bend_angle_deg)
    z_arc0 = params.interface.flange_thickness + params.flange_taper_length

    c_end_x = params.bend_radius * (1.0 - math.cos(phi))
    c_end_z = z_arc0 + params.bend_radius * math.sin(phi)

    tx = math.sin(phi)
    tz = math.cos(phi)

    rim_x = c_end_x + params.collar.collar_length * tx
    rim_z = c_end_z + params.collar.collar_length * tz

    return Plane(
        origin=(rim_x, 0.0, rim_z),
        x_dir=(math.cos(phi), 0.0, -math.sin(phi)),
        z_dir=(-tx, 0.0, -tz),
    )


def _elbow_loft(
    z_arc0: float,
    bend_radius: float,
    bend_angle_deg: float,
    r_start: float,
    r_end: float,
    steps: int = 9,
    start_stub: float = 0.0,
    end_stub: float = 0.0,
) -> Part:
    """Loft a smooth circular duct along the XZ bend arc."""
    frames = []
    if start_stub > 0:
        p_pre = Plane(
            origin=(0.0, 0.0, z_arc0 - start_stub),
            x_dir=(1.0, 0.0, 0.0),
            z_dir=(0.0, 0.0, 1.0),
        )
        frames.append(p_pre * Circle(r_start))

    for i in range(steps):
        t = i / (steps - 1)
        phi = math.radians(bend_angle_deg * t)
        cx = bend_radius * (1.0 - math.cos(phi))
        cz = z_arc0 + bend_radius * math.sin(phi)
        p = Plane(
            origin=(cx, 0.0, cz),
            x_dir=(math.cos(phi), 0.0, -math.sin(phi)),
            z_dir=(math.sin(phi), 0.0, math.cos(phi)),
        )
        r = r_start + (r_end - r_start) * t
        frames.append(p * Circle(r))

    if end_stub > 0:
        phi = math.radians(bend_angle_deg)
        cx = bend_radius * (1.0 - math.cos(phi)) + end_stub * math.sin(phi)
        cz = z_arc0 + bend_radius * math.sin(phi) + end_stub * math.cos(phi)
        p_post = Plane(
            origin=(cx, 0.0, cz),
            x_dir=(math.cos(phi), 0.0, -math.sin(phi)),
            z_dir=(math.sin(phi), 0.0, math.cos(phi)),
        )
        frames.append(p_post * Circle(r_end))

    return Part(loft(frames).wrapped)


def _build_revolved_root_fillet(
    z0: float,
    r_bottom: float,
    r_top: float,
    taper_height: float,
    fillet_radius: float,
) -> Part:
    """Build an exact tangent concave fillet ring at the flange-to-cone junction."""
    alpha = math.atan2(r_bottom - r_top, taper_height)
    r_c = r_bottom + fillet_radius * (1.0 - math.sin(alpha)) / math.cos(alpha)
    z_c = z0 + fillet_radius

    p_flange = (r_c, z0)
    p_cone = (
        r_c - fillet_radius * math.cos(alpha),
        z_c - fillet_radius * math.sin(alpha),
    )
    theta_mid = 0.5 * (math.pi / 2.0 + alpha)
    p_mid = (
        r_c - fillet_radius * math.cos(theta_mid),
        z_c - fillet_radius * math.sin(theta_mid),
    )
    r_in = r_bottom - 1.0
    z_in = z0 - 0.5

    edges = [
        Line((r_in, z_in), (r_c, z_in)),
        Line((r_c, z_in), p_flange),
        ThreePointArc(p_flange, p_mid, p_cone),
        Line(p_cone, (r_in, p_cone[1])),
        Line((r_in, p_cone[1]), (r_in, z_in)),
    ]
    face = Face(Wire(edges))
    return Part(revolve(Plane.XZ * face, axis=Axis.Z, revolution_arc=360.0).wrapped)


def build_dw735_magnetic_adapter(params: DW735MagneticAdapterParams) -> Part:
    """Build the full 45-degree DW735-to-magnetic-interface elbow adapter."""
    assert params.collar is not None
    iface = params.interface
    collar = params.collar

    flange_loc = Location((0.0, 0.0, 0.0), (180.0, 0.0, 0.0))
    collar_plane = compute_collar_frame(params)
    collar_loc = collar_plane.location

    z_flange_top = iface.flange_thickness
    z_arc0 = z_flange_top + params.flange_taper_length

    r_bore_flange = iface.bore_diameter / 2.0
    r_in_mid = params.elbow_start_id / 2.0
    r_in_collar = collar.inner_diameter / 2.0

    r_out_neck_root = r_bore_flange + params.neck_wall_start
    r_out_mid = r_in_mid + collar.wall_thickness
    r_out_collar = collar.outer_diameter / 2.0

    # --- 1. Outer solid shell (with internal overlaps so B-Rep unions are clean) ---
    flange_blank = flange_loc * build_magnetic_flange_blank(iface)

    # Embed a small 0.5 mm root overlap inside flange body so neck fuses cleanly
    neck_overlap = Location((0.0, 0.0, z_flange_top - 0.5)) * Cylinder(
        radius=r_out_neck_root,
        height=0.5,
        align=(Align.CENTER, Align.CENTER, Align.MIN),
    )
    taper_outer = Location((0.0, 0.0, z_flange_top)) * Cone(
        bottom_radius=r_out_neck_root,
        top_radius=r_out_mid,
        height=params.flange_taper_length,
        align=(Align.CENTER, Align.CENTER, Align.MIN),
    )

    elbow_outer = _elbow_loft(
        z_arc0=z_arc0,
        bend_radius=params.bend_radius,
        bend_angle_deg=params.bend_angle_deg,
        r_start=r_out_mid,
        r_end=r_out_collar,
        steps=9,
        start_stub=0.5,
    )

    collar_outer = collar_loc * Cylinder(
        radius=r_out_collar,
        height=collar.collar_length + 0.5,
        align=(Align.CENTER, Align.CENTER, Align.MIN),
    )

    outer_body = Part((flange_blank + neck_overlap + taper_outer).wrapped)

    if params.flange_root_fillet > 0:
        root_fillet = _build_revolved_root_fillet(
            z0=z_flange_top,
            r_bottom=r_out_neck_root,
            r_top=r_out_mid,
            taper_height=params.flange_taper_length,
            fillet_radius=params.flange_root_fillet,
        )
        outer_body = Part((outer_body + root_fillet).wrapped)

    outer_body = Part((outer_body + elbow_outer + collar_outer).wrapped)

    # --- 2. Continuous inner bore solid ---
    flange_bore = Location((0.0, 0.0, -1.5)) * Cylinder(
        radius=r_bore_flange,
        height=z_flange_top + 1.8,
        align=(Align.CENTER, Align.CENTER, Align.MIN),
    )
    taper_bore = Location((0.0, 0.0, z_flange_top)) * Cone(
        bottom_radius=r_bore_flange,
        top_radius=r_in_mid,
        height=params.flange_taper_length,
        align=(Align.CENTER, Align.CENTER, Align.MIN),
    )
    elbow_bore = _elbow_loft(
        z_arc0=z_arc0,
        bend_radius=params.bend_radius,
        bend_angle_deg=params.bend_angle_deg,
        r_start=r_in_mid,
        r_end=r_in_collar,
        steps=9,
        start_stub=0.3,
        end_stub=0.3,
    )
    collar_bore = collar_loc * (
        Location((0.0, 0.0, -2.0))
        * Cylinder(
            radius=r_in_collar,
            height=collar.collar_length + 2.5,
            align=(Align.CENTER, Align.CENTER, Align.MIN),
        )
    )

    full_bore = flange_bore + taper_bore + elbow_bore + collar_bore
    hollow_body = Part((outer_body - full_bore).wrapped)

    # --- 3. Magnetic interface pockets + seal groove on Datum A (Z = 0) ---
    with_mag = cut_magnetic_interface_features(hollow_body, iface, location=flange_loc)

    # --- 4. DW735 bayonet J-slots, spring holes, and rim chamfers ---
    final_part = cut_dw735_collar_features(
        with_mag, collar, location=collar_loc, include_rim_chamfers=True
    )
    return Part(final_part.wrapped)


def build_all() -> dict[str, Part]:
    """Build all printable parts and fit-test coupons for this project."""
    right_params = DW735MagneticAdapterParams(elbow_hand="right")
    left_params = DW735MagneticAdapterParams(elbow_hand="left")

    return {
        "dw735_magnetic_adapter_45deg_right": build_dw735_magnetic_adapter(right_params),
        "dw735_magnetic_adapter_45deg_left": build_dw735_magnetic_adapter(left_params),
        "dw735_bayonet_test_ring": build_dw735_test_ring(DW735CollarParams()),
        "magnetic_pocket_test_coupon": build_magnetic_test_coupon(
            MagneticInterfaceParams()
        ),
    }


def get_metadata() -> dict[str, object]:
    """Return serializable design parameters for manifest.json."""
    return {
        "project": "dw735_magnetic_dust_adapter",
        "variants": {
            "dw735_magnetic_adapter_45deg_right": asdict(
                DW735MagneticAdapterParams(elbow_hand="right")
            ),
            "dw735_magnetic_adapter_45deg_left": asdict(
                DW735MagneticAdapterParams(elbow_hand="left")
            ),
            "dw735_bayonet_test_ring": asdict(DW735CollarParams()),
            "magnetic_pocket_test_coupon": asdict(MagneticInterfaceParams()),
        },
    }
