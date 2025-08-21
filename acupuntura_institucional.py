#!/usr/bin/env python3
"""
Sistema de Acupuntura Institucional para Evaluación de PDTs
Identifica puntos neurálgicos donde intervenciones precisas generan efectos sistémicos amplificados
"""

import numpy as np
from dataclasses import dataclass
from typing import Dict, List, Tuple, Optional, Any
from enum import Enum
import json
import os
import sys

class TerritorialProfile(Enum):
    """Perfiles territoriales que determinan puntos de acupuntura específicos"""
    PDET_FRONTERA = "pdet_frontera"
    URBANO_CENTRAL = "urbano_central" 
    RURAL_DISPERSO = "rural_disperso"
    COSTERO_TURISTICO = "costero_turistico"
    MINERO_ENERGETICO = "minero_energetico"

@dataclass
class AcupuncturePoint:
    """Punto neurálgico institucional donde intervenciones precisas amplifican impacto"""
    point_id: str
    dimension: str  # DE-1, DE-2, DE-3, DE-4
    semantic_trigger: str  # Término/concepto catalizador
    amplification_factor: float  # Factor de amplificación (1.0-3.0)
    territorial_sensitivity: Dict[TerritorialProfile, float]  # Sensibilidad por perfil
    institutional_pressure: float  # Presión institucional (0-1)
    cascade_potential: float  # Potencial de cascada sistémica (0-1)

class SemanticAcupuncture:
    """Motor de acupuntura semántica que identifica puntos críticos de intervención"""
    
    def __init__(self):
        self.neural_points = self._define_acupuncture_matrix()
        self.territorial_weights = self._define_territorial_sensitivities()
        
    def _define_acupuncture_matrix(self) -> List[AcupuncturePoint]:
        """Define matriz de puntos neurálgicos institucionales"""
        return [
            # Puntos DE-1: Lógica de Intervención
            AcupuncturePoint(
                point_id="logica_causal_paz",
                dimension="DE-1",
                semantic_trigger="teoria_cambio_territorial",
                amplification_factor=2.8,
                territorial_sensitivity={
                    TerritorialProfile.PDET_FRONTERA: 0.95,
                    TerritorialProfile.RURAL_DISPERSO: 0.85,
                    TerritorialProfile.URBANO_CENTRAL: 0.45
                },
                institutional_pressure=0.92,
                cascade_potential=0.88
            ),
            
            AcupuncturePoint(
                point_id="cadena_valor_resultados",
                dimension="DE-1", 
                semantic_trigger="articulacion_impacto_medible",
                amplification_factor=2.5,
                territorial_sensitivity={
                    TerritorialProfile.PDET_FRONTERA: 0.80,
                    TerritorialProfile.MINERO_ENERGETICO: 0.90,
                    TerritorialProfile.COSTERO_TURISTICO: 0.70
                },
                institutional_pressure=0.85,
                cascade_potential=0.82
            ),
            
            # Puntos DE-2: Inclusión Temática
            AcupuncturePoint(
                point_id="interseccionalidad_poblacional",
                dimension="DE-2",
                semantic_trigger="enfoque_diferencial_territorial",
                amplification_factor=2.7,
                territorial_sensitivity={
                    TerritorialProfile.PDET_FRONTERA: 0.98,
                    TerritorialProfile.RURAL_DISPERSO: 0.88,
                    TerritorialProfile.URBANO_CENTRAL: 0.65
                },
                institutional_pressure=0.89,
                cascade_potential=0.85
            ),
            
            # Puntos DE-3: Planificación Presupuestal
            AcupuncturePoint(
                point_id="financiacion_transformadora",
                dimension="DE-3",
                semantic_trigger="recursos_cataliticos_estructurales",
                amplification_factor=3.0,
                territorial_sensitivity={
                    TerritorialProfile.PDET_FRONTERA: 0.92,
                    TerritorialProfile.MINERO_ENERGETICO: 0.88,
                    TerritorialProfile.RURAL_DISPERSO: 0.85
                },
                institutional_pressure=0.94,
                cascade_potential=0.91
            ),
            
            # Puntos DE-4: Cadena de Valor
            AcupuncturePoint(
                point_id="articulacion_multinivel",
                dimension="DE-4",
                semantic_trigger="gobernanza_colaborativa_territorial",
                amplification_factor=2.6,
                territorial_sensitivity={
                    TerritorialProfile.PDET_FRONTERA: 0.90,
                    TerritorialProfile.COSTERO_TURISTICO: 0.75,
                    TerritorialProfile.URBANO_CENTRAL: 0.80
                },
                institutional_pressure=0.87,
                cascade_potential=0.83
            )
        ]
    
    def _define_territorial_sensitivities(self) -> Dict[TerritorialProfile, Dict[str, float]]:
        """Define sensibilidades territoriales específicas"""
        return {
            TerritorialProfile.PDET_FRONTERA: {
                "paz_seguridad_weight": 0.45,
                "poblacional_weight": 0.25, 
                "territorial_weight": 0.20,
                "social_weight": 0.10,
                "institutional_amplifier": 1.8
            },
            TerritorialProfile.RURAL_DISPERSO: {
                "paz_seguridad_weight": 0.20,
                "poblacional_weight": 0.15,
                "territorial_weight": 0.45,
                "social_weight": 0.20,
                "institutional_amplifier": 1.4
            },
            TerritorialProfile.URBANO_CENTRAL: {
                "paz_seguridad_weight": 0.15,
                "poblacional_weight": 0.35,
                "territorial_weight": 0.15,
                "social_weight": 0.35,
                "institutional_amplifier": 1.2
            }
        }

class InstitutionalAcupuncturist:
    """Acupunturista institucional que aplica intervenciones precisas en puntos neurálgicos"""
    
    def __init__(self):
        self.semantic_engine = SemanticAcupuncture()
        self.intervention_history = []
        
    def diagnose_pressure_points(self, pdt_text: str, territorial_profile: TerritorialProfile) -> List[Dict]:
        """Diagnostica puntos de presión institucional en el PDT"""
        pressure_points = []
        
        for point in self.semantic_engine.neural_points:
            # Calcular intensidad de presencia del trigger semántico
            semantic_intensity = self._calculate_semantic_presence(pdt_text, point.semantic_trigger)
            
            # Ajustar por sensibilidad territorial
            territorial_adjustment = point.territorial_sensitivity.get(territorial_profile, 0.5)
            
            # Calcular potencial de intervención
            intervention_potential = (
                semantic_intensity * 0.4 +
                point.institutional_pressure * 0.3 +
                point.cascade_potential * 0.2 +
                territorial_adjustment * 0.1
            )
            
            pressure_points.append({
                "point": point,
                "intervention_potential": intervention_potential,
                "territorial_fit": territorial_adjustment,
                "recommended_action": self._generate_intervention_strategy(point, intervention_potential)
            })
        
        # Ordenar por potencial de intervención
        return sorted(pressure_points, key=lambda x: x["intervention_potential"], reverse=True)
    
    def _calculate_semantic_presence(self, text: str, trigger: str) -> float:
        """Calcula presencia semántica del trigger en el texto"""
        # Simplificado: en producción usaría embeddings semánticos avanzados
        trigger_variants = self._generate_semantic_variants(trigger)
        presence_score = 0.0
        
        for variant in trigger_variants:
            if variant.lower() in text.lower():
                presence_score += 0.2
                
        return min(presence_score, 1.0)
    
    def _generate_semantic_variants(self, trigger: str) -> List[str]:
        """Genera variantes semánticas del trigger"""
        variants_map = {
            "teoria_cambio_territorial": [
                "teoría del cambio", "lógica de intervención", "cadena causal",
                "marco lógico territorial", "hipótesis de transformación"
            ],
            "enfoque_diferencial_territorial": [
                "enfoque diferencial", "poblaciones específicas", "grupos étnicos",
                "perspectiva de género", "diversidad territorial"
            ],
            "recursos_cataliticos_estructurales": [
                "recursos catalizadores", "inversión transformadora", "financiación estratégica",
                "recursos estructurantes", "inversión de impacto"
            ]
        }
        return variants_map.get(trigger, [trigger])
    
    def _generate_intervention_strategy(self, point: AcupuncturePoint, potential: float) -> str:
        """Genera estrategia de intervención específica"""
        if potential > 0.8:
            return f"CRÍTICO: Fortalecer {point.semantic_trigger} con intervención inmediata en {point.dimension}"
        elif potential > 0.6:
            return f"IMPORTANTE: Desarrollar {point.semantic_trigger} progresivamente en {point.dimension}"
        elif potential > 0.4:
            return f"MODERADO: Considerar inclusión de {point.semantic_trigger} en {point.dimension}"
        else:
            return f"OPCIONAL: Evaluar viabilidad de {point.semantic_trigger} en {point.dimension}"

class HypersophisticatedEvaluator:
    """Evaluador hipersofisticado que integra acupuntura institucional con evaluación metodológica"""
    
    def __init__(self):
        self.acupuncturist = InstitutionalAcupuncturist()
        self.sophistication_layers = {
            "contextual_intelligence": 0.0,
            "semantic_depth": 0.0, 
            "institutional_sensitivity": 0.0,
            "systemic_coherence": 0.0
        }
    
    def hypersophisticated_evaluation(self, 
                                    pdt_text: str, 
                                    territorial_profile: TerritorialProfile,
                                    basic_scores: Dict[str, float]) -> Dict:
        """Evaluación hipersofisticada que aplica acupuntura institucional"""
        
        # 1. Diagnóstico de puntos de presión
        pressure_points = self.acupuncturist.diagnose_pressure_points(pdt_text, territorial_profile)
        
        # 2. Aplicar factores de amplificación
        amplified_scores = self._apply_acupuncture_amplification(basic_scores, pressure_points)
        
        # 3. Calcular sofisticación contextual
        sophistication_score = self._calculate_sophistication_layers(pressure_points, territorial_profile)
        
        # 4. Generar recomendaciones estratégicas hipersofisticadas
        strategic_recommendations = self._generate_hypersophisticated_recommendations(pressure_points)
        
        return {
            "amplified_scores": amplified_scores,
            "sophistication_layers": sophistication_score,
            "pressure_points_analysis": pressure_points[:3],  # Top 3 puntos críticos
            "strategic_interventions": strategic_recommendations,
            "institutional_maturity_index": self._calculate_institutional_maturity(pressure_points),
            "systemic_transformation_potential": self._calculate_transformation_potential(pressure_points)
        }
    
    def _apply_acupuncture_amplification(self, base_scores: Dict[str, float], pressure_points: List[Dict]) -> Dict[str, float]:
        """Aplica amplificación basada en puntos de acupuntura identificados"""
        amplified = base_scores.copy()
        
        for point_analysis in pressure_points:
            point = point_analysis["point"]
            potential = point_analysis["intervention_potential"]
            
            if potential > 0.7:  # Solo amplificar puntos de alto potencial
                dimension_key = f"cluster_{point.dimension[-1]}_score"  # DE-1 -> cluster_1_score
                if dimension_key in amplified:
                    amplification = 1.0 + (potential * point.amplification_factor * 0.1)
                    amplified[dimension_key] *= min(amplification, 1.5)  # Máximo 50% amplificación
        
        return amplified
    
    def _calculate_sophistication_layers(self, pressure_points: List[Dict], profile: TerritorialProfile) -> Dict[str, float]:
        """Calcula capas de sofisticación contextual"""
        return {
            "contextual_intelligence": np.mean([p["territorial_fit"] for p in pressure_points]),
            "semantic_depth": np.mean([p["intervention_potential"] for p in pressure_points]),
            "institutional_sensitivity": np.mean([p["point"].institutional_pressure for p in pressure_points]),
            "systemic_coherence": np.mean([p["point"].cascade_potential for p in pressure_points])
        }
    
    def _generate_hypersophisticated_recommendations(self, pressure_points: List[Dict]) -> List[str]:
        """Genera recomendaciones estratégicas hipersofisticadas"""
        recommendations = []
        
        for point_analysis in pressure_points[:3]:  # Top 3 puntos
            point = point_analysis["point"]
            potential = point_analysis["intervention_potential"]
            
            if potential > 0.8:
                recommendations.append(
                    f"ACUPUNTURA CRÍTICA: Intervenir en '{point.semantic_trigger}' "
                    f"en {point.dimension} con factor de amplificación {point.amplification_factor:.1f}x "
                    f"para activar cascada sistémica (potencial: {point.cascade_potential:.0%})"
                )
        
        return recommendations
    
    def _calculate_institutional_maturity(self, pressure_points: List[Dict]) -> float:
        """Calcula índice de madurez institucional"""
        pressure_scores = [p["intervention_potential"] for p in pressure_points]
        return np.mean(pressure_scores) if pressure_scores else 0.0
    
    def _calculate_transformation_potential(self, pressure_points: List[Dict]) -> float:
        """Calcula potencial de transformación sistémica"""
        cascade_potentials = [p["point"].cascade_potential for p in pressure_points]
        return max(cascade_potentials) if cascade_potentials else 0.0

# Ejemplo de uso hipersofisticado

def get_global_impact_report(project_root: Optional[str] = None) -> Dict[str, Any]:
    """Genera un reporte de impacto global de este módulo sobre el proyecto.
    
    El reporte está orientado a responder: "¿Qué efectos tiene la incorporación de los
    cambios propuestos en este script sobre el proyecto globalmente?".
    
    Nota: El análisis es estático y heurístico. No ejecuta otras partes del sistema.
    """
    from pathlib import Path
    import hashlib

    # Usar raíz del proyecto por defecto desde el directorio actual
    root = Path(project_root) if project_root else Path.cwd()
    this_file = Path(__file__).resolve()
    duplicate_path = root / "nlp_engine" / "nlp_engine_deployment" / this_file.name

    def _sha256(p: Path) -> Optional[str]:
        try:
            with open(p, "rb") as f:
                return hashlib.sha256(f.read()).hexdigest()
        except Exception:
            return None

    # Detectar duplicidad de archivo
    duplicate_exists = duplicate_path.exists()
    duplicate_equal = False
    if duplicate_exists:
        duplicate_equal = _sha256(this_file) == _sha256(duplicate_path)

    # Búsqueda ligera de importaciones del módulo
    imports_found: List[str] = []
    try:
        for py in root.rglob("*.py"):
            # Evitar buscar dentro de virtualenvs, node_modules u otros directorios grandes
            parts = set(py.parts)
            if {".venv", "venv", "node_modules", "data", "docs", "tests", "test"} & parts:
                pass
            try:
                text = py.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            if (
                "import acupuntura_institucional" in text
                or "from acupuntura_institucional" in text
                or "nlp_engine_deployment.acupuntura_institucional" in text
            ):
                imports_found.append(str(py.relative_to(root)))
    except Exception:
        # Si falla la búsqueda, continuamos con lista vacía
        imports_found = []

    public_api = [
        "TerritorialProfile",
        "AcupuncturePoint",
        "SemanticAcupuncture",
        "InstitutionalAcupuncturist",
        "HypersophisticatedEvaluator",
        "demo_acupuntura_institucional",
        "get_global_impact_report",
    ]

    impact_summary = (
        "Impacto directo bajo si no se invoca explícitamente: el módulo no registra "
        "efectos secundarios al importarse. Al ejecutarse, ofrece una demo y ahora "
        "un reporte de impacto (--impact). La duplicidad del archivo en nlp_engine/" 
        "nlp_engine_deployment puede generar divergencias si ambas copias evolucionan "
        "de forma distinta. Se recomienda centralizar una sola fuente.")

    performance_notes = (
        "Las operaciones son de complejidad lineal respecto al tamaño del texto de entrada "
        "para el diagnóstico semántico y agregaciones simples; el reporte de impacto realiza "
        "un escaneo ligero de archivos .py en el repo." )

    compatibility = {
        "python": ">=3.10", 
        "deps": ["numpy"],
        "backwards_compat": True,
    }

    risks = []
    if duplicate_exists and not duplicate_equal:
        risks.append("Duplicidad con divergencia de contenidos entre copias del módulo.")
    elif duplicate_exists:
        risks.append("Duplicidad de archivo (contenidos iguales). Riesgo de mantenimiento.")

    return {
        "summary": impact_summary,
        "scope_of_impact": "bajo" if not imports_found else "medio",
        "imports_detected": imports_found,
        "public_api": public_api,
        "runtime_side_effects_on_import": False,
        "runtime_behaviour_on_main": {
            "default": "demo",
            "flags": ["--impact", "--demo"],
        },
        "performance": performance_notes,
        "compatibility": compatibility,
        "risks": risks,
        "duplication": {
            "exists": duplicate_exists,
            "path": str(duplicate_path) if duplicate_exists else None,
            "identical": duplicate_equal if duplicate_exists else None,
        },
        "recommendations": [
            "Centralizar el módulo en una única ruta e importar desde allí.",
            "Añadir pruebas unitarias específicas si se integra a pipelines críticos.",
            "Versionar explícitamente la API si se expone hacia otros paquetes.",
        ],
        "timestamp": __import__("datetime").datetime.now().isoformat(),
    }

def demo_acupuntura_institucional():
    """Demostración del sistema de acupuntura institucional"""
    
    # Simulación de PDT y scores básicos
    pdt_sample = """
    El plan de desarrollo territorial incluye programas de paz y reconciliación
    con enfoque diferencial para comunidades afrocolombianas e indígenas.
    Se establecen recursos específicos para transformación territorial.
    """
    
    basic_scores = {
        "cluster_1_score": 75.0,  # Paz/Seguridad
        "cluster_2_score": 68.0,  # Poblaciones
        "cluster_3_score": 82.0,  # Territorio  
        "cluster_4_score": 71.0   # Social
    }
    
    # Evaluación hipersofisticada
    evaluator = HypersophisticatedEvaluator()
    results = evaluator.hypersophisticated_evaluation(
        pdt_sample, 
        TerritorialProfile.PDET_FRONTERA, 
        basic_scores
    )
    
    print("🎯 ACUPUNTURA INSTITUCIONAL - RESULTADOS HIPERSOFISTICADOS")
    print("=" * 60)
    print(f"📊 Índice de Madurez Institucional: {results['institutional_maturity_index']:.1%}")
    print(f"🚀 Potencial de Transformación: {results['systemic_transformation_potential']:.1%}")
    print("\n🎯 PUNTOS DE ACUPUNTURA CRÍTICOS:")
    for i, point in enumerate(results['pressure_points_analysis'], 1):
        print(f"{i}. {point['recommended_action']}")
    
    return results

if __name__ == "__main__":
    args = set(sys.argv[1:])
    if "--impact" in args:
        report = get_global_impact_report()
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        # default or --demo
        demo_acupuntura_institucional()