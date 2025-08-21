#!/bin/bash
# Automated Git checkpoint creation script for F.A.R.F.A.N system
# This script integrates with build and test processes to create automatic recovery points

set -euo pipefail

# Configuration
CHECKPOINT_PREFIX="checkpoint_"
MAX_CHECKPOINTS=20  # Maximum number of checkpoints to keep
LOG_FILE="./logs/checkpoint.log"

# Ensure logs directory exists
mkdir -p ./logs

# Logging function
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

# Create checkpoint function
create_checkpoint() {
    local operation_type="${1:-manual}"
    local timestamp=$(date +%s)
    local checkpoint_name="${CHECKPOINT_PREFIX}${timestamp}_${operation_type}"
    
    # Check if there are changes to stash
    if ! git diff --quiet; then
        log "Creating checkpoint: $checkpoint_name"
        if git stash save "$checkpoint_name"; then
            log "Checkpoint created successfully: $checkpoint_name"
            cleanup_old_checkpoints
            return 0
        else
            log "ERROR: Failed to create checkpoint: $checkpoint_name"
            return 1
        fi
    else
        log "No changes detected, skipping checkpoint creation"
        return 0
    fi
}

# Cleanup old checkpoints
cleanup_old_checkpoints() {
    local checkpoint_count=$(git stash list | grep -c "$CHECKPOINT_PREFIX" || echo "0")
    
    if [ "$checkpoint_count" -gt "$MAX_CHECKPOINTS" ]; then
        log "Cleaning up old checkpoints (current: $checkpoint_count, max: $MAX_CHECKPOINTS)"
        
        # Get list of checkpoint stashes (oldest first)
        local old_stashes=$(git stash list | grep "$CHECKPOINT_PREFIX" | tail -n +$((MAX_CHECKPOINTS + 1)) | cut -d: -f1)
        
        for stash in $old_stashes; do
            if git stash drop "$stash" 2>/dev/null; then
                log "Dropped old checkpoint: $stash"
            else
                log "WARNING: Failed to drop checkpoint: $stash"
            fi
        done
    fi
}

# List checkpoints
list_checkpoints() {
    echo "Available checkpoints:"
    git stash list | grep "$CHECKPOINT_PREFIX" || echo "No checkpoints found"
}

# Restore checkpoint
restore_checkpoint() {
    local checkpoint_id="$1"
    
    if [ -z "$checkpoint_id" ]; then
        echo "ERROR: Checkpoint ID required"
        echo "Available checkpoints:"
        list_checkpoints
        return 1
    fi
    
    log "Restoring checkpoint: $checkpoint_id"
    if git stash apply "$checkpoint_id"; then
        log "Checkpoint restored successfully: $checkpoint_id"
        return 0
    else
        log "ERROR: Failed to restore checkpoint: $checkpoint_id"
        return 1
    fi
}

# Run build with checkpoint creation
build_with_checkpoint() {
    log "Starting build process..."
    
    # Run the build
    if python -m flake8 --max-line-length=100 ingestion_engine/ main.py && \
       python -m black --check ingestion_engine/ main.py; then
        log "Build/lint successful"
        create_checkpoint "build_success"
        return 0
    else
        log "Build/lint failed"
        return 1
    fi
}

# Run tests with checkpoint creation
test_with_checkpoint() {
    log "Starting test process..."
    
    # Run quick tests
    if python -m pytest -m "not slow" --tb=short; then
        log "Tests successful"
        create_checkpoint "test_success"
        return 0
    else
        log "Tests failed"
        return 1
    fi
}

# Main script logic
case "${1:-help}" in
    "create")
        create_checkpoint "${2:-manual}"
        ;;
    "list")
        list_checkpoints
        ;;
    "restore")
        restore_checkpoint "$2"
        ;;
    "build")
        build_with_checkpoint
        ;;
    "test")
        test_with_checkpoint
        ;;
    "help"|*)
        echo "F.A.R.F.A.N Automated Checkpoint System"
        echo ""
        echo "Usage: $0 <command> [args]"
        echo ""
        echo "Commands:"
        echo "  create [type]     - Create a checkpoint (default: manual)"
        echo "  list              - List all available checkpoints"
        echo "  restore <id>      - Restore from a specific checkpoint"
        echo "  build             - Run build process with checkpoint creation"
        echo "  test              - Run tests with checkpoint creation"
        echo "  help              - Show this help message"
        ;;
esac