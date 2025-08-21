"""
Sistema Integrado de Validación Normativa para PDTs
Diseñado para integración orgánica en flujos de análisis existentes
"""

from typing import Dict, List, Any, Optional, Tuple, Set
from dataclasses import dataclass, field
from enum import Enum
import asyncio
import json
import logging
from datetime import datetime
import hashlib

from .models import SectionBlock, SectionType, QualityIndicators
from .validator import PDTValidator, ValidationResult


class NormativeLevel(Enum):
    """Niveles de validación normativa según jerarquía jurídica"""
    CONSTITUTIONAL = "constitutional"  # Constitución y jurisprudencia constitucional
    LEGAL = "legal"  # Leyes y códigos
    REGULATORY = "regulatory"  # Decretos y resoluciones
    TECHNICAL = "technical"  # Guías DNP y estándares técnicos
    OPERATIONAL = "operational"  # Procedimientos internos


class ComplianceStatus(Enum):
    """Estados de cumplimiento normativo"""
    COMPLIANT = "compliant"
    NON_COMPLIANT = "non_compliant"
    PARTIALLY_COMPLIANT = "partially_compliant"
    REQUIRES_REVIEW = "requires_review"
    NOT_APPLICABLE = "not_applicable"


@dataclass
class NormativeReference:
    """Referencia normativa específica"""
    norm_id: str
    title: str
    level: NormativeLevel
    article: Optional[str] = None
    paragraph: Optional[str] = None
    effective_date: Optional[str] = None
    url: Optional[str] = None


@dataclass
class ComplianceCheck:
    """Verificación específica de cumplimiento"""
    check_id: str
    description: str
    norm_reference: NormativeReference
    required: bool = True
    validation_logic: str = ""  # XPath, regex, o lógica de validación
    expected_evidence: List[str] = field(default_factory=list)


@dataclass
class ValidationFinding:
    """Hallazgo de validación normativa"""
    finding_id: str
    check_id: str
    status: ComplianceStatus
    confidence: float
    message: str
    evidence_found: List[str] = field(default_factory=list)
    evidence_missing: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    risk_level: str = "medium"  # low, medium, high, critical


@dataclass
class NormativeValidationResult:
    """Resultado completo de validación normativa"""
    pdt_id: str
    validation_timestamp: str
    overall_compliance_score: float
    findings: List[ValidationFinding] = field(default_factory=list)
    summary_by_level: Dict[str, Dict] = field(default_factory=dict)
    integration_metadata: Dict[str, Any] = field(default_factory=dict)


class NormativeKnowledgeBase:
    """Base de conocimiento normativo actualizable"""
    
    def __init__(self):
        self.norms_registry = {}
        self.compliance_checks = {}
        self.semantic_patterns = {}
        self._load_dnp_standards()
    
    def _load_dnp_standards(self):
        """Carga estándares DNP predeterminados"""
        
        # Ley 152 de 1994 - Ley Orgánica del Plan de Desarrollo
        self.register_norm(NormativeReference(
            norm_id="LEY_152_1994",
            title="Ley Orgánica del Plan de Desarrollo",
            level=NormativeLevel.LEGAL,
            effective_date="1994-07-15"
        ))
        
        # Decreto 1082 de 2015 - Decreto Único Reglamentario del Sector Administrativo
        self.register_norm(NormativeReference(
            norm_id="DECRETO_1082_2015",
            title="Decreto Único Reglamentario del Sector Administrativo",
            level=NormativeLevel.REGULATORY,
            effective_date="2015-05-26"
        ))
        
        # Guía para la formulación de Planes de Desarrollo Territorial - DNP
        self.register_norm(NormativeReference(
            norm_id="GUIA_PDT_DNP_2020",
            title="Guía para la formulación de Planes de Desarrollo Territorial",
            level=NormativeLevel.TECHNICAL,
            effective_date="2020-01-01"
        ))
        
        self._register_compliance_checks()
    
    def register_norm(self, norm: NormativeReference):
        """Registra una norma en la base de conocimiento"""
        self.norms_registry[norm.norm_id] = norm
    
    def _register_compliance_checks(self):
        """Registra verificaciones de cumplimiento específicas"""
        
        # Verificación estructura básica según Ley 152
        self.register_check(ComplianceCheck(
            check_id="LEY152_ESTRUCTURA_BASICA",
            description="Verificar estructura básica: diagnóstico, parte estratégica y plan de inversiones",
            norm_reference=self.norms_registry["LEY_152_1994"],
            required=True,
            validation_logic="sections_required: [DIAGNOSTICO, PROGRAMAS, PRESUPUESTO]",
            expected_evidence=[
                "Diagnóstico situacional del territorio",
                "Definición de objetivos y estrategias",
                "Plan plurianual de inversiones"
            ]
        ))
        
        # Verificación participación ciudadana
        self.register_check(ComplianceCheck(
            check_id="LEY152_PARTICIPACION_CIUDADANA",
            description="Verificar evidencia de participación ciudadana en formulación",
            norm_reference=self.norms_registry["LEY_152_1994"],
            required=True,
            validation_logic="keywords: [participación, ciudadana, consulta, comunidad]",
            expected_evidence=[
                "Evidencia de consultas ciudadanas",
                "Registro de participación comunitaria",
                "Incorporación de propuestas ciudadanas"
            ]
        ))
        
        # Verificación articulación con PND
        self.register_check(ComplianceCheck(
            check_id="GUIA_ARTICULACION_PND",
            description="Verificar articulación con Plan Nacional de Desarrollo",
            norm_reference=self.norms_registry["GUIA_PDT_DNP_2020"],
            required=True,
            validation_logic="keywords: [plan nacional, pnd, articulación, pacto]",
            expected_evidence=[
                "Referencia explícita al PND vigente",
                "Alineación con pactos del PND",
                "Metas articuladas con objetivos nacionales"
            ]
        ))
    
    def register_check(self, check: ComplianceCheck):
        """Registra una verificación de cumplimiento"""
        self.compliance_checks[check.check_id] = check
    
    def get_applicable_checks(self, pdt_type: str = "municipal") -> List[ComplianceCheck]:
        """Obtiene verificaciones aplicables según tipo de PDT"""
        # Por ahora retorna todas, pero se puede filtrar por tipo
        return list(self.compliance_checks.values())


class NormativeValidationEngine:
    """Motor de validación normativa integrado"""
    
    def __init__(self, knowledge_base: Optional[NormativeKnowledgeBase] = None):
        self.knowledge_base = knowledge_base or NormativeKnowledgeBase()
        self.pdt_validator = PDTValidator()  # Integración con validador existente
        self.logger = logging.getLogger(__name__)
    
    async def validate_normative_compliance(self, 
                                          pdt_id: str,
                                          sections: List[SectionBlock],
                                          metadata: Dict[str, Any]) -> NormativeValidationResult:
        """
        Validación normativa integral que se integra orgánicamente con el flujo existente
        
        Args:
            pdt_id: Identificador del PDT
            sections: Secciones procesadas del documento
            metadata: Metadatos extraídos
        
        Returns:
            Resultado completo de validación normativa
        """
        
        validation_start = datetime.now().isoformat()
        applicable_checks = self.knowledge_base.get_applicable_checks()
        findings = []
        
        # Ejecutar verificaciones en paralelo para optimizar rendimiento
        tasks = []
        for check in applicable_checks:
            task = self._execute_compliance_check(check, sections, metadata)
            tasks.append(task)
        
        check_results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Procesar resultados
        for i, result in enumerate(check_results):
            if isinstance(result, Exception):
                self.logger.warning(f"Error en verificación {applicable_checks[i].check_id}: {result}")
                continue
            
            if result:
                findings.append(result)
        
        # Calcular score de cumplimiento general
        overall_score = self._calculate_compliance_score(findings)
        
        # Generar resumen por nivel normativo
        summary_by_level = self._generate_level_summary(findings)
        
        # Metadatos de integración para sistemas downstream
        integration_metadata = self._generate_integration_metadata(findings, sections)
        
        return NormativeValidationResult(
            pdt_id=pdt_id,
            validation_timestamp=validation_start,
            overall_compliance_score=overall_score,
            findings=findings,
            summary_by_level=summary_by_level,
            integration_metadata=integration_metadata
        )
    
    async def _execute_compliance_check(self, 
                                      check: ComplianceCheck,
                                      sections: List[SectionBlock],
                                      metadata: Dict[str, Any]) -> Optional[ValidationFinding]:
        """Ejecuta una verificación específica de cumplimiento"""
        
        try:
            # Preparar contexto para verificación
            full_text = " ".join([section.text for section in sections])
            section_texts = {section.section_type: section.text for section in sections}
            
            # Ejecutar lógica de validación según el tipo
            if check.validation_logic.startswith("sections_required:"):
                return await self._validate_required_sections(check, sections)
            elif check.validation_logic.startswith("keywords:"):
                return await self._validate_keywords(check, full_text)
            else:
                # Lógica personalizada - expandible
                return await self._execute_custom_validation(check, sections, metadata)
                
        except Exception as e:
            self.logger.error(f"Error ejecutando verificación {check.check_id}: {e}")
            return None
    
    async def _validate_required_sections(self, 
                                        check: ComplianceCheck,
                                        sections: List[SectionBlock]) -> ValidationFinding:
        """Valida presencia de secciones requeridas"""
        
        # Extraer secciones requeridas de la lógica de validación
        logic_parts = check.validation_logic.split(": ")[1]
        required_sections = json.loads(logic_parts.replace("[", "[\"").replace("]", "\"]").replace(", ", "\", \""))
        
        found_sections = [section.section_type.value.upper() for section in sections]
        missing_sections = [req for req in required_sections if req not in found_sections]
        
        if not missing_sections:
            status = ComplianceStatus.COMPLIANT
            confidence = 1.0
            message = "Todas las secciones requeridas están presentes"
            risk_level = "low"
        else:
            status = ComplianceStatus.NON_COMPLIANT
            confidence = 1.0
            message = f"Faltan secciones requeridas: {', '.join(missing_sections)}"
            risk_level = "high"
        
        return ValidationFinding(
            finding_id=f"{check.check_id}_{hashlib.md5(str(sections).encode()).hexdigest()[:8]}",
            check_id=check.check_id,
            status=status,
            confidence=confidence,
            message=message,
            evidence_found=[sec for sec in required_sections if sec in found_sections],
            evidence_missing=missing_sections,
            recommendations=self._generate_recommendations(check, status),
            risk_level=risk_level
        )
    
    async def _validate_keywords(self, 
                               check: ComplianceCheck,
                               full_text: str) -> ValidationFinding:
        """Valida presencia de palabras clave normativas"""
        
        # Extraer keywords de la lógica de validación
        logic_parts = check.validation_logic.split(": ")[1]
        keywords = json.loads(logic_parts.replace("[", "[\"").replace("]", "\"]").replace(", ", "\", \""))
        
        full_text_lower = full_text.lower()
        found_keywords = [kw for kw in keywords if kw in full_text_lower]
        missing_keywords = [kw for kw in keywords if kw not in full_text_lower]
        
        # Calcular score basado en keywords encontradas
        coverage_ratio = len(found_keywords) / len(keywords) if keywords else 0
        
        if coverage_ratio >= 0.8:
            status = ComplianceStatus.COMPLIANT
            risk_level = "low"
        elif coverage_ratio >= 0.5:
            status = ComplianceStatus.PARTIALLY_COMPLIANT
            risk_level = "medium"
        else:
            status = ComplianceStatus.NON_COMPLIANT
            risk_level = "high"
        
        message = f"Cobertura de elementos normativos: {coverage_ratio:.1%}"
        
        return ValidationFinding(
            finding_id=f"{check.check_id}_{hashlib.md5(full_text[:100].encode()).hexdigest()[:8]}",
            check_id=check.check_id,
            status=status,
            confidence=min(1.0, coverage_ratio + 0.2),  # Ajuste de confianza
            message=message,
            evidence_found=found_keywords,
            evidence_missing=missing_keywords,
            recommendations=self._generate_recommendations(check, status),
            risk_level=risk_level
        )
    
    async def _execute_custom_validation(self, 
                                       check: ComplianceCheck,
                                       sections: List[SectionBlock],
                                       metadata: Dict[str, Any]) -> ValidationFinding:
        """Ejecuta validación personalizada - extensible para nuevas reglas"""
        
        # Placeholder para lógicas de validación más complejas
        # Aquí se pueden implementar validaciones específicas por entidad o contexto
        
        return ValidationFinding(
            finding_id=f"{check.check_id}_custom",
            check_id=check.check_id,
            status=ComplianceStatus.REQUIRES_REVIEW,
            confidence=0.5,
            message="Verificación personalizada requiere revisión manual",
            recommendations=["Revisar manualmente la conformidad con la norma"],
            risk_level="medium"
        )
    
    def _calculate_compliance_score(self, findings: List[ValidationFinding]) -> float:
        """Calcula score general de cumplimiento normativo"""
        if not findings:
            return 0.0
        
        weighted_scores = []
        for finding in findings:
            if finding.status == ComplianceStatus.COMPLIANT:
                score = 1.0
            elif finding.status == ComplianceStatus.PARTIALLY_COMPLIANT:
                score = 0.5
            elif finding.status == ComplianceStatus.REQUIRES_REVIEW:
                score = 0.3
            else:  # NON_COMPLIANT or NOT_APPLICABLE
                score = 0.0
            
            # Ponderar por confianza
            weighted_score = score * finding.confidence
            weighted_scores.append(weighted_score)
        
        return sum(weighted_scores) / len(weighted_scores)
    
    def _generate_level_summary(self, findings: List[ValidationFinding]) -> Dict[str, Dict]:
        """Genera resumen por nivel normativo"""
        summary = {}
        
        for finding in findings:
            check = self.knowledge_base.compliance_checks[finding.check_id]
            level = check.norm_reference.level.value
            
            if level not in summary:
                summary[level] = {
                    "total_checks": 0,
                    "compliant": 0,
                    "non_compliant": 0,
                    "partially_compliant": 0,
                    "requires_review": 0,
                    "compliance_rate": 0.0
                }
            
            summary[level]["total_checks"] += 1
            summary[level][finding.status.value] += 1
        
        # Calcular tasas de cumplimiento por nivel
        for level_data in summary.values():
            total = level_data["total_checks"]
            compliant = level_data["compliant"] + (level_data["partially_compliant"] * 0.5)
            level_data["compliance_rate"] = compliant / total if total > 0 else 0.0
        
        return summary
    
    def _generate_integration_metadata(self, 
                                     findings: List[ValidationFinding],
                                     sections: List[SectionBlock]) -> Dict[str, Any]:
        """Genera metadatos para integración con sistemas downstream"""
        
        return {
            "validation_engine_version": "1.0.0",
            "integration_points": {
                "quality_indicators_enhancement": {
                    "normative_compliance_score": self._calculate_compliance_score(findings),
                    "critical_violations": len([f for f in findings 
                                              if f.status == ComplianceStatus.NON_COMPLIANT 
                                              and f.risk_level == "critical"]),
                    "review_flags": [f.check_id for f in findings 
                                   if f.status == ComplianceStatus.REQUIRES_REVIEW]
                },
                "alert_system_triggers": [
                    {
                        "trigger_type": "compliance_alert",
                        "condition": f.status == ComplianceStatus.NON_COMPLIANT,
                        "severity": f.risk_level,
                        "message": f.message
                    } for f in findings if f.status == ComplianceStatus.NON_COMPLIANT
                ],
                "analytics_enhancement": {
                    "normative_dimensions": list(set([
                        self.knowledge_base.compliance_checks[f.check_id].norm_reference.level.value 
                        for f in findings
                    ])),
                    "compliance_trends": {
                        "timestamp": datetime.now().isoformat(),
                        "section_compliance": {
                            section.section_type.value: self._assess_section_compliance(section, findings)
                            for section in sections
                        }
                    }
                }
            },
            "data_flow_enhancement": {
                "enriched_sections": [
                    {
                        "section_id": section.section_id,
                        "normative_flags": self._get_section_normative_flags(section, findings),
                        "compliance_score": self._assess_section_compliance(section, findings)
                    }
                    for section in sections
                ]
            }
        }
    
    def _generate_recommendations(self, 
                                check: ComplianceCheck, 
                                status: ComplianceStatus) -> List[str]:
        """Genera recomendaciones específicas por verificación"""
        
        if status == ComplianceStatus.COMPLIANT:
            return ["Mantener el cumplimiento actual"]
        
        recommendations = []
        
        if check.check_id == "LEY152_ESTRUCTURA_BASICA":
            if status == ComplianceStatus.NON_COMPLIANT:
                recommendations.extend([
                    "Incluir sección de diagnóstico situacional completo",
                    "Desarrollar parte estratégica con objetivos y metas claras",
                    "Elaborar plan plurianual de inversiones detallado"
                ])
        elif check.check_id == "LEY152_PARTICIPACION_CIUDADANA":
            recommendations.extend([
                "Documentar procesos de participación ciudadana realizados",
                "Incluir evidencia de consultas y talleres comunitarios",
                "Mostrar cómo se incorporaron las propuestas ciudadanas"
            ])
        elif check.check_id == "GUIA_ARTICULACION_PND":
            recommendations.extend([
                "Referenciar explícitamente el Plan Nacional de Desarrollo vigente",
                "Alinear objetivos territoriales con pactos nacionales",
                "Establecer metas coherentes con indicadores nacionales"
            ])
        
        return recommendations or ["Revisar cumplimiento de la normativa aplicable"]
    
    def _assess_section_compliance(self, 
                                 section: SectionBlock, 
                                 findings: List[ValidationFinding]) -> float:
        """Evalúa cumplimiento normativo de una sección específica"""
        # Lógica simplificada - se puede expandir
        relevant_findings = [f for f in findings 
                           if section.section_type.value.lower() in f.message.lower()]
        
        if not relevant_findings:
            return 0.8  # Score neutral para secciones sin validaciones específicas
        
        return self._calculate_compliance_score(relevant_findings)
    
    def _get_section_normative_flags(self, 
                                   section: SectionBlock, 
                                   findings: List[ValidationFinding]) -> List[str]:
        """Obtiene flags normativos para una sección"""
        flags = []
        
        for finding in findings:
            if (finding.status == ComplianceStatus.NON_COMPLIANT and 
                section.section_type.value.lower() in finding.message.lower()):
                flags.append(f"non_compliant_{finding.check_id}")
        
        return flags


class IntegratedNormativeProcessor:
    """Procesador integrado que extiende el flujo existente con validación normativa"""
    
    def __init__(self, base_processor=None):
        self.validation_engine = NormativeValidationEngine()
        self.base_processor = base_processor
        self.logger = logging.getLogger(__name__)
    
    async def process_with_normative_validation(self, 
                                              pdt_id: str,
                                              sections: List[SectionBlock],
                                              existing_quality_indicators: QualityIndicators,
                                              metadata: Dict[str, Any]) -> Tuple[QualityIndicators, NormativeValidationResult]:
        """
        Procesa con validación normativa integrada, enriqueciendo el flujo existente
        
        Returns:
            Tuple de indicadores de calidad enriquecidos y resultado de validación normativa
        """
        
        # Ejecutar validación normativa
        normative_result = await self.validation_engine.validate_normative_compliance(
            pdt_id, sections, metadata
        )
        
        # Enriquecer indicadores de calidad existentes
        enhanced_quality_indicators = self._enhance_quality_indicators(
            existing_quality_indicators, normative_result
        )
        
        # Registrar métricas para observabilidad
        self._record_processing_metrics(pdt_id, normative_result)
        
        return enhanced_quality_indicators, normative_result
    
    def _enhance_quality_indicators(self, 
                                  base_indicators: QualityIndicators,
                                  normative_result: NormativeValidationResult) -> QualityIndicators:
        """Enriquece indicadores de calidad con dimensiones normativas"""
        
        # Crear copia de indicadores base
        enhanced = QualityIndicators(
            completeness_index=base_indicators.completeness_index,
            logical_coherence_hint=base_indicators.logical_coherence_hint,
            tables_found=base_indicators.tables_found,
            ocr_ratio=base_indicators.ocr_ratio,
            mandatory_sections_present=base_indicators.mandatory_sections_present,
            missing_sections=base_indicators.missing_sections
        )
        
        # Agregar dimensiones normativas (expandir modelo si es necesario)
        if hasattr(enhanced, '__dict__'):
            enhanced.__dict__.update({
                'normative_compliance_score': normative_result.overall_compliance_score,
                'critical_violations': len([f for f in normative_result.findings 
                                          if f.status == ComplianceStatus.NON_COMPLIANT 
                                          and f.risk_level == "critical"]),
                'normative_warnings': len([f for f in normative_result.findings 
                                         if f.status == ComplianceStatus.PARTIALLY_COMPLIANT]),
                'normative_dimensions_covered': len(normative_result.summary_by_level)
            })
        
        return enhanced
    
    def _record_processing_metrics(self, 
                                 pdt_id: str, 
                                 normative_result: NormativeValidationResult):
        """Registra métricas para monitoreo y observabilidad"""
        
        metrics = {
            'pdt_id': pdt_id,
            'timestamp': normative_result.validation_timestamp,
            'compliance_score': normative_result.overall_compliance_score,
            'findings_count': len(normative_result.findings),
            'critical_issues': len([f for f in normative_result.findings 
                                  if f.risk_level == "critical"]),
            'processing_success': True
        }
        
        # En implementación real, esto se enviaría a sistema de métricas
        self.logger.info(f"Normative validation metrics: {json.dumps(metrics)}")


# Función de integración con el flujo principal
async def integrate_normative_validation(pdt_id: str,
                                       sections: List[SectionBlock], 
                                       quality_indicators: QualityIndicators,
                                       metadata: Dict[str, Any]) -> Dict[str, Any]:
    """
    Función de integración que se puede llamar desde el flujo principal de procesamiento
    
    Esta función actúa como punto de entrada orgánico para la validación normativa,
    permitiendo que se integre sin disrupciones en el pipeline existente.
    
    Args:
        pdt_id: ID del documento PDT
        sections: Secciones procesadas del documento
        quality_indicators: Indicadores de calidad del procesamiento base
        metadata: Metadatos del documento
    
    Returns:
        Diccionario con resultados enriquecidos que pueden ser consumidos por sistemas downstream
    """
    
    processor = IntegratedNormativeProcessor()
    
    try:
        enhanced_indicators, normative_result = await processor.process_with_normative_validation(
            pdt_id, sections, quality_indicators, metadata
        )
        
        return {
            'enhanced_quality_indicators': enhanced_indicators,
            'normative_validation_result': normative_result,
            'integration_successful': True,
            'downstream_enhancements': normative_result.integration_metadata
        }
        
    except Exception as e:
        logging.error(f"Error in normative validation integration: {e}")
        return {
            'enhanced_quality_indicators': quality_indicators,  # Fallback to original
            'normative_validation_result': None,
            'integration_successful': False,
            'error_message': str(e)
        }