# PDT Client Library - Installation Guide

Complete installation instructions for the PDT Ingestion Engine Python Client Library.

## Table of Contents

1. [System Requirements](#system-requirements)
2. [Installation Methods](#installation-methods)
3. [Configuration](#configuration)
4. [Verification](#verification)
5. [Troubleshooting](#troubleshooting)
6. [Development Setup](#development-setup)

## System Requirements

### Minimum Requirements

- **Python**: 3.8 or higher
- **Operating System**: Windows 10+, macOS 10.15+, Linux (Ubuntu 18.04+, CentOS 7+)
- **Memory**: 512 MB RAM minimum
- **Network**: Internet connection for API access

### Recommended Requirements

- **Python**: 3.10 or higher
- **Memory**: 2 GB RAM or more
- **Storage**: 100 MB free space

### Dependencies

Core dependencies (automatically installed):
- `pydantic >= 2.5.0`
- `httpx >= 0.25.0` 
- `typing-extensions >= 4.8.0`

Optional dependencies:
- `google-auth >= 2.23.0` (for Google Cloud authentication)
- `requests >= 2.31.0` (alternative HTTP client)

## Installation Methods

### Method 1: Install from PyPI (Recommended)

#### Basic Installation

Install the client library with basic functionality:

```bash
pip install pdt-ingestion-engine[client]
```

#### Full Installation

Install with all optional features:

```bash
pip install pdt-ingestion-engine[full]
```

#### Development Installation

Install with development tools:

```bash
pip install pdt-ingestion-engine[client,dev]
```

### Method 2: Install from Source

#### Clone and Install

```bash
# Clone the repository
git clone https://github.com/your-org/pdt-ingestion-engine.git
cd pdt-ingestion-engine

# Install in development mode
pip install -e .[client]

# Or install with all features
pip install -e .[full]
```

#### Download and Install

```bash
# Download the source archive
curl -L https://github.com/your-org/pdt-ingestion-engine/archive/main.zip -o pdt-engine.zip
unzip pdt-engine.zip
cd pdt-ingestion-engine-main

# Install
pip install .[client]
```

### Method 3: Using pipenv

```bash
# Create new project with pipenv
pipenv install pdt-ingestion-engine[client]

# Activate virtual environment
pipenv shell
```

### Method 4: Using conda

```bash
# Install pip in conda environment first
conda install pip

# Then install the package
pip install pdt-ingestion-engine[client]
```

## Installation Options

### Available Extra Dependencies

| Extra | Description | Install Command |
|-------|-------------|----------------|
| `client` | Basic client functionality | `pip install pdt-ingestion-engine[client]` |
| `dev` | Development tools (pytest, black, flake8) | `pip install pdt-ingestion-engine[dev]` |
| `full` | All features and tools | `pip install pdt-ingestion-engine[full]` |

### Specific Feature Installation

For Google Cloud authentication:
```bash
pip install pdt-ingestion-engine[client] google-auth
```

For alternative HTTP client:
```bash
pip install pdt-ingestion-engine[client] requests
```

## Configuration

### 1. Environment Setup

Create a configuration directory:

```bash
mkdir -p ~/.pdt_client
```

### 2. API Configuration

Create a configuration file `~/.pdt_client/config.json`:

```json
{
    "base_url": "https://your-api-domain.com",
    "auth": {
        "auth_type": "token",
        "token": "your-api-token-here"
    },
    "timeout": 300.0,
    "max_retries": 3,
    "retry_delay": 2.0,
    "debug": false
}
```

### 3. Authentication Setup

#### Token Authentication

1. Obtain API token from your PDT service administrator
2. Set environment variable:
   ```bash
   export PDT_API_TOKEN="your-token-here"
   ```
3. Or include in configuration file (see above)

#### Google Cloud Authentication

1. Install Google Cloud SDK:
   ```bash
   # On macOS
   brew install google-cloud-sdk
   
   # On Ubuntu/Debian
   curl https://sdk.cloud.google.com | bash
   exec -l $SHELL
   ```

2. Authenticate:
   ```bash
   gcloud auth application-default login
   ```

3. Or use service account:
   ```bash
   export GOOGLE_APPLICATION_CREDENTIALS="/path/to/service-account.json"
   ```

### 4. Environment Variables

Supported environment variables:

| Variable | Description | Example |
|----------|-------------|---------|
| `PDT_API_BASE_URL` | API base URL | `https://api.example.com` |
| `PDT_API_TOKEN` | Authentication token | `eyJ0eXAi...` |
| `PDT_CLIENT_TIMEOUT` | Request timeout (seconds) | `300` |
| `PDT_CLIENT_DEBUG` | Enable debug logging | `true` |
| `GOOGLE_APPLICATION_CREDENTIALS` | GCP service account file | `/path/to/creds.json` |

## Verification

### 1. Basic Import Test

```python
# test_installation.py
try:
    from pdt_client import PDTClient, AuthConfig
    from schemas.api_models import PDTProcessingRequest
    print("✅ PDT Client Library installed successfully!")
    
    # Check version
    import pdt_client
    print(f"Version: {pdt_client.__version__}")
    
except ImportError as e:
    print(f"❌ Installation failed: {e}")
```

Run the test:
```bash
python test_installation.py
```

### 2. API Connection Test

```python
# test_connection.py
from pdt_client import PDTClient, AuthConfig

# Replace with your actual API details
auth_config = AuthConfig(
    auth_type="token",
    token="your-token-here"
)

client = PDTClient(
    base_url="https://your-api-domain.com",
    auth=auth_config,
    timeout=30.0
)

try:
    # Test health endpoint
    health = client.get_health_check()
    print(f"✅ API connection successful!")
    print(f"API Status: {health.get('status', 'Unknown')}")
    
except Exception as e:
    print(f"❌ API connection failed: {e}")
    
finally:
    client.close()
```

Run the connection test:
```bash
python test_connection.py
```

### 3. Full Feature Test

```python
# test_features.py
import asyncio
from pdt_client import PDTClient, AuthConfig
from schemas.api_models import PDTProcessingRequest, OCRConfiguration

async def test_async_features():
    auth_config = AuthConfig(
        auth_type="token",
        token="your-token-here"
    )
    
    async with PDTClient(
        base_url="https://your-api-domain.com",
        auth=auth_config
    ) as client:
        
        # Test system status
        try:
            status = client.get_system_status()
            print(f"✅ System status check successful!")
            print(f"Queue length: {status.processing_queue_length}")
            print(f"Available workers: {status.available_workers}")
        except Exception as e:
            print(f"⚠️  System status check failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_async_features())
```

Run the feature test:
```bash
python test_features.py
```

## Troubleshooting

### Common Issues

#### 1. Import Errors

**Problem**: `ImportError: No module named 'pdt_client'`

**Solutions**:
- Verify installation: `pip list | grep pdt-ingestion-engine`
- Check Python path: `python -c "import sys; print(sys.path)"`
- Reinstall: `pip uninstall pdt-ingestion-engine && pip install pdt-ingestion-engine[client]`

#### 2. Authentication Errors

**Problem**: `PDTAuthenticationError: Authentication failed`

**Solutions**:
- Verify token is correct and not expired
- Check API base URL is correct
- Ensure token has required permissions
- For Google Cloud: run `gcloud auth application-default login`

#### 3. Network/Connection Issues

**Problem**: `PDTNetworkError: Connection failed`

**Solutions**:
- Check internet connection
- Verify API URL is accessible: `curl https://your-api-domain.com/health`
- Check firewall/proxy settings
- Try increasing timeout: `PDTClient(timeout=600.0)`

#### 4. SSL Certificate Issues

**Problem**: `SSL: CERTIFICATE_VERIFY_FAILED`

**Solutions**:
```bash
# Update certificates
pip install --upgrade certifi

# Or temporarily disable SSL verification (not recommended for production)
export PYTHONHTTPSVERIFY=0
```

#### 5. Version Conflicts

**Problem**: `VersionConflict: pydantic 1.10.0 is installed but pydantic>=2.5.0 is required`

**Solutions**:
```bash
# Update dependencies
pip install --upgrade pydantic

# Or force reinstall
pip install --force-reinstall pdt-ingestion-engine[client]
```

### Debug Mode

Enable debug logging for troubleshooting:

```python
import logging
logging.basicConfig(level=logging.DEBUG)

from pdt_client import PDTClient

client = PDTClient(
    base_url="https://your-api-domain.com",
    debug=True  # Enable client debug mode
)
```

### Getting Help

If you encounter issues not covered here:

1. Check the [GitHub Issues](https://github.com/your-org/pdt-ingestion-engine/issues)
2. Enable debug logging and include logs in issue reports
3. Provide system information:
   ```bash
   python --version
   pip list | grep pdt
   uname -a  # Linux/macOS
   ```

## Development Setup

### For Contributors

1. **Fork and Clone**:
   ```bash
   git clone https://github.com/your-username/pdt-ingestion-engine.git
   cd pdt-ingestion-engine
   ```

2. **Create Virtual Environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/macOS
   # or
   venv\Scripts\activate  # Windows
   ```

3. **Install in Development Mode**:
   ```bash
   pip install -e .[full]
   ```

4. **Install Pre-commit Hooks**:
   ```bash
   pip install pre-commit
   pre-commit install
   ```

5. **Run Tests**:
   ```bash
   pytest tests/
   ```

6. **Code Quality Checks**:
   ```bash
   black pdt_client/ examples/
   flake8 pdt_client/ examples/
   mypy pdt_client/
   ```

### Testing Different Python Versions

Using `tox`:
```bash
pip install tox
tox
```

Using `pyenv`:
```bash
pyenv install 3.8.18 3.9.18 3.10.13 3.11.6
pyenv local 3.8.18 3.9.18 3.10.13 3.11.6
tox
```

## Docker Setup

For containerized development:

```dockerfile
# Dockerfile
FROM python:3.10-slim

WORKDIR /app

# Install client library
COPY requirements.txt .
RUN pip install -r requirements.txt

# Copy application code
COPY . .

# Install PDT client
RUN pip install .[client]

CMD ["python", "your_app.py"]
```

Build and run:
```bash
docker build -t pdt-client-app .
docker run -e PDT_API_TOKEN=your-token pdt-client-app
```

## Next Steps

After successful installation:

1. Review the [Client Library Guide](client_library_guide.md)
2. Explore the examples in `examples/`
3. Check the [API Reference](api_reference.md)
4. Join the [Developer Community](https://example.com/community)

For production deployments, see the [Production Deployment Guide](production_guide.md).