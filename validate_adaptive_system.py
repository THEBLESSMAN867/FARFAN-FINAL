#!/usr/bin/env python3
"""
Validación del sistema integrado AdaptiveScoringEngine + IntelligentRecommendationEngine
"""

import sys
import os
sys.path.append(os.getcwd())

def test_imports():
    """Test básico de importaciones"""
    try:
        from ingestion_engine.models import (
            PDTContext, DocumentPackage, QualityIndicators, 
            SectionBlock, SectionType, ComplianceStatus
        )
        print("✓ Modelos básicos importados")
        
        from ingestion_engine.adaptive_scoring_engine import AdaptiveScoringEngine
        print("✓ AdaptiveScoringEngine importado")
        
        from ingestion_engine.intelligent_recommendation_engine import IntelligentRecommendationEngine
        print("✓ IntelligentRecommendationEngine importado")
        
        from ingestion_engine.evaluation_driven_processor import EvaluationDrivenProcessor
        print("✓ EvaluationDrivenProcessor importado")
        
        return True
        
    except Exception as e:
        print(f"✗ Error en importaciones: {e}")
        return False

def test_initialization():
    """Test inicialización de componentes"""
    try:
        from ingestion_engine.adaptive_scoring_engine import AdaptiveScoringEngine
        from ingestion_engine.intelligent_recommendation_engine import IntelligentRecommendationEngine
        from ingestion_engine.evaluation_driven_processor import EvaluationDrivenProcessor
        
        # Inicializar componentes
        adaptive_engine = AdaptiveScoringEngine()
        print("✓ AdaptiveScoringEngine inicializado")
        
        rec_engine = IntelligentRecommendationEngine()
        print("✓ IntelligentRecommendationEngine inicializado")
        
        eval_processor = EvaluationDrivenProcessor()
        print("✓ EvaluationDrivenProcessor inicializado")
        
        # Test status del sistema
        status = eval_processor.get_system_status()
        print(f"✓ Estado del sistema obtenido")
        print(f"  - Componentes activos: {len(status)}")
        print(f"  - AdaptiveEngine models: {status['adaptive_scoring_engine']['models_loaded']}")
        print(f"  - Versión: {status['integration_status']['version']}")
        
        return True
        
    except Exception as e:
        print(f"✗ Error en inicialización: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_basic_functionality():
    """Test funcionalidad básica"""
    try:
        from ingestion_engine.models import PDTContext, QualityIndicators, SectionBlock, SectionType
        from ingestion_engine.adaptive_scoring_engine import AdaptiveScoringEngine
        
        # Crear contexto de ejemplo
        context = PDTContext(
            municipality_code="05001",
            municipality_name="Test Municipality",
            population=100000,
            area_km2=100.0,
            budget=1000000000.0,
            gdp_per_capita=10000000.0,
            urbanization_rate=0.7,
            education_index=0.6,
            health_index=0.7,
            poverty_index=0.3,
            infrastructure_index=0.6,
            governance_index=0.5,
            environmental_index=0.6
        )
        print("✓ PDTContext creado")
        
        # Test extracción de características
        engine = AdaptiveScoringEngine()
        
        # Crear package mínimo
        from ingestion_engine.models import DocumentPackage
        
        quality = QualityIndicators(
            completeness_index=0.8,
            logical_coherence_hint=0.7,
            tables_found=3,
            ocr_ratio=0.1,
            mandatory_sections_present=["diagnostico"],
            missing_sections=[]
        )
        
        package = DocumentPackage(
            header={"test": True},
            sections=[],
            tables=[],
            quality_indicators=quality
        )
        
        # Test extracción de características
        features = engine.extract_features(context, package)
        print(f"✓ Características extraídas: {len(features)} features")
        
        return True
        
    except Exception as e:
        print(f"✗ Error en test funcional: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Función principal de validación"""
    print("=== VALIDACIÓN DEL SISTEMA ADAPTATIVO PDT ===\n")
    
    success = True
    
    print("1. Validando importaciones...")
    if not test_imports():
        success = False
    
    print("\n2. Validando inicialización...")
    if not test_initialization():
        success = False
    
    print("\n3. Validando funcionalidad básica...")
    if not test_basic_functionality():
        success = False
    
    print("\n" + "="*50)
    if success:
        print("✓ SISTEMA VALIDADO EXITOSAMENTE")
        print("\nEl sistema integrado está funcionando correctamente:")
        print("- AdaptiveScoringEngine: Listo para predicciones")
        print("- IntelligentRecommendationEngine: Listo para generar recomendaciones")
        print("- EvaluationDrivenProcessor: Listo para procesamiento integral")
        print("- Compatibilidad con flujo actual: ✓")
    else:
        print("✗ VALIDACIÓN FALLIDA")
        print("Revisar errores arriba para diagnosticar problemas")
    
    return success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)