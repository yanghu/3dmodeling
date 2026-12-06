"""Command-line interface for discovering, building, previewing, and scaffolding CAD projects."""

from __future__ import annotations

import argparse
import importlib
from pathlib import Path
import pkgutil
import re
import sys
from typing import Any

from modeling.export import export_part_artifacts, write_manifest
from modeling.preview import render_preview_sheet
import modeling.projects as projects_pkg


def discover_projects() -> list[str]:
    """Return sorted names of registered CAD projects under ``modeling.projects``."""
    names: list[str] = []
    for mod_info in pkgutil.iter_modules(projects_pkg.__path__):
        if mod_info.ispkg and not mod_info.name.startswith("_"):
            names.append(mod_info.name)
    return sorted(names)


def load_project_module(project_name: str) -> Any:
    """Import ``modeling.projects.<project_name>.model``."""
    module_path = f"modeling.projects.{project_name}.model"
    try:
        return importlib.import_module(module_path)
    except ModuleNotFoundError as exc:
        available = ", ".join(discover_projects()) or "<none>"
        raise SystemExit(
            f"Unknown project {project_name!r} (available: {available})"
        ) from exc


def cmd_list(_args: argparse.Namespace) -> int:
    projects = discover_projects()
    if not projects:
        print("No projects registered under src/modeling/projects/")
        return 0
    for name in projects:
        mod = load_project_module(name)
        doc = (mod.__doc__ or "").strip().splitlines()[0] if mod.__doc__ else ""
        print(f"{name}" + (f" — {doc}" if doc else ""))
    return 0


def cmd_build(args: argparse.Namespace) -> int:
    mod = load_project_module(args.project)
    out_dir = Path(args.out) / args.project
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"Building project '{args.project}' -> {out_dir}")
    parts = mod.build_all()
    summaries: list[dict[str, Any]] = []

    for part_name, part in parts.items():
        if not part.is_valid or len(part.solids()) != 1:
            raise RuntimeError(
                f"Part {part_name!r} failed validation: "
                f"is_valid={part.is_valid}, solids={len(part.solids())}"
            )
        summary = export_part_artifacts(part, part_name, out_dir)
        if not args.no_preview:
            preview_path = out_dir / f"{part_name}_preview.png"
            render_preview_sheet(part, part_name, preview_path)
            summary["files"]["preview_png"] = preview_path.name
        summaries.append(summary)
        size = summary["bbox_mm"]["size"]
        print(
            f"  [OK] {part_name}: {size[0]:.1f} x {size[1]:.1f} x {size[2]:.1f} mm, "
            f"{summary['volume_cm3']:.1f} cm^3"
        )

    metadata = mod.get_metadata() if hasattr(mod, "get_metadata") else {}
    manifest_path = write_manifest(out_dir, summaries, metadata=metadata)
    print(f"Wrote manifest: {manifest_path}")
    return 0


def cmd_render(args: argparse.Namespace) -> int:
    mod = load_project_module(args.project)
    out_dir = Path(args.out) / args.project
    out_dir.mkdir(parents=True, exist_ok=True)

    parts = mod.build_all()
    for part_name, part in parts.items():
        preview_path = out_dir / f"{part_name}_preview.png"
        render_preview_sheet(part, part_name, preview_path)
        print(f"  [OK] {preview_path}")
    return 0


def cmd_new(args: argparse.Namespace) -> int:
    name = args.project_name
    if not re.fullmatch(r"[a-z][a-z0-9_]*", name):
        raise SystemExit(
            f"Invalid project name {name!r}: use lowercase snake_case starting with a letter."
        )

    projects_root = Path(projects_pkg.__file__).resolve().parent
    project_dir = projects_root / name
    if project_dir.exists():
        raise SystemExit(f"Project directory already exists: {project_dir}")

    project_dir.mkdir(parents=True)
    (project_dir / "__init__.py").write_text(
        f'"""{name} parametric CAD project."""\n', encoding="utf-8"
    )
    (project_dir / "params.py").write_text(
        f'''"""Parametric configuration for {name}."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ProjectParams:
    """Edit dimensions (mm) for {name}."""

    outer_diameter: float = 50.0
    height: float = 20.0
''',
        encoding="utf-8",
    )
    (project_dir / "model.py").write_text(
        f'''"""Build123D model builder for {name}."""

from __future__ import annotations

from dataclasses import asdict

from build123d import Align, Cylinder, Part

from modeling.projects.{name}.params import ProjectParams


def build_part(params: ProjectParams) -> Part:
    """Build primary part on Z = 0."""
    cyl = Cylinder(
        radius=params.outer_diameter / 2.0,
        height=params.height,
        align=(Align.CENTER, Align.CENTER, Align.MIN),
    )
    return Part(cyl.wrapped)


def build_all() -> dict[str, Part]:
    """Return mapping of artifact basename -> Part."""
    return {{"{name}": build_part(ProjectParams())}}


def get_metadata() -> dict[str, object]:
    """Return serializable metadata for manifest.json."""
    return {{"project": "{name}", "params": asdict(ProjectParams())}}
''',
        encoding="utf-8",
    )
    (project_dir / "README.md").write_text(
        f"# {name}\n\nBuild artifacts with:\n\n```bash\nuv run modeling build {name}\n```\n",
        encoding="utf-8",
    )
    print(f"Created new project scaffold: {project_dir}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="modeling",
        description="Parametric Build123D 3D modeling workspace CLI",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("list", help="List available CAD projects")
    p_list.set_defaults(func=cmd_list)

    p_build = sub.add_parser("build", help="Build STEP/STL/3MF and previews for a project")
    p_build.add_argument("project", help="Project name under src/modeling/projects/")
    p_build.add_argument("--out", default="dist", help="Output base directory (default: dist)")
    p_build.add_argument(
        "--no-preview", action="store_true", help="Skip rendering PNG preview sheets"
    )
    p_build.set_defaults(func=cmd_build)

    p_render = sub.add_parser("render", help="Render 2x2 PNG previews for a project")
    p_render.add_argument("project", help="Project name under src/modeling/projects/")
    p_render.add_argument("--out", default="dist", help="Output base directory (default: dist)")
    p_render.set_defaults(func=cmd_render)

    p_new = sub.add_parser("new", help="Scaffold a new parametric CAD project")
    p_new.add_argument("project_name", help="New project name (lowercase snake_case)")
    p_new.set_defaults(func=cmd_new)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
