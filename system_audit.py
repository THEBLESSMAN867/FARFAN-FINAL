"""
Lightweight system audit script for FARFAN project.
Scans for duplicate modules/packages, risky namespace shadowing, and reports
key startup import chains. Outputs a concise JSON report to stdout.

Usage:
  python system_audit.py
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Dict, List, Set

PROJECT_ROOT = Path(__file__).parent

PACKAGE_DIRS = [
    PROJECT_ROOT,
    PROJECT_ROOT / "farfan",
    PROJECT_ROOT / "farfan_v2",
]

RISKY_NAMESPACES = {"google", "site-packages"}


def find_python_packages(base: Path) -> Dict[str, List[str]]:
    packages: Dict[str, List[str]] = {}
    for root, dirs, files in os.walk(base):
        # Consider a package if it has __init__.py
        if "__init__.py" in files:
            pkg_path = Path(root)
            # Build module name relative to project root
            rel = pkg_path.relative_to(PROJECT_ROOT)
            name = ".".join(rel.parts)
            short = rel.name
            packages.setdefault(short, []).append(str(rel))
    return packages


def find_python_modules(base: Path) -> Dict[str, List[str]]:
    modules: Dict[str, List[str]] = {}
    for root, dirs, files in os.walk(base):
        for f in files:
            if f.endswith(".py") and f != "__init__.py":
                p = Path(root) / f
                rel = p.relative_to(PROJECT_ROOT)
                name = rel.stem
                modules.setdefault(name, []).append(str(rel))
    return modules


def detect_duplicates() -> Dict[str, List[str]]:
    agg_packages: Dict[str, List[str]] = {}
    agg_modules: Dict[str, List[str]] = {}
    for base in PACKAGE_DIRS:
        if base.exists():
            pkgs = find_python_packages(base)
            mods = find_python_modules(base)
            for k, v in pkgs.items():
                agg_packages.setdefault(k, []).extend(v)
            for k, v in mods.items():
                agg_modules.setdefault(k, []).extend(v)
    dup_packages = {k: v for k, v in agg_packages.items() if len(v) > 1}
    dup_modules = {k: v for k, v in agg_modules.items() if len(v) > 1 and k.startswith("main")}
    return {"packages": dup_packages, "modules": dup_modules}


def detect_namespace_shadowing() -> List[str]:
    hits: List[str] = []
    for root, dirs, files in os.walk(PROJECT_ROOT):
        for d in dirs:
            if d in RISKY_NAMESPACES:
                hits.append(str(Path(root, d).relative_to(PROJECT_ROOT)))
    return hits


def assess_startup_chain() -> Dict[str, List[str]]:
    """Check critical imports referenced by farfan_v2.main.
    We only confirm file existence; not executing imports.
    """
    paths = {
        "main_shim": "main.py",
        "farfan_v2_main": "farfan_v2/main.py",
        "auth_core": "farfan/core/auth/__init__.py",
        "tracing_init": "farfan/microservices/tracing/__init__.py",
        "schemas": "farfan/schemas/api_models.py",
        "config_consolidated": "config_consolidated/settings.py",
    }
    missing = [name for name, rel in paths.items() if not (PROJECT_ROOT / rel).exists()]
    return {"missing": missing, "checked": list(paths.values())}


def main() -> None:
    report = {
        "duplicates": detect_duplicates(),
        "namespace_shadowing": detect_namespace_shadowing(),
        "startup_chain": assess_startup_chain(),
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
