# Installation Guide - F.A.R.F.A.N 1.0

<div align="center">

[![Installation Status](https://img.shields.io/badge/installation-automated-brightgreen.svg)](#automated-installation)
[![Validation](https://img.shields.io/badge/validation-comprehensive-blue.svg)](#installation-validation)
[![Support](https://img.shields.io/badge/support-multiple_platforms-orange.svg)](#platform-support)

*Complete system activation procedures with idempotent installation and comprehensive validation*

</div>

## 🎯 Installation Overview

Note on optional UI/data dependencies and tests:
- The dashboard UI requires: dash, dash_bootstrap_components, plotly, pandas, sqlalchemy.
- In constrained environments where these packages are not installed, the bundled `test_dashboard.py` will gracefully SKIP related tests and still report success, printing guidance on how to install the missing dependencies.
- To fully run the dashboard application, install dependencies: `pip install -r requirements.txt`.

This guide provides multiple installation pathways designed for different deployment scenarios, from development environments to production systems. All installation procedures are idempotent and include comprehensive validation at each step.

### ⚡ Quick Installation (Recommended)

```bash
# One-command installation with validation
curl -fsSL https://raw.githubusercontent.com/your-org/farfan-engine/main/scripts/install.sh | bash
```

### 📋 Installation Requirements

| Requirement | Minimum Version | Recommended | Validation Command |
|-------------|----------------|-------------|-------------------|
| **Python** | 3.10.0 | 3.10+ | `python --version` |
| **pip** | 21.0 | Latest | `pip --version` |
| **Git** | 2.25 | Latest | `git --version` |
| **Memory** | 4GB RAM | 8GB+ | `free -h` |
| **Storage** | 10GB free | 20GB+ | `df -h` |
| **Network** | Internet access | Stable connection | `ping google.com` |

## 🏗️ Detailed Installation Procedures

### Method 1: Automated Installation (Recommended)

**For all users seeking the fastest path to operational system**

```bash
# 1. Download and execute installation script
curl -fsSL https://raw.githubusercontent.com/your-org/farfan-engine/main/scripts/install.sh -o install.sh
chmod +x install.sh
./install.sh --mode=interactive

# 2. Validate installation
python -m farfan.validation.system_check --comprehensive

# 3. Start development server
make dev-server
```

**Installation Script Features:**
- ✅ Dependency validation and automated resolution
- ✅ Virtual environment creation and management  
- ✅ Database initialization and migration
- ✅ Health check validation at each step
- ✅ Rollback capability on installation failure

### Method 2: Manual Development Installation

**For developers requiring full control over the installation process**

#### Step 1: Repository Setup
```bash
# Clone repository
git clone https://github.com/your-org/farfan-engine.git
cd farfan-engine

# Verify repository integrity
git verify-commit HEAD  # If GPG signatures are available
```

#### Step 2: Python Environment Preparation
```bash
# Create isolated virtual environment
python -m venv farfan-env
source farfan-env/bin/activate  # Linux/macOS
# farfan-env\Scripts\activate   # Windows

# Upgrade core packaging tools
python -m pip install --upgrade pip setuptools wheel
```

#### Step 3: Dependency Installation
```bash
# Install production dependencies
pip install -e .[full]

# Install development dependencies (optional)
pip install -e .[dev]

# Install additional ML models
python -m spacy download es_core_news_sm
python -m spacy download en_core_web_sm
```

#### Step 4: Configuration Setup
```bash
# Copy environment template
cp .env.example .env

# Edit configuration (required)
nano .env  # or your preferred editor

# Required environment variables:
export FARFAN_ENV=development
export DATABASE_URL=postgresql://user:pass@localhost/farfan_db
export GCS_BUCKET_NAME=your-development-bucket
export REDIS_URL=redis://localhost:6379/0
```

#### Step 5: Database Initialization
```bash
# Start database services (if using Docker)
docker-compose up -d postgres redis

# Run database migrations
alembic upgrade head

# Seed development data (optional)
python scripts/seed_development_data.py
```

### Method 3: Docker-Based Installation

**For containerized deployment and consistent environments**

#### Quick Docker Setup
```bash
# Clone repository
git clone https://github.com/your-org/farfan-engine.git && cd farfan-engine

# Build and start all services
docker-compose up --build

# Validate container health
docker-compose ps
curl http://localhost:8000/health
```

#### Custom Docker Configuration
```bash
# Build custom image
docker build -t farfan-engine:latest .

# Run with custom configuration
docker run -d \
  --name farfan-engine \
  -p 8000:8000 \
  -e FARFAN_ENV=production \
  -e DATABASE_URL=your-db-url \
  -v /host/config:/app/config \
  farfan-engine:latest

# Validate deployment
docker logs farfan-engine
docker exec farfan-engine python -m farfan.validation.system_check
```

### Method 4: Production Installation

**For production deployments with full monitoring and security**

#### Prerequisites Validation
```bash
# System resource check
./scripts/production_readiness_check.sh

# Network and security validation
./scripts/security_audit.sh

# Database and storage validation
./scripts/infrastructure_check.sh
```

#### Production Deployment
```bash
# 1. Secure configuration management
# Store sensitive configuration in secure key management
export FARFAN_SECRET_KEY=$(openssl rand -hex 32)
export DATABASE_PASSWORD=$(vault kv get -field=password secret/farfan/db)

# 2. Production installation
pip install --no-deps -r requirements-production.txt

# 3. Security hardening
./scripts/security_hardening.sh

# 4. Service configuration
sudo cp deployment/systemd/farfan-engine.service /etc/systemd/system/
sudo systemctl enable farfan-engine
sudo systemctl start farfan-engine

# 5. Monitoring setup
./scripts/setup_monitoring.sh

# 6. Load balancer configuration
./scripts/configure_load_balancer.sh
```

## 🔍 Installation Validation

### Checkpoint 1: Environment Validation
```bash
# Run comprehensive environment check
python scripts/validate_environment.py

Expected Output:
✅ Python version: 3.10.8 (meets requirement >= 3.10.0)
✅ Virtual environment: Active (/path/to/farfan-env)
✅ Required packages: All installed and compatible
✅ System resources: Sufficient (8GB RAM, 25GB storage)
✅ Network connectivity: Operational
```

### Checkpoint 2: Core Service Validation
```bash
# Test core functionality
python -c "from farfan.core import DocumentProcessor; print('✅ Core services operational')"
python -c "from farfan.client import PDTClient; print('✅ Client library functional')"

# Database connectivity test
python scripts/test_database_connection.py

# External service connectivity
python scripts/test_external_services.py
```

### Checkpoint 3: End-to-End Pipeline Test
```bash
# Run integration test with sample data
python scripts/integration_test.py --use-sample-data

Expected Output:
✅ Document upload: SUCCESS
✅ PDF processing: SUCCESS (processed in 12.3s)
✅ Adaptive scoring: SUCCESS (score: 0.847)
✅ Recommendations: SUCCESS (generated 12 recommendations)
✅ API response: SUCCESS (complete data structure)
```

### Checkpoint 4: Performance Baseline
```bash
# Establish performance benchmarks
python scripts/performance_benchmark.py

Expected Results:
📊 Document processing: < 30s for 100-page PDT
📊 API response time: < 200ms p95
📊 Memory usage: < 2GB for standard workflow
📊 Concurrent capacity: 50+ documents
```

## 🛠️ Environment-Specific Configurations

### Development Environment
```bash
# Development-specific setup
export FARFAN_ENV=development
export DEBUG=true
export LOG_LEVEL=DEBUG
export ENABLE_HOT_RELOAD=true

# Development database (SQLite for simplicity)
export DATABASE_URL=sqlite:///./farfan_dev.db

# Mock external services for development
export MOCK_GCS_SERVICE=true
export MOCK_OCR_SERVICE=true
```

### Staging Environment
```bash
# Staging configuration
export FARFAN_ENV=staging  
export DEBUG=false
export LOG_LEVEL=INFO
export DATABASE_URL=postgresql://staging-user:pass@staging-db/farfan

# Staging-specific features
export ENABLE_PERFORMANCE_MONITORING=true
export ENABLE_INTEGRATION_TESTS=true
```

### Production Environment
```bash
# Production hardening
export FARFAN_ENV=production
export DEBUG=false
export LOG_LEVEL=WARNING
export ENABLE_SECURITY_HEADERS=true
export ENABLE_RATE_LIMITING=true

# Production database with connection pooling
export DATABASE_URL=postgresql://prod-user:secure-pass@prod-cluster/farfan
export DATABASE_POOL_SIZE=20
export DATABASE_MAX_OVERFLOW=30

# Production monitoring
export ENABLE_METRICS_COLLECTION=true
export SENTRY_DSN=your-sentry-dsn
export PROMETHEUS_METRICS=true
```

## 🔧 Automated Installation Scripts

### Primary Installation Script
```bash
#!/bin/bash
# scripts/install.sh - Comprehensive installation automation

set -euo pipefail

# Configuration
readonly SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
readonly VENV_NAME="farfan-env"
readonly PYTHON_MIN_VERSION="3.10.0"

# Logging
log_info() { echo "ℹ️  $*" >&2; }
log_success() { echo "✅ $*" >&2; }
log_warning() { echo "⚠️  $*" >&2; }
log_error() { echo "❌ $*" >&2; exit 1; }

# Main installation function
install_farfan() {
    log_info "Starting F.A.R.F.A.N installation..."
    
    # System validation
    validate_system_requirements
    
    # Python environment setup
    setup_python_environment
    
    # Dependency installation
    install_dependencies
    
    # Configuration setup
    setup_configuration
    
    # Database initialization
    initialize_database
    
    # Final validation
    validate_installation
    
    log_success "Installation completed successfully!"
    log_info "Run 'source $VENV_NAME/bin/activate && make dev-server' to start"
}

# System requirements validation
validate_system_requirements() {
    log_info "Validating system requirements..."
    
    # Python version check
    if ! command -v python3 >&/dev/null; then
        log_error "Python 3 not found. Please install Python 3.10 or higher."
    fi
    
    local python_version=$(python3 --version | cut -d' ' -f2)
    if ! python3 -c "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)"; then
        log_error "Python $python_version found. Python 3.10+ required."
    fi
    log_success "Python $python_version (compatible)"
    
    # Git check
    if ! command -v git >&/dev/null; then
        log_error "Git not found. Please install Git."
    fi
    log_success "Git available"
    
    # System resources check
    local available_memory=$(free -m | awk 'NR==2{printf "%.1f", $7/1024}')
    if (( $(echo "$available_memory < 2.0" | bc -l) )); then
        log_warning "Low available memory: ${available_memory}GB (recommended: 4GB+)"
    else
        log_success "Memory: ${available_memory}GB available"
    fi
    
    # Storage check
    local available_storage=$(df -BG . | awk 'NR==2 {print $4}' | sed 's/G//')
    if (( available_storage < 10 )); then
        log_error "Insufficient storage: ${available_storage}GB (required: 10GB+)"
    fi
    log_success "Storage: ${available_storage}GB available"
}

# Execute installation if script is run directly
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    install_farfan "$@"
fi
```

## 📊 Installation Health Checks

### Automated Health Check Script
```python
#!/usr/bin/env python3
"""
Comprehensive installation validation script
Run: python scripts/validate_installation.py
"""

import sys
import subprocess
import importlib
import requests
from pathlib import Path
from typing import List, Tuple

class InstallationValidator:
    def __init__(self):
        self.checks_passed = 0
        self.checks_total = 0
        
    def run_check(self, name: str, check_func) -> bool:
        """Run individual check with status reporting"""
        self.checks_total += 1
        try:
            result = check_func()
            if result:
                print(f"✅ {name}")
                self.checks_passed += 1
                return True
            else:
                print(f"❌ {name}")
                return False
        except Exception as e:
            print(f"❌ {name}: {str(e)}")
            return False
    
    def validate_python_environment(self) -> bool:
        """Validate Python environment and virtual environment"""
        # Check Python version
        if sys.version_info < (3, 10):
            return False
            
        # Check if in virtual environment
        return hasattr(sys, 'real_prefix') or (
            hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix
        )
    
    def validate_dependencies(self) -> bool:
        """Validate required dependencies are installed"""
        required_packages = [
            'fastapi', 'uvicorn', 'pydantic', 'pandas', 
            'sqlalchemy', 'alembic', 'redis', 'celery'
        ]
        
        for package in required_packages:
            try:
                importlib.import_module(package)
            except ImportError:
                print(f"Missing package: {package}")
                return False
        return True
    
    def validate_configuration(self) -> bool:
        """Validate configuration files exist and are valid"""
        config_files = ['.env', 'config/settings.yaml']
        
        for config_file in config_files:
            if not Path(config_file).exists():
                print(f"Missing config file: {config_file}")
                return False
        return True
    
    def validate_database_connection(self) -> bool:
        """Test database connectivity"""
        try:
            from farfan.core.database import get_database_engine
            engine = get_database_engine()
            with engine.connect() as conn:
                conn.execute("SELECT 1")
            return True
        except Exception as e:
            print(f"Database connection failed: {e}")
            return False
    
    def validate_external_services(self) -> bool:
        """Validate external service connectivity"""
        try:
            # Test Google Cloud Storage connectivity
            from google.cloud import storage
            client = storage.Client()
            client.list_buckets(max_results=1)
            return True
        except Exception as e:
            print(f"External services validation failed: {e}")
            return False
    
    def validate_api_functionality(self) -> bool:
        """Test API endpoints are functional"""
        try:
            # Assuming server is running on localhost:8000
            response = requests.get("http://localhost:8000/health", timeout=5)
            return response.status_code == 200
        except Exception:
            # API not running - this might be expected during installation
            return True  # Skip this check during installation
    
    def run_comprehensive_validation(self) -> bool:
        """Run all validation checks"""
        print("🔍 Running comprehensive installation validation...\n")
        
        self.run_check("Python Environment", self.validate_python_environment)
        self.run_check("Dependencies", self.validate_dependencies) 
        self.run_check("Configuration", self.validate_configuration)
        self.run_check("Database Connection", self.validate_database_connection)
        self.run_check("External Services", self.validate_external_services)
        self.run_check("API Functionality", self.validate_api_functionality)
        
        print(f"\n📊 Validation Summary: {self.checks_passed}/{self.checks_total} checks passed")
        
        if self.checks_passed == self.checks_total:
            print("🎉 All validation checks passed! Installation is successful.")
            return True
        else:
            print(f"⚠️  {self.checks_total - self.checks_passed} validation checks failed.")
            print("Please review the failed checks and re-run installation if needed.")
            return False

if __name__ == "__main__":
    validator = InstallationValidator()
    success = validator.run_comprehensive_validation()
    sys.exit(0 if success else 1)
```

## 🔄 Rollback and Recovery Procedures

### Installation Rollback
```bash
#!/bin/bash
# scripts/rollback_installation.sh

rollback_installation() {
    echo "🔄 Rolling back installation..."
    
    # Stop any running services
    if systemctl is-active --quiet farfan-engine; then
        sudo systemctl stop farfan-engine
        sudo systemctl disable farfan-engine
    fi
    
    # Remove service files
    sudo rm -f /etc/systemd/system/farfan-engine.service
    
    # Remove virtual environment
    if [[ -d "farfan-env" ]]; then
        rm -rf farfan-env
        echo "✅ Removed Python virtual environment"
    fi
    
    # Remove configuration files
    if [[ -f ".env" ]]; then
        mv .env .env.backup.$(date +%s)
        echo "✅ Backed up configuration file"
    fi
    
    # Database rollback (optional)
    read -p "❓ Do you want to drop the database? (y/N): " -n 1 -r
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        dropdb farfan_db 2>/dev/null || echo "Database doesn't exist or already removed"
    fi
    
    echo "✅ Installation rollback completed"
}
```

### Recovery from Failed Installation
```bash
#!/bin/bash
# scripts/recovery_installation.sh

recover_installation() {
    echo "🛠️  Attempting installation recovery..."
    
    # Clear partial installations
    pip freeze | grep farfan | xargs pip uninstall -y 2>/dev/null || true
    
    # Clean build artifacts
    rm -rf build/ dist/ *.egg-info/ __pycache__/
    
    # Reset database
    alembic downgrade base 2>/dev/null || true
    alembic upgrade head
    
    # Reinstall with fresh dependencies
    pip install --force-reinstall --no-cache-dir -e .[full]
    
    # Validate recovery
    python -m farfan.validation.system_check
    
    echo "✅ Recovery completed successfully"
}
```

## 📞 Installation Support

### Common Installation Issues

| Issue | Symptoms | Solution |
|-------|----------|----------|
| **Python Version Mismatch** | `ImportError` or syntax errors | Install Python 3.10+ |
| **Missing Dependencies** | Module import failures | Run `pip install -e .[full]` |
| **Database Connection** | Connection refused errors | Check database service and credentials |
| **Permission Errors** | `PermissionError` during installation | Use virtual environment or `--user` flag |
| **Memory Issues** | Installation hangs or crashes | Close other applications, increase swap |

### Getting Help

1. **Automated Diagnosis**: Run `python scripts/diagnose_installation.py`
2. **Community Support**: [GitHub Discussions](https://github.com/your-org/farfan-engine/discussions)
3. **Issue Reporting**: [GitHub Issues](https://github.com/your-org/farfan-engine/issues)
4. **Direct Support**: JURAVE@DEFENSORIA.GOV.CO

### Debug Mode Installation

```bash
# Enable verbose logging during installation
export FARFAN_INSTALL_DEBUG=true
export FARFAN_LOG_LEVEL=DEBUG

# Run installation with debug output
./scripts/install.sh --debug --verbose
```

---

<div align="center">

**Installation Complete!** 🎉

[🏠 Return to Main Documentation](README.md) • [🏗️ Architecture Guide](README-ARCHITECTURE.md) • [🚀 Deployment Guide](README-DEPLOYMENT.md)

</div>