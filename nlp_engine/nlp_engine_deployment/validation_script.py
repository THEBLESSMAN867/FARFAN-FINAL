# scripts/validate_and_expand_mapping.py
"""
Script para validar y expandir el mapeo completo de preguntas
Identifica brechas y genera preguntas faltantes automáticamente

Author: Sistema PDT
Version: 1.0.0
Date: 2025-01-20
"""

import sys
import json
import yaml
from pathlib import Path
from typing import Dict, List, Any, Tuple
from dataclasses import dataclass

# Agregar el directorio raíz al path
sys.path.append(str(Path(__file__).parent.parent))

from src.core.question_decalogo_mapper import QuestionDecalogoMapper, QuestionMapping

@dataclass
class MissingQuestion:
    """Estructura para preguntas faltantes identificadas"""
    decalogo_point: int
    point_name: str
    dimension: str
    value_chain_link: str
    suggested_text: str
    priority: str
    reasoning: str

class MappingValidator:
    """Validador avanzado del mapeo con generación automática de preguntas faltantes"""
    
    def __init__(self):
        self.mapper = QuestionDecalogoMapper()
        self.missing_questions = []
        self.validation_rules = self._define_validation_rules()
        self.question_templates = self._define_question_templates()
    
    def _define_validation_rules(self) -> Dict[str, Any]:
        """Definir reglas de validación para el mapeo"""
        return {
            "minimum_questions_per_point": {
                "DE1": 3,  # Mínimo 3 preguntas DE1 por punto
                "DE2": 2,  # Mínimo 2 preguntas DE2 por punto  
                "DE3": 2,  # Mínimo 2 preguntas DE3 por punto
                "DE4": 1   # Mínimo 1 pregunta DE4 por punto
            },
            "required_value_chain_coverage": {
                "high_priority_points": [1, 4, 6],  # Puntos que requieren cobertura completa
                "medium_priority_points": [2, 3, 5, 7, 8],
                "low_priority_points": [9, 10, 11]
            },
            "critical_combinations": [
                # Combinaciones críticas que DEBEN existir
                {"point": 1, "dimension": "DE1", "value_chain": "productos"},
                {"point": 1, "dimension": "DE3", "value_chain": "insumos"}, 
                {"point": 4, "dimension": "DE2", "value_chain": "insumos"},
                {"point": 4, "dimension": "DE3", "value_chain": "insumos"},
                {"point": 6, "dimension": "DE1", "value_chain": "productos"},
                {"point": 6, "dimension": "DE2", "value_chain": "insumos"}
            ]
        }
    
    def _define_question_templates(self) -> Dict[str, Dict[str, str]]:
        """Plantillas para generar preguntas faltantes automáticamente"""
        return {
            "DE1": {
                "productos": "¿Define productos medibles para {sector_focus}?",
                "actividades": "¿Las actividades de {sector_focus} incluyen responsable institucional y cronograma?",
                "resultados": "¿Formula resultados medibles con línea base y meta 2027 para {sector_focus}?",
                "impactos": "¿El impacto esperado en {sector_focus} está definido y alineado con el Decálogo?",
                "insumos": "¿Los insumos necesarios para {sector_focus} están identificados y cuantificados?"
            },
            "DE2": {
                "insumos": "¿El diagnóstico de {sector_focus} incluye enfoque diferencial y datos desagregados?",
                "actividades": "¿Las estrategias de {sector_focus} incorporan participación ciudadana y territorialización?",
                "productos": "¿Los productos de {sector_focus} atienden poblaciones específicas con enfoque diferencial?",
                "resultados": "¿Los resultados de {sector_focus} incluyen indicadores desagregados por población?",
                "impactos": "¿Los impactos de {sector_focus} consideran transformaciones diferenciales por territorio?"
            },
            "DE3": {
                "insumos": "¿El presupuesto para {sector_focus} está identificado con fuentes específicas?",
                "actividades": "¿Los costos de las actividades de {sector_focus} están detallados y justificados?",
                "productos": "¿Los productos de {sector_focus} tienen asignación presupuestal específica?",
                "resultados": "¿El presupuesto de {sector_focus} es coherente con las metas de resultado?",
                "impactos": "¿La inversión en {sector_focus} es sostenible financieramente hasta 2027?"
            },
            "DE4": {
                "insumos": "¿Los insumos de {sector_focus} están articulados en la cadena de valor?",
                "actividades": "¿Las actividades de {sector_focus} siguen una secuencia lógica verificable?",
                "productos": "¿Los productos de {sector_focus} contribuyen claramente a los resultados esperados?",
                "resultados": "¿Los resultados de {sector_focus} conducen lógicamente a los impactos deseados?",
                "impactos": "¿La cadena de valor completa de {sector_focus} es coherente y verificable?"
            }
        }
    
    def run_comprehensive_validation(self) -> Dict[str, Any]:
        """Ejecutar validación comprehensiva del mapeo"""
        
        print("🔍 Iniciando validación comprehensiva del mapeo...")
        
        # 1. Validación básica de completitud
        basic_validation = self.mapper.validate_mapping_completeness()
        
        # 2. Validación avanzada con reglas específicas
        advanced_validation = self._run_advanced_validation()
        
        # 3. Identificación de preguntas faltantes críticas
        critical_gaps = self._identify_critical_gaps()
        
        # 4. Generación automática de preguntas faltantes
        generated_questions = self._generate_missing_questions()
        
        # 5. Análisis de balance y distribución
        balance_analysis = self._analyze_question_balance()
        
        comprehensive_report = {
            "validation_summary": {
                "basic_complete": basic_validation["is_complete"],
                "advanced_complete": advanced_validation["passes_all_rules"],
                "critical_gaps_found": len(critical_gaps),
                "questions_generated": len(generated_questions),
                "overall_status": self._determine_overall_status(basic_validation, advanced_validation, critical_gaps)
            },
            "basic_validation": basic_validation,
            "advanced_validation": advanced_validation,
            "critical_gaps": critical_gaps,
            "generated_questions": generated_questions,
            "balance_analysis": balance_analysis,
            "recommendations": self._generate_recommendations(basic_validation, advanced_validation, critical_gaps)
        }
        
        return comprehensive_report
    
    def _run_advanced_validation(self) -> Dict[str, Any]:
        """Validación avanzada con reglas específicas"""
        
        validation_results = {
            "passes_all_rules": True,
            "rule_results": {},
            "violations": []
        }
        
        # Regla 1: Mínimo de preguntas por dimensión
        min_questions_result = self._validate_minimum_questions()
        validation_results["rule_results"]["minimum_questions"] = min_questions_result
        if not min_questions_result["passes"]:
            validation_results["passes_all_rules"] = False
            validation_results["violations"].extend(min_questions_result["violations"])
        
        # Regla 2: Cobertura de cadena de valor
        value_chain_result = self._validate_value_chain_coverage()
        validation_results["rule_results"]["value_chain_coverage"] = value_chain_result
        if not value_chain_result["passes"]:
            validation_results["passes_all_rules"] = False
            validation_results["violations"].extend(value_chain_result["violations"])
        
        # Regla 3: Combinaciones críticas
        critical_combinations_result = self._validate_critical_combinations()
        validation_results["rule_results"]["critical_combinations"] = critical_combinations_result
        if not critical_combinations_result["passes"]:
            validation_results["passes_all_rules"] = False
            validation_results["violations"].extend(critical_combinations_result["violations"])
        
        return validation_results
    
    def _validate_minimum_questions(self) -> Dict[str, Any]:
        """Validar mínimo de preguntas por dimensión y punto"""
        
        result = {"passes": True, "violations": [], "details": {}}
        min_requirements = self.validation_rules["minimum_questions_per_point"]
        
        for point_id in range(1, 12):
            point_questions = {dim: [] for dim in ["DE1", "DE2", "DE3", "DE4"]}
            
            # Contar preguntas por dimensión para este punto
            for question in self.mapper.complete_mapping.values():
                if question.decalogo_point == point_id:
                    point_questions[question.dimension].append(question)
            
            # Verificar mínimos
            point_violations = []
            for dimension, min_count in min_requirements.items():
                actual_count = len(point_questions[dimension])
                if actual_count < min_count:
                    violation = {
                        "point": point_id,
                        "point_name": self.mapper.decalogo_points[point_id]["name"],
                        "dimension": dimension,
                        "required": min_count,
                        "actual": actual_count,
                        "missing": min_count - actual_count
                    }
                    point_violations.append(violation)
                    result["violations"].append(violation)
                    result["passes"] = False
            
            result["details"][f"point_{point_id}"] = {
                "counts": {dim: len(point_questions[dim]) for dim in point_questions},
                "violations": point_violations
            }
        
        return result
    
    def _validate_value_chain_coverage(self) -> Dict[str, Any]:
        """Validar cobertura de cadena de valor por prioridad"""
        
        result = {"passes": True, "violations": [], "details": {}}
        priority_groups = self.validation_rules["required_value_chain_coverage"]
        value_chain_links = list(self.mapper.value_chain_links.keys())
        
        for priority_level, points in priority_groups.items():
            for point_id in points:
                point_coverage = set()
                
                # Identificar eslabones cubiertos para este punto
                for question in self.mapper.complete_mapping.values():
                    if question.decalogo_point == point_id:
                        point_coverage.add(question.value_chain_link)
                
                # Determinar cobertura requerida según prioridad
                if priority_level == "high_priority_points":
                    required_coverage = set(value_chain_links)  # Cobertura completa
                elif priority_level == "medium_priority_points":
                    required_coverage = {"insumos", "productos", "resultados"}  # Cobertura básica
                else:  # low_priority_points
                    required_coverage = {"productos"}  # Cobertura mínima
                
                missing_links = required_coverage - point_coverage
                if missing_links:
                    violation = {
                        "point": point_id,
                        "point_name": self.mapper.decalogo_points[point_id]["name"],
                        "priority": priority_level,
                        "missing_links": list(missing_links),
                        "current_coverage": list(point_coverage)
                    }
                    result["violations"].append(violation)
                    result["passes"] = False
                
                result["details"][f"point_{point_id}"] = {
                    "priority": priority_level,
                    "coverage": list(point_coverage),
                    "required": list(required_coverage),
                    "missing": list(missing_links)
                }
        
        return result
    
    def _validate_critical_combinations(self) -> Dict[str, Any]:
        """Validar combinaciones críticas específicas"""
        
        result = {"passes": True, "violations": [], "details": {}}
        critical_combinations = self.validation_rules["critical_combinations"]
        
        # Crear índice de combinaciones existentes
        existing_combinations = set()
        for question in self.mapper.complete_mapping.values():
            combo = (question.decalogo_point, question.dimension, question.value_chain_link)
            existing_combinations.add(combo)
        
        # Verificar combinaciones críticas
        for required_combo in critical_combinations:
            combo_tuple = (required_combo["point"], required_combo["dimension"], required_combo["value_chain"])
            
            if combo_tuple not in existing_combinations:
                violation = {
                    "point": required_combo["point"],
                    "point_name": self.mapper.decalogo_points[required_combo["point"]]["name"],
                    "dimension": required_combo["dimension"],
                    "value_chain_link": required_combo["value_chain"],
                    "reason": "Combinación crítica requerida para completitud del sistema"
                }
                result["violations"].append(violation)
                result["passes"] = False
        
        result["details"]["total_critical"] = len(critical_combinations)
        result["details"]["missing_critical"] = len(result["violations"])
        
        return result
    
    def _identify_critical_gaps(self) -> List[Dict[str, Any]]:
        """Identificar brechas críticas en el mapeo"""
        
        critical_gaps = []
        
        # Gap 1: Puntos sin preguntas DE1 (crítico para lógica de intervención)
        for point_id in range(1, 12):
            de1_questions = [q for q in self.mapper.complete_mapping.values() 
                           if q.decalogo_point == point_id and q.dimension == "DE1"]
            if not de1_questions:
                critical_gaps.append({
                    "type": "missing_de1",
                    "point": point_id,
                    "point_name": self.mapper.decalogo_points[point_id]["name"],
                    "severity": "CRITICAL",
                    "impact": "Sin lógica de intervención definida"
                })
        
        # Gap 2: Puntos de máxima prioridad sin cobertura presupuestal (DE3)
        max_priority_points = [1, 4, 6]  # Vida, Salud, Niñez
        for point_id in max_priority_points:
            de3_questions = [q for q in self.mapper.complete_mapping.values() 
                           if q.decalogo_point == point_id and q.dimension == "DE3"]
            if not de3_questions:
                critical_gaps.append({
                    "type": "missing_budget_analysis",
                    "point": point_id,
                    "point_name": self.mapper.decalogo_points[point_id]["name"],
                    "severity": "HIGH",
                    "impact": "Punto de máxima prioridad sin análisis presupuestal"
                })
        
        # Gap 3: Ausencia de eslabón "resultados" en puntos clave
        key_points_for_results = [1, 4, 5, 6]  # Seguridad, Salud, Paz, Niñez
        for point_id in key_points_for_results:
            results_questions = [q for q in self.mapper.complete_mapping.values() 
                               if q.decalogo_point == point_id and q.value_chain_link == "resultados"]
            if not results_questions:
                critical_gaps.append({
                    "type": "missing_results_chain",
                    "point": point_id,
                    "point_name": self.mapper.decalogo_points[point_id]["name"],
                    "severity": "MEDIUM",
                    "impact": "Sin evaluación de resultados en punto clave"
                })
        
        return critical_gaps
    
    def _generate_missing_questions(self) -> List[MissingQuestion]:
        """Generar automáticamente preguntas faltantes"""
        
        generated_questions = []
        
        # Generar preguntas para cubrir violaciones críticas
        for point_id in range(1, 12):
            point_data = self.mapper.decalogo_points[point_id]
            sector_name = point_data["name"].lower()
            
            # Identificar dimensiones y eslabones faltantes
            existing_combos = set()
            for question in self.mapper.complete_mapping.values():
                if question.decalogo_point == point_id:
                    existing_combos.add((question.dimension, question.value_chain_link))
            
            # Generar preguntas para combinaciones faltantes importantes
            important_combos = [
                ("DE1", "productos"), ("DE1", "resultados"),
                ("DE2", "insumos"), ("DE3", "insumos"),
                ("DE4", "productos")
            ]
            
            for dimension, value_chain_link in important_combos:
                if (dimension, value_chain_link) not in existing_combos:
                    
                    # Generar texto de pregunta usando plantillas
                    template = self.question_templates[dimension][value_chain_link]
                    question_text = template.format(sector_focus=sector_name)
                    
                    missing_q = MissingQuestion(
                        decalogo_point=point_id,
                        point_name=point_data["name"],
                        dimension=dimension,
                        value_chain_link=value_chain_link,
                        suggested_text=question_text,
                        priority=self._determine_question_priority(point_id, dimension, value_chain_link),
                        reasoning=f"Combinación {dimension}-{value_chain_link} faltante para completitud"
                    )
                    
                    generated_questions.append(missing_q)
        
        return generated_questions
    
    def _determine_question_priority(self, point_id: int, dimension: str, value_chain_link: str) -> str:
        """Determinar prioridad de una pregunta faltante"""
        
        # Prioridad máxima para puntos críticos
        if point_id in [1, 4, 6]:  # Vida, Salud, Niñez
            if dimension == "DE1" and value_chain_link in ["productos", "resultados"]:
                return "CRITICAL"
            if dimension == "DE3":
                return "HIGH"
        
        # Prioridad alta para DE1 en cualquier punto
        if dimension == "DE1":
            return "HIGH"
        
        # Prioridad media para otras combinaciones importantes
        if dimension in ["DE2", "DE3"] and value_chain_link in ["insumos", "productos"]:
            return "MEDIUM"
        
        return "LOW"
    
    def _analyze_question_balance(self) -> Dict[str, Any]:
        """Analizar balance y distribución de preguntas"""
        
        balance_analysis = {
            "by_dimension": {"DE1": 0, "DE2": 0, "DE3": 0, "DE4": 0},
            "by_value_chain": {link: 0 for link in self.mapper.value_chain_links},
            "by_point": {f"point_{i}": 0 for i in range(1, 12)},
            "by_sector": {},
            "recommendations": []
        }
        
        # Contar distribución actual
        for question in self.mapper.complete_mapping.values():
            balance_analysis["by_dimension"][question.dimension] += 1
            balance_analysis["by_value_chain"][question.value_chain_link] += 1
            balance_analysis["by_point"][f"point_{question.decalogo_point}"] += 1
            
            if question.sector not in balance_analysis["by_sector"]:
                balance_analysis["by_sector"][question.sector] = 0
            balance_analysis["by_sector"][question.sector] += 1
        
        # Generar recomendaciones de balance
        total_questions = len(self.mapper.complete_mapping)
        
        # Análisis por dimensión
        for dimension, count in balance_analysis["by_dimension"].items():
            percentage = (count / total_questions) * 100
            if dimension == "DE1" and percentage < 30:
                balance_analysis["recommendations"].append(
                    f"Incrementar preguntas DE1 (actual: {percentage:.1f}%, recomendado: >30%)"
                )
        
        # Análisis por cadena de valor
        for link, count in balance_analysis["by_value_chain"].items():
            percentage = (count / total_questions) * 100
            if link == "productos" and percentage < 25:
                balance_analysis["recommendations"].append(
                    f"Incrementar preguntas sobre productos (actual: {percentage:.1f}%)"
                )
        
        return balance_analysis
    
    def _determine_overall_status(self, basic_validation: Dict, advanced_validation: Dict, critical_gaps: List) -> str:
        """Determinar estatus general del mapeo"""
        
        if basic_validation["is_complete"] and advanced_validation["passes_all_rules"] and not critical_gaps:
            return "EXCELLENT"
        elif basic_validation["is_complete"] and len(critical_gaps) <= 2:
            return "GOOD"
        elif len(basic_validation["missing_mappings"]) <= 10 and len(critical_gaps) <= 5:
            return "ACCEPTABLE"
        else:
            return "NEEDS_IMPROVEMENT"
    
    def _generate_recommendations(self, basic_validation: Dict, advanced_validation: Dict, critical_gaps: List) -> List[str]:
        """Generar recomendaciones específicas"""
        
        recommendations = []
        
        # Recomendaciones basadas en validación básica
        if not basic_validation["is_complete"]:
            recommendations.append(
                f"Completar {len(basic_validation['missing_mappings'])} mapeos faltantes identificados"
            )
        
        # Recomendaciones basadas en validación avanzada
        if not advanced_validation["passes_all_rules"]:
            recommendations.append("Resolver violaciones de reglas avanzadas de validación")
        
        # Recomendaciones bas