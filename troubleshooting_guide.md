# FARFAN Project Troubleshooting Guide

## 🔧 Common Issues and Solutions

This guide provides comprehensive troubleshooting information for the FARFAN (Framework for Analysis and Revision of Formal Administrative Narratives) project.

### Installation Issues

#### Python Dependencies
**Issue**: `pip install -r requirements.txt` fails
**Solutions**:
```bash
# Update pip first
python -m pip install --upgrade pip

# Install with verbose output
pip install -r requirements.txt -v

# Install with no cache
pip install -r requirements.txt --no-cache-dir
```

#### spaCy Model Download
**Issue**: `python -m spacy download es_core_news_sm` fails
**Solutions**:
```bash
# Direct download
pip install https://github.com/explosion/spacy-models/releases/download/es_core_news_sm-3.4.0/es_core_news_sm-3.4.0.tar.gz

# Alternative model
python -m spacy download es_core_news_md
```

### Runtime Issues

#### Import Errors
**Issue**: `ModuleNotFoundError` when importing project modules
**Solutions**:
1. Verify PYTHONPATH includes project root
2. Check for circular imports: `python detect_circular_imports.py`
3. Validate module structure: `python -m py_compile MODULE_NAME.py`

#### Memory Issues
**Issue**: Out of memory during document processing
**Solutions**:
1. Process documents in smaller batches
2. Increase available memory
3. Use streaming processing for large files

#### API Connection Issues
**Issue**: Cannot connect to PDT API
**Solutions**:
1. Check network connectivity
2. Verify API endpoint URL
3. Validate authentication tokens
4. Check firewall settings

### Configuration Issues

#### Environment Variables
**Issue**: Missing or incorrect environment variables
**Solutions**:
```bash
# Set required variables
export PDT_API_BASE_URL="https://your-api-domain.com"
export PDT_API_TOKEN="your-jwt-token"
export GOOGLE_APPLICATION_CREDENTIALS="/path/to/service-account.json"
```

#### Google Cloud Authentication
**Issue**: GCP authentication failures
**Solutions**:
1. Verify service account JSON file exists
2. Check service account permissions
3. Authenticate using gcloud CLI: `gcloud auth application-default login`

### Performance Issues

#### Slow Document Processing
**Issue**: Documents taking too long to process
**Solutions**:
1. Enable parallel processing
2. Optimize OCR settings
3. Use document preprocessing
4. Check system resources

#### High Memory Usage
**Issue**: Application consuming excessive memory
**Solutions**:
1. Implement document chunking
2. Use streaming parsers
3. Clear caches regularly
4. Monitor memory usage: `python -m memory_profiler script.py`

### Testing Issues

#### Test Failures
**Issue**: Tests failing unexpectedly
**Solutions**:
```bash
# Run tests with verbose output
pytest -v

# Run specific test categories
pytest -m "not slow"

# Run with coverage
pytest --cov=ingestion_engine --cov-report=html
```

#### Mock Data Issues
**Issue**: Test data not available or corrupted
**Solutions**:
1. Regenerate test data: `python generate_test_data.py`
2. Verify test file paths
3. Check file permissions

### Docker Issues

#### Container Build Failures
**Issue**: Docker build failing
**Solutions**:
```bash
# Build with no cache
docker build --no-cache -t farfan .

# Check Dockerfile syntax
docker build --dry-run -t farfan .

# Build with verbose output
docker build -t farfan . --progress=plain
```

#### Container Runtime Issues
**Issue**: Container crashing or not starting
**Solutions**:
1. Check container logs: `docker logs container_name`
2. Verify environment variables
3. Check port mappings
4. Validate volume mounts

### Database Issues

#### Connection Failures
**Issue**: Cannot connect to database
**Solutions**:
1. Verify database service is running
2. Check connection parameters
3. Validate network connectivity
4. Test database credentials

#### Data Corruption
**Issue**: Database data appears corrupted
**Solutions**:
1. Run database integrity checks
2. Restore from backup
3. Rebuild indexes
4. Check disk space

### Logging and Monitoring

#### Log Analysis
**Issue**: Understanding log messages
**Solutions**:
1. Check `fixes.log` for recent changes
2. Enable debug logging: `export PDT_CLIENT_DEBUG=true`
3. Use log aggregation tools
4. Monitor system metrics

#### Error Tracking
**Issue**: Tracking down root causes
**Solutions**:
1. Enable stack traces
2. Use profiling tools
3. Monitor resource usage
4. Check external dependencies

## 🚨 Emergency Recovery Procedures

### Quick Recovery
```bash
# Run the recovery script
./recovery.sh
```

### Manual Recovery Steps
1. **Stop all services**: `docker-compose down`
2. **Clear caches**: `rm -rf __pycache__/ .pytest_cache/`
3. **Reinstall dependencies**: `pip install -r requirements.txt --force-reinstall`
4. **Rebuild containers**: `docker-compose build --no-cache`
5. **Restart services**: `docker-compose up -d`

### Data Recovery
1. **Check backups**: Verify latest backup integrity
2. **Restore data**: Use backup restoration procedures
3. **Validate integrity**: Run data validation scripts
4. **Test functionality**: Execute comprehensive test suite

## 📊 System Monitoring

### Health Checks
```python
from pdt_client import PDTClient

def system_health_check():
    client = PDTClient(base_url="your-api-url", auth=auth_config)
    
    try:
        health = client.get_health_check()
        status = client.get_system_status()
        
        return {
            'api_status': health['status'],
            'queue_length': status.processing_queue_length,
            'workers': status.available_workers,
            'avg_time': status.average_processing_time_seconds
        }
    except Exception as e:
        return {'error': str(e)}
```

### Performance Metrics
- **Response time**: Monitor API response times
- **Throughput**: Track documents processed per hour
- **Error rate**: Monitor failure percentages
- **Resource usage**: CPU, memory, disk utilization

## 🔍 Diagnostic Commands

### System Information
```bash
# Python environment
python --version
pip list | grep -E "(pydantic|fastapi|spacy)"

# System resources
free -h
df -h
ps aux | grep python

# Network connectivity
curl -I https://your-api-domain.com/health
nslookup your-api-domain.com
```

### Application Diagnostics
```bash
# Check syntax
python -m py_compile main.py

# Validate imports
python -c "import ingestion_engine; print('OK')"

# Check configuration
python -c "from config import settings; print(settings)"

# Test database connection
python -c "from document_store import test_connection; test_connection()"
```

## 🆘 Getting Help

### Internal Resources
1. Check `fixes.log` for recent changes
2. Review `REORGANIZATION_SUMMARY.md`
3. Consult API documentation in `docs/`
4. Check integration reports

### External Support
1. **GitHub Issues**: Report bugs and feature requests
2. **Documentation**: Comprehensive guides in `docs/`
3. **Community**: Join discussions and get help
4. **Professional Support**: Contact development team

### Escalation Process
1. **Level 1**: Check this guide and logs
2. **Level 2**: Review system documentation
3. **Level 3**: Contact technical team
4. **Level 4**: Emergency support procedures

---

*This troubleshooting guide is maintained as part of the FARFAN project documentation system. Updates are logged in `fixes.log`.*