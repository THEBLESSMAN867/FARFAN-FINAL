"""
Centralized configuration management system using Pydantic BaseSettings.
Consolidates all environment variables with type safety and validation.
"""

try:
    # Import from compatibility layer
    import sys
    import os
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
    from compat import BaseSettings, Field, validator, HttpUrl
    PYDANTIC_AVAILABLE = True
except ImportError as e:
    print(f"Error importing pydantic compatibility layer: {e}")
    # Import from compat as fallback
    try:
        from compat import BaseSettings, Field, validator, HttpUrl
        PYDANTIC_AVAILABLE = True
    except ImportError:
        print("Warning: pydantic not available. Using fallback configuration.")
        # Fallback to basic configuration without validation
        from typing import Union
        HttpUrl = Union[str, None]
        PYDANTIC_AVAILABLE = False
        
        class Field:
            def __init__(self, default=None, env=None, description=None, **kwargs):
                self.default = default
                self.env = env
                self.description = description
        
        def validator(*args, **kwargs):
            def decorator(func):
                return func
            return decorator
        
        class BaseSettings:
            def __init__(self, **kwargs):
                # First, initialize all Field objects as actual values
                self._init_field_values()
                
                # Update with any provided kwargs
                for key, value in kwargs.items():
                    setattr(self, key, value)
                    
                # Initialize PYTHONPATH if this is PythonPathSettings
                if self.__class__.__name__ == 'PythonPathSettings':
                    self.pythonpath = self._set_pythonpath(getattr(self, 'pythonpath', None))
            
            def _init_field_values(self):
                """Initialize all Field objects as actual values"""
                for attr_name in dir(self.__class__):
                    if not attr_name.startswith('_'):
                        attr_value = getattr(self.__class__, attr_name, None)
                        if isinstance(attr_value, Field):
                            # Replace Field with its actual value
                            actual_value = self._get_field_value(attr_value)
                            setattr(self, attr_name, actual_value)
            
            def _get_field_value(self, field_obj):
                """Get the actual value from a Field object"""
                import os
                if field_obj.env and field_obj.env in os.environ:
                    return os.environ[field_obj.env]
                return field_obj.default
        
        def _init_defaults(self):
            """Initialize default values for settings classes."""
            # This will be implemented by each settings class
            pass
        
        def _set_pythonpath(self, v):
            """Set PYTHONPATH with current directory prepended."""
            import os
            current_dir = os.getcwd()
            
            if v is None:
                v = os.environ.get('PYTHONPATH', '')
            
            if v is None or v == '':
                return current_dir
            
            paths = v.split(os.pathsep) if v else []
            
            if current_dir not in paths:
                paths.insert(0, current_dir)
            
            return os.pathsep.join(paths)
        
        class Config:
            env_file = '.env'
            env_file_encoding = 'utf-8'
            case_sensitive = False
            extra = 'ignore'
from typing import Optional, List, Dict, Any
import os
from pathlib import Path


class GCPSettings(BaseSettings):
    """Google Cloud Platform configuration settings."""
    
    def _init_defaults(self):
        """Initialize default values."""
        if not PYDANTIC_AVAILABLE:
            self.project_id = 'pdt-evaluation-project'
            self.storage_bucket = 'pdt-documents'
            self.packages_bucket = 'pdt-packages'
            self.pubsub_topic = 'pdt-events'
            self.bigquery_dataset = 'pdt_data'
            self.bigquery_table = 'pdt_metadata'
    
    if PYDANTIC_AVAILABLE:
        project_id: str = Field(
            default='pdt-evaluation-project',
            env='GCP_PROJECT_ID',
            description='Google Cloud Project ID for PDT processing'
        )
        storage_bucket: str = Field(
            default='pdt-documents',
            env='STORAGE_BUCKET',
            description='GCS bucket for document storage'
        )
        packages_bucket: str = Field(
            default='pdt-packages',
            env='PACKAGES_BUCKET', 
            description='GCS bucket for processed document packages'
        )
        pubsub_topic: str = Field(
            default='pdt-events',
            env='PUBSUB_TOPIC',
            description='Pub/Sub topic for event notifications'
        )
        bigquery_dataset: str = Field(
            default='pdt_data',
            env='BIGQUERY_DATASET',
            description='BigQuery dataset for PDT metadata'
        )
        bigquery_table: str = Field(
            default='pdt_metadata',
            env='BIGQUERY_TABLE',
            description='BigQuery table for PDT metadata'
        )
    
    class Config:
        env_prefix = 'GCP_'


class DatabaseSettings(BaseSettings):
    """Database configuration settings."""
    
    url: str = Field(
        default='sqlite:///data/dashboard.db',
        env='DATABASE_URL',
        description='Database connection URL'
    )
    pool_size: int = Field(
        default=10,
        env='DATABASE_POOL_SIZE',
        description='Database connection pool size'
    )
    max_overflow: int = Field(
        default=20,
        env='DATABASE_MAX_OVERFLOW',
        description='Maximum database connection overflow'
    )
    pool_timeout: int = Field(
        default=30,
        env='DATABASE_POOL_TIMEOUT',
        description='Database pool timeout in seconds'
    )
    echo: bool = Field(
        default=False,
        env='DATABASE_ECHO',
        description='Enable SQLAlchemy query logging'
    )
    
    class Config:
        env_prefix = 'DATABASE_'


class ProcessingSettings(BaseSettings):
    """Document processing configuration settings."""
    
    max_workers: Optional[int] = Field(
        default=None,
        env='MAX_WORKERS',
        description='Maximum number of worker processes'
    )
    max_memory_per_worker: float = Field(
        default=1.0,
        env='MAX_MEMORY_PER_WORKER',
        description='Maximum memory per worker in GB'
    )
    chunk_size: int = Field(
        default=1,
        env='CHUNK_SIZE',
        description='Processing chunk size'
    )
    timeout: int = Field(
        default=300,
        env='TIMEOUT',
        description='Processing timeout in seconds'
    )
    retry_attempts: int = Field(
        default=3,
        env='RETRY_ATTEMPTS',
        description='Number of retry attempts for failed operations'
    )
    max_pages_parallel: int = Field(
        default=10,
        env='MAX_PAGES_PARALLEL',
        description='Maximum pages to process in parallel'
    )
    max_ocr_concurrent: int = Field(
        default=3,
        env='MAX_OCR_CONCURRENT',
        description='Maximum concurrent OCR operations'
    )
    timeout_per_page: int = Field(
        default=30,
        env='TIMEOUT_PER_PAGE',
        description='Timeout per page processing in seconds'
    )
    total_timeout: int = Field(
        default=900,
        env='TOTAL_TIMEOUT',
        description='Total processing timeout in seconds'
    )
    
    @validator('max_memory_per_worker')
    def validate_memory(cls, v):
        if v <= 0:
            raise ValueError('max_memory_per_worker must be positive')
        return v
    
    @validator('timeout', 'timeout_per_page', 'total_timeout')
    def validate_timeouts(cls, v):
        if v <= 0:
            raise ValueError('timeout values must be positive')
        return v
    
    @validator('retry_attempts')
    def validate_retry_attempts(cls, v):
        if v < 0:
            raise ValueError('retry_attempts cannot be negative')
        return v


class LoggingSettings(BaseSettings):
    """Logging configuration settings."""
    
    level: str = Field(
        default='INFO',
        env='LOG_LEVEL',
        description='Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)'
    )
    file: Optional[str] = Field(
        default=None,
        env='LOG_FILE',
        description='Log file path'
    )
    format: str = Field(
        default='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        env='LOG_FORMAT',
        description='Log message format'
    )
    max_file_size: int = Field(
        default=10485760,  # 10MB
        env='LOG_MAX_FILE_SIZE',
        description='Maximum log file size in bytes'
    )
    backup_count: int = Field(
        default=5,
        env='LOG_BACKUP_COUNT',
        description='Number of log backup files to keep'
    )
    enable_json: bool = Field(
        default=False,
        env='LOG_ENABLE_JSON',
        description='Enable JSON logging format'
    )
    
    @validator('level')
    def validate_log_level(cls, v):
        valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if v.upper() not in valid_levels:
            raise ValueError(f'log_level must be one of {valid_levels}')
        return v.upper()


class MonitoringSettings(BaseSettings):
    """Monitoring and feature flag settings."""
    
    enable_progress_tracking: bool = Field(
        default=True,
        env='ENABLE_PROGRESS_TRACKING',
        description='Enable processing progress tracking'
    )
    enable_memory_monitoring: bool = Field(
        default=True,
        env='ENABLE_MEMORY_MONITORING',
        description='Enable memory usage monitoring'
    )
    enable_tracing: bool = Field(
        default=True,
        env='ENABLE_TRACING',
        description='Enable operation tracing'
    )
    enable_metrics: bool = Field(
        default=True,
        env='ENABLE_METRICS',
        description='Enable metrics collection'
    )
    max_total_memory_gb: float = Field(
        default=8.0,
        env='MAX_TOTAL_MEMORY_GB',
        description='Maximum total memory usage in GB'
    )
    cpu_usage_threshold: float = Field(
        default=0.8,
        env='CPU_USAGE_THRESHOLD',
        description='CPU usage threshold for alerts (0.0-1.0)'
    )
    health_check_interval: int = Field(
        default=30,
        env='HEALTH_CHECK_INTERVAL',
        description='Health check interval in seconds'
    )
    
    @validator('cpu_usage_threshold')
    def validate_cpu_threshold(cls, v):
        if not 0.0 <= v <= 1.0:
            raise ValueError('cpu_usage_threshold must be between 0.0 and 1.0')
        return v
    
    @validator('max_total_memory_gb')
    def validate_memory_limit(cls, v):
        if v <= 0:
            raise ValueError('max_total_memory_gb must be positive')
        return v


class OutputSettings(BaseSettings):
    """Output and storage configuration settings."""
    
    results_output_dir: str = Field(
        default='./results',
        env='RESULTS_OUTPUT_DIR',
        description='Directory for processing results'
    )
    save_individual_results: bool = Field(
        default=False,
        env='SAVE_INDIVIDUAL_RESULTS',
        description='Save individual processing results to files'
    )
    temp_dir: str = Field(
        default='/tmp',
        env='TEMP_DIR',
        description='Temporary directory for processing files'
    )
    cache_dir: str = Field(
        default='./cache',
        env='CACHE_DIR',
        description='Directory for caching intermediate results'
    )
    enable_compression: bool = Field(
        default=True,
        env='ENABLE_COMPRESSION',
        description='Enable output compression'
    )
    compression_level: int = Field(
        default=6,
        env='COMPRESSION_LEVEL',
        description='Compression level (0-9)'
    )
    
    @validator('compression_level')
    def validate_compression_level(cls, v):
        if not 0 <= v <= 9:
            raise ValueError('compression_level must be between 0 and 9')
        return v


class SecuritySettings(BaseSettings):
    """Security configuration settings."""
    
    secret_key: str = Field(
        default='dev-secret-key-change-in-production',
        env='SECRET_KEY',
        description='Secret key for cryptographic operations'
    )
    jwt_algorithm: str = Field(
        default='HS256',
        env='JWT_ALGORITHM',
        description='JWT signing algorithm'
    )
    jwt_expiration: int = Field(
        default=3600,
        env='JWT_EXPIRATION',
        description='JWT token expiration time in seconds'
    )
    api_key_header: str = Field(
        default='X-API-Key',
        env='API_KEY_HEADER',
        description='API key header name'
    )
    allowed_origins: List[str] = Field(
        default=['*'],
        env='ALLOWED_ORIGINS',
        description='CORS allowed origins'
    )
    max_request_size: int = Field(
        default=104857600,  # 100MB
        env='MAX_REQUEST_SIZE',
        description='Maximum request size in bytes'
    )
    
    # Authentication settings
    enable_authentication: bool = Field(
        default=True,
        env='ENABLE_AUTHENTICATION',
        description='Enable authentication middleware'
    )
    auth_provider: str = Field(
        default='token',
        env='AUTH_PROVIDER',
        description='Primary authentication provider (token, google_cloud_iam)'
    )
    
    # Token authentication settings
    token_secret: str = Field(
        default='dev-token-secret-change-in-production',
        env='TOKEN_SECRET',
        description='Secret for token-based authentication'
    )
    
    # Google Cloud IAM settings
    gcp_service_account_key: Optional[str] = Field(
        default=None,
        env='GCP_SERVICE_ACCOUNT_KEY',
        description='Google Cloud service account key JSON'
    )
    gcp_allowed_audiences: List[str] = Field(
        default_factory=list,
        env='GCP_ALLOWED_AUDIENCES',
        description='Allowed audiences for Google Cloud IAM tokens'
    )
    
    # Excluded paths (no authentication required)
    auth_excluded_paths: List[str] = Field(
        default=['/health', '/docs', '/openapi.json', '/redoc'],
        env='AUTH_EXCLUDED_PATHS',
        description='Paths excluded from authentication'
    )
    
    @validator('jwt_expiration')
    def validate_jwt_expiration(cls, v):
        if v <= 0:
            raise ValueError('jwt_expiration must be positive')
        return v
    
    @validator('auth_provider')
    def validate_auth_provider(cls, v):
        valid_providers = ['token', 'google_cloud_iam']
        if v not in valid_providers:
            raise ValueError(f'auth_provider must be one of {valid_providers}')
        return v


class PythonPathSettings(BaseSettings):
    """Python environment and path configuration settings."""
    
    if PYDANTIC_AVAILABLE:
        pythonpath: Optional[str] = Field(
            default=None,
            env='PYTHONPATH',
            description='Python path for module imports (automatically includes current directory)'
        )
        
        @validator('pythonpath', pre=True, always=True)
        def set_pythonpath(cls, v):
            """Ensure current working directory is prepended to PYTHONPATH."""
            import os
            current_dir = os.getcwd()
            
            if v is None:
                v = os.environ.get('PYTHONPATH', '')
            
            if v is None or v == '':
                return current_dir
            
            paths = v.split(os.pathsep) if v else []
            
            if current_dir not in paths:
                paths.insert(0, current_dir)
            
            return os.pathsep.join(paths)
        # Initialize pythonpath attribute
        pythonpath = None
        
        def __init__(self, **kwargs):
            import os
            super().__init__(**kwargs)
            # Set pythonpath default
            self.pythonpath = kwargs.get('pythonpath', os.environ.get('PYTHONPATH', os.getcwd()))
    
    class Config:
        env_prefix = ''


class APISettings(BaseSettings):
    """API server configuration settings."""
    
    host: str = Field(
        default='0.0.0.0',
        env='API_HOST',
        description='API server host'
    )
    port: int = Field(
        default=8080,
        env='API_PORT',
        description='API server port'
    )
    workers: int = Field(
        default=1,
        env='API_WORKERS',
        description='Number of API server workers'
    )
    reload: bool = Field(
        default=False,
        env='API_RELOAD',
        description='Enable API server auto-reload'
    )
    debug: bool = Field(
        default=False,
        env='DEBUG',
        description='Enable debug mode'
    )
    title: str = Field(
        default='PDT Ingestion Engine',
        env='API_TITLE',
        description='API documentation title'
    )
    version: str = Field(
        default='2.0.0',
        env='API_VERSION',
        description='API version'
    )
    docs_url: str = Field(
        default='/docs',
        env='API_DOCS_URL',
        description='API documentation URL path'
    )
    
    @validator('port')
    def validate_port(cls, v):
        if not 1 <= v <= 65535:
            raise ValueError('port must be between 1 and 65535')
        return v


class OCRSettings(BaseSettings):
    """OCR processing configuration settings."""
    
    # Cost decision parameters
    enable_cost_evaluation: bool = Field(
        default=True,
        env='OCR_ENABLE_COST_EVALUATION',
        description='Enable cost-effectiveness evaluation before OCR'
    )
    max_file_size_mb: float = Field(
        default=50.0,
        env='OCR_MAX_FILE_SIZE_MB',
        description='Maximum file size in MB for OCR processing'
    )
    max_page_count: int = Field(
        default=200,
        env='OCR_MAX_PAGE_COUNT',
        description='Maximum page count for OCR processing'
    )
    cost_per_page: float = Field(
        default=0.0015,
        env='OCR_COST_PER_PAGE',
        description='Estimated cost per page for cloud OCR (USD)'
    )
    max_cost_threshold: float = Field(
        default=5.0,
        env='OCR_MAX_COST_THRESHOLD',
        description='Maximum cost threshold for OCR processing (USD)'
    )
    
    # Image complexity evaluation
    enable_image_complexity_check: bool = Field(
        default=True,
        env='OCR_ENABLE_IMAGE_COMPLEXITY_CHECK',
        description='Enable image complexity evaluation'
    )
    min_text_density_threshold: float = Field(
        default=0.1,
        env='OCR_MIN_TEXT_DENSITY_THRESHOLD',
        description='Minimum text density threshold for OCR consideration'
    )
    max_image_complexity_score: float = Field(
        default=0.8,
        env='OCR_MAX_IMAGE_COMPLEXITY_SCORE',
        description='Maximum image complexity score for OCR processing'
    )
    
    # Cloud OCR settings
    cloud_ocr_provider: str = Field(
        default='google_vision',
        env='CLOUD_OCR_PROVIDER',
        description='Cloud OCR provider (google_vision, azure_ocr, aws_textract)'
    )
    cloud_ocr_timeout: int = Field(
        default=30,
        env='CLOUD_OCR_TIMEOUT',
        description='Cloud OCR timeout in seconds'
    )
    
    # Cache settings
    enable_cache: bool = Field(
        default=True,
        env='OCR_ENABLE_CACHE',
        description='Enable OCR result caching'
    )
    cache_bucket: str = Field(
        default='pdt-ocr-cache',
        env='OCR_CACHE_BUCKET',
        description='GCS bucket for OCR cache storage'
    )
    cache_expiration_days: int = Field(
        default=90,
        env='OCR_CACHE_EXPIRATION_DAYS',
        description='Cache expiration time in days'
    )
    cache_key_prefix: str = Field(
        default='ocr_',
        env='OCR_CACHE_KEY_PREFIX',
        description='Prefix for cache keys'
    )
    
    @validator('max_file_size_mb', 'cost_per_page', 'max_cost_threshold')
    def validate_positive_numbers(cls, v):
        if v <= 0:
            raise ValueError('Value must be positive')
        return v
    
    @validator('cloud_ocr_provider')
    def validate_ocr_provider(cls, v):
        valid_providers = ['google_vision', 'azure_ocr', 'aws_textract', 'local_tesseract']
        if v not in valid_providers:
            raise ValueError(f'cloud_ocr_provider must be one of {valid_providers}')
        return v
    
    @validator('min_text_density_threshold', 'max_image_complexity_score')
    def validate_ratio_values(cls, v):
        if not 0.0 <= v <= 1.0:
            raise ValueError('Value must be between 0.0 and 1.0')
        return v


class MLSettings(BaseSettings):
    """Machine Learning model configuration settings."""
    
    model_cache_dir: str = Field(
        default='./models',
        env='MODEL_CACHE_DIR',
        description='Directory for cached ML models'
    )
    spacy_model: str = Field(
        default='es_core_news_sm',
        env='SPACY_MODEL',
        description='spaCy NLP model name'
    )
    enable_gpu: bool = Field(
        default=False,
        env='ENABLE_GPU',
        description='Enable GPU acceleration for ML models'
    )
    batch_size: int = Field(
        default=32,
        env='ML_BATCH_SIZE',
        description='ML model batch size'
    )
    max_sequence_length: int = Field(
        default=512,
        env='MAX_SEQUENCE_LENGTH',
        description='Maximum sequence length for text processing'
    )
    confidence_threshold: float = Field(
        default=0.7,
        env='CONFIDENCE_THRESHOLD',
        description='Minimum confidence threshold for predictions'
    )
    
    @validator('confidence_threshold')
    def validate_confidence_threshold(cls, v):
        if not 0.0 <= v <= 1.0:
            raise ValueError('confidence_threshold must be between 0.0 and 1.0')
        return v


class AdaptiveFeedbackSettings(BaseSettings):
    """Adaptive feedback control system settings."""
    
    # Enable adaptive system
    enable_adaptive_feedback: bool = Field(
        default=True,
        env='ENABLE_ADAPTIVE_FEEDBACK',
        description='Enable adaptive feedback control system'
    )
    
    # Loop timing
    feedback_interval: float = Field(
        default=10.0,
        env='FEEDBACK_INTERVAL',
        description='Feedback loop interval in seconds'
    )
    decision_cooldown: float = Field(
        default=30.0,
        env='DECISION_COOLDOWN',
        description='Cooldown period between scaling decisions in seconds'
    )
    
    # Prometheus settings
    prometheus_port: int = Field(
        default=8000,
        env='PROMETHEUS_PORT',
        description='Prometheus metrics server port'
    )
    
    # Kafka settings
    kafka_servers: str = Field(
        default='localhost:9092',
        env='KAFKA_BOOTSTRAP_SERVERS',
        description='Kafka bootstrap servers'
    )
    kafka_consumer_group: str = Field(
        default='adaptive_feedback',
        env='KAFKA_CONSUMER_GROUP',
        description='Kafka consumer group ID'
    )
    
    # Safety settings
    max_scaling_events_per_hour: int = Field(
        default=10,
        env='MAX_SCALING_EVENTS_PER_HOUR',
        description='Maximum scaling events per hour'
    )
    enable_emergency_scaling: bool = Field(
        default=True,
        env='ENABLE_EMERGENCY_SCALING',
        description='Enable emergency scaling for critical conditions'
    )
    
    # Metric thresholds
    cpu_high_threshold: float = Field(
        default=0.8,
        env='CPU_HIGH_THRESHOLD',
        description='High CPU usage threshold for scaling up'
    )
    memory_high_threshold: float = Field(
        default=0.85,
        env='MEMORY_HIGH_THRESHOLD',
        description='High memory usage threshold for scaling up'
    )
    latency_p95_threshold: float = Field(
        default=5000.0,
        env='LATENCY_P95_THRESHOLD',
        description='P95 latency threshold in milliseconds'
    )
    error_rate_threshold: float = Field(
        default=5.0,
        env='ERROR_RATE_THRESHOLD',
        description='Error rate threshold in percentage'
    )
    
    @validator('feedback_interval', 'decision_cooldown')
    def validate_positive_timing(cls, v):
        if v <= 0:
            raise ValueError('Timing values must be positive')
        return v
        
    @validator('cpu_high_threshold', 'memory_high_threshold')
    def validate_resource_thresholds(cls, v):
        if not 0.0 <= v <= 1.0:
            raise ValueError('Resource thresholds must be between 0.0 and 1.0')
        return v


class ApplicationSettings(BaseSettings):
    """Main application configuration that combines all settings."""
    
    # Environment
    environment: str = Field(
        default='development',
        env='ENVIRONMENT',
        description='Application environment (development, staging, production)'
    )
    
    # Sub-configurations - using Field with default_factory when pydantic available
    if PYDANTIC_AVAILABLE:
        pythonpath: PythonPathSettings = Field(default_factory=PythonPathSettings)
        gcp: GCPSettings = Field(default_factory=GCPSettings)
        database: DatabaseSettings = Field(default_factory=DatabaseSettings)
        processing: ProcessingSettings = Field(default_factory=ProcessingSettings)
        logging: LoggingSettings = Field(default_factory=LoggingSettings)
        monitoring: MonitoringSettings = Field(default_factory=MonitoringSettings)
        output: OutputSettings = Field(default_factory=OutputSettings)
        security: SecuritySettings = Field(default_factory=SecuritySettings)
        api: APISettings = Field(default_factory=APISettings)
        ocr: OCRSettings = Field(default_factory=OCRSettings)
        ml: MLSettings = Field(default_factory=MLSettings)
        adaptive_feedback: AdaptiveFeedbackSettings = Field(default_factory=AdaptiveFeedbackSettings)
    else:
        # Fallback initialization without pydantic
        def __init__(self, **kwargs):
            super().__init__(**kwargs)
            # Initialize sub-settings if not provided
            if not hasattr(self, 'pythonpath') or self.pythonpath is None:
                self.pythonpath = PythonPathSettings()
            if not hasattr(self, 'gcp') or self.gcp is None:
                self.gcp = GCPSettings()
            if not hasattr(self, 'database') or self.database is None:
                self.database = DatabaseSettings()
            if not hasattr(self, 'processing') or self.processing is None:
                self.processing = ProcessingSettings()
            if not hasattr(self, 'logging') or self.logging is None:
                self.logging = LoggingSettings()
            if not hasattr(self, 'monitoring') or self.monitoring is None:
                self.monitoring = MonitoringSettings()
            if not hasattr(self, 'output') or self.output is None:
                self.output = OutputSettings()
            if not hasattr(self, 'security') or self.security is None:
                self.security = SecuritySettings()
            if not hasattr(self, 'api') or self.api is None:
                self.api = APISettings()
            if not hasattr(self, 'ocr') or self.ocr is None:
                self.ocr = OCRSettings()
            if not hasattr(self, 'ml') or self.ml is None:
                self.ml = MLSettings()
            if not hasattr(self, 'adaptive_feedback') or self.adaptive_feedback is None:
                self.adaptive_feedback = AdaptiveFeedbackSettings()
    
    @validator('environment')
    def validate_environment(cls, v):
        valid_envs = ['development', 'staging', 'production']
        if v not in valid_envs:
            raise ValueError(f'environment must be one of {valid_envs}')
        return v
    
    def is_development(self) -> bool:
        """Check if running in development environment."""
        return self.environment == 'development'
    
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.environment == 'production'
    
    def ensure_directories(self):
        """Create necessary directories if they don't exist."""
        try:
            directories = [
                self.output.results_output_dir,
                self.output.temp_dir,
                self.output.cache_dir,
                self.ml.model_cache_dir
            ]
            
            for directory in directories:
                Path(directory).mkdir(parents=True, exist_ok=True)
        except Exception as e:
            # In case of error during directory creation, log but don't fail
            import logging
            logging.warning(f"Could not create directories: {e}")
    
    class Config:
        env_file = '.env'
        env_file_encoding = 'utf-8'
        case_sensitive = False
        extra = 'ignore'


# Global settings instance
_settings = None

def get_settings() -> ApplicationSettings:
    """Get the global settings instance."""
    global _settings
    if _settings is None:
        _settings = ApplicationSettings()
        _settings.ensure_directories()
        # Set PYTHONPATH environment variable to ensure proper module imports
        import os
        if hasattr(_settings, 'pythonpath') and _settings.pythonpath and hasattr(_settings.pythonpath, 'pythonpath') and _settings.pythonpath.pythonpath:
            os.environ['PYTHONPATH'] = _settings.pythonpath.pythonpath
    return _settings

# Create settings instance for module-level access
settings = get_settings()