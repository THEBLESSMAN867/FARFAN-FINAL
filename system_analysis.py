"""
Comprehensive System Analysis Module for NLP Engine Components

This module evaluates architectural coherence and validates data flow integrity
across the NLP processing pipeline components.
"""

import asyncio
import json
import logging
import traceback
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union
import hashlib
import time
import sys
import re


class ComponentType(Enum):
    TEXT_PROCESSING = "text_processing"
    EMBEDDING_GENERATION = "embedding_generation"
    SEMANTIC_RETRIEVAL = "semantic_retrieval"
    SCORING_MODULE = "scoring_module"
    PDF_INGESTION = "pdf_ingestion"
    EVIDENCE_GENERATION = "evidence_generation"
    DISTRIBUTED_EXECUTION = "distributed_execution"
    EVIDENCE_TRACING = "evidence_tracing"


class AnalysisResult(Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    WARNING = "WARNING"
    SKIP = "SKIP"


@dataclass
class DataFlowMetadata:
    """Represents metadata propagated through the processing pipeline"""
    document_id: str
    source: str
    timestamp: float
    format_version: str
    processing_stage: str
    checksum: str
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AnalysisReport:
    """Container for analysis results"""
    component: ComponentType
    test_name: str
    result: AnalysisResult
    message: str
    details: Dict[str, Any] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)


class SystemAnalyzer(ABC):
    """Base class for system analysis components"""
    
    def __init__(self, name: str):
        self.name = name
        self.logger = logging.getLogger(f"analyzer.{name}")
        
    @abstractmethod
    async def analyze(self, context: Dict[str, Any]) -> List[AnalysisReport]:
        """Perform analysis and return results"""
        pass


class ArchitecturalCoherenceAnalyzer(SystemAnalyzer):
    """Analyzes architectural coherence between NLP engine components"""
    
    def __init__(self):
        super().__init__("architectural_coherence")
        
    async def analyze(self, context: Dict[str, Any]) -> List[AnalysisReport]:
        reports = []
        
        # Check component dependencies
        reports.extend(await self._check_component_dependencies(context))
        
        # Validate interface compatibility
        reports.extend(await self._validate_interface_compatibility(context))
        
        # Analyze processing pipeline flow
        reports.extend(await self._analyze_pipeline_flow(context))
        
        return reports
    
    async def _check_component_dependencies(self, context: Dict[str, Any]) -> List[AnalysisReport]:
        """Verify that component dependencies are properly defined"""
        reports = []
        components = context.get('components', {})
        
        dependency_map = {
            ComponentType.TEXT_PROCESSING: [],
            ComponentType.EMBEDDING_GENERATION: [ComponentType.TEXT_PROCESSING],
            ComponentType.SEMANTIC_RETRIEVAL: [ComponentType.EMBEDDING_GENERATION],
            ComponentType.SCORING_MODULE: [ComponentType.SEMANTIC_RETRIEVAL],
            ComponentType.EVIDENCE_GENERATION: [ComponentType.SCORING_MODULE],
            ComponentType.PDF_INGESTION: [],
            ComponentType.DISTRIBUTED_EXECUTION: [ComponentType.TEXT_PROCESSING, ComponentType.EMBEDDING_GENERATION],
            ComponentType.EVIDENCE_TRACING: [ComponentType.EVIDENCE_GENERATION]
        }
        
        for component, required_deps in dependency_map.items():
            available_deps = [comp for comp in required_deps if comp in components]
            missing_deps = [comp for comp in required_deps if comp not in components]
            
            if missing_deps:
                reports.append(AnalysisReport(
                    component=component,
                    test_name="dependency_check",
                    result=AnalysisResult.FAIL,
                    message=f"Missing dependencies: {missing_deps}",
                    details={"required": required_deps, "missing": missing_deps}
                ))
            else:
                reports.append(AnalysisReport(
                    component=component,
                    test_name="dependency_check",
                    result=AnalysisResult.PASS,
                    message="All dependencies satisfied"
                ))
        
        return reports
    
    async def _validate_interface_compatibility(self, context: Dict[str, Any]) -> List[AnalysisReport]:
        """Validate interface compatibility between components"""
        reports = []
        components = context.get('components', {})
        
        # Define expected interfaces
        interfaces = {
            ComponentType.TEXT_PROCESSING: {
                'input': ['raw_text', 'document_metadata'],
                'output': ['processed_text', 'tokens', 'metadata']
            },
            ComponentType.EMBEDDING_GENERATION: {
                'input': ['processed_text', 'metadata'],
                'output': ['embeddings', 'metadata']
            },
            ComponentType.SEMANTIC_RETRIEVAL: {
                'input': ['embeddings', 'query', 'metadata'],
                'output': ['retrieved_documents', 'similarity_scores', 'metadata']
            }
        }
        
        for component_type, interface_spec in interfaces.items():
            if component_type in components:
                component = components[component_type]
                
                # Check if component implements required interface
                has_input_interface = self._check_interface(component, interface_spec['input'], 'input')
                has_output_interface = self._check_interface(component, interface_spec['output'], 'output')
                
                if has_input_interface and has_output_interface:
                    result = AnalysisResult.PASS
                    message = "Interface compatibility verified"
                else:
                    result = AnalysisResult.FAIL
                    message = "Interface compatibility issues detected"
                
                reports.append(AnalysisReport(
                    component=component_type,
                    test_name="interface_compatibility",
                    result=result,
                    message=message,
                    details={
                        'expected_input': interface_spec['input'],
                        'expected_output': interface_spec['output'],
                        'has_input_interface': has_input_interface,
                        'has_output_interface': has_output_interface
                    }
                ))
        
        return reports
    
    def _check_interface(self, component: Dict[str, Any], expected_fields: List[str], interface_type: str) -> bool:
        """Check if component implements expected interface fields"""
        interface_def = component.get(f'{interface_type}_interface', {})
        return all(field in interface_def for field in expected_fields)
    
    async def _analyze_pipeline_flow(self, context: Dict[str, Any]) -> List[AnalysisReport]:
        """Analyze the flow through the processing pipeline"""
        reports = []
        
        # Define expected pipeline flow
        pipeline_stages = [
            ComponentType.PDF_INGESTION,
            ComponentType.TEXT_PROCESSING,
            ComponentType.EMBEDDING_GENERATION,
            ComponentType.SEMANTIC_RETRIEVAL,
            ComponentType.SCORING_MODULE,
            ComponentType.EVIDENCE_GENERATION
        ]
        
        components = context.get('components', {})
        available_stages = [stage for stage in pipeline_stages if stage in components]
        missing_stages = [stage for stage in pipeline_stages if stage not in components]
        
        if len(available_stages) == len(pipeline_stages):
            reports.append(AnalysisReport(
                component=ComponentType.TEXT_PROCESSING,
                test_name="pipeline_flow_completeness",
                result=AnalysisResult.PASS,
                message="Complete pipeline flow detected",
                details={"stages": [s.value for s in available_stages]}
            ))
        else:
            reports.append(AnalysisReport(
                component=ComponentType.TEXT_PROCESSING,
                test_name="pipeline_flow_completeness",
                result=AnalysisResult.WARNING,
                message=f"Incomplete pipeline: missing {len(missing_stages)} stages",
                details={
                    "available_stages": [s.value for s in available_stages],
                    "missing_stages": [s.value for s in missing_stages]
                }
            ))
        
        return reports


class DataFlowSymmetryAnalyzer(SystemAnalyzer):
    """Analyzes data flow symmetry between PDF ingestion and evidence generation"""
    
    def __init__(self):
        super().__init__("data_flow_symmetry")
        
    async def analyze(self, context: Dict[str, Any]) -> List[AnalysisReport]:
        reports = []
        
        # Check metadata propagation
        reports.extend(await self._check_metadata_propagation(context))
        
        # Validate format standardization
        reports.extend(await self._validate_format_standardization(context))
        
        # Verify data integrity
        reports.extend(await self._verify_data_integrity(context))
        
        return reports
    
    async def _check_metadata_propagation(self, context: Dict[str, Any]) -> List[AnalysisReport]:
        """Check that metadata is properly propagated through the pipeline"""
        reports = []
        
        # Simulate metadata flow through pipeline
        input_metadata = context.get('sample_input_metadata', {})
        output_metadata = context.get('sample_output_metadata', {})
        
        # Essential metadata fields that must be preserved
        essential_fields = ['document_id', 'source', 'timestamp', 'format_version']
        
        preserved_fields = []
        missing_fields = []
        
        for field in essential_fields:
            if field in input_metadata and field in output_metadata:
                if input_metadata[field] == output_metadata[field]:
                    preserved_fields.append(field)
                else:
                    missing_fields.append(field)
            else:
                missing_fields.append(field)
        
        if not missing_fields:
            result = AnalysisResult.PASS
            message = "All essential metadata fields preserved"
        elif len(missing_fields) <= 1:
            result = AnalysisResult.WARNING
            message = f"Minor metadata loss: {missing_fields}"
        else:
            result = AnalysisResult.FAIL
            message = f"Significant metadata loss: {missing_fields}"
        
        reports.append(AnalysisReport(
            component=ComponentType.PDF_INGESTION,
            test_name="metadata_propagation",
            result=result,
            message=message,
            details={
                'preserved_fields': preserved_fields,
                'missing_fields': missing_fields,
                'input_metadata': input_metadata,
                'output_metadata': output_metadata
            }
        ))
        
        return reports
    
    async def _validate_format_standardization(self, context: Dict[str, Any]) -> List[AnalysisReport]:
        """Validate that data formats are standardized across processing stages"""
        reports = []
        
        # Check format consistency across stages
        stage_formats = context.get('stage_formats', {})
        expected_format = context.get('expected_format', 'json')
        
        inconsistent_stages = []
        consistent_stages = []
        
        for stage, format_info in stage_formats.items():
            if format_info.get('format') == expected_format:
                consistent_stages.append(stage)
            else:
                inconsistent_stages.append(stage)
        
        if not inconsistent_stages:
            result = AnalysisResult.PASS
            message = "Format standardization verified across all stages"
        else:
            result = AnalysisResult.FAIL
            message = f"Format inconsistencies in stages: {inconsistent_stages}"
        
        reports.append(AnalysisReport(
            component=ComponentType.TEXT_PROCESSING,
            test_name="format_standardization",
            result=result,
            message=message,
            details={
                'expected_format': expected_format,
                'consistent_stages': consistent_stages,
                'inconsistent_stages': inconsistent_stages
            }
        ))
        
        return reports
    
    async def _verify_data_integrity(self, context: Dict[str, Any]) -> List[AnalysisReport]:
        """Verify data integrity through checksums and validation"""
        reports = []
        
        # Check data integrity using checksums
        input_data = context.get('sample_input_data', {})
        output_data = context.get('sample_output_data', {})
        
        if input_data and output_data:
            # Calculate content hashes to verify data integrity
            input_hash = self._calculate_content_hash(input_data)
            output_hash = self._calculate_content_hash(output_data.get('source_content', {}))
            
            if input_hash == output_hash:
                result = AnalysisResult.PASS
                message = "Data integrity verified through content hashing"
            else:
                result = AnalysisResult.WARNING
                message = "Content transformation detected (expected for processing pipeline)"
            
            reports.append(AnalysisReport(
                component=ComponentType.EVIDENCE_GENERATION,
                test_name="data_integrity",
                result=result,
                message=message,
                details={
                    'input_hash': input_hash,
                    'output_hash': output_hash
                }
            ))
        else:
            reports.append(AnalysisReport(
                component=ComponentType.EVIDENCE_GENERATION,
                test_name="data_integrity",
                result=AnalysisResult.SKIP,
                message="Insufficient data for integrity verification"
            ))
        
        return reports
    
    def _calculate_content_hash(self, data: Dict[str, Any]) -> str:
        """Calculate SHA-256 hash of data content"""
        content_str = json.dumps(data, sort_keys=True)
        return hashlib.sha256(content_str.encode()).hexdigest()


class InteroperabilityValidator(SystemAnalyzer):
    """Validates interoperability between distributed execution and scoring systems"""
    
    def __init__(self):
        super().__init__("interoperability")
        
    async def analyze(self, context: Dict[str, Any]) -> List[AnalysisReport]:
        reports = []
        
        # Validate distributed execution coordination
        reports.extend(await self._validate_distributed_coordination(context))
        
        # Check scoring engine integration
        reports.extend(await self._check_scoring_integration(context))
        
        # Verify evidence tracing system
        reports.extend(await self._verify_evidence_tracing(context))
        
        return reports
    
    async def _validate_distributed_coordination(self, context: Dict[str, Any]) -> List[AnalysisReport]:
        """Validate distributed execution framework coordination"""
        reports = []
        
        distributed_config = context.get('distributed_execution', {})
        coordination_tests = [
            ('load_balancing', 'Load balancing configuration'),
            ('fault_tolerance', 'Fault tolerance mechanisms'),
            ('task_distribution', 'Task distribution strategy'),
            ('result_aggregation', 'Result aggregation process')
        ]
        
        for test_key, test_description in coordination_tests:
            if test_key in distributed_config:
                config = distributed_config[test_key]
                if config.get('enabled', False) and config.get('validated', False):
                    result = AnalysisResult.PASS
                    message = f"{test_description} properly configured"
                else:
                    result = AnalysisResult.FAIL
                    message = f"{test_description} not properly configured"
            else:
                result = AnalysisResult.FAIL
                message = f"{test_description} configuration missing"
            
            reports.append(AnalysisReport(
                component=ComponentType.DISTRIBUTED_EXECUTION,
                test_name=f"coordination_{test_key}",
                result=result,
                message=message,
                details={'config': distributed_config.get(test_key, {})}
            ))
        
        return reports
    
    async def _check_scoring_integration(self, context: Dict[str, Any]) -> List[AnalysisReport]:
        """Check multi-criteria scoring engine integration"""
        reports = []
        
        scoring_config = context.get('scoring_engine', {})
        
        # Check scoring criteria configuration
        criteria = scoring_config.get('criteria', [])
        expected_criteria = ['relevance', 'confidence', 'completeness', 'accuracy']
        
        missing_criteria = [c for c in expected_criteria if c not in criteria]
        
        if not missing_criteria:
            result = AnalysisResult.PASS
            message = "All scoring criteria properly configured"
        else:
            result = AnalysisResult.WARNING
            message = f"Missing scoring criteria: {missing_criteria}"
        
        reports.append(AnalysisReport(
            component=ComponentType.SCORING_MODULE,
            test_name="scoring_criteria_integration",
            result=result,
            message=message,
            details={
                'configured_criteria': criteria,
                'missing_criteria': missing_criteria
            }
        ))
        
        # Check scoring weight normalization
        weights = scoring_config.get('weights', {})
        total_weight = sum(weights.values()) if weights else 0
        
        if abs(total_weight - 1.0) < 0.001:  # Allow for floating point precision
            result = AnalysisResult.PASS
            message = "Scoring weights properly normalized"
        else:
            result = AnalysisResult.FAIL
            message = f"Scoring weights not normalized (sum: {total_weight})"
        
        reports.append(AnalysisReport(
            component=ComponentType.SCORING_MODULE,
            test_name="weight_normalization",
            result=result,
            message=message,
            details={'weights': weights, 'total_weight': total_weight}
        ))
        
        return reports
    
    async def _verify_evidence_tracing(self, context: Dict[str, Any]) -> List[AnalysisReport]:
        """Verify evidence tracing system functionality"""
        reports = []
        
        tracing_config = context.get('evidence_tracing', {})
        
        # Check traceability features
        tracing_features = [
            ('source_tracking', 'Source document tracking'),
            ('transformation_logging', 'Processing transformation logging'),
            ('decision_audit', 'Decision point auditing'),
            ('lineage_preservation', 'Data lineage preservation')
        ]
        
        for feature_key, feature_description in tracing_features:
            if tracing_config.get(feature_key, {}).get('enabled', False):
                result = AnalysisResult.PASS
                message = f"{feature_description} enabled and configured"
            else:
                result = AnalysisResult.FAIL
                message = f"{feature_description} not enabled"
            
            reports.append(AnalysisReport(
                component=ComponentType.EVIDENCE_TRACING,
                test_name=f"tracing_{feature_key}",
                result=result,
                message=message,
                details={'config': tracing_config.get(feature_key, {})}
            ))
        
        return reports


class NLPSystemAnalysisEngine:
    """Main engine for comprehensive NLP system analysis"""
    
    def __init__(self):
        self.analyzers = [
            ArchitecturalCoherenceAnalyzer(),
            DataFlowSymmetryAnalyzer(),
            InteroperabilityValidator()
        ]
        self.logger = logging.getLogger("nlp_system_analysis")
        
    async def run_analysis(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Run comprehensive system analysis"""
        self.logger.info("Starting comprehensive NLP system analysis")
        
        all_reports = []
        analysis_summary = {
            'total_tests': 0,
            'passed': 0,
            'failed': 0,
            'warnings': 0,
            'skipped': 0,
            'analyzers': {}
        }
        
        for analyzer in self.analyzers:
            try:
                self.logger.info(f"Running {analyzer.name} analysis")
                reports = await analyzer.analyze(context)
                all_reports.extend(reports)
                
                analyzer_summary = self._summarize_reports(reports)
                analysis_summary['analyzers'][analyzer.name] = analyzer_summary
                
            except Exception as e:
                self.logger.error(f"Error in {analyzer.name} analysis: {e}")
                error_report = AnalysisReport(
                    component=ComponentType.TEXT_PROCESSING,
                    test_name=f"{analyzer.name}_error",
                    result=AnalysisResult.FAIL,
                    message=f"Analysis failed: {str(e)}",
                    details={'error': str(e), 'traceback': traceback.format_exc()}
                )
                all_reports.append(error_report)
        
        # Calculate overall summary
        analysis_summary.update(self._summarize_reports(all_reports))
        
        return {
            'summary': analysis_summary,
            'reports': all_reports,
            'timestamp': time.time()
        }
    
    def _summarize_reports(self, reports: List[AnalysisReport]) -> Dict[str, int]:
        """Summarize analysis reports"""
        summary = {
            'total_tests': len(reports),
            'passed': sum(1 for r in reports if r.result == AnalysisResult.PASS),
            'failed': sum(1 for r in reports if r.result == AnalysisResult.FAIL),
            'warnings': sum(1 for r in reports if r.result == AnalysisResult.WARNING),
            'skipped': sum(1 for r in reports if r.result == AnalysisResult.SKIP)
        }
        return summary
    
    def generate_report(self, analysis_results: Dict[str, Any]) -> str:
        """Generate human-readable analysis report"""
        summary = analysis_results['summary']
        reports = analysis_results['reports']
        
        report_lines = [
            "=" * 80,
            "NLP SYSTEM COMPREHENSIVE ANALYSIS REPORT",
            "=" * 80,
            f"Analysis completed at: {time.ctime(analysis_results['timestamp'])}",
            "",
            "OVERALL SUMMARY:",
            f"  Total Tests: {summary['total_tests']}",
            f"  Passed: {summary['passed']}",
            f"  Failed: {summary['failed']}",
            f"  Warnings: {summary['warnings']}",
            f"  Skipped: {summary['skipped']}",
            "",
            f"Success Rate: {(summary['passed'] / summary['total_tests'] * 100):.1f}%" if summary['total_tests'] > 0 else "No tests run",
            "",
        ]
        
        # Add analyzer-specific summaries
        for analyzer_name, analyzer_summary in summary.get('analyzers', {}).items():
            report_lines.extend([
                f"{analyzer_name.upper()} ANALYZER:",
                f"  Passed: {analyzer_summary['passed']}",
                f"  Failed: {analyzer_summary['failed']}",
                f"  Warnings: {analyzer_summary['warnings']}",
                f"  Skipped: {analyzer_summary['skipped']}",
                ""
            ])
        
        # Add detailed results
        report_lines.extend([
            "DETAILED RESULTS:",
            "-" * 40
        ])
        
        for report in reports:
            status_symbol = {
                AnalysisResult.PASS: "✓",
                AnalysisResult.FAIL: "✗",
                AnalysisResult.WARNING: "⚠",
                AnalysisResult.SKIP: "○"
            }.get(report.result, "?")
            
            report_lines.extend([
                f"{status_symbol} [{report.component.value}] {report.test_name}",
                f"    {report.message}",
                ""
            ])
        
        return "\n".join(report_lines)


def _read_text_safe(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return ""


def _has_main_guard(text: str) -> bool:
    return "if __name__ == \"__main__\"" in text


def build_orchestration_inventory(project_root: Optional[str] = None) -> Dict[str, Any]:
    """Builds a granular inventory of components, invocation modes, and rootedness.
    Heuristic, static, non-executing. Safe to run offline.
    """
    root = Path(project_root) if project_root else Path(__file__).resolve().parent

    # Known components and their canonical flows
    known_dirs = [
        ("ingestion_engine", ["ingestion", "normalization", "sectioning"]),
        ("retrieval_engine", ["retrieval"]),
        ("semantic_reranking", ["retrieval", "reranking"]),
        ("nlp_engine", ["sectioning", "nlp"]),
        ("processing", ["processing"]),
        ("dashboard", ["consolidation", "reporting"]),
        ("query_optimization", ["retrieval"]) ,
    ]
    known_files = [
        ("main.py", ["orchestrator", "api", "ingest_pipeline"], False),
        ("evidence_processor.py", ["evidence", "scoring"], False),
        ("document_store.py", ["indexing", "retrieval"], False),
        ("repository_consolidation.py", ["consolidation"], False),
        ("distributed_processor.py", ["distributed", "orchestrator"], False),
        ("acupuntura_institucional.py", ["acupuncture", "advisory"], True),
        ("system_analysis.py", ["introspection"], True),
        ("consolidation_demo.py", ["demo", "consolidation"], True),
        ("demo.py", ["demo"], True),
        ("demo_adaptive_system.py", ["demo", "scoring"], True),
        ("example_usage.py", ["examples"], True),
    ]

    # Scan repository for validate_*.py and demo*.py
    validate_scripts = sorted([p.name for p in root.glob("validate_*.py")])
    demo_scripts = sorted([p.name for p in root.glob("demo*.py")])

    # Read main.py to determine which components are part of the automatic ingest pipeline
    main_py = root / "main.py"
    main_text = _read_text_safe(main_py) if main_py.exists() else ""

    def referenced_in_main(token: str) -> bool:
        return bool(re.search(rf"\b{re.escape(token)}\b", main_text))

    components: List[Dict[str, Any]] = []

    # Directories
    for dname, flows in known_dirs:
        dpath = root / dname
        exists = dpath.exists() and dpath.is_dir()
        if not exists:
            continue
        components.append({
            "name": dname,
            "paths": [str(dpath)],
            "category": "package",
            "flows": flows,
            "automation_status": "pipeline_auto" if referenced_in_main(dname) or dname in {"ingestion_engine", "retrieval_engine", "semantic_reranking"} else "library_only",
            "rootedness": "rooted_in_pipeline" if referenced_in_main(dname) or dname in {"ingestion_engine", "retrieval_engine", "semantic_reranking"} else "independent",
            "cli_invocable": False,
            "optional": False
        })

    # Files
    for fname, flows, optional in known_files:
        fpath = root / fname
        if not fpath.exists():
            continue
        text = _read_text_safe(fpath)
        cli = _has_main_guard(text)
        auto = referenced_in_main(fname.replace('.py','')) or fname == "main.py"
        automation = "pipeline_auto" if auto else ("both" if cli else "library_only")
        rooted = "rooted_in_pipeline" if auto else ("independent" if cli or optional else "library_only")
        components.append({
            "name": fname,
            "paths": [str(fpath)],
            "category": "module",
            "flows": flows,
            "automation_status": automation,
            "rootedness": rooted,
            "cli_invocable": cli,
            "optional": optional
        })

    # Add validate and demo scripts
    for script in validate_scripts:
        spath = root / script
        text = _read_text_safe(spath)
        components.append({
            "name": script,
            "paths": [str(spath)],
            "category": "validator",
            "flows": ["validation"],
            "automation_status": "explicit_cli",
            "rootedness": "independent",
            "cli_invocable": True,
            "optional": False
        })
    for script in demo_scripts:
        spath = root / script
        text = _read_text_safe(spath)
        components.append({
            "name": script,
            "paths": [str(spath)],
            "category": "demo",
            "flows": ["demo"],
            "automation_status": "explicit_cli",
            "rootedness": "independent",
            "cli_invocable": True,
            "optional": True
        })

    # High-level summary
    summary = {
        "counts": {
            "total": len(components),
            "packages": sum(1 for c in components if c["category"] == "package"),
            "modules": sum(1 for c in components if c["category"] == "module"),
            "validators": sum(1 for c in components if c["category"] == "validator"),
            "demos": sum(1 for c in components if c["category"] == "demo"),
        },
        "automation": {
            "pipeline_auto": sum(1 for c in components if c["automation_status"] == "pipeline_auto"),
            "both": sum(1 for c in components if c["automation_status"] == "both"),
            "explicit_cli": sum(1 for c in components if c.get("automation_status") == "explicit_cli"),
            "library_only": sum(1 for c in components if c["automation_status"] == "library_only"),
        }
    }

    return {
        "project_root": str(root),
        "overview": summary,
        "components_detected": components,
        "entrypoints": {
            "api_server": str(main_py) if main_py.exists() else None,
            "validate_scripts": validate_scripts,
            "demo_scripts": demo_scripts,
        },
        "notes": [
            "Heuristic static scan. Import graphs are approximated.",
            "pipeline_auto assumes main.py orchestrates ingestion/retrieval/scoring",
            "optional indicates non-critical extensions (e.g., acupuntura_institucional.py)"
        ],
        "timestamp": time.time(),
    }


def render_orchestration_human(inventory: Dict[str, Any]) -> str:
    lines = []
    ov = inventory.get("overview", {})
    counts = ov.get("counts", {})
    lines.append("COMPONENT ORCHESTRATION INVENTORY")
    lines.append("-" * 40)
    lines.append(f"Total components: {counts.get('total', 0)} (packages: {counts.get('packages',0)}, modules: {counts.get('modules',0)}, validators: {counts.get('validators',0)}, demos: {counts.get('demos',0)})")
    auto = ov.get("automation", {})
    lines.append(f"Automation: pipeline_auto={auto.get('pipeline_auto',0)}, both={auto.get('both',0)}, explicit_cli={auto.get('explicit_cli',0)}, library_only={auto.get('library_only',0)}")
    lines.append("")
    lines.append("Automated (rooted in pipeline):")
    for c in inventory.get("components_detected", []):
        if c.get("automation_status") == "pipeline_auto":
            lines.append(f"  - {c['name']} [{', '.join(c.get('flows', []))}] → rooted")
    lines.append("")
    lines.append("Explicit invocation (CLI/demos/validators):")
    for c in inventory.get("components_detected", []):
        if c.get("automation_status") == "explicit_cli" or (c.get("cli_invocable") and c.get("automation_status") != "pipeline_auto"):
            lines.append(f"  - {c['name']} [{', '.join(c.get('flows', []))}] → independent")
    lines.append("")
    lines.append("Optional extensions:")
    for c in inventory.get("components_detected", []):
        if c.get("optional"):
            lines.append(f"  - {c['name']} [{', '.join(c.get('flows', []))}] (optional)")
    lines.append("")
    lines.append("Notes:")
    for n in inventory.get("notes", []):
        lines.append(f"  - {n}")
    return "\n".join(lines)


async def main():
    """Main function for running system analysis"""
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # Simple CLI flag parsing
    argv = sys.argv[1:]
    args = set(argv)
    if "--orchestration" in args or "--orchestration-human" in args:
        # Optional: --root <path>
        project_root: Optional[str] = None
        if "--root" in argv:
            try:
                idx = argv.index("--root")
                project_root = argv[idx + 1]
            except Exception:
                project_root = None
        inv = build_orchestration_inventory(project_root=project_root)
        if "--orchestration-human" in args:
            print(render_orchestration_human(inv))
        else:
            print(json.dumps(inv, ensure_ascii=False, indent=2))
        return inv
    
    # Sample context for analysis
    context = {
        'components': {
            ComponentType.TEXT_PROCESSING: {
                'input_interface': ['raw_text', 'document_metadata'],
                'output_interface': ['processed_text', 'tokens', 'metadata']
            },
            ComponentType.EMBEDDING_GENERATION: {
                'input_interface': ['processed_text', 'metadata'],
                'output_interface': ['embeddings', 'metadata']
            },
            ComponentType.SEMANTIC_RETRIEVAL: {
                'input_interface': ['embeddings', 'query', 'metadata'],
                'output_interface': ['retrieved_documents', 'similarity_scores', 'metadata']
            },
            ComponentType.PDF_INGESTION: {},
            ComponentType.SCORING_MODULE: {},
            ComponentType.EVIDENCE_GENERATION: {},
            ComponentType.DISTRIBUTED_EXECUTION: {},
            ComponentType.EVIDENCE_TRACING: {}
        },
        'sample_input_metadata': {
            'document_id': 'doc_123',
            'source': 'test.pdf',
            'timestamp': 1640995200.0,
            'format_version': '1.0'
        },
        'sample_output_metadata': {
            'document_id': 'doc_123',
            'source': 'test.pdf',
            'timestamp': 1640995200.0,
            'format_version': '1.0'
        },
        'stage_formats': {
            'text_processing': {'format': 'json'},
            'embedding_generation': {'format': 'json'},
            'semantic_retrieval': {'format': 'json'}
        },
        'expected_format': 'json',
        'distributed_execution': {
            'load_balancing': {'enabled': True, 'validated': True},
            'fault_tolerance': {'enabled': True, 'validated': True},
            'task_distribution': {'enabled': True, 'validated': False},
            'result_aggregation': {'enabled': True, 'validated': True}
        },
        'scoring_engine': {
            'criteria': ['relevance', 'confidence', 'completeness', 'accuracy'],
            'weights': {'relevance': 0.4, 'confidence': 0.3, 'completeness': 0.2, 'accuracy': 0.1}
        },
        'evidence_tracing': {
            'source_tracking': {'enabled': True},
            'transformation_logging': {'enabled': True},
            'decision_audit': {'enabled': False},
            'lineage_preservation': {'enabled': True}
        }
    }
    
    # Run analysis
    engine = NLPSystemAnalysisEngine()
    results = await engine.run_analysis(context)
    
    # Generate and print report
    report = engine.generate_report(results)
    print(report)
    
    return results


if __name__ == "__main__":
    asyncio.run(main())