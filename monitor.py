#!/usr/bin/env python3
"""FARFAN System Monitor - Lightweight monitoring utility."""

import os
import sys
import json
from datetime import datetime
from fix_logger import FixLogger

def check_system():
    """Quick system health check."""
    logger = FixLogger()
    issues = []
    
    # Check required files
    required = ['main.py', 'requirements.txt', 'ingestion_engine']
    for item in required:
        if not os.path.exists(item):
            issues.append(f"Missing: {item}")
    
    # Check Python modules
    modules = ['fastapi', 'pydantic', 'spacy']
    for module in modules:
        try:
            __import__(module)
        except ImportError:
            issues.append(f"Missing module: {module}")
    
    status = "healthy" if not issues else "unhealthy"
    
    report = {
        'timestamp': datetime.now().isoformat(),
        'status': status,
        'issues': issues
    }
    
    if issues:
        logger.log_error(Exception("System issues detected"), 
                        f"Health check failed: {len(issues)} issues")
    
    return report

if __name__ == "__main__":
    report = check_system()
    print(json.dumps(report, indent=2))