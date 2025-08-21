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