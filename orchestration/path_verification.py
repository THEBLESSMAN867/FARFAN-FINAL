"""
Path and version verification utilities for the orchestrator/choreographer.

This module helps ensure that by default the system uses the intended
implementations and that duplicate packages (top-level vs farfan.microservices)
are in sync. It performs best-effort checks and logs informative messages.

Set FARFAN_ENFORCE_ORCHESTRATION_PATHS=1 to enforce strict checks (raise
RuntimeError on inconsistencies) instead of just logging warnings.
"""
from __future__ import annotations

import importlib
import logging
import os
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, Optional

logger = logging.getLogger(__name__)


@dataclass
class ModuleInfo:
    name: str
    file: Optional[str]
    mtime: Optional[float]

    @classmethod
    def from_module_name(cls, modname: str) -> 'ModuleInfo':
        try:
            mod = importlib.import_module(modname)
            file = getattr(mod, "__file__", None)
            mtime = None
            if file and Path(file).exists():
                try:
                    mtime = Path(file).stat().st_mtime
                except Exception:
                    mtime = None
            return cls(name=modname, file=file, mtime=mtime)
        except Exception:
            return cls(name=modname, file=None, mtime=None)


def _is_strict() -> bool:
    return os.getenv("FARFAN_ENFORCE_ORCHESTRATION_PATHS", "0") == "1"


def verify_orchestration_paths(strict: bool = False) -> Dict[str, ModuleInfo]:
    """Verify and report the import paths for orchestrator modules.

    Returns a mapping with resolved module infos and logs which implementation
    appears to be the newest based on file modification times.

    If strict=True or FARFAN_ENFORCE_ORCHESTRATION_PATHS=1, raises RuntimeError
    when clear inconsistencies are detected (e.g., newer farfan module exists but
    the active imports reference the older top-level version exclusively).
    """
    strict = strict or _is_strict()

    modules_to_check = {
        "top_core": "orchestration.core_orchestrator",
        "micro_core": "farfan.microservices.orchestration.core_orchestrator",
        "top_models": "orchestration.models",
        "micro_models": "farfan.microservices.orchestration.models",
        "micro_choreography": "farfan.microservices.orchestration.event_choreography",
    }

    info: Dict[str, ModuleInfo] = {}
    for key, mod in modules_to_check.items():
        info[key] = ModuleInfo.from_module_name(mod)

    # Determine which core is newer (best-effort)
    top_mtime = info["top_core"].mtime or 0
    micro_mtime = info["micro_core"].mtime or 0

    newer = "equal"
    if micro_mtime > top_mtime:
        newer = "micro"
    elif top_mtime > micro_mtime:
        newer = "top"

    # Log findings
    logger.info("[OrchestrationPathCheck] core(top)=%s core(micro)=%s newer=%s",
                info["top_core"].file, info["micro_core"].file, newer)

    # Simple consistency heuristics
    problems = []
    if newer == "micro" and info["micro_core"].file and not info["top_core"].file:
        # Only micro exists: fine
        pass
    elif newer == "micro" and info["top_core"].file and info["micro_core"].file:
        # Both exist but micro is newer; ensure callers prefer factory if available
        logger.warning(
            "[OrchestrationPathCheck] Microservices core appears newer. Consider using "
            "orchestration.core_orchestrator.get_preferred_core_orchestrator() to select the advanced core by default."
        )
    elif newer == "top" and info["top_core"].file and info["micro_core"].file:
        logger.info("[OrchestrationPathCheck] Top-level core appears newer; continuing with top-level core.")

    # If strict, treat mixed states as errors
    if strict and newer == "micro" and info["top_core"].file and info["micro_core"].file:
        problems.append("Microservices core is newer but top-level core is still present; enforce a single source of truth or adjust imports.")

    if strict and problems:
        raise RuntimeError("Orchestration path verification failed: " + "; ".join(problems))

    return info


def verification_report() -> Dict[str, Dict[str, Optional[str]]]:
    """Return a serializable report of module paths and mtimes for dashboards/tests."""
    info = verify_orchestration_paths(strict=False)
    return {k: {"name": v.name, "file": v.file, "mtime": str(v.mtime) if v.mtime is not None else None} for k, v in info.items()}
