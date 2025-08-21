# Technical Architecture Documentation - PDT Ingestion Engine

## Nivel Macro (Arquitectura Global)

### Dominios Funcionales y Objetivos Institucionales

El PDT Ingestion Engine constituye una arquitectura orientada a microservicios diseñada para el procesamiento inteligente de Planes de Desarrollo Territorial. El sistema opera bajo cuatro dominios funcionales principales que se articulan con los objetivos institucionales de modernización y eficiencia gubernamental.

El **Dominio de Ingesta y Procesamiento Documental** encapsula las capacidades de extracción, análisis semántico y transformación de documentos PDF complejos. Este dominio responde directamente al objetivo institucional de digitalización masiva de procesos gubernamentales, proporcionando capacidades de OCR inteligente, extracción tabular y análisis estructural que permiten procesar volúmenes significativos de documentación territorial.

El **Dominio de Evaluación Adaptativa** implementa un sistema de scoring predictivo basado en contexto municipal y datos históricos. Su vinculación institucional se establece mediante la capacidad de generar evaluaciones automatizadas que apoyan la toma de decisiones técnicas y la priorización de recursos públicos. Utiliza modelos de machine learning para contextualizar evaluaciones según características socioeconómicas municipales específicas.

El **Dominio de Recomendaciones Inteligentes** proporciona capacidades de análisis de brechas y generación de recomendaciones accionables. Se alinea con el objetivo institucional de mejora continua de políticas públicas mediante la identificación automatizada de deficiencias en documentos de planificación territorial y la generación de sugerencias de mejora contextualizadas.

El **Dominio de Orquestación y Control** gestiona la coordinación entre subsistemas, implementando patrones de saga, compensación transaccional y manejo de fallos. Su propósito institucional es garantizar la confiabilidad operacional del sistema en entornos de alta demanda y criticidad.

### Políticas Globales y Restricciones Arquitectónicas

La arquitectura opera bajo restricciones estrictas de escalabilidad horizontal, con capacidad de procesamiento de hasta 10,000 documentos diarios distribuidos en múltiples workers. Se implementa separación de responsabilidades mediante boundaries contexts claramente definidos, prohibiendo dependencias directas entre dominios funcionales.

Las políticas de seguridad establecen autenticación multicapa mediante tokens JWT y Google Cloud IAM, con auditoría completa de todas las operaciones de procesamiento documental. Las restricciones de rendimiento especifican tiempos de respuesta máximos de 5 segundos para operaciones síncronas y 15 minutos para procesamiento completo de documentos de hasta 200 páginas.

### Modelo de Gobernanza Arquitectónica

La gobernanza arquitectónica se estructura mediante un comité técnico que incluye arquitectos de software, expertos en políticas públicas y especialistas en machine learning. Las decisiones arquitectónicas requieren consenso técnico validado mediante pruebas de concepto y análisis de impacto. Los cambios arquitectónicos siguen un proceso de Request for Comments (RFC) con revisión por pares y validación en entornos de pre-producción.

El roadmap evolutivo contempla tres fases de transformación: consolidación de capacidades base, implementación de inteligencia artificial avanzada, y federación con sistemas gubernamentales externos. Los KPIs arquitectónicos incluyen disponibilidad del 99.9%, tiempo medio de procesamiento inferior a 8 minutos, y tasa de error inferior al 0.1%.

## Nivel Meso (Subsistemas y Procesos Clave)

### Subsistema de Ingesta Inteligente

El subsistema de ingesta inteligente encapsula las responsabilidades de recepción, validación inicial y enrutamiento de documentos. Sus límites funcionales abarcan desde la recepción de URIs de Google Cloud Storage hasta la generación de metadata estructurada para downstream processing. Las interfaces de entrada exponen endpoints REST para ingesta síncrona y asíncrona, mientras que las interfaces de salida publican eventos estructurados via Google Pub/Sub.

Los puntos de articulación críticos incluyen la integración con el OCR Engine para decisiones inteligentes de procesamiento óptico, y la interacción con el Table Extractor para análisis estructural complejo. Los contratos de servicio especifican SLAs de 30 segundos para validación inicial y 90 segundos para metadata extraction completa.

### Subsistema de Análisis y Scoring Adaptativo

Este subsistema implementa capacidades de machine learning para evaluación contextualizada de documentos territoriales. Sus responsabilidades incluyen feature extraction de características documentales y municipales, ejecución de modelos predictivos Random Forest y Gradient Boosting, y generación de scores adaptados al contexto sociodemográfico específico.

Las dependencias críticas incluyen acceso a datos históricos de evaluaciones previas, información municipal estructurada, y modelos ML pre-entrenados almacenados en Cloud Storage. Los patrones de integración emplean calls síncronos para scoring en tiempo real y patrones asíncronos para re-entrenamiento de modelos basado en feedback continuo.

### Subsistema de Recomendaciones y Gap Analysis

El motor de recomendaciones inteligentes opera mediante análisis semántico de contenido documental combinado con rules engines configurables para diferentes frameworks normativos. Su arquitectura interna incluye un componente de análisis de brechas que identifica secciones faltantes o deficientes, un sistema de priorización que ranquea recomendaciones por impacto y viabilidad, y un generador de acciones específicas contextualizado por dominio territorial.

Los contratos de integración establecen interfaces claramente definidas con el NLP Engine para análisis semántico avanzado, y con el Adaptive Scoring Engine para correlación entre puntuaciones predictivas y recomendaciones generadas. El manejo de estado compartido se implementa mediante un document context que persiste a lo largo del pipeline de procesamiento.

### Subsistema de Orquestación Workflow

La orquestación del flujo de procesamiento se implementa mediante un Workflow Engine que coordina la ejecución de pasos interdependientes con capacidades de paralelización, retry automático y compensación transaccional. El sistema maneja dependencias complejas entre análisis OCR, extracción tabular, scoring adaptativo y generación de recomendaciones.

Los patrones de integración incluyen request/reply síncrono para operaciones de latencia crítica y publish/subscribe asíncrono para notificaciones de progreso y completion events. El state management utiliza Redis para coordinación distribuida y Google Cloud Storage para persistencia de estado de workflow de larga duración.

### Patrones de Resiliencia y Recuperación

La arquitectura implementa circuit breakers configurables para prevenir cascade failures, con thresholds adaptivos basados en métricas históricas de rendimiento. El sistema de backpressure monitoring ajusta dinámicamente la velocidad de ingesta basada en utilización de recursos downstream.

Los mecanismos de compensación implementan patrones saga distribuidos que permiten rollback semántico de operaciones complejas. La recuperación ante fallos incluye persistent queues para retry asíncrono y dead letter queues para análisis post-mortem de failures irrecuperables.

## Nivel Micro (Módulos y Componentes)

### Módulo PDF Reader (ingestion_engine/pdf_reader.py)

El PDFPageIterator implementa procesamiento lazy de documentos PDF mediante generadores Python que optimizan uso de memoria para documentos de gran tamaño. Su lógica principal incluye extracción diferencial de texto directo versus procesamiento OCR basado en heurísticas de calidad textual. Las funciones core incluyen `extract_page_text()` que retorna tuplas de (texto_directo, imagen_página, metadatos_página) y `needs_ocr_analysis()` que evalúa necesidad de procesamiento óptico mediante análisis de densidad textual y complejidad visual.

Los parámetros configurables incluyen threshold de densidad textual mínima (default 0.1), límite de páginas para paralelización (default 10), y timeout per página (default 30 segundos). El módulo mantiene contexto de documento para optimizar decisiones de procesamiento subsiguientes.

### Módulo Adaptive Scoring Engine (ingestion_engine/adaptive_scoring_engine.py)

La clase AdaptiveScoringEngine encapsula lógica de machine learning para predicción contextualizada de scores territoriales. La función `extract_features()` genera vectores de características de 25 dimensiones combinando indicadores municipales cuantitativos, características documentales y datos históricos de performance.

El método `train_models()` implementa pipeline de entrenamiento con validación cruzada k-fold, selección automática de features mediante SelectKBest, y ensemble de Random Forest y Gradient Boosting Regressors. Los parámetros incluyen n_estimators (100), max_depth (10), y random_state fijo para reproducibilidad.

La función `predict_scores()` ejecuta inferencia en tiempo real retornando DimensionScore objects con raw_score, weighted_score, predicted_score y compliance_status. Implementa fallback graceful cuando modelos no están disponibles, manteniendo funcionalidad básica del sistema.

### Módulo Workflow Engine (orchestration/workflow_engine.py)

El WorkflowEngine gestiona ejecución de flujos complejos mediante definiciones declarativas de workflow. El método `start_workflow()` inicializa WorkflowExecution instances con tracking completo de estado de pasos, dependencias resueltas dinámicamente, y correlation IDs para trazabilidad distribuida.

La función `_execute_workflow()` implementa resolución de dependencias mediante algoritmo topológico que identifica pasos ejecutables en paralelo respetando constraints de dependencia. El control de paralelización usa semáforos configurables (max_parallel_steps) y queues de ejecución con backpressure management.

Los handlers de compensación en `_handle_workflow_failure()` ejecutan rollback semántico mediante invocación de compensation handlers registrados, con logging estructurado para auditoría y análisis de failure patterns.

### Módulo Intelligent OCR Processor (ingestion_engine/ocr.py)

El IntelligentOCRProcessor implementa decisión automática entre OCR local (Tesseract) y cloud OCR (Google Vision) mediante análisis costo-beneficio. La función `evaluate_document_characteristics()` calcula métricas de complejidad visual, estimación de costo cloud, y probabilidad de mejora de calidad textual.

El sistema de cache (CloudOCRCache) utiliza content-based hashing para evitar re-procesamiento de documentos idénticos, con expiración configurable y cleanup automático. Los métodos `run_ocr()` y `run_cloud_ocr()` implementan fallback chains con retry exponencial y circuit breaking para manejo de failures de servicios externos.

### Componente Compensation Engine (orchestration/compensation_engine.py)

El CompensationEngine implementa patrones saga distribuidos para transacciones de larga duración. El método `compensate_workflow()` ejecuta rollback en orden inverso de dependencias, manteniendo idempotencia mediante compensation transaction logs.

La función `register_compensation_handler()` permite registro dinámico de handlers específicos por tipo de operación, con support para both synchronous y asynchronous compensation logic. El sistema mantiene compensation state persistente para recovery en caso de failures durante el proceso de compensación mismo.

## Dimensiones Transversales

### Gestión de Recursos y Orquestación

La arquitectura implementa resource quotas dinámicos basados en métricas de utilización en tiempo real. El sistema de orquestación utiliza message queues distribuidas (Google Pub/Sub) para load balancing automático entre workers disponibles. Los planners de resources monitorizan utilización de CPU, memoria y I/O para scaling predictivo de instancias de procesamiento.

La asignación dinámica de recursos emplea algoritmos de bin-packing para optimizar utilización de workers heterogéneos. El sistema mantiene pools de conexiones reutilizables para servicios externos (GCS, BigQuery, Cloud Vision) con connection pooling inteligente que ajusta tamaños de pool basado en patterns de carga históricos.

### Control de Calidad y Performance

El sistema implementa validaciones en múltiples layers del pipeline de procesamiento. La entrada de documentos se valida mediante schema validation de URIs GCS, verificación de accesibilidad de archivos y pre-validación de formato PDF. Durante el procesamiento se ejecutan quality gates que verifican coherencia de texto extraído, completitud de tablas detectadas y consistencia de metadata generada.

Las métricas de performance incluyen latencia end-to-end por documento, throughput de páginas procesadas por minuto, y accuracy de predicciones ML validadas contra ground truth. El sistema mantiene SLOs de 95th percentile latency inferior a 8 minutos y accuracy de scoring superior al 85%.

### Resiliencia y Tolerancia a Fallos

Los mecanismos de resilience incluyen circuit breakers con thresholds adaptativos que se ajustan basado en historical failure rates. El sistema implementa retry exponential backoff con jitter para evitar thundering herd problems en recovery scenarios.

Las estrategias de recovery incluyen persistent state checkpoints que permiten resumption de processing desde puntos intermedios en caso de worker failures. El sistema mantiene dead letter queues para documentos que fallan repetidamente, con analysis offline para identificar patterns de failure y mejoras de robustez.

### Seguridad y Gobernanza

La arquitectura implementa defense-in-depth mediante múltiples layers de autenticación y autorización. Los controles de integridad incluyen checksums SHA-256 para documentos procesados, audit logging completo de operaciones privilegiadas, y encryption at rest para datos sensibles almacenados en GCS.

Los controles de confidencialidad implementan principio de least privilege mediante IAM roles granulares, network segmentation entre environments, y data classification automática que identifica información sensitive en documentos procesados.

### Eficiencia y Escalabilidad

Las optimizaciones de eficiencia incluyen aggressive caching de resultados intermedios, batching inteligente de operaciones I/O intensivas, y partitioning de workloads basado en características de documento. El sistema implementa content deduplication para evitar re-procesamiento de documentos similares.

La escalabilidad horizontal se logra mediante stateless workers que pueden ser deployed dinámicamente basado en queue depth y processing latency metrics. El sistema support horizontal scaling de hasta 100 concurrent workers con load balancing automático y health checking distribuido para optimal resource utilization.