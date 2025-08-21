# F.A.R.F.A.N Recovery and Rollback System

This document describes the automated rollback and recovery strategy implemented for the F.A.R.F.A.N system.

## Overview

The recovery system consists of three main components:

1. **Automated Git Checkpoint Creation** - Creates recovery points after successful operations
2. **@optional Decorator** - Provides graceful error handling for non-critical functions
3. **Minimal Fallback System** - Ensures basic functionality even when full features are unavailable

## Components

### 1. Git Checkpoint Manager

**Location**: `farfan/utils/recovery.py`

Automatically creates Git stashes as recovery checkpoints using the format:
```bash
git stash save "checkpoint_$(date +%s)_<operation_type>"
```

**Key Features**:
- Automatic checkpoint creation after successful compilation/test runs
- Cleanup of old checkpoints (maintains max 20 checkpoints)
- Easy restoration from any checkpoint
- Integration with build and test processes

**Usage**:
```python
from farfan.utils.recovery import create_checkpoint, list_checkpoints, restore_checkpoint

# Create a checkpoint
create_checkpoint("deployment")

# List available checkpoints
checkpoints = list_checkpoints()

# Restore from a checkpoint
restore_checkpoint("stash@{0}")
```

### 2. @optional Decorator

**Location**: `farfan/utils/recovery.py`

Provides graceful error handling for non-critical functions:

```python
from farfan.utils.recovery import optional

@optional(log_errors=True, default_return=None, critical=False)
def non_critical_function():
    # This function can fail without crashing the system
    return risky_operation()

# For critical functions that should still log but re-raise
@optional(log_errors=True, critical=True)
def critical_function():
    return important_operation()
```

**Parameters**:
- `log_errors`: Whether to log exceptions (default: True)
- `default_return`: Value to return on failure (default: None)
- `critical`: If True, re-raises exceptions after logging (default: False)

### 3. Minimal Fallback System

**Location**: `main_minimal.py`

A stripped-down version of the system that operates without external dependencies:

**Features**:
- Basic text file processing
- Local storage (no cloud dependencies)
- Minimal web interface using standard library only
- Essential validation and metadata extraction
- Graceful degradation notifications

**Usage**:
```bash
# Process a single file
python main_minimal.py document.txt

# Start minimal web server
python main_minimal.py --server
```

## Automated Checkpoint Script

**Location**: `scripts/automated_checkpoints.sh`

Shell script that integrates with build and test processes:

```bash
# Create checkpoint manually
./scripts/automated_checkpoints.sh create deployment

# Run build with automatic checkpoint on success
./scripts/automated_checkpoints.sh build

# Run tests with automatic checkpoint on success
./scripts/automated_checkpoints.sh test

# List all checkpoints
./scripts/automated_checkpoints.sh list

# Restore from checkpoint
./scripts/automated_checkpoints.sh restore stash@{0}

# Emergency recovery procedures
./scripts/automated_checkpoints.sh emergency
```

## Integration with Main System

The recovery system is integrated into the main application:

### 1. Main Application (main.py)

Key functions decorated with `@optional`:
- `_process_single_page()` - PDF page processing
- `_extract_tables()` - Table extraction
- `_check_existing_package()` - Package verification
- `_generate_pdt_id()` - ID generation

Checkpoint creation points:
- After successful PDT processing
- After successful API calls
- After successful compilation/tests

### 2. API Endpoints

Critical endpoints use `@optional(critical=True)` to ensure proper error handling while maintaining system stability.

## Recovery Scenarios

### Scenario 1: Processing Failure
1. Non-critical components fail gracefully using `@optional`
2. System continues operation with reduced functionality
3. Errors are logged for later analysis
4. System can fallback to minimal mode if needed

### Scenario 2: System Crash
1. Use `./scripts/automated_checkpoints.sh emergency` to assess situation
2. Restore from latest successful checkpoint:
   ```bash
   ./scripts/automated_checkpoints.sh restore stash@{0}
   ```
3. If main system fails, switch to minimal mode:
   ```bash
   python main_minimal.py --server
   ```

### Scenario 3: Dependency Issues
1. System automatically detects missing dependencies
2. Falls back to minimal implementation where possible
3. Gracefully degrades functionality rather than crashing
4. Provides clear notifications about degraded mode

## Configuration

### Checkpoint Management
- Maximum checkpoints kept: 20 (configurable in script)
- Checkpoint naming: `checkpoint_<timestamp>_<operation_type>`
- Cleanup occurs automatically after each checkpoint creation

### Optional Decorator Behavior
- Non-critical failures are logged but don't stop execution
- Critical functions can still raise exceptions after logging
- Default return values prevent None-type errors

### Minimal Mode
- Output directory: `./minimal_output`
- Log file: Standard logging to console
- Web server port: 8080 (configurable)

## Monitoring and Alerts

The recovery system includes:
- Structured logging for all recovery events
- Health check endpoints that report degraded mode
- Metrics collection for recovery events
- Integration with existing monitoring systems

## Best Practices

1. **Use @optional for non-critical functions**: Functions that enhance but aren't essential for core functionality
2. **Create checkpoints at stable points**: After successful builds, tests, or major processing steps
3. **Test degraded mode regularly**: Ensure minimal fallback works correctly
4. **Monitor recovery events**: Set up alerts for excessive @optional failures
5. **Document recovery procedures**: Keep emergency runbooks up to date

## Testing

Run the recovery system tests:
```bash
python -m pytest tests/test_recovery_system.py -v
```

The test suite covers:
- @optional decorator behavior
- Git checkpoint operations
- Recovery manager functionality
- Integration scenarios

## Troubleshooting

### Common Issues

1. **Git operations fail**: Ensure Git is installed and repository is initialized
2. **Checkpoint creation fails**: Check disk space and Git permissions
3. **Minimal mode doesn't start**: Verify Python standard library availability
4. **Optional decorator not working**: Check import statements and decorator syntax

### Emergency Procedures

1. **Complete system failure**:
   ```bash
   # Switch to minimal mode immediately
   python main_minimal.py --server
   ```

2. **Corrupted state**:
   ```bash
   # Restore from emergency checkpoint
   ./scripts/automated_checkpoints.sh emergency
   ./scripts/automated_checkpoints.sh restore stash@{0}
   ```

3. **Missing dependencies**:
   ```bash
   # Use minimal mode with no external dependencies
   python main_minimal.py
   ```

## Future Enhancements

- Automated backup to remote repositories
- Integration with container orchestration for service restarts
- Advanced health checking and automatic recovery triggers
- Database transaction rollback integration
- Cloud storage backup for checkpoint data