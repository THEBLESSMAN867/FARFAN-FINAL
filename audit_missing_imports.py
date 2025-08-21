#!/usr/bin/env python3
"""
Comprehensive audit script for F.A.R.F.A.N project to identify missing imports and structure issues
"""

import ast
import os
import sys
from pathlib import Path
from typing import Dict, List, Set, Tuple, Optional
from collections import defaultdict
import importlib.util


class ImportAnalyzer(ast.NodeVisitor):
    """Analyzes Python files for import statements and references"""
    
    def __init__(self):
        self.imports = []
        self.from_imports = []
        self.function_calls = []
        self.class_references = []
        
    def visit_Import(self, node):
        for alias in node.names:
            self.imports.append(alias.name)
        self.generic_visit(node)
    
    def visit_ImportFrom(self, node):
        module = node.module or ""
        for alias in node.names:
            self.from_imports.append((module, alias.name))
        self.generic_visit(node)
    
    def visit_Call(self, node):
        if isinstance(node.func, ast.Name):
            self.function_calls.append(node.func.id)
        elif isinstance(node.func, ast.Attribute):
            self.function_calls.append(f"{ast.unparse(node.func)}")
        self.generic_visit(node)
    
    def visit_Name(self, node):
        if isinstance(node.ctx, ast.Load):
            self.class_references.append(node.id)
        self.generic_visit(node)


def find_python_files(directory: Path) -> List[Path]:
    """Find all Python files in directory"""
    python_files = []
    for root, dirs, files in os.walk(directory):
        # Skip common ignore directories
        dirs[:] = [d for d in dirs if d not in {'.git', '__pycache__', '.pytest_cache', 
                                               'node_modules', '.venv', 'venv', '.idea'}]
        for file in files:
            if file.endswith('.py'):
                python_files.append(Path(root) / file)
    return python_files


def analyze_file(file_path: Path) -> Optional[ImportAnalyzer]:
    """Analyze a single Python file for imports and references"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        tree = ast.parse(content)
        analyzer = ImportAnalyzer()
        analyzer.visit(tree)
        return analyzer
    except (SyntaxError, UnicodeDecodeError, Exception) as e:
        print(f"Error analyzing {file_path}: {e}")
        return None


def check_module_exists(module_path: str, project_root: Path) -> bool:
    """Check if a module exists in the project"""
    if not module_path:
        return False
        
    # Check for standard library modules
    try:
        spec = importlib.util.find_spec(module_path)
        if spec is not None:
            return True
    except (ImportError, ValueError, ModuleNotFoundError, SyntaxError):
        pass
    
    # Check for project modules
    parts = module_path.split('.')
    current_path = project_root
    
    for part in parts:
        potential_file = current_path / f"{part}.py"
        potential_dir = current_path / part
        
        if potential_file.exists():
            current_path = potential_file.parent
        elif potential_dir.exists() and (potential_dir / "__init__.py").exists():
            current_path = potential_dir
        else:
            return False
    
    return True


def main():
    """Main audit function"""
    project_root = Path('.')
    python_files = find_python_files(project_root)
    
    print(f"Found {len(python_files)} Python files to analyze")
    
    missing_modules = defaultdict(list)
    all_imports = defaultdict(list)
    
    for file_path in python_files:
        analyzer = analyze_file(file_path)
        if not analyzer:
            continue
            
        # Check direct imports
        for import_name in analyzer.imports:
            all_imports[import_name].append(str(file_path))
            if not check_module_exists(import_name, project_root):
                missing_modules[import_name].append(str(file_path))
        
        # Check from imports
        for module, name in analyzer.from_imports:
            full_module = module
            all_imports[full_module].append(str(file_path))
            
            if not check_module_exists(full_module, project_root):
                missing_modules[full_module].append(str(file_path))
    
    # Report results
    print("\n=== MISSING MODULES REPORT ===")
    if missing_modules:
        for module, files in missing_modules.items():
            print(f"\nMissing module: {module}")
            for file in set(files):
                print(f"  - Used in: {file}")
    else:
        print("No missing modules found!")
    
    # Analyze directory structure
    print("\n=== DIRECTORY STRUCTURE ANALYSIS ===")
    directories = []
    for root, dirs, files in os.walk(project_root):
        if '__pycache__' not in root and '.git' not in root:
            level = root.replace(str(project_root), '').count(os.sep)
            indent = ' ' * 2 * level
            print(f"{indent}{os.path.basename(root)}/")
            subindent = ' ' * 2 * (level + 1)
            for file in files:
                if file.endswith('.py'):
                    print(f"{subindent}{file}")
    
    # Check for __init__.py files
    print("\n=== MISSING __init__.py FILES ===")
    for root, dirs, files in os.walk(project_root):
        if '__pycache__' not in root and '.git' not in root and 'node_modules' not in root:
            python_files_in_dir = [f for f in files if f.endswith('.py')]
            if python_files_in_dir and '__init__.py' not in files and root != str(project_root):
                print(f"Missing __init__.py in: {root}")
    
    print("\n=== AUDIT COMPLETE ===")


if __name__ == "__main__":
    main()