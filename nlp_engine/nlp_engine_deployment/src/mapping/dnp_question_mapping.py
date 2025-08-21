"""
DNP PDT Question Mapping System
Maps evaluation questions to Decálogo framework points and DNP value chain positions.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Union
from enum import Enum
import json
import logging

logger = logging.getLogger(__name__)


class DNPValueChainPosition(Enum):
    """DNP Value Chain Positions based on MGA methodology"""
    INPUTS = "inputs"          # Recursos, presupuesto, humano, técnico
    ACTIVITIES = "activities"  # Acciones, procesos, procedimientos
    PRODUCTS = "products"      # Productos, bienes, servicios, entregables
    RESULTS = "results"        # Resultados, efectos, cambios, mejoras
    IMPACTS = "impacts"        # Impacto, transformación, bienestar


class DecalogoPoint(Enum):
    """Decálogo de Derechos Humanos Points"""
    VIDA_SEGURIDAD = 1          # Derecho a la vida, a la seguridad y a la convivencia
    IGUALDAD_GENERO = 2         # Igualdad de la mujer y equidad de género
    AGUA_AMBIENTE = 3           # Derecho humano al agua, ambiente sano y gestión del riesgo
    SALUD = 4                   # Derecho humano a la salud
    VICTIMAS_PAZ = 5            # Derechos de las víctimas y construcción de paz
    NINEZ_JUVENTUD = 6          # Derechos de la niñez, la juventud y fortalecimiento familiar
    TERRITORIO_RURAL = 7        # Ordenamiento territorial, tierras y desarrollo rural
    LIDERES_SOCIALES = 8        # Protección y promoción de líderes sociales
    PRIVADOS_LIBERTAD = 9       # Personas privadas de la libertad
    TRABAJO_DECENTE = 10        # Trabajo decente y seguridad social
    PARTICIPACION = 11          # Participación ciudadana y protesta social


@dataclass
class QuestionMapping:
    """Maps a question to its normative references"""
    question_id: str
    dimension_id: str
    decalogo_point: DecalogoPoint
    value_chain_position: DNPValueChainPosition
    question_text: str
    expected_evidence: str
    mandatory: bool = True
    weight: float = 1.0


@dataclass
class ValidationResult:
    """Result of mapping validation"""
    is_valid: bool
    missing_mappings: List[str] = field(default_factory=list)
    invalid_mappings: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


class DNPQuestionMappingSystem:
    """System for managing question mappings to normative frameworks"""
    
    def __init__(self):
        self.mappings: Dict[str, QuestionMapping] = {}
        self._load_default_mappings()
    
    def _load_default_mappings(self):
        """Load default question mappings based on DNP methodology"""
        
        # DE-1: Lógica de Intervención y Coherencia Interna
        de1_mappings = [
            QuestionMapping(
                question_id="Q1",
                dimension_id="DE1", 
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,  # Default, can vary by context
                value_chain_position=DNPValueChainPosition.PRODUCTS,
                question_text="¿El PDT define productos medibles alineados con la prioridad?",
                expected_evidence="Listado exhaustivo de productos concretos y medibles con valor meta cuantificable"
            ),
            QuestionMapping(
                question_id="Q2",
                dimension_id="DE1",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.PRODUCTS,
                question_text="¿Las metas de producto incluyen responsable institucional?",
                expected_evidence="Cada meta con cargo o dependencia institucional responsable explícito"
            ),
            QuestionMapping(
                question_id="Q3", 
                dimension_id="DE1",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.RESULTS,
                question_text="¿Formula resultados medibles con línea base y meta al 2027?",
                expected_evidence="Indicadores con línea base 2023 y meta cuantitativa ambiciosa 2027"
            ),
            QuestionMapping(
                question_id="Q4",
                dimension_id="DE1", 
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.RESULTS,
                question_text="¿Resultados y productos están lógicamente vinculados según la cadena de valor?",
                expected_evidence="Descripción explícita de relación causal entre productos y resultados"
            ),
            QuestionMapping(
                question_id="Q5",
                dimension_id="DE1",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD, 
                value_chain_position=DNPValueChainPosition.IMPACTS,
                question_text="¿El impacto esperado está definido y alineado al Decálogo?",
                expected_evidence="Proyección de indicador de bienestar alineado con Decálogo"
            ),
            QuestionMapping(
                question_id="Q6",
                dimension_id="DE1",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.IMPACTS,
                question_text="¿Existe una explicación explícita de la lógica de intervención completa?",
                expected_evidence="Párrafo explicativo o diagrama integral de lógica de intervención"
            ),
        ]
        
        # DE-2: Inclusión Temática - Subdimensión 2.1 Diagnóstico
        de2_diag_mappings = [
            QuestionMapping(
                question_id="D1",
                dimension_id="DE2",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.INPUTS,
                question_text="Línea base 2023 con fuente citada",
                expected_evidence="Tabla o gráfico con valor de 2023 + referencia"
            ),
            QuestionMapping(
                question_id="D2", 
                dimension_id="DE2",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.INPUTS,
                question_text="Serie histórica ≥ 5 años",
                expected_evidence="Muestra de al menos cinco puntos temporales 2018-2023"
            ),
            QuestionMapping(
                question_id="D3",
                dimension_id="DE2",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD, 
                value_chain_position=DNPValueChainPosition.INPUTS,
                question_text="Identificación de causas directas",
                expected_evidence="Texto analítico que explique por qué ocurre la brecha"
            ),
            QuestionMapping(
                question_id="D4",
                dimension_id="DE2",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.INPUTS, 
                question_text="Identificación de causas estructurales",
                expected_evidence="Mención explícita de determinantes: pobreza, conflicto, género"
            ),
            QuestionMapping(
                question_id="D5",
                dimension_id="DE2",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.INPUTS,
                question_text="Brechas territoriales detalladas", 
                expected_evidence="Comparación intra-municipal: urbano/rural, comunas, corregimientos"
            ),
            QuestionMapping(
                question_id="D6",
                dimension_id="DE2", 
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.INPUTS,
                question_text="Grupos poblacionales afectados identificados",
                expected_evidence="Cuadro o lista mencionando niñez, mujeres, pueblos indígenas"
            ),
        ]
        
        # DE-2: Subdimensión 2.2 Alineación Estratégica  
        de2_align_mappings = [
            QuestionMapping(
                question_id="O1",
                dimension_id="DE2",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.RESULTS,
                question_text="Objetivo específico alineado con transformaciones del PND",
                expected_evidence="Referencia explícita a catalizadores o transformaciones del PND"
            ),
            QuestionMapping(
                question_id="O2",
                dimension_id="DE2", 
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.RESULTS,
                question_text="Indicador de resultado con línea base y meta transformadora",
                expected_evidence="Valor inicial + meta cuantificada a 2027 que busque cambio sistémico"
            ),
            QuestionMapping(
                question_id="O3",
                dimension_id="DE2",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.RESULTS, 
                question_text="Meta que aborde problemas estructurales del territorio",
                expected_evidence="Indicador que enfrente causas profundas identificadas en diagnóstico"
            ),
            QuestionMapping(
                question_id="O4",
                dimension_id="DE2",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.IMPACTS,
                question_text="Relación explícita con múltiples ODS", 
                expected_evidence="Al menos 3 ODS citados y justificados en la ficha del proyecto"
            ),
            QuestionMapping(
                question_id="O5",
                dimension_id="DE2",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.IMPACTS,
                question_text="Acción o programa con visión de largo plazo",
                expected_evidence="Programa que trascienda el período de gobierno con sostenibilidad"
            ),
            QuestionMapping(
                question_id="O6",
                dimension_id="DE2", 
                decalogo_point=DecalogoPoint.AGUA_AMBIENTE,
                value_chain_position=DNPValueChainPosition.IMPACTS,
                question_text="Articulación con determinantes ambientales del ordenamiento",
                expected_evidence="Mención de protección del suelo rural, estructura ecológica"
            ),
        ]
        
        # DE-2: Subdimensión 2.3 Territorialización
        de2_terr_mappings = [
            QuestionMapping(
                question_id="T1",
                dimension_id="DE2",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.PRODUCTS,
                question_text="Proyecto codificado en BPIN o código interno",
                expected_evidence="Número BPIN o código visible en el anexo del PDT"
            ),
            QuestionMapping(
                question_id="T2",
                dimension_id="DE2",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD, 
                value_chain_position=DNPValueChainPosition.INPUTS,
                question_text="Monto plurianual 2024-2027",
                expected_evidence="Valores anuales o acumulado desagregado 2024-2027 especificado"
            ),
            QuestionMapping(
                question_id="T3", 
                dimension_id="DE2",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.INPUTS,
                question_text="Fuente de financiación identificada",
                expected_evidence="SG-P, Regalías, Propios, Convenios, etc."
            ),
            QuestionMapping(
                question_id="T4",
                dimension_id="DE2",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.INPUTS, 
                question_text="Asignación ≥ 1% del total presupuestal",
                expected_evidence="Cálculo explícito dentro del Plan Plurianual de Inversiones (PPI)"
            ),
            QuestionMapping(
                question_id="T5",
                dimension_id="DE2",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.ACTIVITIES,
                question_text="Distribución geográfica o sectorial clara",
                expected_evidence="Tabla que desagrega por comuna, corregimiento o sector"
            ),
        ]
        
        # DE-2: Subdimensión 2.4 Seguimiento
        de2_seg_mappings = [
            QuestionMapping(
                question_id="S1",
                dimension_id="DE2",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.PRODUCTS, 
                question_text="Indicadores de producto y resultado en SUIFP-T",
                expected_evidence="Listado con códigos específicos"
            ),
            QuestionMapping(
                question_id="S2",
                dimension_id="DE2",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.ACTIVITIES,
                question_text="Periodicidad de reporte especificada",
                expected_evidence="Frecuencia de reporte: mensual, trimestral, anual"
            ),
            QuestionMapping(
                question_id="S3", 
                dimension_id="DE2",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.ACTIVITIES,
                question_text="Dependencia responsable de seguimiento",
                expected_evidence="Secretaría, oficina u organismo designado explícitamente"
            ),
            QuestionMapping(
                question_id="S4",
                dimension_id="DE2",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.ACTIVITIES,
                question_text="Coordinación con nivel nacional o departamental", 
                expected_evidence="Convenio, protocolo o comité de articulación"
            ),
        ]
        
        # DE-3: Planificación y Adecuación Presupuestal
        de3_mappings = [
            QuestionMapping(
                question_id="G1",
                dimension_id="DE3",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.INPUTS,
                question_text="¿Existe identificación de fuentes de financiación diversificadas?",
                expected_evidence="Listado de fuentes: Recursos propios, SGR, PGN, banca, cooperación"
            ),
            QuestionMapping(
                question_id="G2",
                dimension_id="DE3",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD, 
                value_chain_position=DNPValueChainPosition.INPUTS,
                question_text="¿Se presenta distribución presupuestal anualizada?",
                expected_evidence="Tabla con montos por año 2024-2027"
            ),
            QuestionMapping(
                question_id="A1",
                dimension_id="DE3",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.RESULTS,
                question_text="¿Los montos son coherentes con la ambición de las metas?",
                expected_evidence="Análisis de suficiencia presupuestal o justificación de montos"
            ),
            QuestionMapping(
                question_id="A2",
                dimension_id="DE3", 
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.ACTIVITIES,
                question_text="¿Hay estrategia de gestión de recursos adicionales?",
                expected_evidence="Plan de consecución de recursos o alianzas documentado"
            ),
            QuestionMapping(
                question_id="R1",
                dimension_id="DE3",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.PRODUCTS, 
                question_text="¿Los recursos están trazados en el PPI con códigos?",
                expected_evidence="Monto específico + código BPIN o identificador presupuestal"
            ),
            QuestionMapping(
                question_id="R2",
                dimension_id="DE3",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.ACTIVITIES,
                question_text="¿Se identifica necesidad de fortalecer capacidades?",
                expected_evidence="Mención de requerimientos de personal técnico o institucional"
            ),
            QuestionMapping(
                question_id="S1_DE3", 
                dimension_id="DE3",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.RESULTS,
                question_text="¿El presupuesto está alineado con el plan indicativo?",
                expected_evidence="Correspondencia entre PPI y metas del plan indicativo"
            ),
            QuestionMapping(
                question_id="S2_DE3",
                dimension_id="DE3",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.ACTIVITIES,
                question_text="¿Existe plan de contingencia presupuestal?",
                expected_evidence="Escenarios alternativos o fuentes de respaldo identificadas"
            ),
        ]
        
        # DE-4: Cadena de Valor
        de4_mappings = [
            QuestionMapping(
                question_id="CV1",
                dimension_id="DE4",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.INPUTS,
                question_text="Diagnóstico con línea base y brechas claras",
                expected_evidence="Diagnóstico con datos de línea base y identificación de brechas detalladas"
            ),
            QuestionMapping(
                question_id="CV2",
                dimension_id="DE4", 
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.RESULTS,
                question_text="Causalidad explícita entre productos, resultados e impacto",
                expected_evidence="Secuencia clara entre actividades, productos, resultados e impactos"
            ),
            QuestionMapping(
                question_id="CV3",
                dimension_id="DE4",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.RESULTS,
                question_text="Metas formuladas con claridad y ambición transformadora", 
                expected_evidence="Metas claras, medibles con línea base y meta cuantitativa ambiciosa"
            ),
            QuestionMapping(
                question_id="CV4",
                dimension_id="DE4",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.ACTIVITIES,
                question_text="Programas o acciones detalladas con responsable y presupuesto",
                expected_evidence="Programas con responsables institucionales y presupuesto identificado"
            ),
            QuestionMapping(
                question_id="CV5", 
                dimension_id="DE4",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.ACTIVITIES,
                question_text="Territorialización de las intervenciones (geográfica o sectorial)",
                expected_evidence="Intervenciones definidas para áreas geográficas específicas"
            ),
            QuestionMapping(
                question_id="CV6",
                dimension_id="DE4",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.ACTIVITIES,
                question_text="Vinculación institucional (articulación con sectores o niveles)",
                expected_evidence="Articulación con otras instituciones o niveles de gobierno"
            ),
            QuestionMapping(
                question_id="CV7",
                dimension_id="DE4", 
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.PRODUCTS,
                question_text="Seguimiento con indicadores y calendario definido",
                expected_evidence="Indicadores de seguimiento con periodicidad definida"
            ),
            QuestionMapping(
                question_id="CV8",
                dimension_id="DE4",
                decalogo_point=DecalogoPoint.VIDA_SEGURIDAD,
                value_chain_position=DNPValueChainPosition.IMPACTS,
                question_text="Proyección de impacto o beneficio con alineación al Decálogo",
                expected_evidence="Impacto proyectado alineado con principios del Decálogo"
            ),
        ]
        
        # Consolidate all mappings
        all_mappings = (de1_mappings + de2_diag_mappings + de2_align_mappings + 
                       de2_terr_mappings + de2_seg_mappings + de3_mappings + de4_mappings)
        
        # Store in dictionary for easy access
        for mapping in all_mappings:
            self.mappings[mapping.question_id] = mapping
        
        logger.info(f"Loaded {len(self.mappings)} default question mappings")
    
    def get_mapping(self, question_id: str) -> Optional[QuestionMapping]:
        """Get mapping for a specific question"""
        return self.mappings.get(question_id)
    
    def get_mappings_by_dimension(self, dimension_id: str) -> List[QuestionMapping]:
        """Get all mappings for a specific dimension"""
        return [mapping for mapping in self.mappings.values() 
                if mapping.dimension_id == dimension_id]
    
    def get_mappings_by_decalogo_point(self, decalogo_point: DecalogoPoint) -> List[QuestionMapping]:
        """Get all mappings for a specific Decálogo point"""
        return [mapping for mapping in self.mappings.values()
                if mapping.decalogo_point == decalogo_point]
    
    def get_mappings_by_value_chain_position(self, position: DNPValueChainPosition) -> List[QuestionMapping]:
        """Get all mappings for a specific value chain position"""
        return [mapping for mapping in self.mappings.values()
                if mapping.value_chain_position == position]
    
    def update_mapping(self, question_id: str, decalogo_point: DecalogoPoint, 
                      value_chain_position: DNPValueChainPosition):
        """Update the normative mapping for a question"""
        if question_id in self.mappings:
            self.mappings[question_id].decalogo_point = decalogo_point
            self.mappings[question_id].value_chain_position = value_chain_position
            logger.info(f"Updated mapping for {question_id}")
        else:
            logger.warning(f"Question {question_id} not found in mappings")
    
    def validate_mappings(self) -> ValidationResult:
        """Validate that all mappings are properly defined"""
        result = ValidationResult(is_valid=True)
        
        # Check for missing mappings
        for question_id, mapping in self.mappings.items():
            if not mapping.decalogo_point or not mapping.value_chain_position:
                result.missing_mappings.append(question_id)
                result.is_valid = False
        
        # Check for invalid combinations
        for question_id, mapping in self.mappings.items():
            # Validate DE4 questions have appropriate value chain positions
            if (mapping.dimension_id == "DE4" and 
                mapping.value_chain_position not in [DNPValueChainPosition.INPUTS, 
                                                   DNPValueChainPosition.ACTIVITIES,
                                                   DNPValueChainPosition.PRODUCTS,
                                                   DNPValueChainPosition.RESULTS,
                                                   DNPValueChainPosition.IMPACTS]):
                result.invalid_mappings.append(f"{question_id}: Invalid value chain position for DE4")
                result.is_valid = False
        
        # Check for dimension coverage
        dimensions_covered = set(mapping.dimension_id for mapping in self.mappings.values())
        required_dimensions = {"DE1", "DE2", "DE3", "DE4"}
        missing_dims = required_dimensions - dimensions_covered
        if missing_dims:
            result.warnings.append(f"Missing coverage for dimensions: {missing_dims}")
        
        logger.info(f"Mapping validation: {'PASSED' if result.is_valid else 'FAILED'}")
        return result
    
    def export_mappings(self, filepath: str):
        """Export mappings to JSON file"""
        export_data = {}
        for question_id, mapping in self.mappings.items():
            export_data[question_id] = {
                "dimension_id": mapping.dimension_id,
                "decalogo_point": mapping.decalogo_point.value,
                "value_chain_position": mapping.value_chain_position.value,
                "question_text": mapping.question_text,
                "expected_evidence": mapping.expected_evidence,
                "mandatory": mapping.mandatory,
                "weight": mapping.weight
            }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Exported {len(export_data)} mappings to {filepath}")
    
    def import_mappings(self, filepath: str) -> ValidationResult:
        """Import mappings from JSON file with validation"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                import_data = json.load(f)
            
            new_mappings = {}
            for question_id, data in import_data.items():
                try:
                    mapping = QuestionMapping(
                        question_id=question_id,
                        dimension_id=data['dimension_id'],
                        decalogo_point=DecalogoPoint(data['decalogo_point']),
                        value_chain_position=DNPValueChainPosition(data['value_chain_position']),
                        question_text=data['question_text'],
                        expected_evidence=data['expected_evidence'],
                        mandatory=data.get('mandatory', True),
                        weight=data.get('weight', 1.0)
                    )
                    new_mappings[question_id] = mapping
                except (KeyError, ValueError) as e:
                    logger.error(f"Error importing mapping for {question_id}: {e}")
                    raise
            
            # Validate imported mappings
            self.mappings = new_mappings
            validation_result = self.validate_mappings()
            
            if validation_result.is_valid:
                logger.info(f"Successfully imported {len(new_mappings)} mappings from {filepath}")
            else:
                logger.error(f"Validation failed for imported mappings: {validation_result}")
            
            return validation_result
            
        except Exception as e:
            logger.error(f"Failed to import mappings from {filepath}: {e}")
            return ValidationResult(
                is_valid=False,
                warnings=[f"Import failed: {str(e)}"]
            )
    
    def get_mapping_statistics(self) -> Dict[str, int]:
        """Get statistics about current mappings"""
        stats = {
            "total_questions": len(self.mappings),
            "by_dimension": {},
            "by_decalogo_point": {},
            "by_value_chain_position": {}
        }
        
        for mapping in self.mappings.values():
            # Count by dimension
            stats["by_dimension"][mapping.dimension_id] = stats["by_dimension"].get(mapping.dimension_id, 0) + 1
            
            # Count by Decálogo point
            point_name = mapping.decalogo_point.name
            stats["by_decalogo_point"][point_name] = stats["by_decalogo_point"].get(point_name, 0) + 1
            
            # Count by value chain position
            position_name = mapping.value_chain_position.value
            stats["by_value_chain_position"][position_name] = stats["by_value_chain_position"].get(position_name, 0) + 1
        
        return stats