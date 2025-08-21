"""
Extractor de tablas con Camelot y Tabula como fallback
"""

import camelot
import tabula
import pandas as pd
from typing import List, Optional, Union
from PIL import Image
import tempfile
import os
from .models import TableArtifact


class TableExtractor:
    """Extractor de tablas con múltiples motores"""
    
    def __init__(self):
        self.camelot_config = {
            'flavor': 'lattice',
            'pages': 'all',
            'table_areas': None,
            'columns': None,
            'split_text': False,
            'flag_size': False,
            'strip_text': '\n'
        }
        
        self.tabula_config = {
            'pages': 'all',
            'multiple_tables': True,
            'pandas_options': {'header': 'infer'},
            'lattice': True
        }
    
    def extract_tables(self, 
                      pdf_path: Optional[str] = None, 
                      images: Optional[List[Image.Image]] = None,
                      page_nums: Optional[List[int]] = None) -> List[TableArtifact]:
        """
        Extrae tablas usando Camelot como principal y Tabula como fallback
        
        Args:
            pdf_path: Ruta al archivo PDF
            images: Lista de imágenes (alternativa a PDF)
            page_nums: Números de página específicos
        
        Returns:
            Lista de artefactos de tabla
        """
        tables = []
        
        if pdf_path:
            # Intentar con Camelot primero
            camelot_tables = self._extract_with_camelot(pdf_path, page_nums)
            tables.extend(camelot_tables)
            
            # Si Camelot no encuentra suficientes tablas, usar Tabula
            if len(camelot_tables) < 2:  # Heurística: si menos de 2 tablas
                tabula_tables = self._extract_with_tabula(pdf_path, page_nums)
                tables.extend(tabula_tables)
        
        elif images:
            # Para imágenes, convertir a PDF temporal y procesar
            tables = self._extract_from_images(images, page_nums)
        
        # Deduplicar y rankear por calidad
        return self._deduplicate_and_rank(tables)
    
    def _extract_with_camelot(self, pdf_path: str, page_nums: Optional[List[int]] = None) -> List[TableArtifact]:
        """Extrae tablas usando Camelot"""
        tables = []
        
        try:
            pages = 'all' if not page_nums else ','.join(map(str, page_nums))
            
            # Intentar con lattice primero
            camelot_tables = camelot.read_pdf(
                pdf_path, 
                flavor='lattice',
                pages=pages,
                **{k: v for k, v in self.camelot_config.items() 
                   if k not in ['flavor', 'pages']}
            )
            
            # Si lattice no funciona bien, intentar con stream
            if len(camelot_tables) == 0 or all(t.accuracy < 50 for t in camelot_tables):
                camelot_tables = camelot.read_pdf(
                    pdf_path,
                    flavor='stream', 
                    pages=pages,
                    **{k: v for k, v in self.camelot_config.items() 
                       if k not in ['flavor', 'pages']}
                )
            
            for i, table in enumerate(camelot_tables):
                artifact = TableArtifact(
                    table_id=f"camelot_{table.page}_{i}",
                    source="camelot",
                    page=table.page,
                    dataframe=table.df,
                    quality_score=table.accuracy / 100.0
                )
                tables.append(artifact)
                
        except Exception as e:
            print(f"Error con Camelot: {e}")
            
        return tables
    
    def _extract_with_tabula(self, pdf_path: str, page_nums: Optional[List[int]] = None) -> List[TableArtifact]:
        """Extrae tablas usando Tabula como fallback"""
        tables = []
        
        try:
            pages = 'all' if not page_nums else page_nums
            
            dfs = tabula.read_pdf(
                pdf_path,
                pages=pages,
                **self.tabula_config
            )
            
            if not isinstance(dfs, list):
                dfs = [dfs]
            
            for i, df in enumerate(dfs):
                if df.empty:
                    continue
                    
                # Estimar página (Tabula no siempre la reporta bien)
                page = page_nums[i] if page_nums and i < len(page_nums) else i + 1
                
                # Calcular score de calidad simple
                quality_score = self._calculate_tabula_quality(df)
                
                artifact = TableArtifact(
                    table_id=f"tabula_{page}_{i}",
                    source="tabula", 
                    page=page,
                    dataframe=df,
                    quality_score=quality_score
                )
                tables.append(artifact)
                
        except Exception as e:
            print(f"Error con Tabula: {e}")
            
        return tables
    
    def _extract_from_images(self, images: List[Image.Image], page_nums: Optional[List[int]] = None) -> List[TableArtifact]:
        """Extrae tablas de imágenes convirtiendo a PDF temporal"""
        tables = []
        
        try:
            with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp_pdf:
                # Convertir imágenes a PDF
                if images:
                    images[0].save(tmp_pdf.name, "PDF", 
                                 resolution=100.0, 
                                 save_all=True, 
                                 append_images=images[1:])
                
                # Extraer tablas del PDF temporal
                tables = self.extract_tables(pdf_path=tmp_pdf.name, page_nums=page_nums)
                
                # Limpiar archivo temporal
                os.unlink(tmp_pdf.name)
                
        except Exception as e:
            print(f"Error extrayendo tablas de imágenes: {e}")
            
        return tables
    
    def _calculate_tabula_quality(self, df: pd.DataFrame) -> float:
        """Calcula score de calidad simple para tablas de Tabula"""
        if df.empty:
            return 0.0
        
        # Métricas simples
        non_null_ratio = df.count().sum() / (df.shape[0] * df.shape[1])
        
        # Penalizar tablas con muchas celdas vacías o "Unnamed"
        unnamed_cols = sum(1 for col in df.columns if str(col).startswith('Unnamed'))
        unnamed_penalty = unnamed_cols / len(df.columns) if len(df.columns) > 0 else 0
        
        quality = non_null_ratio * (1 - unnamed_penalty)
        return max(0.0, min(1.0, quality))
    
    def _deduplicate_and_rank(self, tables: List[TableArtifact]) -> List[TableArtifact]:
        """Deduplica tablas y las ordena por calidad"""
        if not tables:
            return tables
        
        # Agrupar por página
        by_page = {}
        for table in tables:
            if table.page not in by_page:
                by_page[table.page] = []
            by_page[table.page].append(table)
        
        # Para cada página, quedarse con las mejores tablas
        result = []
        for page, page_tables in by_page.items():
            # Ordenar por calidad
            page_tables.sort(key=lambda t: t.quality_score, reverse=True)
            
            # Tomar las mejores (máximo 3 por página)
            result.extend(page_tables[:3])
        
        return result