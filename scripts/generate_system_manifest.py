#!/usr/bin/env python3
"""
Generate a survival manifest that enumerates all files required to fully support
and execute F.A.R.F.A.N.'s core processes, flows, and working ecosystems.

Outputs:
- SYSTEM_SURVIVAL_MANIFEST.json (machine-readable)
- SYSTEM_SURVIVAL_MANIFEST.md (human-readable)

The manifest groups files by architectural capability and marks alternates
(duplicated implementations) while designating a preferred path.

This script is intentionally conservative: it lists only files that are either
explicitly referenced by the main runtime (FastAPI app and orchestrators),
core pipelines, or are declared critical by project docs and tests.
"""
from __future__ import annotations

import json
import hashlib
from pathlib import Path
from typing import Dict, List, Any

ROOT = Path(__file__).resolve().parents[1]


def sha256_of(path: Path) -> str:
    try:
        h = hashlib.sha256()
        with path.open('rb') as f:
            for chunk in iter(lambda: f.read(8192), b''):
                h.update(chunk)
        return h.hexdigest()
    except Exception:
        return ""


def entry(path: str, role: str = "primary", optional: bool = False, notes: str = "") -> Dict[str, Any]:
    p = ROOT / path
    return {
        "path": path,
        "exists": p.exists(),
        "role": role,
        "optional": optional,
        "mtime": (p.stat().st_mtime if p.exists() else None),
        "sha256": (sha256_of(p) if p.exists() else ""),
        "notes": notes,
    }


def build_manifest() -> Dict[str, Any]:
    # Canonical, minimal set to keep the system operational
    manifest: Dict[str, Any] = {
        "meta": {
            "description": "Survival manifest for F.A.R.F.A.N core system",
            "root": str(ROOT),
            "version": 1,
        },
        "components": {
            # 1) API and entrypoints
            "api": {
                "description": "FastAPI app and its strong-typed schemas",
                "preferred": "farfan_v2/main.py",
                "files": [
                    entry("main.py", role="shim", notes="Exports app and processor for tests and prod"),
                    entry("farfan_v2/main.py", role="primary", notes="Main FastAPI application and endpoints"),
                    entry("config_consolidated/settings.py", role="config", notes="Centralized configuration"),
                    entry("compat.py", role="support", optional=True, notes="Compat layer for pydantic and typing"),
                    entry("schemas/api_models.py", role="schemas", notes="Strongly-typed API models (legacy path)", optional=True),
                    entry("farfan/schemas/api_models.py", role="schemas", optional=True, notes="Preferred schemas package if present"),
                ],
            },
            # 2) Tracing/Instrumentation/Auth (governance and observability)
            "governance_observability_security": {
                "description": "Tracing, metrics, SLOs, and auth hooks",
                "files": [
                    entry("tracing/trace_manager.py", role="tracing", optional=True),
                    entry("tracing/decorators.py", role="tracing", optional=True),
                    entry("farfan/microservices/tracing/__init__.py", role="otel", optional=True),
                    entry("farfan/core/auth/__init__.py", role="auth", optional=True, notes="Auth factories and models"),
                ],
            },
            # 3) Ingestion pipeline
            "ingestion": {
                "description": "PDT ingestion components (PDF/structure/metadata/packaging)",
                "files": [
                    entry("ingestion_engine/pdf_reader.py"),
                    entry("ingestion_engine/ocr.py"),
                    entry("ingestion_engine/table_extractor.py"),
                    entry("ingestion_engine/structure_parser.py"),
                    entry("ingestion_engine/normalizer.py"),
                    entry("ingestion_engine/validator.py"),
                    entry("ingestion_engine/metadata.py"),
                    entry("ingestion_engine/packager.py"),
                    entry("ingestion_engine/gcp_io.py"),
                    entry("ingestion_engine/models.py"),
                    entry("ingestion_engine/evaluation_driven_processor.py", notes="Evaluation-Driven Architecture core in ingestion"),
                ],
            },
            # 4) Persistence layer (relational + vector + repository)
            "persistence": {
                "description": "Relational store, repository pattern, and vector index sync",
                "files": [
                    entry("document_store.py", notes="Repository pattern for document persistence"),
                    entry("schemas/database_schema.py", role="schema", optional=True),
                    entry("schemas/relationships.py", role="schema", optional=True),
                    entry("schemas/vector_db_schema.py", role="schema", optional=True),
                    entry("retrieval_engine/sync.py", role="sync", notes="Keeps DB and vector index in sync"),
                ],
            },
            # 5) NLP pipeline and embedding generation
            "nlp_pipeline": {
                "description": "spaCy pipeline and embedding generation",
                "files": [
                    entry("nlp_engine/pipeline.py", role="primary"),
                    entry("nlp_engine/processors.py", role="processors", optional=True),
                    entry("nlp_engine/embedding_generator.py", role="embeddings", optional=True),
                    entry("processing/embedding_generator.py", role="embeddings_alt", optional=True, notes="Alternate embedding generator used by validators and examples"),
                ],
            },
            # 6) Retrieval and semantic reranking
            "retrieval_reranking": {
                "description": "Hybrid search + semantic reranking",
                "files": [
                    entry("query_optimization/query_optimizer.py", optional=True),
                    entry("query_optimization/domain_vocabulary.py", optional=True),
                    entry("query_optimization/search_integration.py", optional=True),
                    entry("semantic_reranking/reranker.py", role="reranker"),
                ],
            },
            # 7) Conjunctive aggregation model
            "aggregation": {
                "description": "Aggregation engine to validate evidences in conjunction",
                "files": [
                    entry("nlp_engine/aggregation_engine.py"),
                    entry("processing/conjunctive_model.py", role="core"),
                    entry("nlp_engine/evaluation.py", role="metrics", optional=True),
                ],
            },
            # 8) Business/domain controllers
            "business_controllers": {
                "description": "High-level domain controllers consuming aggregated evidence",
                "files": [
                    entry("src/pdt_scoring_controller.py"),
                    entry("src/mapping/dnp_question_mapping.py", optional=True),
                    entry("acupuntura_institucional.py", optional=True),
                    entry("src/bidirectional_module_connector.py", optional=True),
                    entry("causal_detection/pipeline_integration.py", optional=True),
                ],
            },
            # 9) Dashboard and data flows
            "dashboard": {
                "description": "Interactive Dash app and its data processing/export",
                "files": [
                    entry("dashboard/app.py"),
                    entry("dashboard/utils/data_processing.py", optional=True),
                    entry("dashboard/utils/export.py", optional=True),
                    entry("data/connection.py", optional=True),
                    entry("dashboard/components/evidence_viz.py", optional=True),
                    entry("dashboard/components/score_display.py", optional=True),
                    entry("dashboard/layouts/overview.py", optional=True),
                    entry("dashboard/layouts/evidence_explorer.py", optional=True),
                    entry("dashboard/components/filters.py", optional=True),
                ],
            },
            # 10) Feedback and adaptive learning
            "adaptive_feedback": {
                "description": "Feedback loop and adaptive scoring/calibration",
                "files": [
                    entry("adaptive_feedback_integration.py"),
                    entry("adaptive_feedback_system/__init__.py", optional=True),
                    entry("continuous_analytical_calibration.py", optional=True),
                    entry("adaptive_scoring_system.py", optional=True),
                    entry("models/predictive_features.py", optional=True),
                ],
            },
            # 11) Orchestration and choreography (Event-driven / Airflow)
            "orchestration": {
                "description": "Event-driven orchestrator, workflows, and optional advanced loaders",
                "preferred": "orchestration/*",
                "files": [
                    entry("orchestration/__init__.py"),
                    entry("orchestration/core_orchestrator.py", role="primary"),
                    entry("orchestration/event_bus.py"),
                    entry("orchestration/workflow_engine.py"),
                    entry("orchestration/workflow_definitions.py"),
                    entry("orchestration/step_handlers.py"),
                    entry("orchestration/compensation_engine.py"),
                    entry("orchestration/models.py"),
                    entry("orchestration/advanced_loader.py", optional=True),
                    entry("orchestration/path_verification.py", role="governance"),
                    # Alternates (microservices tree)
                    entry("farfan/microservices/orchestration/core_orchestrator.py", role="alternate", notes="Alternate orchestrator implementation"),
                    entry("farfan/microservices/orchestration/event_choreography.py", role="alternate", optional=True),
                    entry("farfan/microservices/orchestration/models.py", role="alternate", optional=True),
                    entry("farfan/microservices/orchestration/event_bus.py", role="alternate", optional=True),
                ],
            },
            # 12) Batch processing engine
            "batch_processing": {
                "description": "Next-generation batch processor for distributed execution and adaptive scheduling",
                "files": [
                    entry("batch_processor.py", role="primary", notes="Ray-enabled batch engine with SmartScheduler and RLPolicyAgent")
                ],
            },
            # 13) Governance: tests and validation scripts critical for integrity
            "governance_testing": {
                "description": "Critical tests and validation scripts to ensure integrity post-prune",
                "files": [
                    entry("validate_installation.py"),
                    entry("validate_system.py"),
                    entry("tests/performance/test_api_endpoints.py"),
                    entry("test_document_store.py"),
                    entry("test_orchestration.py"),
                    entry("test_feedback_system_integration.py", optional=True),
                    entry("pytest.ini", optional=True),
                ],
            }
        }
    }
    return manifest


def to_markdown(manifest: Dict[str, Any]) -> str:
    lines: List[str] = []
    lines.append("# SYSTEM SURVIVAL MANIFEST")
    lines.append("")
    lines.append("This document lists the minimal set of files required to keep the system functional across API, ingestion, NLP, retrieval, reranking, aggregation, business controllers, dashboard, feedback, persistence, orchestration, and governance/testing.")
    lines.append("")
    comps = manifest["components"]
    for section, data in comps.items():
        lines.append(f"## {section}")
        if "description" in data and data["description"]:
            lines.append(data["description"])
        if "preferred" in data:
            lines.append(f"Preferred path: {data['preferred']}")
        lines.append("")
        lines.append("- Files:")
        for f in data["files"]:
            status = "OK" if f["exists"] else "MISSING"
            role = f.get("role", "")
            opt = " (optional)" if f.get("optional") else ""
            note = f" — {f['notes']}" if f.get("notes") else ""
            lines.append(f"  - [{status}] {f['path']} ({role}){opt}{note}")
        lines.append("")
    return "\n".join(lines)


def main() -> None:
    manifest = build_manifest()

    # Ensure manifests directory exists
    manifests_dir = ROOT / "manifests"
    try:
        manifests_dir.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass

    # File contents
    json_content = json.dumps(manifest, indent=2, ensure_ascii=False)
    md_content = to_markdown(manifest)

    # Write to repo root (backward compatibility)
    (ROOT / "SYSTEM_SURVIVAL_MANIFEST.json").write_text(json_content)
    (ROOT / "SYSTEM_SURVIVAL_MANIFEST.md").write_text(md_content)

    # Write to manifests/ as canonical location
    (manifests_dir / "SYSTEM_SURVIVAL_MANIFEST.json").write_text(json_content)
    (manifests_dir / "SYSTEM_SURVIVAL_MANIFEST.md").write_text(md_content)

    print("Generated manifest at root and manifests/ directory:")
    print(" - SYSTEM_SURVIVAL_MANIFEST.json")
    print(" - SYSTEM_SURVIVAL_MANIFEST.md")


if __name__ == "__main__":
    main()
