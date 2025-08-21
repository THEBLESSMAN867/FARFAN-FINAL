"""Ingestion engine package with enhanced exception handling and intelligent OCR."""

from .exception_telemetry import (
    log_structured_exception,
    get_telemetry_stats,
    clear_telemetry_stats
)

from .exception_monitoring import (
    start_exception_monitoring,
    stop_exception_monitoring,
    get_monitoring_report,
    export_monitoring_data
)

# OCR imports are optional to avoid dependency issues
try:
    from .ocr import (
        IntelligentOCRDecisionSystem,
        CloudOCRCache,
        IntelligentOCRProcessor,
        DocumentCharacteristics,
        OCRDecision,
        OCRCacheEntry,
        needs_ocr,
        run_ocr,
        run_cloud_ocr
    )
    OCR_AVAILABLE = True
except ImportError:
    # Create dummy classes/functions if OCR dependencies not available
    class IntelligentOCRDecisionSystem: pass
    class CloudOCRCache: pass
    class IntelligentOCRProcessor: pass
    class DocumentCharacteristics: pass
    class OCRDecision: pass
    class OCRCacheEntry: pass
    def needs_ocr(*args, **kwargs): return False
    def run_ocr(*args, **kwargs): return None
    def run_cloud_ocr(*args, **kwargs): return None
    OCR_AVAILABLE = False

__all__ = [
    'log_structured_exception',
    'get_telemetry_stats',
    'clear_telemetry_stats',
    'start_exception_monitoring',
    'stop_exception_monitoring',
    'get_monitoring_report',
    'export_monitoring_data',
    'IntelligentOCRDecisionSystem',
    'CloudOCRCache',
    'IntelligentOCRProcessor',
    'DocumentCharacteristics',
    'OCRDecision',
    'OCRCacheEntry',
    'needs_ocr',
    'run_ocr',
    'run_cloud_ocr'
]