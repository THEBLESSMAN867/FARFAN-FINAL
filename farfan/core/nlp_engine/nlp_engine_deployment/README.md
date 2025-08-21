# Motor de Ingesta PDT

Sistema de ingesta de Planes de Desarrollo Territorial (PDT) que convierte documentos PDF/DOCX/imagen a texto estructurado con conservación de jerarquías para evaluación semántica.

## Características

- **Extracción inteligente**: PyMuPDF + pdfplumber para texto, OCR con Tesseract para páginas escaneadas
- **Detección semántica**: Identificación automática de secciones (diagnóstico, programas, presupuesto, metas, seguimiento)
- **Extracción de tablas**: Camelot + Tabula con fallback automático
- **Normalización avanzada**: Preservación de offsets para citas, limpieza tipográfica
- **Validación DNP**: Verificación de secciones obligatorias y longitud mínima
- **Procesamiento paralelo**: Optimizado para documentos grandes
- **Integración GCP**: Cloud Storage, Pub/Sub, BigQuery

## Arquitectura

```
ingestion_engine/
├── models.py           # Modelos de datos (DocumentEnvelope, SectionBlock, TableArtifact)
├── pdf_reader.py       # Extracción PDF con layout
├── ocr.py             # OCR con preprocesamiento OpenCV
├── table_extractor.py # Extracción de tablas (Camelot/Tabula)
├── structure_parser.py # Detección de secciones semánticas
├── normalizer.py      # Normalización con preservación de citas
├── validator.py       # Validación de integridad documental
├── metadata.py        # Extracción de metadatos
├── packager.py        # Empaquetado JSONL/Parquet
└── gcp_io.py          # Operaciones GCP
```

## Instalación

### Local
```bash
pip install -r requirements.txt
python -m spacy download es_core_news_sm

# OCR dependencies (Ubuntu/Debian)
apt-get install tesseract-ocr tesseract-ocr-spa
```

### Docker
```bash
docker build -t pdt-ingestion .
docker-compose up
```

## Uso

### API Endpoints

**POST /ingest**
```json
{
  "gcs_uri": "gs://pdt-documents/municipio/2024/pdt.pdf",
  "force_ocr": false,
  "force_tables": false
}
```

**Respuesta:**
```json
{
  "pdt_id": "pdt_1703123456_abc123def456",
  "package_uri": "gs://pdt-packages/pdt_123/package.jsonl",
  "metadata_row_id": "pdt_123",
  "processing_time_seconds": 45.2,
  "quality_indicators": {
    "completeness_index": 0.95,
    "coherence_hint": 0.88,
    "tables_found": 12,
    "ocr_ratio": 0.15
  }
}
```

### Programático

```python
from main import PDTProcessor

processor = PDTProcessor()
result = await processor.process_pdt("gs://bucket/pdt.pdf")
```

- Python 3.10+
- Poetry
- Docker
- Google Cloud SDK (for deployment)

### Development Setup

```bash
# Clone and setup
git clone <repository-url>
cd pdt-ingest
make setup

# Verify setup
make all-checks
```

### Building

```bash
# Build Python wheel
make build-wheel

# Build Docker image
make build-image

# Run full CI pipeline locally
make ci-pipeline
```

## 🏗️ Build System

### Reproducible Builds

The build system ensures deterministic outputs through:

- **Locked Dependencies**: `poetry.lock` with SHA256 hashes
- **Deterministic Docker**: Base image pinned by digest, consistent timestamps
- **Reproducible Wheels**: Built with `python -m build` using locked dependencies

### Security & Compliance

- **Vulnerability Scanning**: Trivy for containers and dependencies
- **Secret Detection**: Automated secret scanning in code and containers  
- **SBOM Generation**: Software Bill of Materials for compliance
- **Code Quality**: Linting, type checking, security analysis

### Artifacts

All builds produce:
- Python wheels (`.whl`) and source distributions (`.tar.gz`)
- Docker images in Artifact Registry
- SBOM in SPDX and CycloneDX formats
- Security scan reports
- Artifact manifests with metadata

## 🛠️ Development

### Available Commands

```bash
make help                 # Show all available commands
make setup               # Setup development environment  
make lint                # Run linters
make test                # Run tests
make build-wheel         # Build Python wheel
make build-image         # Build Docker image
make scan-image          # Scan for vulnerabilities
make repro-check         # Verify build reproducibility
make release             # Prepare release (bump version, tag)
```

### Code Quality

```bash
# Run all quality checks
make all-checks

# Fix linting issues
make lint-fix

# Type checking
make type-check

# Security scanning
make security-scan
```

### Testing

```bash
# Unit tests
make test

# CI mode (with coverage)
make test-ci
```

## 🌥️ Google Cloud Deployment

### Setup Cloud Build

1. **Create Artifact Registry repositories**:
   ```bash
   # Container registry
   gcloud artifacts repositories create pdt-ingest \
     --repository-format=docker \
     --location=us-central1

   # Python package registry (optional)
   gcloud artifacts repositories create python-packages \
     --repository-format=python \
     --location=us-central1
   ```

2. **Create GCS bucket for artifacts**:
   ```bash
   gsutil mb gs://pdt-artifacts-${PROJECT_ID}
   ```

3. **Setup service account**:
   ```bash
   # Create service account for Cloud Build
   gcloud iam service-accounts create cloudbuild-sa \
     --display-name="Cloud Build Service Account"

   # Grant necessary permissions
   gcloud projects add-iam-policy-binding ${PROJECT_ID} \
     --member="serviceAccount:cloudbuild-sa@${PROJECT_ID}.iam.gserviceaccount.com" \
     --role="roles/artifactregistry.writer"

   gcloud projects add-iam-policy-binding ${PROJECT_ID} \
     --member="serviceAccount:cloudbuild-sa@${PROJECT_ID}.iam.gserviceaccount.com" \
     --role="roles/storage.admin"
   ```

4. **Create Cloud Build trigger**:
   ```bash
   gcloud builds triggers create github \
     --repo-name=pdt-ingest \
     --repo-owner=your-org \
     --branch-pattern="^main$" \
     --build-config=cloudbuild.yaml \
     --service-account="projects/${PROJECT_ID}/serviceAccounts/cloudbuild-sa@${PROJECT_ID}.iam.gserviceaccount.com"
   ```

### Deploy to Cloud Run

```bash
# Deploy latest image
gcloud run deploy pdt-ingest \
  --image=us-central1-docker.pkg.dev/${PROJECT_ID}/pdt-ingest/pdt-ingest:latest \
  --platform=managed \
  --region=us-central1 \
  --allow-unauthenticated \
  --port=8080
```

## 📋 Build Pipeline

The Cloud Build pipeline (`cloudbuild.yaml`) executes:

1. **Setup**: Install dependencies, export requirements
2. **Quality**: Lint, type check, security scan
3. **Test**: Unit tests with coverage
4. **Build**: Create wheel and Docker image
5. **Scan**: Vulnerability and configuration scanning
6. **SBOM**: Generate Software Bill of Materials
7. **Publish**: Push to Artifact Registry and GCS
8. **Manifest**: Generate artifact metadata

## 🔒 Security

### Vulnerability Management

- **Continuous Scanning**: Every build scanned with Trivy
- **Severity Gates**: Builds fail on CRITICAL/HIGH vulnerabilities
- **SARIF Reports**: Compatible with GitHub Security tab
- **Regular Updates**: Automated dependency updates

### Supply Chain Security

- **Signed Artifacts**: Optional cosign integration
- **SBOM Compliance**: SPDX and CycloneDX formats
- **Provenance**: Full build metadata and commit traceability
- **Immutable Tags**: Semantic versioning with commit SHAs

## 📊 Monitoring & Observability

- **Health Checks**: `/health` and `/ready` endpoints
- **Structured Logging**: JSON format for Cloud Logging
- **Metrics**: Prometheus-compatible metrics (when enabled)
- **Tracing**: OpenTelemetry support (when configured)

## 🔄 Release Process

1. **Develop**: Create feature branch, implement changes
2. **Test**: Run `make all-checks` locally
3. **PR**: Create pull request, automated checks run
4. **Release**: Use `make release` to bump version and tag
5. **Deploy**: Push tag triggers production build and deployment

```bash
# Release flow
make release
git push
git push --tags
# Cloud Build automatically triggers
```

## 📁 Project Structure

```
pdt-ingest/
├── src/pdt_ingest/          # Application source code
├── tests/                   # Test suite
├── scripts/                 # Build and utility scripts
├── cloudbuild/             # Cloud Build configurations
├── sbom/                   # Generated SBOM files
├── security-reports/       # Security scan results
├── repro-check/           # Reproducibility verification
├── Dockerfile             # Multi-stage Docker build
├── cloudbuild.yaml        # CI/CD pipeline
├── pyproject.toml         # Project configuration
├── poetry.lock           # Locked dependencies
└── Makefile              # Build automation
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Run `make all-checks` before committing
4. Submit a pull request

## 📄 License

[MIT License](LICENSE)

## 🆘 Support

- **Documentation**: See `/docs` directory
- **Issues**: GitHub Issues
- **Security**: Report to security@company.com
=======
# Motor de Ingesta PDT

Sistema de ingesta de Planes de Desarrollo Territorial (PDT) que convierte documentos PDF/DOCX/imagen a texto estructurado con conservación de jerarquías para evaluación semántica.

## Características

- **Extracción inteligente**: PyMuPDF + pdfplumber para texto, OCR con Tesseract para páginas escaneadas
- **Detección semántica**: Identificación automática de secciones (diagnóstico, programas, presupuesto, metas, seguimiento)
- **Extracción de tablas**: Camelot + Tabula con fallback automático
- **Normalización avanzada**: Preservación de offsets para citas, limpieza tipográfica
- **Validación DNP**: Verificación de secciones obligatorias y longitud mínima
- **Procesamiento paralelo**: Optimizado para documentos grandes
- **Integración GCP**: Cloud Storage, Pub/Sub, BigQuery

## Arquitectura

```
ingestion_engine/
├── models.py           # Modelos de datos (DocumentEnvelope, SectionBlock, TableArtifact)
├── pdf_reader.py       # Extracción PDF con layout
├── ocr.py             # OCR con preprocesamiento OpenCV
├── table_extractor.py # Extracción de tablas (Camelot/Tabula)
├── structure_parser.py # Detección de secciones semánticas
├── normalizer.py      # Normalización con preservación de citas
├── validator.py       # Validación de integridad documental
├── metadata.py        # Extracción de metadatos
├── packager.py        # Empaquetado JSONL/Parquet
└── gcp_io.py          # Operaciones GCP
```

## Instalación

### Local
```bash
pip install -r requirements.txt
python -m spacy download es_core_news_sm

# OCR dependencies (Ubuntu/Debian)
apt-get install tesseract-ocr tesseract-ocr-spa
```

### Docker
```bash
docker build -t pdt-ingestion .
docker-compose up
```

## Uso

### API Endpoints

**POST /ingest**
```json
{
  "gcs_uri": "gs://pdt-documents/municipio/2024/pdt.pdf",
  "force_ocr": false,
  "force_tables": false
}
```

**Respuesta:**
```json
{
  "pdt_id": "pdt_1703123456_abc123def456",
  "package_uri": "gs://pdt-packages/pdt_123/package.jsonl",
  "metadata_row_id": "pdt_123",
  "processing_time_seconds": 45.2,
  "quality_indicators": {
    "completeness_index": 0.95,
    "coherence_hint": 0.88,
    "tables_found": 12,
    "ocr_ratio": 0.15
  }
}
```

### Programático

```python
from main import PDTProcessor

processor = PDTProcessor()
result = await processor.process_pdt("gs://bucket/pdt.pdf")
```

## Formato de Salida

### Paquete JSONL (package.jsonl)
```jsonl
{"pdt_id": "pdt_123", "municipality": "Bogotá", "hash": "sha256...", ...}
{"type": "section", "section_type": "diagnostico", "text": "...", "citations": [...]}
{"type": "table", "table_id": "tab_1", "parquet_uri": "gs://...", ...}
{"type": "quality_indicators", "completeness_index": 0.95, ...}
```

### Metadatos BigQuery
```sql
CREATE TABLE pdt_metadata (
  pdt_id STRING,
  municipality STRING,
  department STRING,
  evaluation_date DATE,
  document_pages INT64,
  document_size_mb FLOAT64,
  year_start INT64,
  year_end INT64,
  extraction_timestamp TIMESTAMP,
  sha256_hash STRING,
  processing_version STRING
);
```

## Validación

### Secciones Obligatorias (DNP)
- **Diagnóstico**: ≥1000 tokens
- **Programas**: ≥800 tokens  
- **Presupuesto**: ≥500 tokens
- **Metas**: ≥400 tokens
- **Seguimiento**: ≥300 tokens (opcional)

### Indicadores de Calidad
- `completeness_index`: % secciones obligatorias presentes
- `logical_coherence_hint`: Score de coherencia estructural
- `ocr_ratio`: % páginas procesadas con OCR
- `tables_found`: Número de tablas extraídas

## Tests

```bash
# Tests rápidos
pytest -m "not slow"

# Tests completos
pytest

# Tests específicos  
pytest tests/test_structure_parser.py
pytest tests/test_integration.py -m slow
```

## Configuración GCP

### Variables de Entorno
```bash
export GCP_PROJECT_ID=pdt-evaluation-project
export STORAGE_BUCKET=pdt-documents
export PACKAGES_BUCKET=pdt-packages
export PUBSUB_TOPIC=pdt-events
export GOOGLE_APPLICATION_CREDENTIALS=path/to/service-account.json
```

### Recursos GCP Requeridos
- Cloud Storage: buckets para documentos y paquetes
- Pub/Sub: topic para eventos de procesamiento  
- BigQuery: dataset con tabla pdt_metadata
- Cloud Run: para deployment del servicio

## Rendimiento

- **Procesamiento**: <15 minutos para documentos completos
- **Paralelización**: Hasta 10 páginas simultáneas
- **OCR concurrente**: Máximo 3 procesos
- **Timeout**: 30s por página, 15min total
- **Memoria**: ~2GB para documentos de 100 páginas

## Eventos Pub/Sub

### pdt.uploaded
```json
{
  "event_type": "pdt.uploaded",
  "gcs_uri": "gs://...",
  "file_size": 1024000,
  "upload_timestamp": "2024-01-01T00:00:00Z"
}
```

### pdt.ingested  
```json
{
  "event_type": "pdt.ingested",
  "pdt_id": "pdt_123",
  "package_uri": "gs://...",
  "ready_for_semantic_indexing": true
}
```

## Monitoreo

### Health Check
```bash
curl http://localhost:8080/health
```

### Logs Estructurados
```json
{
  "level": "INFO",
  "timestamp": "2024-01-01T00:00:00Z",
  "pdt_id": "pdt_123",
  "processing_stage": "ocr_pages",
  "pages_processed": 15,
  "processing_time": 120.5
}
```

## Contribuir

1. Fork del repositorio
2. Crear rama feature (`git checkout -b feature/nueva-caracteristica`)
3. Commit cambios (`git commit -am 'Agregar nueva característica'`)
4. Push rama (`git push origin feature/nueva-caracteristica`)  
5. Crear Pull Request

## Licencia

MIT License - ver archivo LICENSE para detalles.
>>>>>>> dc80739 (Technical document ingestion engine for PDT files with structured text extraction and semantic sectioning)
