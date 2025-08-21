from typing import Dict, Any, List, Optional, Union
from enum import Enum
import hashlib

# Importación condicional para environments sin dependencias completas
try:
    from farfan.microservices.tracing import TraceManager, TraceEventType
    from tracing.decorators import trace_pipeline_stage
    HAS_TRACING = True
except ImportError:
    # Fallbacks para testing sin dependencias completas
    HAS_TRACING = False
    
    class TraceEventType:
        SCORING_CALCULATION = "SCORING_CALCULATION"
    
    class TraceManager:
        def get_current_trace_id(self): return None
        def trace_context(self, *args, **kwargs): 
            class MockContext:
                def __enter__(self): return "mock_trace_id"
                def __exit__(self, *args): pass
            return MockContext()
        def create_lineage(self, *args, **kwargs): pass
        def update_lineage(self, *args, **kwargs): pass
    
    def trace_pipeline_stage(stage_name):
        def decorator(func):
            return func
        return decorator


class SatisfiabilityStatus(Enum):
    """Estados de satisfacibilidad del PDT"""
    SATISFIED = "SATISFIED"
    PARTIAL = "PARTIAL"
    UNSATISFIED = "UNSATISFIED"


class ConjunctiveModel:
    """
    Modelo conjuntivo para evaluación de satisfacibilidad de PDT.
    
    Opera como paso intermedio que recibe aggregate_scores y evaluation_rubric
    para determinar un estado de satisfacibilidad general y generar lista de
    requisitos no cumplidos.
    """
    
    def __init__(self, rubric_path: str = "config/evaluation_rubric.yaml"):
        self.trace_manager = TraceManager()
        self.rubric_path = rubric_path
        
        # Configuración predeterminada de umbrales
        self.default_thresholds = {
            'satisfied': 0.8,
            'partial': 0.6,
            'min_aggregate': 0.7,
            'required_dimensions': ['global']
        }
        
        # Cargar configuración desde archivo YAML si existe
        self.loaded_config = self._load_rubric_config()
    
    @trace_pipeline_stage("conjunctive_evaluation")
    def evaluate_satisfiability(self, 
                               aggregate_scores: Dict[str, Any],
                               evaluation_rubric: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Evalúa la satisfacibilidad del PDT basado en aggregate_scores y evaluation_rubric.
        
        Args:
            aggregate_scores: Diccionario con puntuaciones agregadas
            evaluation_rubric: Configuración de reglas y umbrales
            
        Returns:
            Dict con SatisfiabilityStatus y unsatisfied_requirements
        """
        parent_trace_id = self.trace_manager.get_current_trace_id()
        
        with self.trace_manager.trace_context(
            TraceEventType.SCORING_CALCULATION,  # Reutilizamos el tipo más apropiado
            parent_trace_id,
            {
                "evaluation_type": "conjunctive_satisfiability",
                "aggregate_scores_count": len(aggregate_scores) if aggregate_scores else 0,
                "has_evaluation_rubric": evaluation_rubric is not None
            }
        ) as conjunctive_trace_id:
            
            # Obtener configuración efectiva de umbrales
            effective_thresholds = self.get_effective_thresholds(evaluation_rubric)
            
            satisfied_threshold = effective_thresholds['satisfied']
            partial_threshold = effective_thresholds['partial'] 
            min_aggregate = effective_thresholds['min_aggregate']
            required_dimensions = effective_thresholds['required_dimensions']
            
            # Evaluar requisitos individualmente
            requirement_results = self._evaluate_requirements(
                aggregate_scores, satisfied_threshold, partial_threshold, 
                min_aggregate, required_dimensions
            )
            
            # Determinar estado general
            satisfiability_status = self._determine_overall_status(requirement_results)
            
            # Generar lista de requisitos no cumplidos
            unsatisfied_requirements = self._identify_unsatisfied_requirements(requirement_results)
            
            # Crear ID único para esta evaluación
            evaluation_id = hashlib.md5(
                f"conjunctive_{conjunctive_trace_id}_{satisfiability_status.value}".encode()
            ).hexdigest()
            
            # Actualizar trazabilidad
            self._update_conjunctive_lineage(conjunctive_trace_id, aggregate_scores, evaluation_id)
            
            result = {
                "evaluation_id": evaluation_id,
                "satisfiability_status": satisfiability_status,
                "unsatisfied_requirements": unsatisfied_requirements,
                "requirement_details": requirement_results,
                "evaluation_metadata": {
                    "thresholds_used": {
                        "satisfied": satisfied_threshold,
                        "partial": partial_threshold,
                        "min_aggregate": min_aggregate,
                        "required_dimensions": required_dimensions
                    },
                    "total_requirements_evaluated": len(requirement_results),
                    "satisfied_count": len([r for r in requirement_results if r['status'] == 'satisfied']),
                    "partial_count": len([r for r in requirement_results if r['status'] == 'partial']),
                    "unsatisfied_count": len([r for r in requirement_results if r['status'] == 'unsatisfied'])
                },
                "trace_id": conjunctive_trace_id
            }
            
            return result
    
    def _evaluate_requirements(self, 
                             aggregate_scores: Dict[str, Any],
                             satisfied_threshold: float,
                             partial_threshold: float,
                             min_aggregate: float,
                             required_dimensions: List[str]) -> List[Dict[str, Any]]:
        """Evalúa cada requisito individualmente."""
        requirement_results = []
        
        # 1. Evaluar puntuación global/agregada
        global_score = aggregate_scores.get('global', aggregate_scores.get('aggregate_score', 0.0))
        requirement_results.append(self._evaluate_single_requirement(
            'global_score', global_score, satisfied_threshold, partial_threshold,
            f"Puntuación global debe ser >= {min_aggregate}"
        ))
        
        # 2. Evaluar dimensiones requeridas
        for dimension in required_dimensions:
            if dimension != 'global':
                dimension_key = f'dimension:{dimension}'
                dimension_score = aggregate_scores.get(dimension_key, 0.0)
                requirement_results.append(self._evaluate_single_requirement(
                    f'dimension_{dimension}', dimension_score, satisfied_threshold, partial_threshold,
                    f"Dimensión {dimension} debe cumplir umbrales"
                ))
        
        # 3. Evaluar puntos del decálogo (si están presentes)
        for key, score in aggregate_scores.items():
            if key.startswith('punto_decalogo:'):
                punto_num = key.split(':')[1]
                requirement_results.append(self._evaluate_single_requirement(
                    f'punto_decalogo_{punto_num}', score, satisfied_threshold, partial_threshold,
                    f"Punto del decálogo {punto_num} debe cumplir umbrales"
                ))
        
        # 4. Verificar puntuación mínima agregada
        if global_score < min_aggregate:
            requirement_results.append({
                'requirement_id': 'min_aggregate_threshold',
                'description': f"Puntuación agregada mínima de {min_aggregate}",
                'actual_value': global_score,
                'expected_value': min_aggregate,
                'status': 'unsatisfied',
                'gap': min_aggregate - global_score
            })
        else:
            requirement_results.append({
                'requirement_id': 'min_aggregate_threshold',
                'description': f"Puntuación agregada mínima de {min_aggregate}",
                'actual_value': global_score,
                'expected_value': min_aggregate,
                'status': 'satisfied',
                'gap': 0.0
            })
        
        return requirement_results
    
    def _evaluate_single_requirement(self,
                                   requirement_id: str,
                                   actual_score: float,
                                   satisfied_threshold: float,
                                   partial_threshold: float,
                                   description: str) -> Dict[str, Any]:
        """Evalúa un requisito individual."""
        if actual_score >= satisfied_threshold:
            status = 'satisfied'
            gap = 0.0
        elif actual_score >= partial_threshold:
            status = 'partial'
            gap = satisfied_threshold - actual_score
        else:
            status = 'unsatisfied'
            gap = satisfied_threshold - actual_score
        
        return {
            'requirement_id': requirement_id,
            'description': description,
            'actual_value': actual_score,
            'expected_value': satisfied_threshold,
            'status': status,
            'gap': gap
        }
    
    def _determine_overall_status(self, requirement_results: List[Dict[str, Any]]) -> SatisfiabilityStatus:
        """Determina el estado general de satisfacibilidad."""
        if not requirement_results:
            return SatisfiabilityStatus.UNSATISFIED
        
        status_counts = {'satisfied': 0, 'partial': 0, 'unsatisfied': 0}
        
        for result in requirement_results:
            status_counts[result['status']] += 1
        
        total_requirements = len(requirement_results)
        
        # Lógica conjuntiva: todos deben estar satisfechos para SATISFIED
        if status_counts['satisfied'] == total_requirements:
            return SatisfiabilityStatus.SATISFIED
        elif status_counts['unsatisfied'] == 0:
            # Solo satisfechos y parciales -> PARTIAL
            return SatisfiabilityStatus.PARTIAL
        elif status_counts['satisfied'] > 0 or status_counts['partial'] > 0:
            # Mezcla con algunos insatisfechos -> PARTIAL
            return SatisfiabilityStatus.PARTIAL
        else:
            # Todos insatisfechos -> UNSATISFIED
            return SatisfiabilityStatus.UNSATISFIED
    
    def _identify_unsatisfied_requirements(self, requirement_results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Identifica requisitos no cumplidos (unsatisfied y partial)."""
        unsatisfied = []
        
        for result in requirement_results:
            if result['status'] in ['unsatisfied', 'partial']:
                unsatisfied.append({
                    'requirement_id': result['requirement_id'],
                    'description': result['description'],
                    'status': result['status'],
                    'actual_value': result['actual_value'],
                    'expected_value': result['expected_value'],
                    'gap': result['gap']
                })
        
        return unsatisfied
    
    def _update_conjunctive_lineage(self,
                                  trace_id: str,
                                  aggregate_scores: Dict[str, Any],
                                  evaluation_id: str):
        """Actualiza la trazabilidad del modelo conjuntivo."""
        try:
            # Crear linaje para la evaluación conjuntiva
            self.trace_manager.create_lineage(
                trace_id=trace_id,
                source_document="conjunctive_evaluation",
                document_section="satisfiability_assessment"
            )
            
            # Recopilar IDs de puntuaciones que contribuyeron
            contributing_score_ids = []
            for key, value in aggregate_scores.items():
                if isinstance(value, dict) and 'trace_id' in value:
                    contributing_score_ids.append(key)
            
            # Actualizar linaje con información de evaluación
            self.trace_manager.update_lineage(
                trace_id,
                score_ids=contributing_score_ids,
                final_report_id=evaluation_id
            )
            
        except Exception as e:
            from ingestion_engine.exception_telemetry import log_structured_exception
            log_structured_exception(
                type(e), e, e.__traceback__,
                context={
                    "evaluation_id": evaluation_id,
                    "evidence_count": len(evidence),
                    "satisfiability_status": satisfiability_status
                },
                component="conjunctive_model",
                operation="update_lineage"
            )
    
    def _load_rubric_config(self) -> Optional[Dict[str, Any]]:
        """Carga configuración desde archivo YAML si está disponible."""
        try:
            import os
            if not os.path.exists(self.rubric_path):
                return None
            
            # Importación condicional de yaml
            try:
                import yaml
            except ImportError:
                return None
            
            with open(self.rubric_path, 'r', encoding='utf-8') as f:
                rubric_data = yaml.safe_load(f)
            
            # Extraer configuración relevante para ConjunctiveModel
            config = {}
            
            if 'thresholds' in rubric_data:
                config['thresholds'] = rubric_data['thresholds']
            
            if 'conjunctive_evaluation' in rubric_data:
                config['conjunctive_evaluation'] = rubric_data['conjunctive_evaluation']
            
            return config
            
        except Exception as e:
            from ingestion_engine.exception_telemetry import log_structured_exception
            log_structured_exception(
                type(e), e, e.__traceback__,
                context={
                    "rubric_path": self.rubric_path,
                    "path_exists": os.path.exists(self.rubric_path) if 'os' in locals() else False
                },
                component="conjunctive_model",
                operation="load_rubric_config"
            )
            return None
    
    def get_effective_thresholds(self, evaluation_rubric: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Obtiene umbrales efectivos combinando fuentes de configuración."""
        # Prioridad: evaluation_rubric > archivo YAML > valores predeterminados
        
        effective = self.default_thresholds.copy()
        
        # Aplicar configuración desde archivo YAML
        if self.loaded_config and 'thresholds' in self.loaded_config:
            effective.update(self.loaded_config['thresholds'])
        
        # Aplicar configuración desde evaluation_rubric (prioridad más alta)
        if evaluation_rubric and 'thresholds' in evaluation_rubric:
            effective.update(evaluation_rubric['thresholds'])
        
        return effective