# SYSTEM SURVIVAL MANIFEST

This document lists the minimal set of files required to keep the system functional across API, ingestion, NLP, retrieval, reranking, aggregation, business controllers, dashboard, feedback, persistence, orchestration, and governance/testing.

## api
FastAPI app and its strong-typed schemas
Preferred path: farfan_v2/main.py

- Files:
  - [OK] main.py (shim) — Exports app and processor for tests and prod
  - [OK] farfan_v2/main.py (primary) — Main FastAPI application and endpoints
  - [OK] config_consolidated/settings.py (config) — Centralized configuration
  - [OK] compat.py (support) (optional) — Compat layer for pydantic and typing
  - [OK] schemas/api_models.py (schemas) (optional) — Strongly-typed API models (legacy path)
  - [OK] farfan/schemas/api_models.py (schemas) (optional) — Preferred schemas package if present

## governance_observability_security
Tracing, metrics, SLOs, and auth hooks

- Files:
  - [OK] tracing/trace_manager.py (tracing) (optional)
  - [OK] tracing/decorators.py (tracing) (optional)
  - [OK] farfan/microservices/tracing/__init__.py (otel) (optional)
  - [OK] farfan/core/auth/__init__.py (auth) (optional) — Auth factories and models

## ingestion
PDT ingestion components (PDF/structure/metadata/packaging)

- Files:
  - [OK] ingestion_engine/pdf_reader.py (primary)
  - [OK] ingestion_engine/ocr.py (primary)
  - [OK] ingestion_engine/table_extractor.py (primary)
  - [OK] ingestion_engine/structure_parser.py (primary)
  - [OK] ingestion_engine/normalizer.py (primary)
  - [OK] ingestion_engine/validator.py (primary)
  - [OK] ingestion_engine/metadata.py (primary)
  - [OK] ingestion_engine/packager.py (primary)
  - [OK] ingestion_engine/gcp_io.py (primary)
  - [OK] ingestion_engine/models.py (primary)
  - [OK] ingestion_engine/evaluation_driven_processor.py (primary) — Evaluation-Driven Architecture core in ingestion

## persistence
Relational store, repository pattern, and vector index sync

- Files:
  - [OK] document_store.py (primary) — Repository pattern for document persistence
  - [OK] schemas/database_schema.py (schema) (optional)
  - [OK] schemas/relationships.py (schema) (optional)
  - [OK] schemas/vector_db_schema.py (schema) (optional)
  - [OK] retrieval_engine/sync.py (sync) — Keeps DB and vector index in sync

## nlp_pipeline
spaCy pipeline and embedding generation

- Files:
  - [OK] nlp_engine/pipeline.py (primary)
  - [OK] nlp_engine/processors.py (processors) (optional)
  - [OK] nlp_engine/embedding_generator.py (embeddings) (optional)
  - [OK] processing/embedding_generator.py (embeddings_alt) (optional) — Alternate embedding generator used by validators and examples

## retrieval_reranking
Hybrid search + semantic reranking

- Files:
  - [OK] query_optimization/query_optimizer.py (primary) (optional)
  - [OK] query_optimization/domain_vocabulary.py (primary) (optional)
  - [OK] query_optimization/search_integration.py (primary) (optional)
  - [OK] semantic_reranking/reranker.py (reranker)

## aggregation
Aggregation engine to validate evidences in conjunction

- Files:
  - [OK] nlp_engine/aggregation_engine.py (primary)
  - [OK] processing/conjunctive_model.py (core)
  - [OK] nlp_engine/evaluation.py (metrics) (optional)

## business_controllers
High-level domain controllers consuming aggregated evidence

- Files:
  - [OK] src/pdt_scoring_controller.py (primary)
  - [OK] src/mapping/dnp_question_mapping.py (primary) (optional)
  - [OK] acupuntura_institucional.py (primary) (optional)
  - [OK] src/bidirectional_module_connector.py (primary) (optional)
  - [OK] causal_detection/pipeline_integration.py (primary) (optional)

## dashboard
Interactive Dash app and its data processing/export

- Files:
  - [OK] dashboard/app.py (primary)
  - [OK] dashboard/utils/data_processing.py (primary) (optional)
  - [OK] dashboard/utils/export.py (primary) (optional)
  - [MISSING] data/connection.py (primary) (optional)
  - [OK] dashboard/components/evidence_viz.py (primary) (optional)
  - [OK] dashboard/components/score_display.py (primary) (optional)
  - [OK] dashboard/layouts/overview.py (primary) (optional)
  - [OK] dashboard/layouts/evidence_explorer.py (primary) (optional)
  - [OK] dashboard/components/filters.py (primary) (optional)

## adaptive_feedback
Feedback loop and adaptive scoring/calibration

- Files:
  - [OK] adaptive_feedback_integration.py (primary)
  - [OK] adaptive_feedback_system/__init__.py (primary) (optional)
  - [MISSING] continuous_analytical_calibration.py (primary) (optional)
  - [MISSING] adaptive_scoring_system.py (primary) (optional)
  - [MISSING] models/predictive_features.py (primary) (optional)

## orchestration
Event-driven orchestrator, workflows, and optional advanced loaders
Preferred path: orchestration/*

- Files:
  - [OK] orchestration/__init__.py (primary)
  - [OK] orchestration/core_orchestrator.py (primary)
  - [OK] orchestration/event_bus.py (primary)
  - [OK] orchestration/workflow_engine.py (primary)
  - [OK] orchestration/workflow_definitions.py (primary)
  - [OK] orchestration/step_handlers.py (primary)
  - [OK] orchestration/compensation_engine.py (primary)
  - [OK] orchestration/models.py (primary)
  - [OK] orchestration/advanced_loader.py (primary) (optional)
  - [OK] orchestration/path_verification.py (governance)
  - [OK] farfan/microservices/orchestration/core_orchestrator.py (alternate) — Alternate orchestrator implementation
  - [OK] farfan/microservices/orchestration/event_choreography.py (alternate) (optional)
  - [OK] farfan/microservices/orchestration/models.py (alternate) (optional)
  - [OK] farfan/microservices/orchestration/event_bus.py (alternate) (optional)

## batch_processing
Next-generation batch processor for distributed execution and adaptive scheduling

- Files:
  - [OK] batch_processor.py (primary) — Ray-enabled batch engine with SmartScheduler and RLPolicyAgent

## governance_testing
Critical tests and validation scripts to ensure integrity post-prune

- Files:
  - [OK] validate_installation.py (primary)
  - [OK] validate_system.py (primary)
  - [OK] tests/performance/test_api_endpoints.py (primary)
  - [OK] test_document_store.py (primary)
  - [OK] test_orchestration.py (primary)
  - [OK] test_feedback_system_integration.py (primary) (optional)
  - [OK] pytest.ini (primary) (optional)
