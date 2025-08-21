"""
Tests para el sistema de fallback de extracción de tablas
"""

import pytest
import pandas as pd
from unittest.mock import Mock, patch, MagicMock
from PIL import Image
import tempfile
import os

from ingestion_engine.table_extractor import TableExtractor
from ingestion_engine.models import TableArtifact


class TestTableExtractionFallback:
    """Test suite para el sistema de fallback de extracción de tablas"""
    
    def setup_method(self):
        """Setup para cada test"""
        self.extractor = TableExtractor()
    
    def test_fallback_activation_empty_results(self):
        """Test que el fallback se activa cuando no hay resultados"""
        empty_tables = []
        quality_metrics = {'confidence_score': 0.0, 'completeness_score': 0.0, 'structure_score': 0.0}
        
        should_activate = self.extractor._should_activate_fallback(empty_tables, quality_metrics)
        assert should_activate == True
    
    def test_fallback_activation_low_confidence(self):
        """Test que el fallback se activa con baja confianza"""
        # Crear tabla mock con baja confianza
        mock_df = pd.DataFrame({'A': [1, 2], 'B': [3, 4]})
        low_confidence_table = TableArtifact(
            table_id="test_1",
            source="camelot",
            page=1,
            dataframe=mock_df,
            quality_score=0.1  # Muy baja confianza
        )
        
        quality_metrics = {'confidence_score': 0.1, 'completeness_score': 0.8, 'structure_score': 0.8}
        
        should_activate = self.extractor._should_activate_fallback([low_confidence_table], quality_metrics)
        assert should_activate == True
    
    def test_fallback_activation_low_completeness(self):
        """Test que el fallback se activa con baja completitud"""
        # DataFrame con muchas celdas vacías
        sparse_df = pd.DataFrame({
            'A': [1, None, None, None],
            'B': [None, None, 2, None],
            'C': [None, None, None, None]
        })
        
        incomplete_table = TableArtifact(
            table_id="test_1",
            source="camelot", 
            page=1,
            dataframe=sparse_df,
            quality_score=0.8
        )
        
        quality_metrics = {
            'confidence_score': 0.8, 
            'completeness_score': 0.1,  # Muy baja completitud
            'structure_score': 0.8
        }
        
        should_activate = self.extractor._should_activate_fallback([incomplete_table], quality_metrics)
        assert should_activate == True
    
    def test_fallback_not_activated_good_quality(self):
        """Test que el fallback NO se activa con buena calidad"""
        good_df = pd.DataFrame({
            'Columna1': ['Valor1', 'Valor2', 'Valor3'],
            'Columna2': [100, 200, 300],
            'Columna3': ['A', 'B', 'C']
        })
        
        good_table = TableArtifact(
            table_id="test_1",
            source="camelot",
            page=1,
            dataframe=good_df,
            quality_score=0.9
        )
        
        quality_metrics = {
            'confidence_score': 0.9,
            'completeness_score': 1.0,
            'structure_score': 0.8
        }
        
        should_activate = self.extractor._should_activate_fallback([good_table], quality_metrics)
        assert should_activate == False
    
    def test_ocr_text_to_dataframe_parsing(self):
        """Test de conversión de texto OCR a DataFrame"""
        # Texto OCR simulado con delimitadores de tabs
        ocr_text = "Nombre\tEdad\tCiudad\nJuan\t25\tBogotá\nMaría\t30\tMedellín\nCarlos\t35\tCali"
        
        df = self.extractor._parse_ocr_text_to_dataframe(ocr_text)
        
        assert not df.empty
        assert list(df.columns) == ['Nombre', 'Edad', 'Ciudad']
        assert len(df) == 3
        assert df.iloc[0]['Nombre'] == 'Juan'
        assert df.iloc[0]['Edad'] == '25'
        assert df.iloc[0]['Ciudad'] == 'Bogotá'
    
    def test_ocr_text_to_dataframe_pipe_delimited(self):
        """Test de parsing con delimitador de pipe"""
        ocr_text = "Concepto | Valor | Porcentaje\nEducación | 1000000 | 30%\nSalud | 800000 | 24%"
        
        df = self.extractor._parse_ocr_text_to_dataframe(ocr_text)
        
        assert not df.empty
        assert 'Concepto' in df.columns
        assert 'Valor' in df.columns
        assert 'Porcentaje' in df.columns
        assert len(df) == 2
    
    def test_ocr_text_to_dataframe_malformed(self):
        """Test que maneja texto mal formateado"""
        malformed_texts = [
            "",  # Texto vacío
            "Una sola línea sin estructura",  # Sin estructura tabular
            "A\nB",  # Solo una columna
            "Línea1\n\nLínea3"  # Líneas vacías
        ]
        
        for text in malformed_texts:
            df = self.extractor._parse_ocr_text_to_dataframe(text)
            assert df.empty, f"Debería retornar DataFrame vacío para: {text}"
    
    def test_quality_evaluation_empty_tables(self):
        """Test evaluación de calidad con lista vacía"""
        quality = self.extractor._evaluate_extraction_quality([])
        
        assert quality['overall_score'] == 0.0
        assert quality['confidence_score'] == 0.0
        assert quality['completeness_score'] == 0.0
        assert quality['structure_score'] == 0.0
    
    def test_quality_evaluation_multiple_tables(self):
        """Test evaluación de calidad con múltiples tablas"""
        # Tabla buena
        good_df = pd.DataFrame({
            'A': [1, 2, 3, 4],
            'B': [5, 6, 7, 8],
            'C': [9, 10, 11, 12]
        })
        good_table = TableArtifact("good", "camelot", 1, good_df, quality_score=0.9)
        
        # Tabla regular
        ok_df = pd.DataFrame({'X': [1, None], 'Y': [2, 3]})
        ok_table = TableArtifact("ok", "tabula", 2, ok_df, quality_score=0.5)
        
        quality = self.extractor._evaluate_extraction_quality([good_table, ok_table])
        
        assert quality['table_count'] == 2
        assert 0.5 < quality['confidence_score'] < 1.0  # Promedio de 0.9 y 0.5
        assert quality['completeness_score'] > 0.5  # Debería ser razonable
    
    @patch('ingestion_engine.table_extractor.run_ocr')
    @patch('ingestion_engine.table_extractor.get_ocr_confidence')
    def test_ocr_detection_mock(self, mock_confidence, mock_ocr):
        """Test de detección OCR con mocks"""
        # Configurar mocks
        mock_ocr.return_value = "Col1\tCol2\nVal1\tVal2\nVal3\tVal4"
        mock_confidence.return_value = 0.8
        
        # Crear imagen mock
        test_image = Image.new('RGB', (100, 100), color='white')
        
        # Ejecutar detección
        tables = self.extractor._detect_table_with_ocr(test_image, page_num=1)
        
        # Verificar que se llamaron los mocks
        assert mock_ocr.called
        assert mock_confidence.called
        
        # En un escenario real con detección de contornos, podríamos no obtener tablas
        # debido a que la imagen es muy simple, pero el mock debería funcionar
    
    def test_merge_extraction_results_fallback_better(self):
        """Test que selecciona fallback cuando es mejor"""
        # Tabla primaria pobre
        poor_df = pd.DataFrame({'A': [None, None]})
        primary_table = TableArtifact("primary", "camelot", 1, poor_df, quality_score=0.1)
        
        # Tabla fallback buena
        good_df = pd.DataFrame({'X': [1, 2, 3], 'Y': [4, 5, 6]})
        fallback_table = TableArtifact("fallback", "ocr", 1, good_df, quality_score=0.9)
        
        extraction_log = {}
        merged = self.extractor._merge_extraction_results([primary_table], [fallback_table], extraction_log)
        
        # Debería preferir el resultado de fallback
        assert len(merged) == 1
        assert merged[0].source == "ocr"
    
    def test_merge_extraction_results_combine(self):
        """Test que combina resultados cuando ambos son aceptables"""
        # Ambas tablas con calidad aceptable
        df1 = pd.DataFrame({'A': [1, 2], 'B': [3, 4]})
        primary_table = TableArtifact("primary", "camelot", 1, df1, quality_score=0.7)
        
        df2 = pd.DataFrame({'X': [5, 6], 'Y': [7, 8]})
        fallback_table = TableArtifact("fallback", "alt_camelot", 2, df2, quality_score=0.6)
        
        extraction_log = {}
        merged = self.extractor._merge_extraction_results([primary_table], [fallback_table], extraction_log)
        
        # Debería combinar ambos resultados
        assert len(merged) == 2
        sources = {t.source for t in merged}
        assert 'camelot' in sources
        assert 'alt_camelot' in sources
    
    def test_extraction_statistics_tracking(self):
        """Test que las estadísticas se rastrean correctamente"""
        # Inicializar estadísticas
        initial_stats = self.extractor.get_extraction_statistics()
        assert 'total_extractions' in initial_stats
        
        # Simular incremento de estadísticas
        self.extractor.extraction_stats['total_extractions'] = 10
        self.extractor.extraction_stats['fallback_activated'] = 3
        self.extractor.extraction_stats['ocr_fallback_success'] = 2
        self.extractor.extraction_stats['primary_success'] = 7
        
        stats = self.extractor.get_extraction_statistics()
        
        assert stats['total_extractions'] == 10
        assert stats['fallback_activation_rate'] == 0.3
        assert stats['ocr_fallback_success_rate'] == 0.2
        assert stats['primary_success_rate'] == 0.7
    
    def test_alternative_camelot_configurations(self):
        """Test que las configuraciones alternativas están definidas"""
        # Este test verifica que el método existe y maneja errores correctamente
        with patch('camelot.read_pdf') as mock_camelot:
            mock_camelot.side_effect = Exception("Test error")
            
            # No debería fallar, solo retornar lista vacía
            tables = self.extractor._extract_with_alternative_camelot("/fake/path.pdf", [1])
            assert isinstance(tables, list)
            assert len(tables) == 0
    
    def test_alternative_tabula_configurations(self):
        """Test que las configuraciones alternativas de Tabula están definidas"""
        with patch('tabula.read_pdf') as mock_tabula:
            mock_tabula.side_effect = Exception("Test error")
            
            # No debería fallar
            tables = self.extractor._extract_with_alternative_tabula("/fake/path.pdf", [1])
            assert isinstance(tables, list)
            assert len(tables) == 0


if __name__ == "__main__":
    pytest.main([__file__])