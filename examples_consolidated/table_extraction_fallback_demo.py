"""
Demostración del sistema de fallback de extracción de tablas
"""

import logging
from pathlib import Path
import tempfile
import sys
import os

# Agregar el directorio padre al path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Configurar logging para ver el sistema de fallback en acción
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

from ingestion_engine.table_extractor import TableExtractor


def create_sample_table_image():
    """Crea una representación simulada de imagen para testing (sin PIL)"""
    # En lugar de crear una imagen real, simulamos una estructura
    # que represente una tabla para demostrar el concepto
    
    class MockImage:
        def __init__(self):
            self.width = 400
            self.height = 300
            self.mode = 'RGB'
            
        def crop(self, box):
            return MockImage()
    
    return MockImage()


def demo_fallback_system():
    """Demuestra el sistema de fallback de extracción"""
    print("🚀 Demostración del Sistema de Fallback de Extracción de Tablas")
    print("=" * 60)
    
    # Inicializar extractor
    extractor = TableExtractor()
    print("✅ TableExtractor inicializado")
    
    # Mostrar configuración de fallback
    print("\n📋 Configuración de Fallback:")
    config = extractor.fallback_config
    for key, value in config.items():
        print(f"  {key}: {value}")
    
    # Demo 1: Activación con tablas vacías
    print("\n🧪 Demo 1: Activación con resultado vacío")
    empty_tables = []
    quality = extractor._evaluate_extraction_quality(empty_tables)
    should_activate = extractor._should_activate_fallback(empty_tables, quality)
    print(f"  📊 Calidad evaluada: {quality}")
    print(f"  🔄 ¿Activar fallback?: {'SÍ' if should_activate else 'NO'}")
    
    # Demo 2: Parsing de texto OCR
    print("\n🧪 Demo 2: Parsing de texto OCR")
    sample_texts = [
        "Nombre\tEdad\tCiudad\nJuan\t25\tBogotá\nMaría\t30\tMedellín",
        "Concepto | Valor | Porcentaje\nEducación | 1000000 | 30%\nSalud | 800000 | 24%",
        "Datos mal formateados\nSin estructura clara",
        ""
    ]
    
    for i, text in enumerate(sample_texts, 1):
        print(f"  📝 Texto {i}: {text[:50]}{'...' if len(text) > 50 else ''}")
        df = extractor._parse_ocr_text_to_dataframe(text)
        if not df.empty:
            print(f"    ✅ Parseado: {len(df)} filas, {len(df.columns)} columnas")
            print(f"    📋 Columnas: {list(df.columns)}")
        else:
            print("    ❌ No se pudo parsear (texto mal formateado)")
        print()
    
    # Demo 3: Calidad de extracción
    print("\n🧪 Demo 3: Evaluación de calidad")
    
    # Simular tablas con diferentes calidades
    import pandas as pd
    from ingestion_engine.models import TableArtifact
    
    # Tabla de alta calidad
    good_df = pd.DataFrame({
        'Municipio': ['Bogotá', 'Medellín', 'Cali'],
        'Población': [7500000, 2500000, 2200000],
        'Presupuesto': [15000, 8000, 7500]
    })
    good_table = TableArtifact("good", "camelot", 1, good_df, quality_score=0.95)
    
    # Tabla de baja calidad
    poor_df = pd.DataFrame({
        'Col1': [None, 'Dato1', None],
        'Col2': [None, None, 'Dato2'],
        'Col3': [None, None, None]
    })
    poor_table = TableArtifact("poor", "tabula", 2, poor_df, quality_score=0.15)
    
    for table, label in [(good_table, "Alta calidad"), (poor_table, "Baja calidad")]:
        quality = extractor._evaluate_extraction_quality([table])
        should_activate = extractor._should_activate_fallback([table], quality)
        
        print(f"  📊 {label}:")
        print(f"    Confianza: {quality['confidence_score']:.3f}")
        print(f"    Completitud: {quality['completeness_score']:.3f}")
        print(f"    Estructura: {quality['structure_score']:.3f}")
        print(f"    🔄 Activar fallback: {'SÍ' if should_activate else 'NO'}")
        print()
    
    # Demo 4: Merge de resultados
    print("\n🧪 Demo 4: Estrategia de merge de resultados")
    extraction_log = {}
    
    merged_results = extractor._merge_extraction_results([good_table], [poor_table], extraction_log)
    print(f"  📋 Resultados primarios: 1 tabla (calidad {good_table.quality_score})")
    print(f"  🔄 Resultados fallback: 1 tabla (calidad {poor_table.quality_score})")
    print(f"  🎯 Resultado final: {len(merged_results)} tabla(s)")
    print(f"  📊 Log de extracción: {extraction_log}")
    
    # Demo 5: Estadísticas del sistema
    print("\n📈 Demo 5: Estadísticas del sistema")
    
    # Simular algunas operaciones
    extractor.extraction_stats['total_extractions'] = 20
    extractor.extraction_stats['fallback_activated'] = 6
    extractor.extraction_stats['ocr_fallback_success'] = 4
    extractor.extraction_stats['primary_success'] = 14
    
    stats = extractor.get_extraction_statistics()
    print("  📊 Estadísticas actuales:")
    for key, value in stats.items():
        if isinstance(value, float):
            print(f"    {key}: {value:.1%}")
        else:
            print(f"    {key}: {value}")
    
    # Demo 6: Configuraciones alternativas
    print("\n🧪 Demo 6: Métodos alternativos disponibles")
    print("  🔧 Configuraciones alternativas de Camelot:")
    alt_configs = [
        {'flavor': 'stream', 'edge_tol': 500},
        {'flavor': 'lattice', 'line_scale': 15},
        {'flavor': 'stream', 'row_tol': 10, 'column_tol': 0}
    ]
    for config in alt_configs:
        print(f"    - {config}")
    
    print("  🔧 Configuraciones alternativas de Tabula:")
    tabula_configs = [
        {'lattice': False, 'stream': True},
        {'area': None, 'columns': None, 'guess': False},
        {'multiple_tables': False}
    ]
    for config in tabula_configs:
        print(f"    - {config}")
    
    print("\n✅ Demostración completada!")
    print("\n💡 El sistema de fallback se activa automáticamente cuando:")
    print("  - No se encuentran tablas")
    print("  - La confianza es menor al 30%")  
    print("  - La completitud es menor al 20%")
    print("  - Las tablas son muy pequeñas (< 2 filas/columnas)")
    print("\n🔄 Métodos de fallback incluyen:")
    print("  - OCR con detección de estructuras tabulares")
    print("  - Configuraciones alternativas de Camelot")
    print("  - Configuraciones alternativas de Tabula")
    print("  - Estrategias de merge inteligentes")


def demo_image_extraction():
    """Demuestra extracción desde imágenes con fallback"""
    print("\n🖼️  Demo: Extracción desde imagen con fallback")
    print("-" * 50)
    
    # Crear imagen de muestra
    test_image = create_sample_table_image()
    print("✅ Imagen de tabla creada")
    
    extractor = TableExtractor()
    
    # Simular extracción (normalmente requiere OCR real)
    print("🔍 Simulando detección de tabla en imagen...")
    
    # En un caso real, esto usaría OCR y detección de contornos
    # Aquí solo demostramos la estructura
    
    extraction_log = {}
    try:
        # Esto normalmente procesaría la imagen
        tables = extractor._extract_from_images_with_fallback([test_image], [1], extraction_log)
        print(f"📊 Tablas encontradas: {len(tables)}")
        print(f"📝 Log de extracción: {extraction_log}")
    except Exception as e:
        print(f"⚠️  Error simulado (esperado en demo): {e}")
        print("💡 En implementación real, el OCR procesaría la imagen")
    
    print("✅ Demo de imagen completado")


if __name__ == "__main__":
    demo_fallback_system()
    demo_image_extraction()
    
    print("\n" + "=" * 60)
    print("🎉 ¡Sistema de fallback de extracción de tablas implementado!")
    print("🔍 Revisa los logs para ver el fallback en acción durante extracciones reales")