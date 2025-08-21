#!/usr/bin/env python3
"""
Script to update import statements in the reorganized F.A.R.F.A.N project
"""

import os
import re
from pathlib import Path
from typing import Dict, List, Tuple


# Mapping of old import patterns to new ones
IMPORT_MAPPINGS = {
    # Core modules
    r'from farfan.core.auth import': 'from farfan.core.auth import',
    r'from farfan.core.causal_detection import': 'from farfan.core.causal_detection import',  
    r'from farfan.core.ingestion_engine import': 'from farfan.core.ingestion_engine import',
    r'from farfan.core.nlp_engine import': 'from farfan.core.nlp_engine import',
    r'from farfan.core.retrieval_engine import': 'from farfan.core.retrieval_engine import',
    r'from farfan.core.semantic_reranking import': 'from farfan.core.semantic_reranking import',
    
    # Standalone imports that should now be in core
    r'from farfan.core.mapping import': 'from farfan.core.mapping import',
    r'from farfan.core.validation import': 'from farfan.core.validation import',
    r'from farfan.core.catalog import': 'from farfan.core.catalog import',
    r'from farfan.core.predictive_system import': 'from farfan.core.predictive_system import',
    
    # Microservices framework
    r'from farfan.microservices.framework import': 'from farfan.microservices.framework import',
    r'from farfan.microservices.orchestration import': 'from farfan.microservices.orchestration import',
    r'from farfan.microservices.monitoring import': 'from farfan.microservices.monitoring import', 
    r'from farfan.microservices.tracing import': 'from farfan.microservices.tracing import',
    
    # Adapters
    r'from farfan.adapters.dashboard import': 'from farfan.adapters.dashboard import',
    r'from farfan.adapters.processing import': 'from farfan.adapters.processing import',
    
    # Schemas
    r'from farfan.schemas import': 'from farfan.schemas import',
    r'from schemas\.': 'from farfan.schemas.',
    
    # Config
    r'from config_consolidated import': 'from config_consolidated import',
    r'from config\.': 'from config_consolidated.',
    
    # Direct imports without from
    r'^import auth$': 'import farfan.core.auth as auth',
    r'^import causal_detection$': 'import farfan.core.causal_detection as causal_detection',
    r'^import ingestion_engine$': 'import farfan.core.ingestion_engine as ingestion_engine',
    r'^import nlp_engine$': 'import farfan.core.nlp_engine as nlp_engine',
    r'^import retrieval_engine$': 'import farfan.core.retrieval_engine as retrieval_engine',
    r'^import semantic_reranking$': 'import farfan.core.semantic_reranking as semantic_reranking',
    r'^import mapping$': 'import farfan.core.mapping as mapping',
    r'^import validation$': 'import farfan.core.validation as validation',
    r'^import catalog$': 'import farfan.core.catalog as catalog',
    r'^import predictive_system$': 'import farfan.core.predictive_system as predictive_system',
}


def update_imports_in_file(file_path: Path) -> int:
    """Update imports in a single Python file"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        original_content = content
        updates_made = 0
        
        # Apply each mapping
        for old_pattern, new_import in IMPORT_MAPPINGS.items():
            pattern = re.compile(old_pattern, re.MULTILINE)
            new_content = pattern.sub(new_import, content)
            if new_content != content:
                updates_made += len(pattern.findall(content))
                content = new_content
        
        # Write back if changes were made
        if content != original_content:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            print(f"Updated {updates_made} imports in {file_path}")
        
        return updates_made
        
    except Exception as e:
        print(f"Error updating {file_path}: {e}")
        return 0


def find_python_files(directory: Path) -> List[Path]:
    """Find all Python files in directory"""
    python_files = []
    for root, dirs, files in os.walk(directory):
        # Skip certain directories
        dirs[:] = [d for d in dirs if d not in {
            '.git', '__pycache__', '.pytest_cache', 'node_modules', 
            '.venv', 'venv', '.idea', 'build', 'dist'
        }]
        
        for file in files:
            if file.endswith('.py'):
                python_files.append(Path(root) / file)
    
    return python_files


def main():
    """Main function"""
    project_root = Path('.')
    
    # Find all Python files
    python_files = find_python_files(project_root)
    
    print(f"Found {len(python_files)} Python files to update")
    
    total_updates = 0
    files_updated = 0
    
    for file_path in python_files:
        updates = update_imports_in_file(file_path)
        if updates > 0:
            total_updates += updates
            files_updated += 1
    
    print(f"\nUpdate complete!")
    print(f"Files updated: {files_updated}")  
    print(f"Total import statements updated: {total_updates}")


if __name__ == "__main__":
    main()