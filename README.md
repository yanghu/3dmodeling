# 3D Modeling (Build123D)

Parametric, test-verified 3D-printable CAD repository powered by **Python 3.12**, **Build123D** (OpenCascade B-Rep kernel), and **`uv`**.

Every project lives as typed, version-controlled Python code that exports **`.step`**, **`.stl`**, **`.3mf`**, **`manifest.json`**, and **2×2 orthographic/cross-section PNG previews** into `dist/<project>/` so ready-to-print releases can be downloaded directly from GitHub.

## Quick Start

```bash
# 1. Install dependencies into .venv
uv sync

# 2. Run automated geometric verification tests
uv run pytest -v

# 3. List registered projects
uv run modeling list

# 4. Build STEP, STL, 3MF, previews, and manifest for a project
uv run modeling build dw735_magnetic_dust_adapter
```

Or via `Makefile`:

```bash
make setup
make test
make build PROJECT=dw735_magnetic_dust_adapter
```

## Repository Structure

```text
├── dist/                            # Ready-to-print STEP / STL / 3MF / PNG previews
├── docs/specs/
│   └── magnetic_interface.md        # Controlled magnetic interface specification
├── reference/
│   └── DWE7491RS_Magnetic_Dust_Adapter_-_Taper_Fit_v1.step
├── src/modeling/
│   ├── cli.py                       # `modeling` CLI (list / build / render / new)
│   ├── export.py                    # STEP, STL, 3MF & manifest.json exporter
│   ├── preview.py                   # Headless 2x2 shaded + Y=0 cross-section PNG renderer
│   ├── common/
│   │   ├── magnetic_interface.py    # Shared 6-magnet + seal groove flange (Single Source of Truth)
│   │   └── dewalt_dw735.py          # Shared DW735 Ø71 mm bayonet collar
│   └── projects/
│       └── dw735_magnetic_dust_adapter/
│           ├── params.py            # Dataclass dimensions
│           ├── model.py             # Right/left 45° elbows + fit-test coupons
│           └── README.md            # Print orientation & test-fit guide
└── tests/                           # Automated B-Rep geometry & tolerance tests
```

## Starting a New 3D Modeling Project

Scaffold a new project under `src/modeling/projects/` in one command:

```bash
uv run modeling new my_new_part
```

Reuse shared interfaces from `modeling.common` (such as `MagneticInterfaceParams`, `build_magnetic_flange_blank`, and `cut_magnetic_interface_features`) so all workshop dust adapters stay 100% compatible from one single source of truth.

## Registered Projects

- [`dw735_magnetic_dust_adapter`](src/modeling/projects/dw735_magnetic_dust_adapter/README.md) — 45° elbow magnetic dust port adapter for DeWalt DW735 / DW735X planers (single 12×3 mm magnet pockets, 4-position bayonet mount, plus quick fit-test coupons). Download built files directly from [`dist/dw735_magnetic_dust_adapter/`](dist/dw735_magnetic_dust_adapter/).
- [`parallel_clamp_rack`](src/modeling/projects/parallel_clamp_rack/README.md) — Single-piece 4-slot parallel clamp wall rack (`208.74 × 177.80 × 63.50 mm`) preserving the `49.21 mm` clamp spacing, with flush edges, entry chamfers, root fillets, and 6-hole stud-aligned mounting. Download built files directly from [`dist/parallel_clamp_rack/`](dist/parallel_clamp_rack/).
