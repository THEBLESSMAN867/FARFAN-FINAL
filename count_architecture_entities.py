#!/usr/bin/env python3
"""
Repository Architecture Counter

Counts and reports the number of:
- systems: top-level code systems (top-level directories that contain substantial Python code or packages)
- subsystems: immediate subpackages within each system (directories with __init__.py or multiple .py files)
- modules: Python modules (.py files, excluding tests and vendor dirs)
- processes: runnable entry points (Python files with if __name__ == "__main__":) and shell scripts (.sh)
- fluxes (flows): files that appear to define workflows/pipelines/orchestration (by keyword heuristics)

Outputs:
- architecture_count_report.json
- architecture_count_report.md

Heuristics are conservative and configurable. The goal is to provide a reproducible snapshot with clear rationale.
"""

from __future__ import annotations

import os
import re
import json
from pathlib import Path
from typing import Dict, List, Set, Tuple

ROOT = Path(__file__).parent

EXCLUDE_DIRS = {
    ".git", "__pycache__", ".idea", "venv", "env", "node_modules", "build", "dist", 
    ".pytest_cache", ".mypy_cache", ".ruff_cache", ".tox", ".eggs", "eggs",
}

TEST_DIR_HINTS = {
    "test", "tests", "tests_consolidated"
}

# Keywords that suggest a file defines or implements execution flows/workflows/pipelines
FLOW_KEYWORDS = [
    r"\bflow\b", r"workflow", r"pipeline", r"orchestr", r"choreograph", r"saga\b", r"\bdag\b", r"flux"
]
FLOW_REGEX = re.compile("|".join(FLOW_KEYWORDS), re.IGNORECASE)

MAIN_GUARD_REGEX = re.compile(r"if __name__\s*==\s*['\"]__main__['\"]\s*:")

PY_SUFFIX = ".py"


def is_excluded(path: Path) -> bool:
    parts = set(path.parts)
    return any(d in parts for d in EXCLUDE_DIRS)


def is_test_path(path: Path) -> bool:
    parts = {p.lower() for p in path.parts}
    if any(h in parts for h in TEST_DIR_HINTS):
        return True
    name = path.name.lower()
    return name.startswith("test_") or name.endswith("_test.py")


def list_py_files(root: Path) -> List[Path]:
    files: List[Path] = []
    for p in root.rglob("*.py"):
        if not p.is_file():
            continue
        if is_excluded(p):
            continue
        files.append(p)
    return files


def read_text_safe(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return ""


def detect_systems(root: Path) -> List[Path]:
    """Top-level systems: immediate subdirectories under root that look like code systems.
    Criteria: contains at least one .py file in subtree (excluding tests/vendor), and either
      - has an __init__.py somewhere (package), or
      - has >= 5 .py files, or
      - has a README*.md inside itself
    """
    systems: List[Path] = []
    for child in root.iterdir():
        if not child.is_dir():
            continue
        if child.name in EXCLUDE_DIRS:
            continue
        # Quick scan
        py_count = 0
        has_init = False
        has_readme = False
        for p in child.rglob("*"):
            if is_excluded(p):
                continue
            if p.is_file() and p.suffix == PY_SUFFIX:
                if not is_test_path(p):
                    py_count += 1
                if p.name == "__init__.py":
                    has_init = True
            if p.is_file() and p.name.lower().startswith("readme") and p.suffix.lower() in {".md", ".markdown"}:
                has_readme = True
            # early stop if conditions met
            if has_init and py_count >= 1:
                break
        if has_init or py_count >= 5 or has_readme:
            # Exclude some clearly non-system top-level dirs by heuristic (e.g., docs, data, public)
            if child.name.lower() in {"docs", "data", "public", "examples", "examples_consolidated", "scripts", "scripts_consolidated"}:
                # still consider system if clearly a code package (__init__.py at child level)
                if (child / "__init__.py").exists():
                    systems.append(child)
                continue
            systems.append(child)
    return systems


def detect_subsystems(system_dir: Path) -> List[Path]:
    """Immediate subdirectories in a system that appear to be code packages/subsystems."""
    subs: List[Path] = []
    for child in system_dir.iterdir():
        if not child.is_dir():
            continue
        if is_excluded(child):
            continue
        py_files = [p for p in child.glob("*.py") if p.is_file()]
        has_init = (child / "__init__.py").exists()
        deep_py = list(child.rglob("*.py"))
        if has_init or len(py_files) >= 2 or len(deep_py) >= 3:
            subs.append(child)
    return subs


def detect_processes(py_files: List[Path]) -> Tuple[List[Path], List[Path]]:
    """Return (python_entrypoints, shell_scripts)"""
    py_entry: List[Path] = []
    for p in py_files:
        if is_test_path(p):
            continue
        content = read_text_safe(p)
        if MAIN_GUARD_REGEX.search(content):
            py_entry.append(p)
    sh_scripts: List[Path] = []
    for p in ROOT.rglob("*.sh"):
        if p.is_file() and not is_excluded(p):
            sh_scripts.append(p)
    return py_entry, sh_scripts


def detect_flows(py_files: List[Path]) -> List[Path]:
    flow_files: List[Path] = []
    for p in py_files:
        if is_test_path(p):
            continue
        name = p.name
        if FLOW_REGEX.search(name):
            flow_files.append(p)
            continue
        content = read_text_safe(p)
        if FLOW_REGEX.search(content):
            flow_files.append(p)
    # include YAML workflow definitions if any
    for p in ROOT.rglob("*.yml"):
        if p.is_file() and not is_excluded(p):
            txt = read_text_safe(p)
            if FLOW_REGEX.search(txt) or FLOW_REGEX.search(p.name):
                flow_files.append(p)
    for p in ROOT.rglob("*.yaml"):
        if p.is_file() and not is_excluded(p):
            txt = read_text_safe(p)
            if FLOW_REGEX.search(txt) or FLOW_REGEX.search(p.name):
                flow_files.append(p)
    # de-duplicate
    seen = set()
    uniq: List[Path] = []
    for f in flow_files:
        s = str(f.resolve())
        if s not in seen:
            seen.add(s)
            uniq.append(f)
    return uniq


def make_relative(paths: List[Path]) -> List[str]:
    out: List[str] = []
    for p in paths:
        try:
            out.append(str(p.relative_to(ROOT)))
        except Exception:
            out.append(str(p))
    return sorted(out)


def main() -> int:
    py_files = list_py_files(ROOT)

    systems = detect_systems(ROOT)
    subsystems: List[Tuple[str, List[Path]]] = []
    subsystems_flat: List[Path] = []
    for sys_dir in systems:
        subs = detect_subsystems(sys_dir)
        subsystems.append((str(sys_dir.relative_to(ROOT)), subs))
        subsystems_flat.extend(subs)

    py_entry, sh_scripts = detect_processes(py_files)
    flows = detect_flows(py_files)

    # modules: all python files excluding tests/vendor
    modules = [p for p in py_files if not is_test_path(p)]

    report = {
        "summary": {
            "systems": len(systems),
            "subsystems": len(subsystems_flat),
            "modules": len(modules),
            "processes": len(py_entry) + len(sh_scripts),
            "processes_python_entrypoints": len(py_entry),
            "processes_shell_scripts": len(sh_scripts),
            "fluxes_flows": len(flows),
        },
        "systems": make_relative(systems),
        "subsystems": {
            sys_dir: make_relative(subs) for sys_dir, subs in subsystems
        },
        "modules": make_relative(modules),
        "processes": {
            "python_entrypoints": make_relative(py_entry),
            "shell_scripts": make_relative(sh_scripts),
        },
        "fluxes_flows": make_relative(flows),
    }

    # save JSON
    (ROOT / "architecture_count_report.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )

    # save Markdown
    lines: List[str] = []
    s = report["summary"]
    lines.append("# Architecture Count Report")
    lines.append("")
    lines.append(f"Systems: {s['systems']}")
    lines.append(f"Subsystems: {s['subsystems']}")
    lines.append(f"Modules (Python .py): {s['modules']}")
    lines.append(f"Processes (total): {s['processes']} — Python: {s['processes_python_entrypoints']}, Shell: {s['processes_shell_scripts']}")
    lines.append(f"Fluxes/Flows: {s['fluxes_flows']}")
    lines.append("")
    lines.append("## Notes on Heuristics")
    lines.append("- Systems: top-level code directories containing packages or substantial Python code.")
    lines.append("- Subsystems: immediate subpackages/code dirs inside each system (init file or multiple .py files).")
    lines.append("- Modules: Python files (.py) excluding tests and vendor/temp directories.")
    lines.append("- Processes: Python files with `if __name__ == \"__main__\":` and shell scripts (*.sh).")
    lines.append("- Fluxes/Flows: files whose names or contents include keywords like flow, workflow, pipeline, orchestr*, choreograph*, saga, dag, flux.")
    lines.append("")

    lines.append("## Systems")
    for item in report["systems"]:
        lines.append(f"- {item}")
    lines.append("")

    lines.append("## Subsystems")
    for sys_dir, subs in report["subsystems"].items():
        lines.append(f"- {sys_dir}:")
        for sub in subs:
            lines.append(f"  - {sub}")
    lines.append("")

    lines.append("## Processes")
    lines.append("### Python Entrypoints")
    for p in report["processes"]["python_entrypoints"]:
        lines.append(f"- {p}")
    lines.append("")
    lines.append("### Shell Scripts")
    for p in report["processes"]["shell_scripts"]:
        lines.append(f"- {p}")
    lines.append("")

    lines.append("## Fluxes / Flows")
    for p in report["fluxes_flows"]:
        lines.append(f"- {p}")

    (ROOT / "architecture_count_report.md").write_text("\n".join(lines), encoding="utf-8")

    # Print brief summary to console
    print("Architecture count complete. Summary:")
    for k, v in s.items():
        print(f"  {k}: {v}")
    print("Reports written to architecture_count_report.json and architecture_count_report.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
