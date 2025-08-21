Title: Advanced Orchestrator Integration Strategy

Why a minimal (safe) integration first?
- Stability: The existing system already runs in production-like environments. A direct replacement of core orchestrators (Airflow + core event engine) could introduce runtime dependency changes (Airflow providers, Kafka/Redis/Otel, Istio/K8s clients, etc.). Minimal integration guarantees zero behavior change unless explicitly enabled.
- Backward compatibility: The advanced modules use relative imports assuming a different package layout. Moving or replacing files outright would break imports. The dynamic loader (orchestration/advanced_loader.py) bridges these differences safely.
- Progressive rollout: Teams can enable the advanced features per environment using env flags, test them in staging, then promote to production with confidence.

How to enable advanced modules (optional mode)
- Advanced Airflow (DAG generator and Hyper orchestrator):
  - Set FARFAN_USE_ADVANCED_AIRFLOW=1
  - Use factory: orchestration.airflow_orchestrator.get_preferred_airflow_orchestrator(...)
  - AirflowOrchestrator will also prefer AdvancedDAGGenerator when enabled.
- Enhanced core orchestrator:
  - Set FARFAN_USE_ENHANCED_CORE=1
  - Use factory: orchestration.core_orchestrator.get_preferred_core_orchestrator(...)

How to require advanced modules (force mode)
If you want to go beyond “minimal/optional” and mandate the new modules (failing fast when unavailable), use these env vars:
- FARFAN_FORCE_ADVANCED_AIRFLOW=1 (or FARFAN_FORCE_ADVANCED=1)
  - get_hyper_airflow_orchestrator and get_advanced_dag_generator will raise if the advanced module/class cannot be loaded/instantiated.
- FARFAN_FORCE_ENHANCED_CORE=1 (or FARFAN_FORCE_ADVANCED=1)
  - get_hyper_advanced_core will raise if the enhanced core cannot be loaded/instantiated.

Summary of flags
- FARFAN_USE_ADVANCED_AIRFLOW=1 → optional usage, fall back on failure
- FARFAN_USE_ENHANCED_CORE=1 → optional usage, fall back on failure
- FARFAN_FORCE_ADVANCED_AIRFLOW=1 → required usage, raise on failure
- FARFAN_FORCE_ENHANCED_CORE=1 → required usage, raise on failure
- FARFAN_FORCE_ADVANCED=1 → generic force for both Airflow and Core

What gets superseded when advanced modules are enabled
- Airflow orchestration:
  - AdvancedDAGGenerator supersedes DynamicDAGGenerator for DAG generation.
  - HyperAirflowOrchestrator can supersede AirflowOrchestrator when requested via factory.
- Core event-driven orchestration:
  - HyperAdvancedOrchestrator can supersede EventDrivenOrchestrator via factory.

Roadmap from minimal to full replacement
1) Staging: Enable FARFAN_USE_* to exercise new paths without risk. Collect metrics and validate.
2) Pre-production: Switch to FARFAN_FORCE_* to ensure fast failure if advanced modules are missing/misconfigured.
3) Full replacement: Once stable, refactor imports to use advanced classes directly, or flip factories to prefer advanced by default in your environment management.

Notes
- The advanced modules are located in F.A.R.F.A.N-1.O/Nueva carpeta con elementos and are dynamically loaded via a synthetic package farfan_advanced.* created by advanced_loader.
- This approach avoids moving files and preserves existing import structures across the codebase.
