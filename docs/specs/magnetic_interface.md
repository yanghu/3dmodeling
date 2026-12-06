# Magnetic Host Interface Specification

Status: **measured baseline from the working Fusion model**  
Units: **millimetres**

## 1. Coordinate system and datums

Use the center of the circular flow path as `X = 0, Y = 0`.

- Datum A: flat mating face, defined as `Z = 0` in this specification.
- Positive Z: outward from the adapter toward the mating accessory.
- The source Fusion model places Datum A at model `Z = 70 mm`.
- Clocking datum: the magnet center at `(X, Y) = (+61, 0)`.

All depths below are measured inward from Datum A, in the negative-Z
direction.

## 2. Compatibility-critical geometry

### 2.1 Magnet pattern

There are six equally spaced blind magnet pockets.

| Property | Measured value |
| --- | ---: |
| Quantity | 6 |
| Angular spacing | 60 degrees |
| Pocket center radius | 61.00 |
| Pitch-circle diameter (PCD) | 122.00 |
| Straight pocket diameter | 12.10 |
| Straight pocket radius | 6.05 |
| Total depth from Datum A | 3.20 |
| Straight cylindrical depth | 2.70 |
| Entry diameter at Datum A | 13.10 |
| Entry treatment | 0.50 radial x 0.50 axial chamfer |
| Intended magnet nominal size | 12 x 3 |

Pocket centers, using the coordinate system above:

| Clock angle | X | Y |
| ---: | ---: | ---: |
| 0 deg | +61.0000 | 0.0000 |
| 60 deg | +30.5000 | +52.8275 |
| 120 deg | -30.5000 | +52.8275 |
| 180 deg | -61.0000 | 0.0000 |
| 240 deg | -30.5000 | -52.8275 |
| 300 deg | +30.5000 | -52.8275 |

The measured cavity provides approximately `0.10 mm` diametral clearance and
`0.20 mm` axial clearance around a nominal 12 x 3 mm magnet. Treat those as
the proven geometry of the current printed part, not as a universal printer
tolerance.

### 2.2 Annular seal groove

The seal groove is concentric with the interface and lies inside the magnet
pattern.

| Property | Measured value |
| --- | ---: |
| Groove-bottom inner diameter | 96.90 |
| Groove-bottom outer diameter | 105.20 |
| Groove-bottom radial width | 4.15 |
| Groove centerline diameter | 101.05 |
| Total groove depth | 1.90 |
| Straight wall depth below entry chamfer | 1.40 |
| Opening inner diameter at Datum A | 95.90 |
| Opening outer diameter at Datum A | 106.20 |
| Opening radial width | 5.15 |
| Entry treatment | 0.50 radial x 0.50 axial chamfer on both edges |

The source model's groove floor is at Fusion `Z = 68.10 mm`; Datum A is at
Fusion `Z = 70.00 mm`.

This geometry can accept a separate compliant seal, including a TPU-printed
ring, but the final seal cross-section and compression target are not yet a
frozen standard. Validate them with a short test coupon before producing a
large mating part.

### 2.3 Mating face

- Keep Datum A flat around the magnet pockets and seal groove.
- A mating accessory must not intrude into the annular groove unless that
  intrusion is the deliberately designed seal.
- Preserve a continuous opposing sealing surface over the groove centerline.
- Keep the interface center and the six-pocket clocking pattern concentric.
- The six-lobed outer flange silhouette is **not** currently part of the
  compatibility standard; it may change on later host variants.

## 3. Current application-side geometry (reference only)

These dimensions describe the working hose version but are not required for
other compatible adapters.

| Property | Current model |
| --- | ---: |
| Overall bounding size | 138 x 125 x 60 |
| Lower tube outside diameter | 61.0 |
| Lower tube inside diameter | 55.0 |
| Straight lower-tube length | 30.0 |
| Circular opening at taper transition | 90.0 diameter |
| Flange/base thickness region | about 10.0 |
| Hose-retention beads | 2 revolved annular beads |

The rear/application side may become a different hose diameter, pipe thread,
duct transition, cap, instrument mount, or another connection while retaining
the interface geometry in Section 2.

## 4. Rules for new mating designs

1. Copy or derive the interface from one controlled master sketch/component;
   do not redraw the six locations independently.
2. Parameterize at least `magnet_pcd`, `magnet_pocket_diameter`,
   `magnet_pocket_depth`, `seal_id`, `seal_od`, and `seal_depth`.
3. Preserve the 0-degree clocking reference so asymmetric future features can
   be compared unambiguously.
4. Define and document magnet polarity before gluing magnets into either half.
   Geometry alone does not encode polarity. A proposed convention is recorded
   below but remains undecided.
5. Print a small magnet-pocket and seal-groove coupon when changing printer,
   material, nozzle, layer height, or slicer compensation.
6. Confirm that the installed magnets sit below or flush with Datum A and do
   not carry the sealing load.
7. Avoid exporting manufacturing meshes into this folder unless a specific
   release is intentionally being recorded.

## 5. Open decisions

- Magnet polarity convention: alternating around the circle versus all six
  presenting the same pole on one host side.
- Whether mating accessories use six magnets, ferromagnetic inserts, or a
  mixture of both.
- Final TPU material, hardness, layer orientation, and seal cross-section.
- Target gasket compression and permissible mating-face gap.
- Whether the six-lobed flange outline will become a standardized clearance
  envelope or remain variant-specific.
- Naming/versioning scheme for the reusable Fusion interface component.

## 6. Inspection notes

The dimensions in this document were read from BRep faces and edges in the
active Fusion model, not inferred from the filename. In particular:

- the six circular features are blind magnet pockets, not through-holes;
- their cylindrical walls run from 0.50 mm to 3.20 mm below Datum A;
- the seal-groove cylindrical walls run from 0.50 mm to 1.90 mm below Datum A;
- all six magnet-pocket centers lie on a measured 61.00 mm radius.

