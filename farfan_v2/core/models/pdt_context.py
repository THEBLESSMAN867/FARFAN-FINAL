"""
PDT Context Models - Municipal and documentary context for evaluation
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from enum import Enum
import datetime


class MunicipalCategory(Enum):
    """Categorías de municipios según el DNP"""
    CATEGORIA_ESPECIAL = "categoria_especial"
    CATEGORIA_1 = "categoria_1"
    CATEGORIA_2 = "categoria_2"
    CATEGORIA_3 = "categoria_3"
    CATEGORIA_4 = "categoria_4"
    CATEGORIA_5 = "categoria_5"
    CATEGORIA_6 = "categoria_6"


class RegionalClassification(Enum):
    """Clasificaciones regionales del territorio"""
    CARIBE = "caribe"
    PACIFICA = "pacifica"
    ANDINA = "andina"
    ORINOQUIA = "orinoquia"
    AMAZONIA = "amazonia"


class ConflictLevel(Enum):
    """Niveles de conflicto territorial"""
    ALTO = "alto"
    MEDIO = "medio"
    BAJO = "bajo"
    MUY_BAJO = "muy_bajo"


@dataclass
class DemographicProfile:
    """Perfil demográfico del municipio"""
    poblacion_total: int
    poblacion_urbana: int
    poblacion_rural: int
    poblacion_etnica: int
    densidad_poblacional: float
    tasa_crecimiento_poblacional: float
    indice_envejecimiento: float


@dataclass
class EconomicProfile:
    """Perfil económico del municipio"""
    pib_percapita: float
    ingresos_propios_percapita: float
    dependencia_transferencias: float
    indice_desempeno_fiscal: float
    vocacion_economica_principal: str
    sectores_productivos: List[str] = field(default_factory=list)
    proyectos_inversion_publica: int = 0


@dataclass
class SocialProfile:
    """Perfil social del municipio"""
    indice_pobreza_multidimensional: float
    cobertura_educativa: float
    cobertura_salud: float
    cobertura_acueducto: float
    cobertura_alcantarillado: float
    indice_desarrollo_humano: float
    victimas_conflicto: int
    organizaciones_sociales: int


@dataclass
class InstitutionalProfile:
    """Perfil institucional del municipio"""
    indice_gobierno_abierto: float
    indice_desempeno_integral: float
    capacidad_institucional: float
    transparencia_score: float
    participacion_ciudadana_score: float
    experiencia_planificacion: int  # años
    equipos_tecnicos_especializados: int


@dataclass
class TerritorialProfile:
    """Perfil territorial del municipio"""
    area_km2: float
    altitud_media: int
    temperatura_promedio: float
    precipitacion_promedio: float
    riesgo_desastres_naturales: str
    conectividad_vial: float
    distancia_capital_departamental: int
    zona_fronteriza: bool = False


@dataclass
class PDTContext:
    """Contexto completo del PDT y municipio"""
    # Identificación básica
    codigo_dane: str
    nombre_municipio: str
    departamento: str
    categoria_municipal: MunicipalCategory
    clasificacion_regional: RegionalClassification
    nivel_conflicto: ConflictLevel
    
    # Perfiles contextuales
    perfil_demografico: DemographicProfile
    perfil_economico: EconomicProfile
    perfil_social: SocialProfile
    perfil_institucional: InstitutionalProfile
    perfil_territorial: TerritorialProfile
    
    # Contexto histórico de planificación
    numero_pdt_anteriores: int
    experiencia_planificacion_participativa: bool
    asistencia_tecnica_recibida: List[str] = field(default_factory=list)
    
    # Contexto del documento actual
    fecha_formulacion: datetime.date
    periodo_vigencia: str
    metodologia_utilizada: str
    nivel_participacion_ciudadana: str
    
    # Características del documento
    numero_paginas: int
    numero_tablas: int
    numero_graficos: int
    calidad_tecnica_documento: float  # 0-1
    
    # Metadatos adicionales
    metadatos_adicionales: Dict[str, Any] = field(default_factory=dict)
    
    def to_feature_vector(self) -> Dict[str, float]:
        """Convierte el contexto a vector de características para ML"""
        features = {
            # Características demográficas
            'poblacion_total_log': np.log1p(self.perfil_demografico.poblacion_total),
            'densidad_poblacional': self.perfil_demografico.densidad_poblacional,
            'tasa_crecimiento': self.perfil_demografico.tasa_crecimiento_poblacional,
            'proporcion_urbana': self.perfil_demografico.poblacion_urbana / max(self.perfil_demografico.poblacion_total, 1),
            'proporcion_etnica': self.perfil_demografico.poblacion_etnica / max(self.perfil_demografico.poblacion_total, 1),
            
            # Características económicas
            'pib_percapita_log': np.log1p(self.perfil_economico.pib_percapita),
            'dependencia_transferencias': self.perfil_economico.dependencia_transferencias,
            'desempeno_fiscal': self.perfil_economico.indice_desempeno_fiscal,
            'diversificacion_economica': len(self.perfil_economico.sectores_productivos),
            
            # Características sociales
            'ipm': self.perfil_social.indice_pobreza_multidimensional,
            'idh': self.perfil_social.indice_desarrollo_humano,
            'cobertura_servicios_media': np.mean([
                self.perfil_social.cobertura_acueducto,
                self.perfil_social.cobertura_alcantarillado,
                self.perfil_social.cobertura_educativa,
                self.perfil_social.cobertura_salud
            ]),
            'victimas_per_capita': self.perfil_social.victimas_conflicto / max(self.perfil_demografico.poblacion_total, 1),
            
            # Características institucionales
            'capacidad_institucional': self.perfil_institucional.capacidad_institucional,
            'experiencia_planificacion': self.perfil_institucional.experiencia_planificacion,
            'gobierno_abierto': self.perfil_institucional.indice_gobierno_abierto,
            'participacion_ciudadana': self.perfil_institucional.participacion_ciudadana_score,
            
            # Características territoriales
            'area_log': np.log1p(self.perfil_territorial.area_km2),
            'conectividad_vial': self.perfil_territorial.conectividad_vial,
            'distancia_capital': self.perfil_territorial.distancia_capital_departamental,
            
            # Características del documento
            'paginas_log': np.log1p(self.numero_paginas),
            'tablas_per_pagina': self.numero_tablas / max(self.numero_paginas, 1),
            'graficos_per_pagina': self.numero_graficos / max(self.numero_paginas, 1),
            'calidad_tecnica': self.calidad_tecnica_documento,
            
            # Características categóricas (one-hot encoding)
            'categoria_1': 1.0 if self.categoria_municipal == MunicipalCategory.CATEGORIA_1 else 0.0,
            'categoria_2': 1.0 if self.categoria_municipal == MunicipalCategory.CATEGORIA_2 else 0.0,
            'categoria_3': 1.0 if self.categoria_municipal == MunicipalCategory.CATEGORIA_3 else 0.0,
            'categoria_4': 1.0 if self.categoria_municipal == MunicipalCategory.CATEGORIA_4 else 0.0,
            'categoria_5': 1.0 if self.categoria_municipal == MunicipalCategory.CATEGORIA_5 else 0.0,
            'categoria_6': 1.0 if self.categoria_municipal == MunicipalCategory.CATEGORIA_6 else 0.0,
            
            'region_caribe': 1.0 if self.clasificacion_regional == RegionalClassification.CARIBE else 0.0,
            'region_pacifica': 1.0 if self.clasificacion_regional == RegionalClassification.PACIFICA else 0.0,
            'region_andina': 1.0 if self.clasificacion_regional == RegionalClassification.ANDINA else 0.0,
            'region_orinoquia': 1.0 if self.clasificacion_regional == RegionalClassification.ORINOQUIA else 0.0,
            'region_amazonia': 1.0 if self.clasificacion_regional == RegionalClassification.AMAZONIA else 0.0,
            
            'conflicto_alto': 1.0 if self.nivel_conflicto == ConflictLevel.ALTO else 0.0,
            'conflicto_medio': 1.0 if self.nivel_conflicto == ConflictLevel.MEDIO else 0.0,
            'zona_fronteriza': 1.0 if self.perfil_territorial.zona_fronteriza else 0.0,
        }
        
        return features


@dataclass
class EvaluationConfiguration:
    """Configuración para la evaluación del PDT"""
    # Pesos por dimensión del Decálogo
    pesos_dimensiones: Dict[str, float] = field(default_factory=lambda: {
        'DE1': 0.25,  # Coherencia y articulación
        'DE2': 0.30,  # Diagnóstico y priorización
        'DE3': 0.25,  # Programación y metas
        'DE4': 0.20   # Seguimiento y evaluación
    })
    
    # Pesos por punto del Decálogo
    pesos_puntos_decalogo: Dict[int, float] = field(default_factory=lambda: {
        1: 0.12, 2: 0.13, 3: 0.10, 4: 0.10, 5: 0.10,
        6: 0.10, 7: 0.10, 8: 0.10, 9: 0.08, 10: 0.07
    })
    
    # Umbrales de satisfacibilidad
    umbrales_dimensiones: Dict[str, Dict[str, float]] = field(default_factory=lambda: {
        'DE1': {'CUMPLE': 80.0, 'CUMPLE_PARCIAL': 60.0},
        'DE2': {'CUMPLE': 85.0, 'CUMPLE_PARCIAL': 65.0},
        'DE3': {'CUMPLE': 80.0, 'CUMPLE_PARCIAL': 60.0},
        'DE4': {'CUMPLE': 75.0, 'CUMPLE_PARCIAL': 55.0}
    })
    
    # Umbrales por punto del Decálogo
    umbrales_puntos: Dict[int, Dict[str, float]] = field(default_factory=lambda: {
        i: {'CUMPLE': 80.0, 'CUMPLE_PARCIAL': 60.0} for i in range(1, 11)
    })
    
    # Umbral global
    umbral_global: Dict[str, float] = field(default_factory=lambda: {
        'CUMPLE': 80.0, 'CUMPLE_PARCIAL': 65.0
    })


# Importación necesaria para np.log1p y np.mean
try:
    import numpy as np
except ImportError:
    class NumpyFallback:
        @staticmethod
        def log1p(x):
            import math
            return math.log1p(x)
        
        @staticmethod
        def mean(data):
            return sum(data) / len(data)
    
    np = NumpyFallback()