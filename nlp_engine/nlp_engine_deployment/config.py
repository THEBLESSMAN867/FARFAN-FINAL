"""
Legacy configuration module - DEPRECATED
Use config.settings instead for centralized configuration management.
"""

import warnings
from typing import Optional

# Import centralized configuration
import sys
sys.path.append('../../')
from config_consolidated.settings import get_settings

warnings.warn(
    "This config module is deprecated. Use 'from config_consolidated.settings import get_settings' instead.",
    DeprecationWarning,
    stacklevel=2
)

# Provide backwards compatibility
settings = get_settings()

# Legacy class for backwards compatibility
class DistributedProcessingConfig:
    """Legacy configuration class - use ApplicationSettings instead."""
    
    def __init__(self):
        warnings.warn(
            "DistributedProcessingConfig is deprecated. Use ApplicationSettings from config_consolidated.settings instead.",
            DeprecationWarning,
            stacklevel=2
        )
        
        # Map old attributes to new settings structure
        self.max_workers = settings.processing.max_workers
        self.max_memory_per_worker = settings.processing.max_memory_per_worker
        self.chunk_size = settings.processing.chunk_size
        self.timeout = settings.processing.timeout
        self.retry_attempts = settings.processing.retry_attempts
        self.enable_progress_tracking = settings.monitoring.enable_progress_tracking
        self.enable_memory_monitoring = settings.monitoring.enable_memory_monitoring
        self.log_level = settings.logging.level
        self.log_file = settings.logging.file
        self.results_output_dir = settings.output.results_output_dir
        self.save_individual_results = settings.output.save_individual_results
        self.max_total_memory_gb = settings.monitoring.max_total_memory_gb
        self.cpu_usage_threshold = settings.monitoring.cpu_usage_threshold
    
    def validate(self) -> bool:
        """Validate configuration parameters."""
        # Validation is now handled by Pydantic in ApplicationSettings
        return True


# Default configuration instance for backwards compatibility
DEFAULT_CONFIG = DistributedProcessingConfig()