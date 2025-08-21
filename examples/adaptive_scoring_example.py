#!/usr/bin/env python3
"""
Ejemplo de uso del Sistema de Puntuación Adaptativa para PDTs.
Demuestra las capacidades predictivas y de recomendaciones inteligentes.
"""

import logging
from datetime import datetime
from typing import Dict, Any

from src.adaptive_scoring_system import AdaptiveScoringSystem
from models.predictive_features import MunicipalCategory, ConflictStatus, BorderType

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_sample_training_data():
    """Crear datos de entrenamiento de ejemplo."""
    return [
        {
            'document_text': """
            Plan de Desarrollo Territorial 2024-2027
            
            DIAGNÓSTICO
            El municipio presenta desafíos significativos en educación, con una cobertura del 85% 
            en educación básica. Los indicadores de salud muestran una mortalidad infantil del 15 
            por mil nacidos vivos, superior al promedio nacional.
            
            VISIÓN
            Ser un municipio próspero, equitativo y sostenible para el año 2027.
            
            OBJETIVOS ESTRATÉGICOS
            1. Mejorar la cobertura educativa al 95%
            2. Reducir la mortalidad infantil al 10 por mil
            3. Aumentar la participación ciudadana
            
            ESTRATEGIAS
            - Construcción de 3 nuevas escuelas
            - Implementación del programa "Municipio Saludable"
            - Fortalecimiento de espacios de participación ciudadana
            
            PRESUPUESTO
            Total: $5.000 millones de pesos
            - Educación: $2.000 millones
            - Salud: $1.500 millones  
            - Participación: $500 millones
            - Administración: $1.000 millones
            
            SEGUIMIENTO Y EVALUACIÓN
            Se realizará seguimiento trimestral con indicadores específicos.
            """,
            'document_structure': {
                'sections': {
                    'diagnostico': 'Análisis detallado de la situación actual...',
                    'vision': 'Ser un municipio próspero, equitativo y sostenible...',
                    'objetivos': 'Lista de objetivos estratégicos...',
                    'estrategias': 'Estrategias para alcanzar los objetivos...',
                    'presupuesto': 'Detalle del presupuesto por sectores...',
                    'seguimiento': 'Mecanismos de seguimiento y evaluación...'
                }
            },
            'municipal_data': {
                'name': 'San José del Progreso',
                'total_population': 25000,
                'urban_population': 15000,
                'rural_population': 10000,
                'population_density': 45.5,
                'category': 'quinta',
                'department': 'Antioquia',
                'area_km2': 550.0,
                'altitude': 1200,
                'border_type': 'interno',
                'conflict_status': 'bajo_conflicto',
                'poverty_index': 35.2,
                'nbi': 28.5,
                'development_index': 0.65,
                'has_planning_office': True,
                'previous_experience': True,
                'budget_per_capita': 200000,
                'fiscal_performance': 72.0,
                'economic_activities': ['agricultura', 'ganadería', 'comercio']
            },
            'metadata': {
                'creation_date': '2024-01-15',
                'version': '1.0',
                'author': 'Oficina de Planeación Municipal'
            },
            'final_score': 0.75  # Score real histórico
        },
        {
            'document_text': """
            Plan de Desarrollo Municipal 2024-2027
            
            DIAGNÓSTICO
            El municipio enfrenta retos en infraestructura vial y servicios públicos.
            
            OBJETIVOS
            Mejorar la calidad de vida de los habitantes.
            
            ESTRATEGIAS  
            Inversión en infraestructura básica.
            
            PRESUPUESTO
            $3.000 millones aproximadamente.
            """,
            'document_structure': {
                'sections': {
                    'diagnostico': 'Diagnóstico básico...',
                    'objetivos': 'Objetivos generales...',
                    'estrategias': 'Estrategias básicas...',
                    'presupuesto': 'Presupuesto aproximado...'
                }
            },
            'municipal_data': {
                'name': 'Villa Esperanza',
                'total_population': 8000,
                'urban_population': 3000,
                'rural_population': 5000,
                'population_density': 20.5,
                'category': 'sexta',
                'department': 'Chocó',
                'area_km2': 390.0,
                'border_type': 'interno',
                'conflict_status': 'ninguno',
                'poverty_index': 65.8,
                'nbi': 55.2,
                'development_index': 0.35,
                'has_planning_office': False,
                'previous_experience': False,
                'budget_per_capita': 120000,
                'economic_activities': ['minería', 'pesca']
            },
            'final_score': 0.45
        },
        # Agregar más muestras de entrenamiento...
        {
            'document_text': """
            Plan Estratégico de Desarrollo Territorial 2024-2027
            
            DIAGNÓSTICO INTEGRAL
            Análisis comprehensivo basado en datos del DANE 2023, estudios socioeconómicos
            del PNUD y diagnósticos participativos realizados en 15 veredas del municipio.
            
            La población total asciende a 45.230 habitantes según proyecciones DANE 2024,
            con una densidad poblacional de 85.3 hab/km². El 65% reside en el área urbana
            y 35% en zona rural distribuida en 18 veredas.
            
            INDICADORES SOCIOECONÓMICOS CLAVE:
            - Índice de Pobreza Multidimensional: 28.5% (línea base 2023)
            - Necesidades Básicas Insatisfechas: 22.1%
            - Cobertura educación preescolar: 87%
            - Cobertura educación básica primaria: 98%
            - Cobertura educación media: 79%
            - Mortalidad infantil: 12 por 1.000 nacidos vivos
            - Cobertura acueducto urbano: 95%
            - Cobertura acueducto rural: 68%
            
            VISIÓN 2027
            "Nuestro municipio será reconocido como territorio de oportunidades, con desarrollo
            sostenible, instituciones fortalecidas, alta participación ciudadana y calidad de vida
            para todos sus habitantes, preservando nuestro patrimonio natural y cultural."
            
            OBJETIVOS ESTRATÉGICOS CON METAS CUANTIFICABLES
            
            Objetivo 1: Reducir la pobreza multidimensional
            Meta: Disminuir el IPM del 28.5% al 22% para 2027
            Indicador: Índice de Pobreza Multidimensional DANE
            Línea base: 28.5% (2023)
            Meta anual: Reducción del 1.6% anual
            
            Objetivo 2: Mejorar cobertura y calidad educativa
            Meta 2.1: Alcanzar 95% cobertura en educación media
            Meta 2.2: Implementar 5 programas de educación técnica
            Meta 2.3: Reducir deserción escolar al 3%
            
            Objetivo 3: Fortalecer sistema de salud
            Meta: Reducir mortalidad infantil a 8 por 1.000 nacidos vivos
            
            PROGRAMA ESTRATÉGICO: EDUCACIÓN INTEGRAL
            
            Proyecto 1: "Ampliación Infraestructura Educativa"
            Descripción: Construcción de 2 instituciones educativas y ampliación de 3 existentes
            Beneficiarios: 1.200 estudiantes adicionales
            Duración: 2024-2026
            Presupuesto: $3.800 millones
            Fuentes de financiación:
            - SGP Educación: $2.280 millones (60%)
            - Recursos propios: $760 millones (20%)
            - Cofinanciación departamental: $760 millones (20%)
            
            Cronograma de ejecución:
            2024: Estudios y diseños - $380 millones
            2025: Construcción fase 1 - $1.900 millones  
            2026: Construcción fase 2 y dotación - $1.520 millones
            
            Indicadores de seguimiento:
            - Metros cuadrados construidos por trimestre
            - Número de estudiantes matriculados anualmente
            - Índice de hacinamiento por aula
            
            Proyecto 2: "Fortalecimiento Calidad Educativa"
            Presupuesto: $1.200 millones
            Componentes:
            - Capacitación docente: $400 millones
            - Dotación tecnológica: $500 millones
            - Material pedagógico: $300 millones
            
            PRESUPUESTO PLURIANUAL DETALLADO
            
            Presupuesto total 4 años: $18.500 millones
            
            Por sectores:
            Educación: $5.500 millones (29.7%)
            Salud: $3.700 millones (20.0%)
            Infraestructura vial: $4.200 millones (22.7%)
            Servicios públicos: $2.800 millones (15.1%)
            Desarrollo agropecuario: $1.200 millones (6.5%)
            Fortalecimiento institucional: $1.100 millones (5.9%)
            
            Por fuentes de financiación:
            SGP (Sistema General de Participaciones): $7.400 millones (40%)
            Recursos propios: $3.700 millones (20%)
            Regalías: $2.775 millones (15%)
            Cofinanciación departamental: $2.775 millones (15%)
            Cooperación internacional: $925 millones (5%)
            Crédito: $925 millones (5%)
            
            Programación anual:
            2024: $4.200 millones (22.7%)
            2025: $5.000 millones (27.0%)
            2026: $4.800 millones (25.9%)
            2027: $4.500 millones (24.3%)
            
            SISTEMA DE SEGUIMIENTO Y EVALUACIÓN
            
            Marco lógico con 25 indicadores de resultado y 45 indicadores de producto
            Seguimiento trimestral con reportes públicos
            Evaluación externa anual por universidad regional
            Sistema de alertas tempranas para desviaciones presupuestales
            
            Comité de Seguimiento integrado por:
            - Alcalde (presidente)
            - Secretarios de despacho
            - Representante Concejo Municipal
            - 2 representantes sociedad civil
            - 1 representante sector productivo
            
            PARTICIPACIÓN CIUDADANA
            
            Proceso participativo con 450 ciudadanos en 25 talleres territoriales
            12 mesas sectoriales especializadas
            Consulta virtual con 1.200 participaciones
            Validación con 8 grupos poblacionales diferenciales
            """,
            'document_structure': {
                'sections': {
                    'diagnostico': 'Análisis comprehensivo con datos actualizados...',
                    'vision': 'Visión 2027 construida participativamente...',
                    'objetivos': '3 objetivos estratégicos con metas cuantificables...',
                    'estrategias': 'Estrategias detalladas por sector...',
                    'programas': 'Programas con proyectos específicos...',
                    'presupuesto': 'Presupuesto plurianual detallado por fuentes...',
                    'seguimiento': 'Sistema robusto de seguimiento y evaluación...',
                    'participacion': 'Proceso participativo documentado...'
                }
            },
            'municipal_data': {
                'name': 'Ciudad Modelo',
                'total_population': 45230,
                'urban_population': 29400,
                'rural_population': 15830,
                'population_density': 85.3,
                'category': 'tercera',
                'department': 'Cundinamarca',
                'area_km2': 530.0,
                'altitude': 2150,
                'border_type': 'interno',
                'conflict_status': 'ninguno',
                'poverty_index': 28.5,
                'nbi': 22.1,
                'development_index': 0.78,
                'has_planning_office': True,
                'previous_experience': True,
                'technical_staff': 8,
                'budget_per_capita': 410000,
                'fiscal_performance': 85.2,
                'economic_activities': ['agricultura', 'turismo', 'manufactura', 'servicios']
            },
            'final_score': 0.92
        }
    ]


def demonstrate_adaptive_scoring():
    """Demostrar el sistema de puntuación adaptativa."""
    print("=== DEMO: Sistema de Puntuación Adaptativa para PDTs ===\n")
    
    # Inicializar sistema
    adaptive_system = AdaptiveScoringSystem()
    
    # 1. Entrenar modelos con datos históricos
    print("1. ENTRENAMIENTO DE MODELOS PREDICTIVOS")
    print("-" * 50)
    
    training_data = create_sample_training_data()
    print(f"Iniciando entrenamiento con {len(training_data)} muestras históricas...")
    
    training_success = adaptive_system.train_predictive_models(training_data)
    
    if training_success:
        print("✅ Modelos predictivos entrenados exitosamente")
        print(f"   - Modelos disponibles: Random Forest, Gradient Boosting")
        print(f"   - Características extraídas: >25 features por documento")
        print(f"   - Contexto municipal: >15 variables socio-demográficas")
    else:
        print("❌ Error en el entrenamiento de modelos")
        return
    
    print("\n2. EVALUACIÓN ADAPTATIVA DE UN NUEVO PDT")
    print("-" * 50)
    
    # PDT de ejemplo para evaluar
    new_pdt = {
        'document_text': """
        PLAN DE DESARROLLO TERRITORIAL 2024-2027
        "JUNTOS CONSTRUIMOS FUTURO"
        
        DIAGNÓSTICO TERRITORIAL
        Nuestro municipio cuenta con 32.500 habitantes distribuidos en 12 veredas.
        Los principales desafíos identificados son:
        - Déficit de vivienda: 450 familias
        - Vías terciarias en mal estado: 85%
        - Cobertura internet rural: 25%
        - Deserción escolar: 8.5%
        
        VISIÓN AL 2027
        Territorio sostenible, conectado e inclusivo donde todos los ciudadanos
        tienen oportunidades de desarrollo integral.
        
        OBJETIVOS ESTRATÉGICOS
        1. Reducir el déficit de vivienda en 60%
        2. Mejorar el estado del 50% de vías terciarias
        3. Aumentar conectividad digital rural al 70%
        4. Disminuir deserción escolar al 5%
        
        LÍNEAS ESTRATÉGICAS
        
        1. HÁBITAT Y VIVIENDA DIGNA
        - Programa de mejoramiento de vivienda rural: 200 unidades
        - Construcción de vivienda VIS urbana: 150 unidades
        - Titulación de predios urbanos y rurales
        
        2. CONECTIVIDAD E INFRAESTRUCTURA
        - Pavimentación de vías urbanas: 8 km
        - Mantenimiento vías rurales: 45 km
        - Ampliación red de internet rural
        
        3. EDUCACIÓN Y CAPITAL HUMANO
        - Fortalecimiento institucional educativo
        - Programas de educación para el trabajo
        - Reducción de brechas digitales
        
        PRESUPUESTO ESTIMADO
        Total cuatrienio: $12.800 millones
        
        Distribución por sectores:
        - Infraestructura: $5.120 millones (40%)
        - Educación: $2.560 millones (20%)
        - Vivienda: $2.304 millones (18%)
        - Salud: $1.536 millones (12%)
        - Otros sectores: $1.280 millones (10%)
        
        Fuentes de financiación:
        - SGP: $6.400 millones (50%)
        - Recursos propios: $3.200 millones (25%)
        - Gestión externa: $3.200 millones (25%)
        
        SEGUIMIENTO Y EVALUACIÓN
        Seguimiento semestral con indicadores de gestión y resultado.
        Reportes públicos trimestrales de avance físico y financiero.
        """,
        
        'document_structure': {
            'sections': {
                'diagnostico': 'Análisis de situación actual con datos estadísticos',
                'vision': 'Visión de desarrollo territorial al 2027',
                'objetivos': '4 objetivos estratégicos cuantificables',
                'estrategias': '3 líneas estratégicas con programas específicos',
                'presupuesto': 'Presupuesto desagregado por sectores y fuentes',
                'seguimiento': 'Sistema de seguimiento semestral'
            }
        },
        
        'municipal_data': {
            'name': 'Santa Rosa de la Montaña',
            'total_population': 32500,
            'urban_population': 19500,
            'rural_population': 13000,
            'population_density': 62.5,
            'category': 'cuarta',
            'department': 'Antioquia',
            'area_km2': 520.0,
            'altitude': 1850,
            'border_type': 'interno',
            'conflict_status': 'postconflicto',
            'security_index': 7.2,
            'poverty_index': 42.1,
            'nbi': 35.8,
            'development_index': 0.58,
            'mayor_education_level': 'profesional',
            'has_planning_office': True,
            'previous_experience': True,
            'technical_staff': 4,
            'budget_per_capita': 320000,
            'fiscal_performance': 68.5,
            'economic_activities': ['agricultura', 'ganadería', 'turismo_rural', 'comercio']
        }
    }
    
    # Realizar evaluación adaptativa
    print("Ejecutando evaluación adaptativa integral...")
    
    evaluation_result = adaptive_system.evaluate_pdt_comprehensive(
        new_pdt['document_text'],
        new_pdt['document_structure'],
        new_pdt['municipal_data']
    )
    
    print(f"✅ Evaluación completada en {evaluation_result.processing_time_seconds:.1f} segundos\n")
    
    # 3. Mostrar resultados detallados
    print("3. RESULTADOS DE LA EVALUACIÓN ADAPTATIVA")
    print("-" * 50)
    
    performance_summary = evaluation_result.get_performance_summary()
    
    print("PUNTUACIONES:")
    print(f"  • Score Tradicional:    {performance_summary['traditional_score']:.3f}")
    print(f"  • Score Predictivo:     {performance_summary['predicted_score']:.3f}")
    print(f"  • Score Refinado FINAL: {performance_summary['refined_score']:.3f}")
    print(f"  • Factor de Refinamiento: {performance_summary['refinement_factor']:.3f}")
    print(f"  • Intervalo de Confianza: [{evaluation_result.confidence_interval[0]:.3f}, {evaluation_result.confidence_interval[1]:.3f}]")
    
    print(f"\nCONFIANZA EN LA PREDICCIÓN:")
    print(f"  • Nivel: {evaluation_result.predictive_scoring.prediction_confidence.value}")
    print(f"  • Score: {evaluation_result.predictive_scoring.confidence_score:.3f}")
    
    print(f"\nANÁLISIS DE BRECHAS:")
    print(f"  • Brecha de Predicción: {evaluation_result.predictive_scoring.prediction_gap:+.3f}")
    print(f"  • Dirección: {evaluation_result.predictive_scoring.gap_direction}")
    print(f"  • Significancia: {evaluation_result.predictive_scoring.gap_significance:.3f}")
    
    print(f"\n4. CARACTERÍSTICAS EXTRAÍDAS DEL DOCUMENTO")
    print("-" * 50)
    
    doc_features = evaluation_result.document_features
    print("CARACTERÍSTICAS TEXTUALES:")
    print(f"  • Longitud total: {doc_features.total_length:,} caracteres")
    print(f"  • Palabras: {doc_features.word_count:,}")
    print(f"  • Longitud promedio oración: {doc_features.avg_sentence_length:.1f} palabras")
    print(f"  • Diversidad léxica: {doc_features.lexical_diversity:.3f}")
    print(f"  • Legibilidad: {doc_features.readability_score:.1f}/100")
    print(f"  • Densidad términos técnicos: {doc_features.technical_term_density:.3f}")
    
    print("\nCOMPLETITUD ESTRUCTURAL:")
    print(f"  • Score estructural: {doc_features.structural_score:.3f}")
    print(f"  • Secciones faltantes: {len(doc_features.missing_sections)}")
    if doc_features.missing_sections:
        print(f"    - {', '.join(doc_features.missing_sections)}")
    
    print("\nRIQUEZA EVIDENCIAL:")
    print(f"  • Densidad de evidencia: {doc_features.evidence_density:.1f} por 1000 palabras")
    print(f"  • Citas: {doc_features.citation_count}")
    print(f"  • Referencias: {doc_features.reference_count}")
    
    print("\nINDICADORES:")
    print(f"  • Riqueza de indicadores: {doc_features.indicator_richness:.3f}")
    print(f"  • Indicadores cuantitativos: {doc_features.quantitative_indicators}")
    print(f"  • Indicadores cualitativos: {doc_features.qualitative_indicators}")
    
    print("\nPRESUPUESTO:")
    print(f"  • Nivel de detalle presupuestal: {doc_features.budget_detail_level:.3f}")
    print(f"  • Items presupuestales: {doc_features.budget_items_count}")
    print(f"  • Fuentes de financiación: {doc_features.financing_sources_count}")
    
    print(f"\n5. CONTEXTO MUNICIPAL")
    print("-" * 50)
    
    context = evaluation_result.municipal_context
    print("CARACTERÍSTICAS DEMOGRÁFICAS:")
    print(f"  • Población total: {context.total_population:,} habitantes")
    print(f"  • Densidad poblacional: {context.population_density:.1f} hab/km²")
    print(f"  • Categoría municipal: {context.municipal_category.value}")
    print(f"  • Área total: {context.total_area_km2:.1f} km²")
    
    print("\nCONTEXTO SOCIOECONÓMICO:")
    print(f"  • Índice de pobreza: {context.poverty_index}%")
    print(f"  • NBI: {context.unsatisfied_basic_needs}%")
    print(f"  • Índice de desarrollo: {context.development_index:.3f}")
    print(f"  • Status de conflicto: {context.conflict_status.value}")
    
    print("\nCAPACIDAD INSTITUCIONAL:")
    print(f"  • Oficina de planeación: {'Sí' if context.planning_office_exists else 'No'}")
    print(f"  • Experiencia previa: {'Sí' if context.previous_plan_experience else 'No'}")
    print(f"  • Personal técnico: {context.technical_staff_count} personas")
    print(f"  • Presupuesto per cápita: ${context.budget_per_capita:,}")
    
    print(f"\n6. RECOMENDACIONES INTELIGENTES")
    print("-" * 50)
    
    recommendations = evaluation_result.intelligent_recommendations
    print(f"EVALUACIÓN GENERAL: {recommendations.overall_assessment}")
    
    print(f"\nFORTALEZAS IDENTIFICADAS:")
    for i, strength in enumerate(recommendations.key_strengths, 1):
        print(f"  {i}. {strength}")
    
    print(f"\nBRECHAS CRÍTICAS:")
    for i, gap in enumerate(recommendations.critical_gaps, 1):
        print(f"  {i}. {gap}")
    
    print(f"\nRECOMENDACIONES PRIORIZADAS ({len(recommendations.recommendations)} total):")
    
    high_priority_recs = recommendations.get_high_priority_recommendations()
    for i, rec in enumerate(high_priority_recs[:3], 1):  # Top 3
        print(f"\n  {i}. {rec.title}")
        print(f"     Tipo: {rec.recommendation_type.value}")
        print(f"     Prioridad: {rec.priority_score:.2f} | Impacto esperado: {rec.expected_impact:.2f}")
        print(f"     Dificultad: {rec.implementation_difficulty:.2f} | Esfuerzo: {rec.estimated_effort_hours}h")
        print(f"     Descripción: {rec.description}")
        print(f"     Acciones clave:")
        for step in rec.actionable_steps[:2]:  # Top 2 actions
            print(f"       • {step}")
    
    print(f"\nROADMAP DE IMPLEMENTACIÓN:")
    print(f"  • Victorias rápidas: {len(recommendations.quick_wins)} recomendaciones")
    print(f"  • Metas medio plazo: {len(recommendations.medium_term_goals)} recomendaciones")
    print(f"  • Aspiraciones largo plazo: {len(recommendations.long_term_aspirations)} recomendaciones")
    
    print(f"\n7. SIMULACIÓN DE RETROALIMENTACIÓN")
    print("-" * 50)
    
    # Simular retroalimentación del mundo real
    print("Simulando implementación de recomendaciones y retroalimentación...")
    
    # Simular que el PDT actual obtuvo un score real de 0.82 después de implementar mejoras
    actual_outcome = 0.82
    feedback_success = adaptive_system.update_model_with_feedback(
        evaluation_result,
        actual_outcome,
        "PDT implementó recomendaciones estructurales y de indicadores"
    )
    
    if feedback_success:
        print(f"✅ Retroalimentación registrada")
        print(f"   Score predicho: {evaluation_result.refined_score:.3f}")
        print(f"   Score real: {actual_outcome:.3f}")
        print(f"   Error de predicción: {abs(evaluation_result.refined_score - actual_outcome):.3f}")
    
    # Mostrar resumen de performance del sistema
    performance = adaptive_system.get_performance_summary()
    print(f"\nRESUMEN DE PERFORMANCE DEL SISTEMA:")
    print(f"  • Evaluaciones totales: {performance['total_evaluations']}")
    print(f"  • Precisión promedio: {performance.get('model_accuracy', 0):.3f}")
    print(f"  • Estado: {'Entrenado' if performance['is_trained'] else 'No entrenado'}")
    
    print(f"\n🎯 DEMO COMPLETADO")
    print("El sistema adaptativo demostró capacidades avanzadas de:")
    print("  ✓ Extracción automática de características complejas")
    print("  ✓ Modelado predictivo con múltiples algoritmos ML")
    print("  ✓ Refinamiento adaptativo de puntuaciones")
    print("  ✓ Generación de recomendaciones inteligentes contextualizadas")
    print("  ✓ Análisis de brechas de rendimiento")
    print("  ✓ Aprendizaje continuo con retroalimentación")
    print("  ✓ Priorización automática de mejoras")


if __name__ == "__main__":
    try:
        demonstrate_adaptive_scoring()
    except Exception as e:
        logger.error(f"Error en demo: {str(e)}")
        raise