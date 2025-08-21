"""
Punto de entrada principal del motor de ingesta PDT
"""

import asyncio
import concurrent.futures
import time
from typing import Dict, Any, Optional
import hashlib
from pathlib import Path

from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
import uvicorn

# Import centralized configuration
import sys
sys.path.append('../../')
from config_consolidated.settings import get_settings

from ingestion_engine.pdf_reader import PDFPageIterator
from ingestion_engine.ocr import needs_ocr, run_ocr
from ingestion_engine.table_extractor import TableExtractor
from ingestion_engine.structure_parser import StructureParser
from ingestion_engine.normalizer import TextNormalizer
from ingestion_engine.validator import PDTValidator
from ingestion_engine.metadata import MetadataExtractor
from ingestion_engine.packager import DocumentPackager
from ingestion_engine.gcp_io import GCPIOManager, EventPayloads
from ingestion_engine.models import DocumentEnvelope, QualityIndicators


# Modelos de API
class IngestRequest(BaseModel):
    gcs_uri: str
    force_ocr: bool = False
    force_tables: bool = False


class IngestResponse(BaseModel):
    pdt_id: str
    package_uri: str
    metadata_row_id: str
    processing_time_seconds: float
    quality_indicators: Dict[str, Any]


# Configuración centralizada
settings = get_settings()

# Inicializar FastAPI
app = FastAPI(
    title=settings.api.title,
    description="Motor de ingesta de Planes de Desarrollo Territorial",
    version=settings.api.version,
    docs_url=settings.api.docs_url,
    debug=settings.api.debug
)

# Inicializar componentes
gcp_io = GCPIOManager(
    settings.gcp.project_id,
    settings.gcp.storage_bucket,
    settings.gcp.pubsub_topic
)
table_extractor = TableExtractor()
structure_parser = StructureParser()
normalizer = TextNormalizer()
validator = PDTValidator()
metadata_extractor = MetadataExtractor()
packager = DocumentPackager()


class PDTProcessor:
    """Procesador principal de PDTs"""
    
    def __init__(self):
        self.performance_limits = {
            'max_pages_parallel': settings.processing.max_pages_parallel,
            'max_ocr_concurrent': settings.processing.max_ocr_concurrent,
            'timeout_per_page': settings.processing.timeout_per_page,
            'total_timeout': settings.processing.total_timeout
        }
    
    async def process_pdt(self, gcs_uri: str, 
                         force_ocr: bool = False,
                         force_tables: bool = False) -> Dict[str, Any]:
        """
        Procesa un PDT completo
        
        Args:
            gcs_uri: URI del archivo en GCS
            force_ocr: Forzar OCR en todas las páginas
            force_tables: Forzar extracción de tablas
        
        Returns:
            Resultado del procesamiento
        """
        start_time = time.time()
        
        try:
            # 1. Generar PDT ID y verificar si ya existe
            pdt_id = self._generate_pdt_id(gcs_uri)
            
            # Check idempotencia
            existing_package = await self._check_existing_package(pdt_id, gcs_uri)
            if existing_package:
                return existing_package
            
            # 2. Descargar archivo
            file_content = gcp_io.read_from_gcs(gcs_uri)
            
            # 3. Crear envelope
            envelope = DocumentEnvelope(
                pdt_id=pdt_id,
                gcs_uri=gcs_uri,
                sha256_hash=hashlib.sha256(file_content).hexdigest(),
                processing_timestamp=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
            )
            
            # 4. Guardar archivo temporalmente
            temp_file = f"/tmp/{pdt_id}.pdf"
            with open(temp_file, 'wb') as f:
                f.write(file_content)
            
            # 5. Procesamiento por páginas (paralelo)
            text_by_page, ocr_pages_count = await self._process_pages(
                temp_file, force_ocr
            )
            
            # 6. Extracción de tablas (paralelo)
            tables = await self._extract_tables(temp_file, force_tables)
            
            # 7. Detección de estructura semántica
            sections = structure_parser.detect_sections(text_by_page)
            
            # 8. Normalización de texto
            normalized_sections = []
            for section in sections:
                normalized_section = normalizer.normalize_text(section)
                normalized_sections.append(normalized_section)
            
            # 9. Validación
            validation_result = validator.check_mandatory_sections(normalized_sections)
            
            # 10. Extracción de metadatos
            full_text = '\n'.join(text_by_page.values())
            metadata = metadata_extractor.infer_metadata(full_text, temp_file)
            envelope.clean_metadata = metadata
            envelope.clean_metadata['document_pages'] = len(text_by_page)
            envelope.clean_metadata['document_size_mb'] = len(file_content) / (1024 * 1024)
            
            # 11. Cálculo de indicadores de calidad
            quality_indicators = validator.calculate_quality_indicators(
                normalized_sections, ocr_pages_count, len(text_by_page), len(tables)
            )
            
            # 12. Empaquetado
            package = packager.build_document_package(
                envelope, normalized_sections, tables, quality_indicators
            )
            
            # 13. Serialización y guardado
            package_uri = f"gs://{PACKAGES_BUCKET}/{pdt_id}/package.jsonl"
            jsonl_content = packager.serialize_to_jsonl(package)
            gcp_io.write_jsonl_to_gcs(jsonl_content, package_uri)
            
            # 14. Guardar tablas en parquet
            updated_tables = packager.save_tables_to_parquet(
                tables, f"gs://{PACKAGES_BUCKET}/{pdt_id}"
            )
            
            # 15. Insertar metadatos en BigQuery
            bq_row = metadata_extractor.create_bigquery_row(
                metadata, pdt_id, len(text_by_page),
                len(file_content) / (1024 * 1024)
            )
            gcp_io.insert_bigquery_row('pdt_data', 'pdt_metadata', bq_row)
            
            # 16. Publicar evento de completado
            processing_time = time.time() - start_time
            event_payload = EventPayloads.pdt_ingested(
                pdt_id, package_uri, pdt_id, processing_time
            )
            gcp_io.publish_event('pdt-events', event_payload)
            
            # 17. Limpiar archivo temporal
            os.unlink(temp_file)
            
            return {
                'pdt_id': pdt_id,
                'package_uri': package_uri,
                'metadata_row_id': pdt_id,
                'processing_time_seconds': processing_time,
                'quality_indicators': {
                    'completeness_index': quality_indicators.completeness_index,
                    'coherence_hint': quality_indicators.logical_coherence_hint,
                    'tables_found': quality_indicators.tables_found,
                    'ocr_ratio': quality_indicators.ocr_ratio
                },
                'validation_result': validation_result
            }
            
        except Exception as e:
            # Publicar evento de error
            error_payload = EventPayloads.processing_error(gcs_uri, str(e))
            gcp_io.publish_event('pdt-events', error_payload)
            raise e
    
    async def _process_pages(self, pdf_path: str, 
                           force_ocr: bool) -> tuple[Dict[int, str], int]:
        """Procesa páginas del PDF en paralelo"""
        text_by_page = {}
        ocr_pages_count = 0
        
        with PDFPageIterator(pdf_path) as pdf_reader:
            # Procesar páginas en lotes
            pages = list(pdf_reader)
            
            with concurrent.futures.ThreadPoolExecutor(
                max_workers=self.performance_limits['max_ocr_concurrent']
            ) as executor:
                
                futures = []
                for page in pages:
                    future = executor.submit(self._process_single_page, page, force_ocr)
                    futures.append((page.page_num, future))
                
                # Recoger resultados
                for page_num, future in futures:
                    try:
                        page_text, used_ocr = future.result(
                            timeout=self.performance_limits['timeout_per_page']
                        )
                        text_by_page[page_num] = page_text
                        if used_ocr:
                            ocr_pages_count += 1
                    except Exception as e:
                        print(f"Error procesando página {page_num}: {e}")
                        text_by_page[page_num] = ""
        
        return text_by_page, ocr_pages_count
    
    def _process_single_page(self, page, force_ocr: bool) -> tuple[str, bool]:
        """Procesa una página individual"""
        # Texto directo del PDF
        direct_text = page.text.strip()
        
        # Decidir si usar OCR
        use_ocr = force_ocr or needs_ocr(direct_text)
        
        if use_ocr and page.image:
            ocr_text = run_ocr(page.image)
            # Usar OCR si es significativamente mejor
            if len(ocr_text) > len(direct_text) * 1.5:
                return ocr_text, True
        
        return direct_text, False
    
    async def _extract_tables(self, pdf_path: str, force_tables: bool) -> list:
        """Extrae tablas del PDF"""
        try:
            tables = table_extractor.extract_tables(pdf_path)
            return tables
        except Exception as e:
            print(f"Error extrayendo tablas: {e}")
            return []
    
    async def _check_existing_package(self, pdt_id: str, gcs_uri: str) -> Optional[Dict]:
        """Verifica si ya existe un paquete procesado (idempotencia)"""
        package_uri = f"gs://{PACKAGES_BUCKET}/{pdt_id}/package.jsonl"
        
        if gcp_io.check_file_exists(package_uri):
            # Re-publicar evento existente
            event_payload = EventPayloads.pdt_ingested(
                pdt_id, package_uri, pdt_id, 0.0
            )
            gcp_io.publish_event('pdt-events', event_payload)
            
            return {
                'pdt_id': pdt_id,
                'package_uri': package_uri,
                'metadata_row_id': pdt_id,
                'processing_time_seconds': 0.0,
                'note': 'Existing package found'
            }
        
        return None
    
    def _generate_pdt_id(self, gcs_uri: str) -> str:
        """Genera ID único para PDT"""
        uri_hash = hashlib.sha256(gcs_uri.encode()).hexdigest()[:12]
        timestamp = int(time.time())
        return f"pdt_{timestamp}_{uri_hash}"


# Inicializar procesador
processor = PDTProcessor()


# Endpoints de API
@app.post("/ingest", response_model=IngestResponse)
async def ingest_pdt(request: IngestRequest, background_tasks: BackgroundTasks):
    """Endpoint principal de ingesta"""
    try:
        result = await processor.process_pdt(
            request.gcs_uri, 
            request.force_ocr,
            request.force_tables
        )
        
        return IngestResponse(**result)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/reprocess")
async def reprocess_pdt(request: IngestRequest):
    """Endpoint para reprocesar con parámetros específicos"""
    try:
        result = await processor.process_pdt(
            request.gcs_uri,
            force_ocr=request.force_ocr,
            force_tables=request.force_tables
        )
        
        return {"message": "Reprocessing completed", "result": result}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        "version": "1.0.0"
    }


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "service": "PDT Ingestion Engine",
        "version": "1.0.0",
        "docs": "/docs"
    }


# Ejecutar servidor
if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8080,
        reload=False,
        workers=1
    )