"""
Modelos de datos para el motor de ingesta de PDTs
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from enum import Enum
import pandas as pd


class SectionType(Enum):
    """Tipos de secciones reconocidas en PDTs"""
    DIAGNOSTICO = "diagnostico"
    PROGRAMAS = "programas" 
    PRESUPUESTO = "presupuesto"
    METAS = "metas"
    SEGUIMIENTO = "seguimiento"


@dataclass
class Citation:
    """Referencia a ubicación específica en el documento"""
    page: int
    char_start: int
    char_end: int


@dataclass
class DocumentEnvelope:
    """Contenedor principal del documento PDT"""
    pdt_id: str
    gcs_uri: str
    raw_metadata: Dict[str, Any] = field(default_factory=dict)
    clean_metadata: Dict[str, Any] = field(default_factory=dict)
    sha256_hash: str = ""
    processing_timestamp: Optional[str] = None


@dataclass 
class SectionBlock:
    """Bloque de sección semántica del PDT"""
    section_id: str
    section_type: SectionType
    page_start: int
    page_end: int
    text: str
    citations: List[Citation] = field(default_factory=list)
    confidence: float = 1.0


@dataclass
class TableArtifact:
    """Artefacto de tabla extraída del documento"""
    table_id: str
    source: str  # "camelot" o "tabula"
    page: int
    dataframe: pd.DataFrame
    csv_uri: Optional[str] = None
    parquet_uri: Optional[str] = None
    quality_score: float = 0.0
    header_map: Dict[str, str] = field(default_factory=dict)


@dataclass
class QualityIndicators:
    """Indicadores de calidad del documento procesado"""
    completeness_index: float
    logical_coherence_hint: float
    tables_found: int
    ocr_ratio: float
    mandatory_sections_present: List[str] = field(default_factory=list)
    missing_sections: List[str] = field(default_factory=list)


@dataclass
class DocumentPackage:
    """Paquete normalizado final del documento PDT"""
    header: Dict[str, Any]
    sections: List[SectionBlock]
    tables: List[TableArtifact] 
    quality_indicators: QualityIndicators
    package_uri: Optional[str] = None