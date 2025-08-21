#!/usr/bin/env python3
"""
Custom circular import detection script for Python modules.
This script will analyze the codebase to identify circular import dependencies.
"""

import os
import ast
import sys
from collections import defaultdict, deque
from typing import Dict, List, Set, Tuple


class ImportVisitor(ast.NodeVisitor):
    """AST visitor to extract import statements from Python files."""
    
    def __init__(self):
        self.imports = []
        self.from_imports = []
    
    def visit_Import(self, node):
        for alias in node.names:
            self.imports.append(alias.name)
    
    def visit_ImportFrom(self, node):
        if node.module:
            self.from_imports.append(node.module)


def get_python_files(directory: str) -> List[str]:
    """Get all Python files in the directory recursively."""
    python_files = []
    for root, dirs, files in os.walk(directory):
        # Skip common non-source directories
        dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ['__pycache__', 'node_modules', 'venv', 'env']]
        
        for file in files:
            if file.endswith('.py'):
                python_files.append(os.path.join(root, file))
    
    return python_files


def extract_imports(file_path: str) -> Tuple[List[str], List[str]]:
    """Extract import statements from a Python file."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        tree = ast.parse(content, filename=file_path)
        visitor = ImportVisitor()
        visitor.visit(tree)
        
        return visitor.imports, visitor.from_imports
    
    except (SyntaxError, UnicodeDecodeError, Exception) as e:
        print(f"Warning: Could not parse {file_path}: {e}")
        return [], []


def module_path_to_name(file_path: str, root_dir: str) -> str:
    """Convert file path to module name."""
    # Remove root directory and .py extension
    rel_path = os.path.relpath(file_path, root_dir)
    if rel_path.endswith('.py'):
        rel_path = rel_path[:-3]
    
    # Convert path separators to dots
    module_name = rel_path.replace(os.path.sep, '.')
    
    # Handle __init__.py files
    if module_name.endswith('.__init__'):
        module_name = module_name[:-9]
    
    return module_name


def build_import_graph(root_dir: str) -> Dict[str, Set[str]]:
    """Build a graph of module imports."""
    python_files = get_python_files(root_dir)
    import_graph = defaultdict(set)
    
    # Map file paths to module names
    file_to_module = {}
    module_to_file = {}
    
    for file_path in python_files:
        module_name = module_path_to_name(file_path, root_dir)
        file_to_module[file_path] = module_name
        module_to_file[module_name] = file_path
    
    # Extract imports for each file
    for file_path in python_files:
        module_name = file_to_module[file_path]
        imports, from_imports = extract_imports(file_path)
        
        all_imports = imports + from_imports
        
        for imported_module in all_imports:
            # Normalize relative imports and handle local modules
            if imported_module.startswith('.'):
                # Handle relative imports
                parts = module_name.split('.')
                if imported_module.startswith('..'):
                    # Go up directories
                    up_levels = len(imported_module) - len(imported_module.lstrip('.'))
                    if up_levels <= len(parts):
                        base_parts = parts[:-up_levels] if up_levels < len(parts) else []
                        remaining = imported_module.lstrip('.')
                        if remaining:
                            imported_module = '.'.join(base_parts + [remaining])
                        else:
                            imported_module = '.'.join(base_parts)
                else:
                    # Single dot - same package
                    parts = module_name.split('.')
                    if len(parts) > 1:
                        imported_module = '.'.join(parts[:-1]) + '.' + imported_module[1:]
                    else:
                        imported_module = imported_module[1:]
            
            # Check if this is a local module
            if imported_module in module_to_file or any(imported_module.startswith(mod + '.') for mod in module_to_file):
                import_graph[module_name].add(imported_module)
    
    return import_graph


def find_cycles(graph: Dict[str, Set[str]]) -> List[List[str]]:
    """Find all cycles in the import graph using DFS."""
    cycles = []
    visited = set()
    rec_stack = set()
    path = []
    
    def dfs(node):
        if node in rec_stack:
            # Found a cycle
            cycle_start = path.index(node)
            cycle = path[cycle_start:] + [node]
            cycles.append(cycle)
            return
        
        if node in visited:
            return
        
        visited.add(node)
        rec_stack.add(node)
        path.append(node)
        
        for neighbor in graph.get(node, []):
            dfs(neighbor)
        
        rec_stack.remove(node)
        path.pop()
    
    for node in graph:
        if node not in visited:
            dfs(node)
    
    return cycles


def analyze_circular_imports(root_dir: str = '.') -> Tuple[Dict[str, Set[str]], List[List[str]]]:
    """Analyze circular imports in the given directory."""
    print(f"Analyzing circular imports in: {os.path.abspath(root_dir)}")
    
    # Build import graph
    import_graph = build_import_graph(root_dir)
    
    print(f"Found {len(import_graph)} modules with imports")
    
    # Find cycles
    cycles = find_cycles(import_graph)
    
    return import_graph, cycles


def main():
    """Main function to run the circular import analysis."""
    root_dir = '.'
    
    import_graph, cycles = analyze_circular_imports(root_dir)
    
    # Write results to file
    with open('circular_imports_analysis.txt', 'w') as f:
        f.write("CIRCULAR IMPORT ANALYSIS REPORT\n")
        f.write("=" * 50 + "\n\n")
        
        f.write(f"Analysis performed on: {os.path.abspath(root_dir)}\n")
        f.write(f"Total modules analyzed: {len(import_graph)}\n")
        f.write(f"Circular dependencies found: {len(cycles)}\n\n")
        
        if cycles:
            f.write("CIRCULAR DEPENDENCIES DETECTED:\n")
            f.write("-" * 40 + "\n\n")
            
            for i, cycle in enumerate(cycles, 1):
                f.write(f"Cycle #{i}:\n")
                f.write("Module path: " + " -> ".join(cycle) + "\n")
                f.write("Impact: This circular import can cause ImportError or incomplete module initialization\n")
                f.write("Resolution: Refactor to remove circular dependency, use lazy imports, or restructure modules\n\n")
        else:
            f.write("No circular dependencies detected.\n\n")
        
        f.write("DETAILED IMPORT GRAPH:\n")
        f.write("-" * 30 + "\n")
        for module, imports in sorted(import_graph.items()):
            if imports:
                f.write(f"{module}:\n")
                for imp in sorted(imports):
                    f.write(f"  -> {imp}\n")
                f.write("\n")
    
    print(f"Analysis complete. Results written to circular_imports_analysis.txt")
    print(f"Found {len(cycles)} circular dependencies.")
    
    if cycles:
        print("\nCircular dependencies found:")
        for i, cycle in enumerate(cycles, 1):
            print(f"  {i}. {' -> '.join(cycle)}")


if __name__ == "__main__":
    main()