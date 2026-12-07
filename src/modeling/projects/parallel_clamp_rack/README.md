# 4-Slot Parallel Clamp Wall Rack

Parametric, single-piece wall-mounted rack for **4 parallel bar clamps**, expanded and refined from the classic 3-clamp (`7" × 7" × 2.5"`) design while **preserving the exact `49.21 mm` clamp center-to-center spacing** and fitting cleanly on a single `256 × 256 mm` print bed (Bambu Lab P1S / X1C / A1).

## Included Build Targets & Downloads

All generated `.3mf`, `.stl`, `.step`, and preview sheets are committed in [`dist/parallel_clamp_rack/`](../../../../dist/parallel_clamp_rack/) (regenerate anytime via `uv run modeling build parallel_clamp_rack`):

| Part | Description | Downloads |
| --- | --- | --- |
| **`parallel_clamp_rack_4slot`** | Single-piece 4-clamp rack (`208.74 × 177.80 × 63.50 mm`), flush outer edges, 6 counterbored mounting holes | [3MF](../../../../dist/parallel_clamp_rack/parallel_clamp_rack_4slot.3mf) · [STL](../../../../dist/parallel_clamp_rack/parallel_clamp_rack_4slot.stl) · [STEP](../../../../dist/parallel_clamp_rack/parallel_clamp_rack_4slot.step) |

### Preview Sheet

![4-Slot Parallel Clamp Rack](../../../../dist/parallel_clamp_rack/parallel_clamp_rack_4slot_preview.png)

## Original 3-Clamp vs. Optimized 4-Clamp Comparison

| Feature | Original 3-Clamp STL | Optimized 4-Clamp (`parallel_clamp_rack_4slot`) |
| --- | --- | --- |
| Clamp capacity | 3 clamps | **4 clamps** |
| Footprint (`W × H × D`) | `177.8 × 177.8 × 63.5 mm` | **`208.74 × 177.80 × 63.50 mm`** (fits `256 × 256 mm` bed) |
| Slot width | `11.11 mm` (`7/16"`) | **`11.11 mm`** (preserved) |
| Middle rib width | `38.10 mm` (`1.50"`) | **`38.10 mm`** (preserved) |
| Center-to-center pitch | `49.21 mm` | **`49.21 mm`** (preserved) |
| Outer edges | Asymmetric + exposed dovetails | **Flush symmetric `25.00 mm` outer ribs**, `3 mm` corner fillets |
| Slot entry & root stress | Sharp 90° edges | **`2.50 mm` 45° entry chamfers** + **`3.00 mm` root fillets** |
| Wall mounting | 4 large `Ø6.35 / Ø12.7 mm` holes | **6 hybrid combo holes (`3 × 2`)** — `Ø13.50 × 5.00 mm` flat counterbore + `82°` countersink (`Ø4.80 → Ø8.60 mm`), center pair aligned on `X = 0` for single wall stud |

## Recommended 3D Printing & Mounting Settings

- **Orientation**: Print as exported — **backplate flat on the build plate (`Z = 0`)**.
- **Supports**: **None (`0` supports required)** — the `~47°` ramp slopes inward cleanly as Z rises, and the `82°` countersinks open upward.
- **Material**: **PETG** or **PLA+** (PETG recommended for slightly better creep resistance under heavy clamp loads).
- **Strength / Perimeters / Infill**:
  - `0.20 mm` layer height (`0.4 mm` or `0.6 mm` nozzle)
  - **5 wall loops** (`~2.0 mm` perimeters) so the slot walls and screw bosses are solid
  - **25% Gyroid or Cubic infill** (4 heavy parallel clamps easily exceed 15–20 kg total weight)
- **Wall & Cabinet Mounting (Supports Both `#8` Wafer-Head & `#8` Flat-Head Screws)**:
  - **Wafer-head / cabinet screws** (head `Ø10.5–12.5 mm`): Seat flat on the `Ø13.50 mm` counterbore shelf (`Z = 7.70 mm`), leaving `7.70 mm` solid plastic backing — `1"` (`25.4 mm`) short wafer-head screws penetrate `~17.7 mm` into a `3/4"` (`19 mm`) MDF cabinet wall without poking through the back.
  - **Flat-head screws (`82°`, `#8`)**: Seat cleanly in the recessed `82°` cone (`Ø4.80 → Ø8.60 mm`) with `~5.5 mm` cylindrical wall below, completely recessed behind the clamp heads.
  - The center column (`X = 0`) aligns directly with the center rib for driving long `#8 / #10` screws straight into a **wall stud**, supplemented by the outer 4 holes (`X = ±91.87 mm`, `5.75 mm` edge wall remaining on the `25 mm` outer ribs).
