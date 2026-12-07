# DeWalt DW735 45° Magnetic Dust Adapter

Parametric 45° elbow dust-collection adapter connecting the **DeWalt DW735 / DW735X** thickness planer directly to the standardized **6-magnet 100 mm magnetic dust host interface** (`docs/specs/magnetic_interface.md`), using **single-magnet pocket depth (3.20 mm)** for 12×3 mm round neodymium magnets.

## Included Build Targets & Downloads

All generated `.3mf`, `.stl`, `.step`, and preview images are committed in [`dist/dw735_magnetic_dust_adapter/`](../../../../dist/dw735_magnetic_dust_adapter/) (regenerate anytime via `uv run modeling build dw735_magnetic_dust_adapter`):

| Part | Description | Downloads |
| --- | --- | --- |
| **`dw735_magnetic_adapter_45deg_right`** | 4 clock angles `(135°, 180°, 225°, 270°)` biasing hose toward **Right / Up-Right / Up / Up-Left** | [3MF](../../../../dist/dw735_magnetic_dust_adapter/dw735_magnetic_adapter_45deg_right.3mf) · [STL](../../../../dist/dw735_magnetic_dust_adapter/dw735_magnetic_adapter_45deg_right.stl) · [STEP](../../../../dist/dw735_magnetic_dust_adapter/dw735_magnetic_adapter_45deg_right.step) |
| **`dw735_magnetic_adapter_45deg_left`** | 4 clock angles `(90°, 135°, 180°, 225°)` biasing hose toward **Up-Right / Up / Up-Left / Left** | [3MF](../../../../dist/dw735_magnetic_dust_adapter/dw735_magnetic_adapter_45deg_left.3mf) · [STL](../../../../dist/dw735_magnetic_dust_adapter/dw735_magnetic_adapter_45deg_left.stl) · [STEP](../../../../dist/dw735_magnetic_dust_adapter/dw735_magnetic_adapter_45deg_left.step) |
| **`dw735_bayonet_test_ring`** | ~15-min collar fit-test ring (1 J-slot + 1 spring hole + 84 mm grip lip) | [3MF](../../../../dist/dw735_magnetic_dust_adapter/dw735_bayonet_test_ring.3mf) · [STL](../../../../dist/dw735_magnetic_dust_adapter/dw735_bayonet_test_ring.stl) · [STEP](../../../../dist/dw735_magnetic_dust_adapter/dw735_bayonet_test_ring.step) |
| **`magnetic_pocket_test_coupon`** | ~15-min 2-pocket (`12×3 mm` single depth) + seal-groove fit-test coupon | [3MF](../../../../dist/dw735_magnetic_dust_adapter/magnetic_pocket_test_coupon.3mf) · [STL](../../../../dist/dw735_magnetic_dust_adapter/magnetic_pocket_test_coupon.stl) · [STEP](../../../../dist/dw735_magnetic_dust_adapter/magnetic_pocket_test_coupon.step) |

### Preview Sheets

![Right 45-degree Adapter](../../../../dist/dw735_magnetic_dust_adapter/dw735_magnetic_adapter_45deg_right_preview.png)
![Left 45-degree Adapter](../../../../dist/dw735_magnetic_dust_adapter/dw735_magnetic_adapter_45deg_left_preview.png)
![DW735 Bayonet Test Ring](../../../../dist/dw735_magnetic_dust_adapter/dw735_bayonet_test_ring_preview.png)
![Magnetic Pocket Test Coupon](../../../../dist/dw735_magnetic_dust_adapter/magnetic_pocket_test_coupon_preview.png)

## Key Dimensions

- **DW735 Bayonet Collar** (replaces OEM `5140011-48`, mounts directly onto `5140010-00` shroud stub):
  - Inner diameter: `71.20 mm` (nominal 71.0 mm stub + 0.20 mm FDM clearance)
  - Wall thickness: `3.80 mm` → **Outer diameter `78.80 mm`** (`< 80.2 mm` housing recess — prevents outer rubbing)
  - Collar engagement length: `18.00 mm`, with `0.50 mm` inner / `0.60 mm` outer lead-in chamfers
  - Ramped J-slots (`6.50 mm` wide, `14.5°` clockwise lock twist, `7.50 -> 9.00 mm` axial pull-in cam) + opposing `Ø6.75 mm` spring-pin detent holes at `Z = 7.875 mm`
- **45° Duct Transition**:
  - Centerline bend radius `80.0 mm`, `15.0 mm` vertical taper below bend (`Ø90.0 mm -> Ø78.0 mm -> Ø71.2 mm`)
  - Overhang angles kept `<= 47.1°` so the curved duct prints **without internal supports**
  - Clearance from magnetic flange back to DW735 rear housing plane: `>= 29 mm`
- **Magnetic Host Interface (`docs/specs/magnetic_interface.md`)**:
  - 6 blind magnet pockets on `Ø122.00 mm` PCD (`R = 61.00 mm`, `60°` spacing, Magnet #0 at `(+61, 0)`)
  - Straight pocket `Ø12.10 mm` (`0.50 × 0.50 mm` chamfer → `Ø13.10 mm` at Datum A)
  - **Single-magnet pocket depth: `3.20 mm`** (for one `12 × 3 mm` magnet + `0.20 mm` axial clearance)
  - Concentric annular seal groove: `Ø96.90 mm` ID × `Ø105.20 mm` OD × `1.90 mm` depth (`0.50 mm` edge chamfers)
  - Flange thickness: `7.00 mm` (leaves `3.80 mm` solid backing behind magnet pockets; broad `R62 mm` / `R20.5 mm` lobe shoulders give a wide build-plate footprint to resist ear warping)

## Recommended 3D Printing Settings

- **Material**: **PETG** (recommended) or **ABS/ASA** — resists planer motor warmth and chip impacts better than PLA.
- **Orientation**: Print as exported — **Datum A flat on the build plate (`Z = 0`)**.
- **Bed Adhesion & Anti-Warping (Important for Magnet Mating Flatness)**:
  - Add a **`5–8 mm` outer brim** (and optionally ear-tabs/mouse-ears if printing in ABS/ASA or in a drafty room).
  - Clean the build plate with dish soap / IPA, keep **part cooling fan OFF for the first 3–4 layers**, and allow the bed to cool before popping the part off so the 6 magnet lobes stay dead-flat against Datum A.
- **Supports (Required for Bayonet Hooks & Recommended for Magnet Pockets)**:
  - Enable **Tree / Organic supports** (`Touching buildplate` / build-plate-only, overhang threshold `45–50°`).
  - **Bayonet collar (`Z ≈ 84–118 mm`)**: Because the collar exits at 45°, the upper J-slot hook tips (`135°` on the right variant; `90°` & `135°` on the left variant) and horizontal sections (`180°`) overhang/cantilever and **require support**. Tree supports reach up around the outside cleanly without filling the interior airflow duct.
  - **Magnet pockets (`Z = 3.2 mm`)**: Supports inside the 6 shallow `Ø12.1 mm` blind pockets keep the pocket roofs flat so `12 × 3 mm` magnets sit flush without bridging sag.
  - **Curved 45° duct bore (`Z = 8–70 mm`)**: Max overhang is `47.1°` — keep supports **off** inside the duct interior (build-plate-only / support blockers inside the bore).
  - **`dw735_bayonet_test_ring`**: Prints flat on `Z = 0` with zero floating hook tips, though adding build-plate support under the upper J-slot arch (`Z ≈ 10.8–12.3 mm`) keeps the slot ceiling crisp.
- **Walls / Infill**: `0.20 mm` layer height, `4` perimeters (`~1.6–1.8 mm`), `20%` Gyroid infill (`100%` infill recommended for `dw735_bayonet_test_ring` or around collar if printing with thinner nozzles).

## Recommended Fit & Assembly Workflow

1. Print **`dw735_bayonet_test_ring`** and **`magnetic_pocket_test_coupon`** first (~15 min each).
2. Test-fit `dw735_bayonet_test_ring` onto your DW735 rear stub (press lock button, push straight on, twist clockwise until button clicks). If too tight/loose on your printer, adjust `inner_diameter` in `params.py` (e.g., `71.0–71.6 mm`).
3. Test-fit two `12 × 3 mm` magnets in `magnetic_pocket_test_coupon` and check mating alignment against your existing hose magnetic adapter. Adjust `magnet_pocket_diameter` if needed (`12.10–12.30 mm`).
4. **Check magnet polarity BEFORE gluing!** Record and enforce the same pole orientation across all 6 pockets (`INTERFACE_SPEC.md` Rule 4) so the adapter mates cleanly in every 60° clocked position and matches your hose end. Ensure installed magnets sit flush or slightly below Datum A.
5. Print `dw735_magnetic_adapter_45deg_right` (or `left` depending on your shop hose routing).
