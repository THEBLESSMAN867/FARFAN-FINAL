"""
Test suite for DNP Question Mapping System
Tests the comprehensive mapping functionality and validation
"""

import pytest
import tempfile
import json
import os
from unittest.mock import patch, MagicMock

from src.mapping import (
    DNPQuestionMappingSystem,
    QuestionMapping,
    ValidationResult,
    DNPValueChainPosition,
    DecalogoPoint
)
from src.validation import (
    MappingValidator,
    ComprehensiveValidationResult,
    ValidationSeverity,
    ValidationIssue
)
from src.catalog import (
    QuestionCatalogSystem,
    ImportResult,
    ImportStatus,
    ImportFormat
)


class TestDNPQuestionMappingSystem:
    """Test DNP Question Mapping System"""
    
    def setup_method(self):
        """Setup test environment"""
        self.mapping_system = DNPQuestionMappingSystem()
    
    def test_initialization(self):
        """Test system initializes with default mappings"""
        assert len(self.mapping_system.mappings) > 0
        assert "Q1" in self.mapping_system.mappings
        assert "D1" in self.mapping_system.mappings
        
    def test_get_mapping(self):
        """Test retrieving individual mappings"""
        mapping = self.mapping_system.get_mapping("Q1")
        assert mapping is not None
        assert mapping.question_id == "Q1"
        assert mapping.dimension_id == "DE1"
        
    def test_get_mappings_by_dimension(self):
        """Test filtering mappings by dimension"""
        de1_mappings = self.mapping_system.get_mappings_by_dimension("DE1")
        assert len(de1_mappings) > 0
        assert all(m.dimension_id == "DE1" for m in de1_mappings)
        
    def test_get_mappings_by_decalogo_point(self):
        """Test filtering mappings by Decálogo point"""
        vida_seguridad_mappings = self.mapping_system.get_mappings_by_decalogo_point(DecalogoPoint.VIDA_SEGURIDAD)
        assert len(vida_seguridad_mappings) > 0
        assert all(m.decalogo_point == DecalogoPoint.VIDA_SEGURIDAD for m in vida_seguridad_mappings)
        
    def test_get_mappings_by_value_chain_position(self):
        """Test filtering mappings by value chain position"""
        products_mappings = self.mapping_system.get_mappings_by_value_chain_position(DNPValueChainPosition.PRODUCTS)
        assert len(products_mappings) > 0
        assert all(m.value_chain_position == DNPValueChainPosition.PRODUCTS for m in products_mappings)
        
    def test_update_mapping(self):
        """Test updating existing mappings"""
        original_mapping = self.mapping_system.get_mapping("Q1")
        original_point = original_mapping.decalogo_point
        
        # Update to a different point
        new_point = DecalogoPoint.SALUD
        self.mapping_system.update_mapping("Q1", new_point, DNPValueChainPosition.RESULTS)
        
        updated_mapping = self.mapping_system.get_mapping("Q1")
        assert updated_mapping.decalogo_point == new_point
        assert updated_mapping.value_chain_position == DNPValueChainPosition.RESULTS
        
    def test_validate_mappings(self):
        """Test mapping validation"""
        result = self.mapping_system.validate_mappings()
        assert isinstance(result, ValidationResult)
        # With default mappings, validation should pass
        assert result.is_valid
        
    def test_export_mappings(self):
        """Test exporting mappings to JSON"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            temp_file = f.name
        
        try:
            self.mapping_system.export_mappings(temp_file)
            
            with open(temp_file, 'r', encoding='utf-8') as f:
                exported_data = json.load(f)
            
            assert len(exported_data) > 0
            assert "Q1" in exported_data
            assert "decalogo_point" in exported_data["Q1"]
            assert "value_chain_position" in exported_data["Q1"]
            
        finally:
            os.unlink(temp_file)
            
    def test_import_mappings(self):
        """Test importing mappings from JSON"""
        # Create test data
        test_data = {
            "TEST1": {
                "dimension_id": "DE1",
                "decalogo_point": 1,
                "value_chain_position": "products",
                "question_text": "Test question 1?",
                "expected_evidence": "Test evidence for question 1",
                "mandatory": True,
                "weight": 1.0
            },
            "TEST2": {
                "dimension_id": "DE2",
                "decalogo_point": 2,
                "value_chain_position": "inputs",
                "question_text": "Test question 2?",
                "expected_evidence": "Test evidence for question 2",
                "mandatory": False,
                "weight": 0.8
            }
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(test_data, f)
            temp_file = f.name
        
        try:
            result = self.mapping_system.import_mappings(temp_file)
            assert result.is_valid
            
            # Check imported mappings
            test1_mapping = self.mapping_system.get_mapping("TEST1")
            assert test1_mapping is not None
            assert test1_mapping.decalogo_point == DecalogoPoint.VIDA_SEGURIDAD
            assert test1_mapping.value_chain_position == DNPValueChainPosition.PRODUCTS
            
        finally:
            os.unlink(temp_file)
            
    def test_get_mapping_statistics(self):
        """Test mapping statistics generation"""
        stats = self.mapping_system.get_mapping_statistics()
        
        assert "total_questions" in stats
        assert "by_dimension" in stats
        assert "by_decalogo_point" in stats
        assert "by_value_chain_position" in stats
        
        assert stats["total_questions"] > 0
        assert len(stats["by_dimension"]) == 4  # DE1, DE2, DE3, DE4


class TestMappingValidator:
    """Test Mapping Validator"""
    
    def setup_method(self):
        """Setup test environment"""
        self.mapping_system = DNPQuestionMappingSystem()
        self.validator = MappingValidator(self.mapping_system)
    
    def test_comprehensive_validation(self):
        """Test comprehensive validation"""
        result = self.validator.validate_comprehensive()
        
        assert isinstance(result, ComprehensiveValidationResult)
        assert isinstance(result.is_valid, bool)
        assert isinstance(result.overall_score, float)
        assert 0 <= result.overall_score <= 100
        
    def test_validate_question_before_use(self):
        """Test individual question validation before pipeline use"""
        # Test valid question
        result = self.validator.validate_question_before_use("Q1")
        assert isinstance(result, bool)
        
        # Test invalid question
        result = self.validator.validate_question_before_use("NONEXISTENT")
        assert result is False
        
    def test_generate_validation_report(self):
        """Test validation report generation"""
        validation_result = self.validator.validate_comprehensive()
        report = self.validator.generate_validation_report(validation_result)
        
        assert isinstance(report, str)
        assert "DNP Question Mapping Validation Report" in report
        assert "Overall Score:" in report


class TestQuestionCatalogSystem:
    """Test Question Catalog System"""
    
    def setup_method(self):
        """Setup test environment"""
        self.catalog_system = QuestionCatalogSystem()
    
    def test_initialization(self):
        """Test catalog system initialization"""
        assert self.catalog_system.mapping_system is not None
        assert self.catalog_system.validator is not None
        assert isinstance(self.catalog_system.catalog, dict)
        
    def test_import_requirements_initialization(self):
        """Test import requirements are properly initialized"""
        requirements = self.catalog_system.import_requirements
        
        assert "required_fields" in requirements
        assert "optional_fields" in requirements
        assert "field_validations" in requirements
        assert "dimension_specific_rules" in requirements
        
        assert "question_id" in requirements["required_fields"]
        assert "decalogo_point" in requirements["required_fields"]
        assert "value_chain_position" in requirements["required_fields"]
        
    def test_import_questions_from_json_valid(self):
        """Test importing valid questions from JSON"""
        test_questions = {
            "questions": [
                {
                    "question_id": "TEST_Q1",
                    "dimension_id": "DE1",
                    "question_text": "Test question 1?",
                    "expected_evidence": "Detailed test evidence for question 1 with sufficient length",
                    "decalogo_point": 1,
                    "value_chain_position": "products",
                    "mandatory": True,
                    "weight": 1.0
                },
                {
                    "question_id": "TEST_Q2",
                    "dimension_id": "DE2",
                    "question_text": "Test question 2?",
                    "expected_evidence": "Detailed test evidence for question 2 with sufficient length",
                    "decalogo_point": 2,
                    "value_chain_position": "inputs",
                    "mandatory": False,
                    "weight": 0.8
                }
            ]
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(test_questions, f)
            temp_file = f.name
        
        try:
            result = self.catalog_system.import_questions_from_json(temp_file, validate_immediately=True)
            
            assert result.status in [ImportStatus.SUCCESS, ImportStatus.PARTIAL]
            assert result.imported_count == 2
            assert result.error_count == 0
            
            # Check catalog was updated
            assert "TEST_Q1" in self.catalog_system.catalog
            assert "TEST_Q2" in self.catalog_system.catalog
            
        finally:
            os.unlink(temp_file)
    
    def test_import_questions_from_json_invalid(self):
        """Test importing invalid questions from JSON"""
        test_questions = {
            "questions": [
                {
                    "question_id": "INVALID_Q1",
                    # Missing required fields
                    "dimension_id": "DE1",
                    "question_text": "Test question?",
                    # Missing expected_evidence, decalogo_point, value_chain_position
                },
                {
                    "question_id": "INVALID_Q2",
                    "dimension_id": "INVALID_DIMENSION",  # Invalid dimension
                    "question_text": "Test question 2?",
                    "expected_evidence": "Test evidence",
                    "decalogo_point": 15,  # Invalid point (> 11)
                    "value_chain_position": "invalid_position"  # Invalid position
                }
            ]
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(test_questions, f)
            temp_file = f.name
        
        try:
            result = self.catalog_system.import_questions_from_json(temp_file, validate_immediately=True)
            
            assert result.status == ImportStatus.FAILED
            assert result.imported_count == 0
            assert result.error_count > 0
            assert len(result.errors) > 0
            
        finally:
            os.unlink(temp_file)
    
    def test_export_catalog_template(self):
        """Test exporting catalog template"""
        with tempfile.NamedTemporaryFile(suffix='.json', delete=False) as f:
            temp_file = f.name
        
        try:
            self.catalog_system.export_catalog_template(temp_file, ImportFormat.JSON)
            
            with open(temp_file, 'r', encoding='utf-8') as f:
                template_data = json.load(f)
            
            assert "questions" in template_data
            assert len(template_data["questions"]) > 0
            
            # Check required fields are present
            first_question = template_data["questions"][0]
            for field in self.catalog_system.import_requirements["required_fields"]:
                assert field in first_question
                
        finally:
            os.unlink(temp_file)
    
    def test_validate_catalog_integrity(self):
        """Test catalog integrity validation"""
        result = self.catalog_system.validate_catalog_integrity()
        
        assert isinstance(result, ComprehensiveValidationResult)
        assert isinstance(result.is_valid, bool)
        
    def test_validate_question_before_pipeline_use(self):
        """Test question validation before pipeline use"""
        # Add a test question to catalog
        test_questions = {
            "questions": [
                {
                    "question_id": "PIPELINE_TEST",
                    "dimension_id": "DE1",
                    "question_text": "Pipeline test question?",
                    "expected_evidence": "Detailed evidence for pipeline testing with sufficient content length",
                    "decalogo_point": 1,
                    "value_chain_position": "products",
                    "mandatory": True,
                    "weight": 1.0
                }
            ]
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(test_questions, f)
            temp_file = f.name
        
        try:
            self.catalog_system.import_questions_from_json(temp_file, validate_immediately=False)
            
            # Test validation
            result = self.catalog_system.validate_question_before_pipeline_use("PIPELINE_TEST")
            assert isinstance(result, bool)
            
            # Test non-existent question
            result = self.catalog_system.validate_question_before_pipeline_use("NONEXISTENT")
            assert result is False
            
        finally:
            os.unlink(temp_file)
    
    def test_get_questions_by_filters(self):
        """Test filtering questions by various criteria"""
        # Add test questions
        test_questions = {
            "questions": [
                {
                    "question_id": "FILTER_TEST_1",
                    "dimension_id": "DE1",
                    "question_text": "Filter test 1?",
                    "expected_evidence": "Test evidence with adequate length for filtering tests",
                    "decalogo_point": 1,
                    "value_chain_position": "products",
                    "mandatory": True,
                    "weight": 1.0
                },
                {
                    "question_id": "FILTER_TEST_2", 
                    "dimension_id": "DE2",
                    "question_text": "Filter test 2?",
                    "expected_evidence": "Test evidence with adequate length for filtering tests",
                    "decalogo_point": 2,
                    "value_chain_position": "inputs",
                    "mandatory": False,
                    "weight": 0.8
                }
            ]
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(test_questions, f)
            temp_file = f.name
        
        try:
            self.catalog_system.import_questions_from_json(temp_file, validate_immediately=False)
            
            # Test dimension filtering
            de1_questions = self.catalog_system.get_questions_by_dimension("DE1")
            assert any(q.question_id == "FILTER_TEST_1" for q in de1_questions)
            
            # Test Decálogo point filtering
            point1_questions = self.catalog_system.get_questions_by_decalogo_point(1)
            assert any(q.question_id == "FILTER_TEST_1" for q in point1_questions)
            
            # Test value chain position filtering
            products_questions = self.catalog_system.get_questions_by_value_chain_position("products")
            assert any(q.question_id == "FILTER_TEST_1" for q in products_questions)
            
        finally:
            os.unlink(temp_file)
    
    def test_get_catalog_statistics(self):
        """Test catalog statistics generation"""
        stats = self.catalog_system.get_catalog_statistics()
        
        assert "total_questions" in stats
        assert "by_dimension" in stats
        assert "by_decalogo_point" in stats
        assert "by_value_chain_position" in stats
        assert "by_mandatory" in stats
        assert "weight_distribution" in stats
        assert "completeness" in stats
        
        # With empty catalog initially, stats should reflect that
        assert stats["total_questions"] >= 0


class TestIntegrationScenarios:
    """Test integration scenarios between mapping, validation, and catalog systems"""
    
    def setup_method(self):
        """Setup test environment"""
        self.catalog_system = QuestionCatalogSystem()
    
    def test_end_to_end_import_and_validate(self):
        """Test complete import and validation workflow"""
        # Create comprehensive test data covering all dimensions and points
        test_questions = {
            "questions": [
                # DE1 questions
                {
                    "question_id": "E2E_Q1",
                    "dimension_id": "DE1",
                    "question_text": "¿El PDT define productos medibles alineados con la prioridad de seguridad?",
                    "expected_evidence": "Listado exhaustivo de productos concretos y medibles con valor meta cuantificable para seguridad ciudadana",
                    "decalogo_point": 1,
                    "value_chain_position": "products",
                    "mandatory": True,
                    "weight": 1.2
                },
                # DE2 questions  
                {
                    "question_id": "E2E_D1",
                    "dimension_id": "DE2",
                    "question_text": "Línea base 2023 con fuente citada para indicadores de salud",
                    "expected_evidence": "Tabla o gráfico con valor de 2023 + referencia de fuente oficial como SISPRO o DANE",
                    "decalogo_point": 4,
                    "value_chain_position": "inputs",
                    "mandatory": True,
                    "weight": 1.0,
                    "subdimension": "2.1_diagnostico"
                },
                # DE3 questions
                {
                    "question_id": "E2E_G1",
                    "dimension_id": "DE3",
                    "question_text": "¿Existe identificación de fuentes de financiación diversificadas para programas ambientales?",
                    "expected_evidence": "Listado detallado de fuentes: Recursos propios, SGR, PGN, cooperación internacional para ambiente",
                    "decalogo_point": 3,
                    "value_chain_position": "inputs",
                    "mandatory": True,
                    "weight": 1.0
                },
                # DE4 questions
                {
                    "question_id": "E2E_CV1",
                    "dimension_id": "DE4",
                    "question_text": "Diagnóstico con línea base y brechas claras para derechos de niñez",
                    "expected_evidence": "Diagnóstico completo con datos de línea base y identificación detallada de brechas para protección de niñez",
                    "decalogo_point": 6,
                    "value_chain_position": "inputs",
                    "mandatory": True,
                    "weight": 1.0
                }
            ]
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(test_questions, f)
            temp_file = f.name
        
        try:
            # Step 1: Import questions
            import_result = self.catalog_system.import_questions_from_json(temp_file, validate_immediately=True)
            
            assert import_result.status in [ImportStatus.SUCCESS, ImportStatus.PARTIAL]
            assert import_result.imported_count == 4
            
            # Step 2: Validate catalog integrity
            validation_result = self.catalog_system.validate_catalog_integrity()
            
            assert isinstance(validation_result, ComprehensiveValidationResult)
            assert validation_result.overall_score > 0
            
            # Step 3: Validate individual questions for pipeline use
            for question_id in ["E2E_Q1", "E2E_D1", "E2E_G1", "E2E_CV1"]:
                is_valid = self.catalog_system.validate_question_before_pipeline_use(question_id)
                assert isinstance(is_valid, bool)
            
            # Step 4: Test filtering and retrieval
            de1_questions = self.catalog_system.get_questions_by_dimension("DE1")
            assert len([q for q in de1_questions if q.question_id.startswith("E2E_")]) >= 1
            
            salud_questions = self.catalog_system.get_questions_by_decalogo_point(4)
            assert len([q for q in salud_questions if q.question_id.startswith("E2E_")]) >= 1
            
            # Step 5: Generate reports
            import_report = self.catalog_system.generate_import_report(import_result)
            validation_report = self.catalog_system.validator.generate_validation_report(validation_result)
            
            assert isinstance(import_report, str)
            assert isinstance(validation_report, str)
            assert "Question Catalog Import Report" in import_report
            assert "DNP Question Mapping Validation Report" in validation_report
            
        finally:
            os.unlink(temp_file)
    
    def test_error_handling_and_recovery(self):
        """Test error handling and recovery mechanisms"""
        # Create data with various types of errors
        problematic_data = {
            "questions": [
                # Valid question
                {
                    "question_id": "VALID_Q1",
                    "dimension_id": "DE1",
                    "question_text": "Valid question?",
                    "expected_evidence": "Valid evidence with sufficient detail and length",
                    "decalogo_point": 1,
                    "value_chain_position": "products",
                    "mandatory": True,
                    "weight": 1.0
                },
                # Missing required fields
                {
                    "question_id": "INVALID_Q1",
                    "dimension_id": "DE1"
                    # Missing other required fields
                },
                # Invalid values
                {
                    "question_id": "INVALID_Q2",
                    "dimension_id": "INVALID_DIM",
                    "question_text": "Invalid question?",
                    "expected_evidence": "Evidence",
                    "decalogo_point": 99,
                    "value_chain_position": "invalid_position",
                    "weight": -1.0
                },
                # Another valid question
                {
                    "question_id": "VALID_Q2",
                    "dimension_id": "DE2",
                    "question_text": "Another valid question?",
                    "expected_evidence": "Another valid evidence with sufficient detail",
                    "decalogo_point": 2,
                    "value_chain_position": "inputs",
                    "mandatory": False,
                    "weight": 0.8
                }
            ]
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(problematic_data, f)
            temp_file = f.name
        
        try:
            result = self.catalog_system.import_questions_from_json(temp_file, validate_immediately=True)
            
            # Should be partial success - some valid, some invalid
            assert result.status == ImportStatus.PARTIAL
            assert result.imported_count == 2  # Two valid questions
            assert result.error_count == 2     # Two invalid questions
            assert len(result.errors) > 0
            
            # Valid questions should be in catalog
            assert "VALID_Q1" in self.catalog_system.catalog
            assert "VALID_Q2" in self.catalog_system.catalog
            
            # Invalid questions should not be in catalog
            assert "INVALID_Q1" not in self.catalog_system.catalog
            assert "INVALID_Q2" not in self.catalog_system.catalog
            
        finally:
            os.unlink(temp_file)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])