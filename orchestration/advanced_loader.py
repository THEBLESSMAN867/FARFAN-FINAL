"""
Helper loader to integrate advanced orchestrator modules placed in
"F.A.R.F.A.N-1.O/Nueva carpeta con elementos" without relocating files.

It enables optional use of the advanced implementations via dynamic loading
so that existing imports and runtime remain backward compatible unless explicitly
enabled via environment variables.

Env flags:
- FARFAN_USE_ADVANCED_AIRFLOW = "1" to prefer HyperAirflowOrchestrator/AdvancedDAGGenerator
- FARFAN_USE_ENHANCED_CORE   = "1" to prefer HyperAdvancedOrchestrator
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from types import ModuleType
from importlib.machinery import SourceFileLoader
from importlib.util import spec_from_loader, module_from_spec
from typing import Optional, Any


ADV_DIR_NAME = "Nueva carpeta con elementos"


def _env_enabled(name: str) -> bool:
    return os.getenv(name, "0") == "1"


def _advanced_dir() -> Optional[Path]:
    here = Path(__file__).resolve().parents[1]  # points to F.A.R.F.A.N-1.O
    candidate = here / ADV_DIR_NAME
    if candidate.exists() and candidate.is_dir():
        return candidate
    return None


def _load_module(module_filename: str, module_qualname: str) -> Optional[ModuleType]:
    adv_dir = _advanced_dir()
    if not adv_dir:
        return None
    src_path = adv_dir / module_filename
    if not src_path.exists():
        return None
    # Ensure a parent package exists for relative imports inside advanced modules
    pkg_name = module_qualname.split('.')[0]
    if pkg_name not in sys.modules:
        pkg = ModuleType(pkg_name)
        pkg.__path__ = [str(adv_dir)]  # type: ignore[attr-defined]
        sys.modules[pkg_name] = pkg
    # Map expected sibling modules used by advanced files to existing orchestration modules
    alias_map = {
        f"{pkg_name}.process_inventory": "orchestration.process_inventory",
        f"{pkg_name}.service_discovery": "orchestration.service_discovery",
        f"{pkg_name}.circuit_breaker": "orchestration.circuit_breaker",
        f"{pkg_name}.models": "orchestration.models",
        f"{pkg_name}.monitoring_stack": "orchestration.monitoring_stack",
        f"{pkg_name}.event_bus": "orchestration.event_bus",
        f"{pkg_name}.workflow_engine": "orchestration.workflow_engine",
        f"{pkg_name}.compensation_engine": "orchestration.compensation_engine",
        f"{pkg_name}.workflow_definitions": "orchestration.workflow_definitions",
        f"{pkg_name}.step_handlers": "orchestration.step_handlers",
        f"{pkg_name}.telemetry_collector": "orchestration.telemetry_collector",
        f"{pkg_name}.optimization_engine": f"{pkg_name}.optimization_engine",  # load from advanced dir
    }
    for alias, target in alias_map.items():
        if alias not in sys.modules:
            try:
                if target.startswith(f"{pkg_name}."):
                    # Load advanced-local module lazily when requested
                    pass
                else:
                    # Import the orchestration module and alias it
                    target_mod = __import__(target, fromlist=['*'])
                    sys.modules[alias] = target_mod
            except Exception:
                # Skip if not available; the advanced module may not need it at runtime
                pass

    loader = SourceFileLoader(module_qualname, str(src_path))
    spec = spec_from_loader(module_qualname, loader)
    if spec is None:
        return None
    module = module_from_spec(spec)
    try:
        loader.exec_module(module)  # type: ignore[arg-type]
        sys.modules[module_qualname] = module
        return module
    except Exception:
        # Do not crash the orchestrator if advanced module fails to load
        return None


def load_advanced_airflow_module() -> Optional[ModuleType]:
    """Attempt to load advanced_airflow_orchestrator.py module."""
    return _load_module("advanced_airflow_orchestrator.py", "farfan_advanced.airflow")


def load_enhanced_core_module() -> Optional[ModuleType]:
    """Attempt to load enhanced_core_orchestrator.py module."""
    return _load_module("enhanced_core_orchestrator.py", "farfan_advanced.core")


def get_hyper_airflow_orchestrator(*args, **kwargs) -> Optional[Any]:
    """Return HyperAirflowOrchestrator if available; can be forced by env flags.

    Flags:
      - FARFAN_USE_ADVANCED_AIRFLOW=1 enables optional usage (default: off)
      - FARFAN_FORCE_ADVANCED_AIRFLOW=1 (or FARFAN_FORCE_ADVANCED=1) requires advanced
        orchestrator to be present; raises RuntimeError if not available.
    """
    use = _env_enabled("FARFAN_USE_ADVANCED_AIRFLOW") or _env_enabled("FARFAN_FORCE_ADVANCED_AIRFLOW") or _env_enabled("FARFAN_FORCE_ADVANCED")
    force = _env_enabled("FARFAN_FORCE_ADVANCED_AIRFLOW") or _env_enabled("FARFAN_FORCE_ADVANCED")
    if not use:
        return None
    mod = load_advanced_airflow_module()
    if not mod:
        if force:
            raise RuntimeError("Advanced Airflow module required but could not be loaded")
        return None
    cls = getattr(mod, "HyperAirflowOrchestrator", None)
    if cls is None:
        if force:
            raise RuntimeError("HyperAirflowOrchestrator class not found in advanced module")
        return None
    try:
        return cls(*args, **kwargs)
    except Exception:
        if force:
            raise
        return None


def get_advanced_dag_generator(*args, **kwargs) -> Optional[Any]:
    """Return AdvancedDAGGenerator if available; can be forced by env flags.

    Flags:
      - FARFAN_USE_ADVANCED_AIRFLOW=1 enables optional usage (default: off)
      - FARFAN_FORCE_ADVANCED_AIRFLOW=1 (or FARFAN_FORCE_ADVANCED=1) requires advanced
        DAG generator to be present; raises RuntimeError if not available.
    """
    use = _env_enabled("FARFAN_USE_ADVANCED_AIRFLOW") or _env_enabled("FARFAN_FORCE_ADVANCED_AIRFLOW") or _env_enabled("FARFAN_FORCE_ADVANCED")
    force = _env_enabled("FARFAN_FORCE_ADVANCED_AIRFLOW") or _env_enabled("FARFAN_FORCE_ADVANCED")
    if not use:
        return None
    mod = load_advanced_airflow_module()
    if not mod:
        if force:
            raise RuntimeError("Advanced Airflow module required but could not be loaded")
        return None
    cls = getattr(mod, "AdvancedDAGGenerator", None)
    if cls is None:
        if force:
            raise RuntimeError("AdvancedDAGGenerator class not found in advanced module")
        return None
    try:
        return cls(*args, **kwargs)
    except Exception:
        if force:
            raise
        return None


def get_hyper_advanced_core(*args, **kwargs) -> Optional[Any]:
    """Return HyperAdvancedOrchestrator if available; can be forced by env flags.

    Flags:
      - FARFAN_USE_ENHANCED_CORE=1 enables optional usage (default: off)
      - FARFAN_FORCE_ENHANCED_CORE=1 (or FARFAN_FORCE_ADVANCED=1) requires enhanced
        core orchestrator; raises RuntimeError if not available.
    """
    use = _env_enabled("FARFAN_USE_ENHANCED_CORE") or _env_enabled("FARFAN_FORCE_ENHANCED_CORE") or _env_enabled("FARFAN_FORCE_ADVANCED")
    force = _env_enabled("FARFAN_FORCE_ENHANCED_CORE") or _env_enabled("FARFAN_FORCE_ADVANCED")
    if not use:
        return None
    mod = load_enhanced_core_module()
    if not mod:
        if force:
            raise RuntimeError("Enhanced core module required but could not be loaded")
        return None
    cls = getattr(mod, "HyperAdvancedOrchestrator", None)
    if cls is None:
        if force:
            raise RuntimeError("HyperAdvancedOrchestrator class not found in enhanced module")
        return None
    try:
        return cls(*args, **kwargs)
    except Exception:
        if force:
            raise
        return None
