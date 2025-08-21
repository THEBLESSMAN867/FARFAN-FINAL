"""
Event handlers for the choreography system
"""
import asyncio
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone

from .event_schemas import BaseEvent, EventType, EventStatus
from .choreography_engine import ChoreographyEngine
from .pdf_reader import PDFPageIterator
from .ocr import needs_ocr, run_ocr
from .table_extractor import TableExtractor
from .structure_parser import StructureParser
from .normalizer import TextNormalizer
from .validator import PDTValidator
from .metadata import MetadataExtractor
from .packager import DocumentPackager
from .gcp_io import GCPIOManager


class PDTIngestionHandler:
    """Handler for PDT document ingestion choreography"""
    
    def __init__(self, choreography_engine: ChoreographyEngine):
        self.choreography_engine = choreography_engine
        self.logger = logging.getLogger(__name__)
        
        # Initialize processing components
        self.table_extractor = TableExtractor()
        self.structure_parser = StructureParser()
        self.normalizer = TextNormalizer()
        self.validator = PDTValidator()
        self.metadata_extractor = MetadataExtractor()
        self.packager = DocumentPackager()
        
        # Initialize GCP I/O manager (would get config from environment)
        self.gcp_io = GCPIOManager(
            project_id="your-project-id",  # From config
            bucket_name="your-bucket",     # From config
            pubsub_topic="pdt-events"      # From config
        )
    
    async def handle_ingestion_request(self, event: BaseEvent):
        """Handle document ingestion request"""
        try:
            self.logger.info(f"Starting PDT ingestion for correlation_id: {event.metadata.correlation_id}")
            
            # Extract payload data
            gcs_uri = event.payload.get('gcs_uri')
            pdt_id = event.payload.get('pdt_id')
            force_ocr = event.payload.get('force_ocr', False)
            force_tables = event.payload.get('force_tables', False)
            
            if not gcs_uri or not pdt_id:
                raise ValueError("Missing required parameters: gcs_uri and pdt_id")
            
            # Update event status
            event.metadata.update_status(EventStatus.PROCESSING)
            
            # Download document
            file_content = self.gcp_io.read_from_gcs(gcs_uri)
            temp_file = f"/tmp/{pdt_id}.pdf"
            
            with open(temp_file, 'wb') as f:
                f.write(file_content)
            
            # Orchestrate the processing pipeline
            await self._orchestrate_processing_pipeline(event, temp_file, force_ocr, force_tables)
            
        except Exception as e:
            self.logger.error(f"Ingestion failed: {e}")
            await self._handle_ingestion_failure(event, str(e))
    
    async def _orchestrate_processing_pipeline(
        self, 
        parent_event: BaseEvent, 
        pdf_path: str,
        force_ocr: bool,
        force_tables: bool
    ):
        """Orchestrate the complete processing pipeline"""
        
        try:
            # Step 1: OCR Processing (if needed)
            ocr_event = await self._trigger_ocr_processing(parent_event, pdf_path, force_ocr)
            
            # Step 2: Table Extraction (parallel with OCR)
            table_event = await self._trigger_table_extraction(parent_event, pdf_path, force_tables)
            
            # Step 3: Wait for OCR and table extraction to complete
            text_by_page, ocr_pages_count = await self._wait_for_ocr_completion(ocr_event)
            tables = await self._wait_for_table_completion(table_event)
            
            # Step 4: Structure parsing
            sections = self.structure_parser.detect_sections(text_by_page)
            
            # Step 5: Text normalization
            normalized_sections = []
            for section in sections:
                normalized_section = self.normalizer.normalize_text(section)
                normalized_sections.append(normalized_section)
            
            # Step 6: Validation
            validation_event = await self._trigger_validation(parent_event, normalized_sections)
            validation_result = await self._wait_for_validation_completion(validation_event)
            
            # Step 7: Packaging
            packaging_event = await self._trigger_packaging(
                parent_event, 
                normalized_sections, 
                tables, 
                validation_result,
                ocr_pages_count,
                len(text_by_page)
            )
            
            package_uri = await self._wait_for_packaging_completion(packaging_event)
            
            # Step 8: Complete ingestion
            await self._complete_ingestion(parent_event, package_uri)
            
        except Exception as e:
            self.logger.error(f"Processing pipeline failed: {e}")
            raise
    
    async def _trigger_ocr_processing(self, parent_event: BaseEvent, pdf_path: str, force_ocr: bool) -> BaseEvent:
        """Trigger OCR processing event"""
        ocr_event = parent_event.create_child_event(
            EventType.OCR_REQUESTED,
            "pdt-ingestion-handler",
            payload={
                'pdf_path': pdf_path,
                'force_ocr': force_ocr,
                'pdt_id': parent_event.payload.get('pdt_id')
            }
        )
        
        await self.choreography_engine.publish_event(ocr_event)
        return ocr_event
    
    async def _trigger_table_extraction(self, parent_event: BaseEvent, pdf_path: str, force_tables: bool) -> BaseEvent:
        """Trigger table extraction event"""
        table_event = parent_event.create_child_event(
            EventType.TABLE_EXTRACTION_REQUESTED,
            "pdt-ingestion-handler",
            payload={
                'pdf_path': pdf_path,
                'force_tables': force_tables,
                'pdt_id': parent_event.payload.get('pdt_id')
            }
        )
        
        await self.choreography_engine.publish_event(table_event)
        return table_event
    
    async def _trigger_validation(self, parent_event: BaseEvent, normalized_sections: List[Any]) -> BaseEvent:
        """Trigger validation event"""
        validation_event = parent_event.create_child_event(
            EventType.VALIDATION_REQUESTED,
            "pdt-ingestion-handler",
            payload={
                'normalized_sections': [section.model_dump() for section in normalized_sections],
                'pdt_id': parent_event.payload.get('pdt_id')
            }
        )
        
        await self.choreography_engine.publish_event(validation_event)
        return validation_event
    
    async def _trigger_packaging(
        self, 
        parent_event: BaseEvent, 
        normalized_sections: List[Any],
        tables: List[Any],
        validation_result: Dict[str, Any],
        ocr_pages_count: int,
        total_pages: int
    ) -> BaseEvent:
        """Trigger packaging event"""
        packaging_event = parent_event.create_child_event(
            EventType.PACKAGE_REQUESTED,
            "pdt-ingestion-handler",
            payload={
                'normalized_sections': [section.model_dump() for section in normalized_sections],
                'tables': [table.model_dump() if hasattr(table, 'model_dump') else table for table in tables],
                'validation_result': validation_result,
                'ocr_pages_count': ocr_pages_count,
                'total_pages': total_pages,
                'pdt_id': parent_event.payload.get('pdt_id')
            }
        )
        
        await self.choreography_engine.publish_event(packaging_event)
        return packaging_event
    
    async def _wait_for_ocr_completion(self, ocr_event: BaseEvent) -> tuple[Dict[int, str], int]:
        """Wait for OCR processing to complete"""
        # This would typically involve waiting for the OCR_COMPLETED event
        # For now, we'll implement a simplified version
        
        timeout = 300  # 5 minutes timeout
        start_time = datetime.now()
        
        while (datetime.now() - start_time).total_seconds() < timeout:
            # Check if OCR event has completed
            # In a real implementation, this would check event status in a database or cache
            await asyncio.sleep(1)
            
            # For demo purposes, simulate completion
            if (datetime.now() - start_time).total_seconds() > 5:
                return {"1": "Sample OCR text"}, 1
        
        raise TimeoutError("OCR processing timeout")
    
    async def _wait_for_table_completion(self, table_event: BaseEvent) -> List[Any]:
        """Wait for table extraction to complete"""
        timeout = 300  # 5 minutes timeout
        start_time = datetime.now()
        
        while (datetime.now() - start_time).total_seconds() < timeout:
            await asyncio.sleep(1)
            
            # For demo purposes, simulate completion
            if (datetime.now() - start_time).total_seconds() > 3:
                return []  # Empty tables list
        
        raise TimeoutError("Table extraction timeout")
    
    async def _wait_for_validation_completion(self, validation_event: BaseEvent) -> Dict[str, Any]:
        """Wait for validation to complete"""
        timeout = 60  # 1 minute timeout
        start_time = datetime.now()
        
        while (datetime.now() - start_time).total_seconds() < timeout:
            await asyncio.sleep(1)
            
            # For demo purposes, simulate completion
            if (datetime.now() - start_time).total_seconds() > 2:
                return {"validation_passed": True, "issues": []}
        
        raise TimeoutError("Validation timeout")
    
    async def _wait_for_packaging_completion(self, packaging_event: BaseEvent) -> str:
        """Wait for packaging to complete"""
        timeout = 180  # 3 minutes timeout
        start_time = datetime.now()
        
        while (datetime.now() - start_time).total_seconds() < timeout:
            await asyncio.sleep(1)
            
            # For demo purposes, simulate completion
            if (datetime.now() - start_time).total_seconds() > 4:
                pdt_id = packaging_event.payload.get('pdt_id')
                return f"gs://packages/{pdt_id}/package.jsonl"
        
        raise TimeoutError("Packaging timeout")
    
    async def _complete_ingestion(self, parent_event: BaseEvent, package_uri: str):
        """Complete the ingestion process"""
        completed_event = parent_event.create_child_event(
            EventType.DOCUMENT_INGESTION_COMPLETED,
            "pdt-ingestion-handler",
            payload={
                'package_uri': package_uri,
                'pdt_id': parent_event.payload.get('pdt_id'),
                'processing_completed_at': datetime.now(timezone.utc).isoformat()
            }
        )
        
        completed_event.metadata.update_status(EventStatus.COMPLETED)
        await self.choreography_engine.publish_event(completed_event)
        
        self.logger.info(f"Ingestion completed for pdt_id: {parent_event.payload.get('pdt_id')}")
    
    async def _handle_ingestion_failure(self, event: BaseEvent, error_message: str):
        """Handle ingestion failure"""
        failed_event = event.create_child_event(
            EventType.DOCUMENT_INGESTION_FAILED,
            "pdt-ingestion-handler",
            payload={
                'error_message': error_message,
                'failed_at': datetime.now(timezone.utc).isoformat(),
                'pdt_id': event.payload.get('pdt_id')
            }
        )
        
        failed_event.metadata.update_status(EventStatus.FAILED)
        failed_event.metadata.retry_metadata.last_failure_reason = error_message
        
        await self.choreography_engine.publish_event(failed_event)
        
        # Trigger compensation if this is part of a saga
        if event.metadata.relationships.saga_id:
            await self.choreography_engine.compensation_manager.trigger_compensation(
                event, 
                error_message
            )


class OCRProcessingHandler:
    """Handler for OCR processing events"""
    
    def __init__(self, choreography_engine: ChoreographyEngine):
        self.choreography_engine = choreography_engine
        self.logger = logging.getLogger(__name__)
    
    async def handle_ocr_request(self, event: BaseEvent):
        """Handle OCR processing request"""
        try:
            self.logger.info(f"Starting OCR processing for correlation_id: {event.metadata.correlation_id}")
            
            pdf_path = event.payload.get('pdf_path')
            force_ocr = event.payload.get('force_ocr', False)
            pdt_id = event.payload.get('pdt_id')
            
            if not pdf_path:
                raise ValueError("Missing required parameter: pdf_path")
            
            # Process OCR
            text_by_page, ocr_pages_count = await self._process_ocr(pdf_path, force_ocr)
            
            # Create completion event
            completed_event = event.create_child_event(
                EventType.OCR_COMPLETED,
                "ocr-handler",
                payload={
                    'text_by_page': text_by_page,
                    'ocr_pages_count': ocr_pages_count,
                    'pdt_id': pdt_id
                }
            )
            
            completed_event.metadata.update_status(EventStatus.COMPLETED)
            await self.choreography_engine.publish_event(completed_event)
            
        except Exception as e:
            await self._handle_ocr_failure(event, str(e))
    
    async def _process_ocr(self, pdf_path: str, force_ocr: bool) -> tuple[Dict[int, str], int]:
        """Process OCR for PDF"""
        text_by_page = {}
        ocr_pages_count = 0
        
        try:
            with PDFPageIterator(pdf_path) as pdf_reader:
                for page in pdf_reader:
                    # Get direct text
                    direct_text = page.text.strip()
                    
                    # Decide if OCR is needed
                    use_ocr = force_ocr or needs_ocr(direct_text)
                    
                    if use_ocr and page.image:
                        ocr_text = run_ocr(page.image)
                        if len(ocr_text) > len(direct_text) * 1.5:
                            text_by_page[page.page_num] = ocr_text
                            ocr_pages_count += 1
                        else:
                            text_by_page[page.page_num] = direct_text
                    else:
                        text_by_page[page.page_num] = direct_text
            
            return text_by_page, ocr_pages_count
            
        except Exception as e:
            self.logger.error(f"OCR processing failed: {e}")
            raise
    
    async def _handle_ocr_failure(self, event: BaseEvent, error_message: str):
        """Handle OCR processing failure"""
        failed_event = event.create_child_event(
            EventType.OCR_FAILED,
            "ocr-handler",
            payload={
                'error_message': error_message,
                'failed_at': datetime.now(timezone.utc).isoformat(),
                'pdt_id': event.payload.get('pdt_id')
            }
        )
        
        failed_event.metadata.update_status(EventStatus.FAILED)
        await self.choreography_engine.publish_event(failed_event)


class TableExtractionHandler:
    """Handler for table extraction events"""
    
    def __init__(self, choreography_engine: ChoreographyEngine):
        self.choreography_engine = choreography_engine
        self.table_extractor = TableExtractor()
        self.logger = logging.getLogger(__name__)
    
    async def handle_table_extraction_request(self, event: BaseEvent):
        """Handle table extraction request"""
        try:
            self.logger.info(f"Starting table extraction for correlation_id: {event.metadata.correlation_id}")
            
            pdf_path = event.payload.get('pdf_path')
            force_tables = event.payload.get('force_tables', False)
            pdt_id = event.payload.get('pdt_id')
            
            if not pdf_path:
                raise ValueError("Missing required parameter: pdf_path")
            
            # Extract tables
            tables = await self._extract_tables(pdf_path, force_tables)
            
            # Create completion event
            completed_event = event.create_child_event(
                EventType.TABLE_EXTRACTION_COMPLETED,
                "table-extraction-handler",
                payload={
                    'tables': [table.model_dump() if hasattr(table, 'model_dump') else table for table in tables],
                    'tables_count': len(tables),
                    'pdt_id': pdt_id
                }
            )
            
            completed_event.metadata.update_status(EventStatus.COMPLETED)
            await self.choreography_engine.publish_event(completed_event)
            
        except Exception as e:
            await self._handle_table_extraction_failure(event, str(e))
    
    async def _extract_tables(self, pdf_path: str, force_tables: bool) -> List[Any]:
        """Extract tables from PDF"""
        try:
            tables = self.table_extractor.extract_tables(pdf_path)
            return tables
        except Exception as e:
            self.logger.error(f"Table extraction failed: {e}")
            if force_tables:
                raise
            return []  # Return empty list if not forced
    
    async def _handle_table_extraction_failure(self, event: BaseEvent, error_message: str):
        """Handle table extraction failure"""
        failed_event = event.create_child_event(
            EventType.TABLE_EXTRACTION_FAILED,
            "table-extraction-handler",
            payload={
                'error_message': error_message,
                'failed_at': datetime.now(timezone.utc).isoformat(),
                'pdt_id': event.payload.get('pdt_id')
            }
        )
        
        failed_event.metadata.update_status(EventStatus.FAILED)
        await self.choreography_engine.publish_event(failed_event)


class ValidationHandler:
    """Handler for validation events"""
    
    def __init__(self, choreography_engine: ChoreographyEngine):
        self.choreography_engine = choreography_engine
        self.validator = PDTValidator()
        self.logger = logging.getLogger(__name__)
    
    async def handle_validation_request(self, event: BaseEvent):
        """Handle validation request"""
        try:
            self.logger.info(f"Starting validation for correlation_id: {event.metadata.correlation_id}")
            
            normalized_sections_data = event.payload.get('normalized_sections', [])
            pdt_id = event.payload.get('pdt_id')
            
            # Perform validation
            validation_result = await self._validate_document(normalized_sections_data)
            
            # Create completion event
            completed_event = event.create_child_event(
                EventType.VALIDATION_COMPLETED,
                "validation-handler",
                payload={
                    'validation_result': validation_result,
                    'pdt_id': pdt_id
                }
            )
            
            completed_event.metadata.update_status(EventStatus.COMPLETED)
            await self.choreography_engine.publish_event(completed_event)
            
        except Exception as e:
            await self._handle_validation_failure(event, str(e))
    
    async def _validate_document(self, normalized_sections_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Validate document sections"""
        try:
            # Convert back to section objects (simplified)
            validation_result = self.validator.check_mandatory_sections(normalized_sections_data)
            return validation_result
            
        except Exception as e:
            self.logger.error(f"Validation failed: {e}")
            raise
    
    async def _handle_validation_failure(self, event: BaseEvent, error_message: str):
        """Handle validation failure"""
        failed_event = event.create_child_event(
            EventType.VALIDATION_FAILED,
            "validation-handler",
            payload={
                'error_message': error_message,
                'failed_at': datetime.now(timezone.utc).isoformat(),
                'pdt_id': event.payload.get('pdt_id')
            }
        )
        
        failed_event.metadata.update_status(EventStatus.FAILED)
        await self.choreography_engine.publish_event(failed_event)


class PackagingHandler:
    """Handler for packaging events"""
    
    def __init__(self, choreography_engine: ChoreographyEngine):
        self.choreography_engine = choreography_engine
        self.packager = DocumentPackager()
        self.gcp_io = GCPIOManager(
            project_id="your-project-id",
            bucket_name="your-bucket", 
            pubsub_topic="pdt-events"
        )
        self.logger = logging.getLogger(__name__)
    
    async def handle_packaging_request(self, event: BaseEvent):
        """Handle packaging request"""
        try:
            self.logger.info(f"Starting packaging for correlation_id: {event.metadata.correlation_id}")
            
            normalized_sections_data = event.payload.get('normalized_sections', [])
            tables_data = event.payload.get('tables', [])
            validation_result = event.payload.get('validation_result', {})
            ocr_pages_count = event.payload.get('ocr_pages_count', 0)
            total_pages = event.payload.get('total_pages', 1)
            pdt_id = event.payload.get('pdt_id')
            
            # Create package
            package_uri = await self._create_package(
                normalized_sections_data,
                tables_data,
                validation_result,
                ocr_pages_count,
                total_pages,
                pdt_id
            )
            
            # Create completion event
            completed_event = event.create_child_event(
                EventType.PACKAGE_COMPLETED,
                "packaging-handler",
                payload={
                    'package_uri': package_uri,
                    'pdt_id': pdt_id
                }
            )
            
            completed_event.metadata.update_status(EventStatus.COMPLETED)
            await self.choreography_engine.publish_event(completed_event)
            
        except Exception as e:
            await self._handle_packaging_failure(event, str(e))
    
    async def _create_package(
        self,
        normalized_sections_data: List[Dict[str, Any]],
        tables_data: List[Dict[str, Any]],
        validation_result: Dict[str, Any],
        ocr_pages_count: int,
        total_pages: int,
        pdt_id: str
    ) -> str:
        """Create document package"""
        try:
            # This would involve creating the full document package
            # For now, we'll simulate the process
            
            package_uri = f"gs://packages/{pdt_id}/package.jsonl"
            
            # Simulate package creation
            await asyncio.sleep(1)
            
            return package_uri
            
        except Exception as e:
            self.logger.error(f"Package creation failed: {e}")
            raise
    
    async def _handle_packaging_failure(self, event: BaseEvent, error_message: str):
        """Handle packaging failure"""
        failed_event = event.create_child_event(
            EventType.PACKAGE_FAILED,
            "packaging-handler",
            payload={
                'error_message': error_message,
                'failed_at': datetime.now(timezone.utc).isoformat(),
                'pdt_id': event.payload.get('pdt_id')
            }
        )
        
        failed_event.metadata.update_status(EventStatus.FAILED)
        await self.choreography_engine.publish_event(failed_event)