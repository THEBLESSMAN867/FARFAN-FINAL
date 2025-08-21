"""
Test suite for NLP System Analysis Module
"""

import asyncio
import pytest
import json
from unittest.mock import Mock, patch
from system_analysis import (
    NLPSystemAnalysisEngine,
    ArchitecturalCoherenceAnalyzer,
    DataFlowSymmetryAnalyzer,
    InteroperabilityValidator,
    ComponentType,
    AnalysisResult,
    DataFlowMetadata
)


class TestArchitecturalCoherenceAnalyzer:
    """Test architectural coherence analysis"""
    
    @pytest.fixture
    def analyzer(self):
        return ArchitecturalCoherenceAnalyzer()
    
    @pytest.fixture
    def complete_context(self):
        return {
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
            }
        }
    
    @pytest.mark.asyncio
    async def test_complete_dependency_check(self, analyzer, complete_context):
        """Test dependency checking with complete components"""
        reports = await analyzer._check_component_dependencies(complete_context)
        
        # All components should pass dependency check
        pass_reports = [r for r in reports if r.result == AnalysisResult.PASS]
        assert len(pass_reports) >= 5  # At least basic components should pass
        
        # Text processing should always pass (no dependencies)
        text_proc_reports = [r for r in reports if r.component == ComponentType.TEXT_PROCESSING]
        assert any(r.result == AnalysisResult.PASS for r in text_proc_reports)
    
    @pytest.mark.asyncio
    async def test_missing_dependencies(self, analyzer):
        """Test dependency checking with missing components"""
        incomplete_context = {
            'components': {
                ComponentType.EMBEDDING_GENERATION: {},  # Missing text processing dependency
            }
        }
        
        reports = await analyzer._check_component_dependencies(incomplete_context)
        
        # Should have failure for embedding generation due to missing text processing
        embedding_reports = [r for r in reports if r.component == ComponentType.EMBEDDING_GENERATION]
        assert any(r.result == AnalysisResult.FAIL for r in embedding_reports)
    
    @pytest.mark.asyncio
    async def test_interface_compatibility(self, analyzer, complete_context):
        """Test interface compatibility validation"""
        reports = await analyzer._validate_interface_compatibility(complete_context)
        
        # Components with proper interfaces should pass
        text_proc_reports = [r for r in reports if r.component == ComponentType.TEXT_PROCESSING]
        assert any(r.result == AnalysisResult.PASS for r in text_proc_reports)
    
    @pytest.mark.asyncio
    async def test_pipeline_flow_analysis(self, analyzer, complete_context):
        """Test pipeline flow analysis"""
        reports = await analyzer._analyze_pipeline_flow(complete_context)
        
        # Should detect complete pipeline flow
        flow_reports = [r for r in reports if r.test_name == "pipeline_flow_completeness"]
        assert len(flow_reports) > 0
        assert any(r.result in [AnalysisResult.PASS, AnalysisResult.WARNING] for r in flow_reports)


class TestDataFlowSymmetryAnalyzer:
    """Test data flow symmetry analysis"""
    
    @pytest.fixture
    def analyzer(self):
        return DataFlowSymmetryAnalyzer()
    
    @pytest.fixture
    def symmetric_context(self):
        return {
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
            'sample_input_data': {'content': 'test data'},
            'sample_output_data': {'source_content': {'content': 'test data'}}
        }
    
    @pytest.mark.asyncio
    async def test_metadata_propagation_success(self, analyzer, symmetric_context):
        """Test successful metadata propagation"""
        reports = await analyzer._check_metadata_propagation(symmetric_context)
        
        metadata_reports = [r for r in reports if r.test_name == "metadata_propagation"]
        assert len(metadata_reports) > 0
        assert any(r.result == AnalysisResult.PASS for r in metadata_reports)
    
    @pytest.mark.asyncio
    async def test_metadata_propagation_failure(self, analyzer):
        """Test metadata propagation failure"""
        asymmetric_context = {
            'sample_input_metadata': {
                'document_id': 'doc_123',
                'source': 'test.pdf',
                'timestamp': 1640995200.0,
                'format_version': '1.0'
            },
            'sample_output_metadata': {
                'document_id': 'doc_456',  # Different ID
                'source': 'test.pdf',
                'format_version': '2.0'    # Different version
            }
        }
        
        reports = await analyzer._check_metadata_propagation(asymmetric_context)
        
        metadata_reports = [r for r in reports if r.test_name == "metadata_propagation"]
        assert any(r.result in [AnalysisResult.FAIL, AnalysisResult.WARNING] for r in metadata_reports)
    
    @pytest.mark.asyncio
    async def test_format_standardization(self, analyzer, symmetric_context):
        """Test format standardization validation"""
        reports = await analyzer._validate_format_standardization(symmetric_context)
        
        format_reports = [r for r in reports if r.test_name == "format_standardization"]
        assert len(format_reports) > 0
        assert any(r.result == AnalysisResult.PASS for r in format_reports)
    
    @pytest.mark.asyncio
    async def test_data_integrity(self, analyzer, symmetric_context):
        """Test data integrity verification"""
        reports = await analyzer._verify_data_integrity(symmetric_context)
        
        integrity_reports = [r for r in reports if r.test_name == "data_integrity"]
        assert len(integrity_reports) > 0
        # Should pass or warn (transformation is expected)
        assert any(r.result in [AnalysisResult.PASS, AnalysisResult.WARNING] for r in integrity_reports)


class TestInteroperabilityValidator:
    """Test interoperability validation"""
    
    @pytest.fixture
    def validator(self):
        return InteroperabilityValidator()
    
    @pytest.fixture
    def interop_context(self):
        return {
            'distributed_execution': {
                'load_balancing': {'enabled': True, 'validated': True},
                'fault_tolerance': {'enabled': True, 'validated': True},
                'task_distribution': {'enabled': True, 'validated': True},
                'result_aggregation': {'enabled': True, 'validated': True}
            },
            'scoring_engine': {
                'criteria': ['relevance', 'confidence', 'completeness', 'accuracy'],
                'weights': {'relevance': 0.4, 'confidence': 0.3, 'completeness': 0.2, 'accuracy': 0.1}
            },
            'evidence_tracing': {
                'source_tracking': {'enabled': True},
                'transformation_logging': {'enabled': True},
                'decision_audit': {'enabled': True},
                'lineage_preservation': {'enabled': True}
            }
        }
    
    @pytest.mark.asyncio
    async def test_distributed_coordination(self, validator, interop_context):
        """Test distributed execution coordination validation"""
        reports = await validator._validate_distributed_coordination(interop_context)
        
        # Should have reports for all coordination aspects
        coordination_tests = ['load_balancing', 'fault_tolerance', 'task_distribution', 'result_aggregation']
        for test in coordination_tests:
            coord_reports = [r for r in reports if f"coordination_{test}" in r.test_name]
            assert len(coord_reports) > 0
    
    @pytest.mark.asyncio
    async def test_scoring_integration(self, validator, interop_context):
        """Test scoring engine integration"""
        reports = await validator._check_scoring_integration(interop_context)
        
        # Check criteria integration
        criteria_reports = [r for r in reports if r.test_name == "scoring_criteria_integration"]
        assert len(criteria_reports) > 0
        assert any(r.result == AnalysisResult.PASS for r in criteria_reports)
        
        # Check weight normalization
        weight_reports = [r for r in reports if r.test_name == "weight_normalization"]
        assert len(weight_reports) > 0
        assert any(r.result == AnalysisResult.PASS for r in weight_reports)
    
    @pytest.mark.asyncio
    async def test_evidence_tracing(self, validator, interop_context):
        """Test evidence tracing system"""
        reports = await validator._verify_evidence_tracing(interop_context)
        
        # Should have reports for all tracing features
        tracing_features = ['source_tracking', 'transformation_logging', 'decision_audit', 'lineage_preservation']
        for feature in tracing_features:
            trace_reports = [r for r in reports if f"tracing_{feature}" in r.test_name]
            assert len(trace_reports) > 0


class TestNLPSystemAnalysisEngine:
    """Test the main analysis engine"""
    
    @pytest.fixture
    def engine(self):
        return NLPSystemAnalysisEngine()
    
    @pytest.fixture
    def full_context(self):
        return {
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
                'task_distribution': {'enabled': True, 'validated': True},
                'result_aggregation': {'enabled': True, 'validated': True}
            },
            'scoring_engine': {
                'criteria': ['relevance', 'confidence', 'completeness', 'accuracy'],
                'weights': {'relevance': 0.4, 'confidence': 0.3, 'completeness': 0.2, 'accuracy': 0.1}
            },
            'evidence_tracing': {
                'source_tracking': {'enabled': True},
                'transformation_logging': {'enabled': True},
                'decision_audit': {'enabled': True},
                'lineage_preservation': {'enabled': True}
            }
        }
    
    @pytest.mark.asyncio
    async def test_run_full_analysis(self, engine, full_context):
        """Test running full system analysis"""
        results = await engine.run_analysis(full_context)
        
        # Check structure of results
        assert 'summary' in results
        assert 'reports' in results
        assert 'timestamp' in results
        
        # Check summary structure
        summary = results['summary']
        assert 'total_tests' in summary
        assert 'passed' in summary
        assert 'failed' in summary
        assert 'warnings' in summary
        assert 'skipped' in summary
        assert 'analyzers' in summary
        
        # Should have run multiple tests
        assert summary['total_tests'] > 0
        
        # Should have reports from all analyzers
        assert len(summary['analyzers']) == 3
        
    def test_generate_report(self, engine):
        """Test report generation"""
        sample_results = {
            'summary': {
                'total_tests': 10,
                'passed': 7,
                'failed': 2,
                'warnings': 1,
                'skipped': 0,
                'analyzers': {
                    'architectural_coherence': {'passed': 3, 'failed': 1, 'warnings': 0, 'skipped': 0},
                    'data_flow_symmetry': {'passed': 2, 'failed': 1, 'warnings': 1, 'skipped': 0},
                    'interoperability': {'passed': 2, 'failed': 0, 'warnings': 0, 'skipped': 0}
                }
            },
            'reports': [
                Mock(component=ComponentType.TEXT_PROCESSING, test_name='test1', 
                     result=AnalysisResult.PASS, message='Test passed'),
                Mock(component=ComponentType.EMBEDDING_GENERATION, test_name='test2', 
                     result=AnalysisResult.FAIL, message='Test failed'),
            ],
            'timestamp': 1640995200.0
        }
        
        report = engine.generate_report(sample_results)
        
        # Check report contains key sections
        assert "NLP SYSTEM COMPREHENSIVE ANALYSIS REPORT" in report
        assert "OVERALL SUMMARY:" in report
        assert "DETAILED RESULTS:" in report
        assert "Success Rate:" in report
        
        # Check statistics are included
        assert "Total Tests: 10" in report
        assert "Passed: 7" in report
        assert "Failed: 2" in report


# Integration tests
class TestIntegration:
    """Integration tests for the complete system"""
    
    @pytest.mark.asyncio
    async def test_end_to_end_analysis(self):
        """Test complete end-to-end analysis"""
        engine = NLPSystemAnalysisEngine()
        
        # Create realistic context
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
                ComponentType.PDF_INGESTION: {},
                ComponentType.EVIDENCE_GENERATION: {}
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
                'embedding_generation': {'format': 'json'}
            },
            'expected_format': 'json',
            'distributed_execution': {
                'load_balancing': {'enabled': True, 'validated': True}
            },
            'scoring_engine': {
                'criteria': ['relevance', 'confidence'],
                'weights': {'relevance': 0.6, 'confidence': 0.4}
            },
            'evidence_tracing': {
                'source_tracking': {'enabled': True}
            }
        }
        
        # Run analysis
        results = await engine.run_analysis(context)
        
        # Generate report
        report = engine.generate_report(results)
        
        # Verify we get meaningful results
        assert results['summary']['total_tests'] > 0
        assert len(report) > 100  # Should be a substantial report
        
        # Should have results from all analyzers
        assert len(results['summary']['analyzers']) == 3


if __name__ == "__main__":
    pytest.main([__file__, "-v"])