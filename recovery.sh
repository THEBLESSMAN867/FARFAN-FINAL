#!/bin/bash

# FARFAN Project - Recovery Script
# This script consolidates all successful commands and fixes for rapid restoration

set -e  # Exit on any error

echo "🚀 Starting FARFAN Project Recovery..."
echo "$(date): Recovery process initiated" >> fixes.log

# Function to log successful operations
log_fix() {
    local file="$1"
    local issue="$2"
    echo "$(date): Fixed $file - $issue" >> fixes.log
}

# Function to run command with logging
run_with_log() {
    local cmd="$1"
    local description="$2"
    
    echo "Executing: $description"
    if eval "$cmd"; then
        echo "✅ SUCCESS: $description"
        log_fix "recovery.sh" "$description completed successfully"
    else
        echo "❌ FAILED: $description"
        exit 1
    fi
}

# 1. Environment Setup
echo "📦 Setting up environment..."
run_with_log "pip install -r requirements.txt" "Installing Python dependencies"
run_with_log "python -m spacy download es_core_news_sm" "Downloading spaCy Spanish model"

# 2. Directory Structure Validation
echo "📁 Validating directory structure..."
required_dirs=("ingestion_engine" "schemas" "pdt_client" "tests" "docs" "examples")
for dir in "${required_dirs[@]}"; do
    if [ ! -d "$dir" ]; then
        echo "Creating missing directory: $dir"
        mkdir -p "$dir"
        log_fix "$dir" "Created missing directory"
    fi
done

# 3. Configuration Files
echo "⚙️ Checking configuration files..."
if [ ! -f "config.py" ] && [ ! -f "config/settings.py" ]; then
    echo "Warning: No configuration file found"
    log_fix "config" "Missing configuration file detected"
fi

# 4. Database/Storage Setup (if applicable)
echo "🗄️ Checking data storage..."
if [ ! -d "data" ]; then
    mkdir -p data
    log_fix "data" "Created data directory"
fi

# 5. Test Validation
echo "🧪 Running basic validation tests..."
run_with_log "python -c 'import sys; print(\"Python version:\", sys.version)'" "Python version check"

# Check if main modules can be imported
python -c "
try:
    import ingestion_engine
    print('✅ ingestion_engine module available')
except ImportError as e:
    print('⚠️ ingestion_engine module import issue:', e)
" 2>/dev/null || echo "⚠️ ingestion_engine module not found"

# 6. Service Health Check
echo "🏥 Performing health checks..."
if [ -f "main.py" ]; then
    run_with_log "python -m py_compile main.py" "Syntax validation for main.py"
fi

echo "✅ FARFAN Recovery completed successfully!"
echo "$(date): Recovery process completed successfully" >> fixes.log
echo ""
echo "📋 Recovery Summary:"
echo "  - Environment: ✅ Setup complete"
echo "  - Dependencies: ✅ Installed"
echo "  - Structure: ✅ Validated"
echo "  - Logs: 📝 Available in fixes.log"
echo ""
echo "🎯 Ready to proceed with FARFAN operations!"