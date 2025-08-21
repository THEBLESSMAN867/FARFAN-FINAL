#!/usr/bin/env python3
"""
Comprehensive Python code quality audit script for F.A.R.F.A.N project.
Detects syntax errors, unterminated strings, duplicate parameters, and code quality issues.
"""

import ast
import os
import re
import sys
import tokenize
import io
from pathlib import Path
from collections import defaultdict
from typing import List, Dict, Tuple, Set

class CodeQualityAuditor:
    def __init__(self, root_dir: str = "."):
        self.root_dir = Path(root_dir)
        self.issues = defaultdict(list)
        self.files_processed = 0
        
    def find_python_files(self) -> List[Path]:
        """Find all Python files in the project."""
        python_files = []
        for pattern in ["**/*.py"]:
            python_files.extend(self.root_dir.glob(pattern))
        return [f for f in python_files if f.is_file()]
    
    def check_syntax_errors(self, file_path: Path) -> List[str]:
        """Check for Python syntax errors using ast.parse()."""
        errors = []
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            ast.parse(content, filename=str(file_path))
        except SyntaxError as e:
            errors.append(f"Syntax error at line {e.lineno}: {e.msg}")
        except UnicodeDecodeError as e:
            errors.append(f"Unicode decode error: {e}")
        except Exception as e:
            errors.append(f"Parse error: {e}")
        return errors
    
    def check_unterminated_strings(self, file_path: Path) -> List[str]:
        """Check for unterminated strings using tokenize module."""
        errors = []
        try:
            with open(file_path, 'rb') as f:
                tokens = tokenize.tokenize(f.readline)
                for token in tokens:
                    pass  # Just iterate to catch tokenization errors
        except tokenize.TokenError as e:
            if "unterminated" in str(e).lower():
                errors.append(f"Unterminated string: {e}")
        except IndentationError as e:
            errors.append(f"Indentation error at line {e.lineno}: {e.msg}")
        except Exception as e:
            errors.append(f"Tokenization error: {e}")
        return errors
    
    def check_git_merge_conflicts(self, file_path: Path) -> List[str]:
        """Check for Git merge conflict markers."""
        errors = []
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            conflict_markers = ['<<<<<<<', '>>>>>>>', '=======']
            for i, line in enumerate(lines, 1):
                for marker in conflict_markers:
                    if marker in line:
                        errors.append(f"Git merge conflict marker '{marker}' at line {i}")
        except Exception as e:
            errors.append(f"Error checking merge conflicts: {e}")
        return errors
    
    def check_duplicate_parameters(self, file_path: Path) -> List[str]:
        """Check for duplicate function parameters."""
        errors = []
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Parse AST to find function definitions
            tree = ast.parse(content)
            
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    param_names = []
                    
                    # Regular parameters
                    for arg in node.args.args:
                        param_names.append(arg.arg)
                    
                    # Keyword-only parameters
                    for arg in node.args.kwonlyargs:
                        param_names.append(arg.arg)
                    
                    # Check for duplicates
                    seen = set()
                    for param in param_names:
                        if param in seen:
                            errors.append(f"Duplicate parameter '{param}' in function '{node.name}' at line {node.lineno}")
                        seen.add(param)
                
                # Check function calls for duplicate keyword arguments
                elif isinstance(node, ast.Call):
                    keyword_names = []
                    for keyword in node.keywords:
                        if keyword.arg:  # Skip **kwargs
                            keyword_names.append(keyword.arg)
                    
                    seen = set()
                    for keyword in keyword_names:
                        if keyword in seen:
                            errors.append(f"Duplicate keyword argument '{keyword}' at line {node.lineno}")
                        seen.add(keyword)
                        
        except Exception as e:
            errors.append(f"Error checking duplicate parameters: {e}")
        return errors
    
    def check_specific_issues(self, file_path: Path) -> List[str]:
        """Check for specific issues mentioned in the audit request."""
        errors = []
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            # Check for specific line issues mentioned
            file_name = file_path.name
            
            # Check for unterminated triple quotes
            in_triple_quote = False
            triple_quote_start = 0
            quote_type = None
            
            for i, line in enumerate(lines, 1):
                # Check for triple quotes
                if '"""' in line or "'''" in line:
                    if not in_triple_quote:
                        in_triple_quote = True
                        triple_quote_start = i
                        quote_type = '"""' if '"""' in line else "'''"
                    else:
                        if quote_type in line:
                            in_triple_quote = False
                            quote_type = None
                
                # Specific file checks
                if file_name == "example_microservice.py" and i == 182:
                    if "processing_time_ms" in line:
                        # Look for duplicate processing_time_ms in the same call
                        full_call = line
                        if line.count("processing_time_ms") > 1:
                            errors.append(f"Duplicate 'processing_time_ms' parameter at line {i}")
            
            # Check if we ended with an open triple quote
            if in_triple_quote:
                errors.append(f"Unterminated triple-quoted string starting at line {triple_quote_start}")
                
        except Exception as e:
            errors.append(f"Error checking specific issues: {e}")
        return errors
    
    def audit_file(self, file_path: Path) -> Dict[str, List[str]]:
        """Perform comprehensive audit on a single file."""
        file_issues = {}
        
        # Skip certain directories and files
        skip_patterns = [
            '__pycache__',
            '.git',
            'venv',
            'node_modules',
            '.idea',
            'build',
        ]
        
        if any(pattern in str(file_path) for pattern in skip_patterns):
            return file_issues
        
        # Check syntax errors
        syntax_errors = self.check_syntax_errors(file_path)
        if syntax_errors:
            file_issues['syntax_errors'] = syntax_errors
        
        # Check unterminated strings
        string_errors = self.check_unterminated_strings(file_path)
        if string_errors:
            file_issues['string_errors'] = string_errors
        
        # Check Git merge conflicts
        merge_errors = self.check_git_merge_conflicts(file_path)
        if merge_errors:
            file_issues['merge_conflicts'] = merge_errors
        
        # Check duplicate parameters
        param_errors = self.check_duplicate_parameters(file_path)
        if param_errors:
            file_issues['duplicate_parameters'] = param_errors
        
        # Check specific issues
        specific_errors = self.check_specific_issues(file_path)
        if specific_errors:
            file_issues['specific_issues'] = specific_errors
        
        return file_issues
    
    def run_audit(self) -> Dict[str, Dict[str, List[str]]]:
        """Run comprehensive audit on all Python files."""
        python_files = self.find_python_files()
        all_issues = {}
        
        print(f"Found {len(python_files)} Python files to audit...")
        
        for file_path in python_files:
            self.files_processed += 1
            print(f"Processing {self.files_processed}/{len(python_files)}: {file_path}")
            
            issues = self.audit_file(file_path)
            if issues:
                all_issues[str(file_path)] = issues
        
        return all_issues
    
    def generate_report(self, issues: Dict[str, Dict[str, List[str]]]) -> str:
        """Generate a comprehensive audit report."""
        report = []
        report.append("=" * 80)
        report.append("COMPREHENSIVE PYTHON CODE QUALITY AUDIT REPORT")
        report.append("=" * 80)
        report.append(f"Files processed: {self.files_processed}")
        report.append(f"Files with issues: {len(issues)}")
        report.append("")
        
        if not issues:
            report.append("🎉 No issues found! All files passed the audit.")
            return "\n".join(report)
        
        # Group issues by type
        issue_types = defaultdict(list)
        total_issues = 0
        
        for file_path, file_issues in issues.items():
            for issue_type, issue_list in file_issues.items():
                for issue in issue_list:
                    issue_types[issue_type].append(f"{file_path}: {issue}")
                    total_issues += 1
        
        report.append(f"Total issues found: {total_issues}")
        report.append("")
        
        # Report by issue type
        for issue_type, issue_list in issue_types.items():
            report.append(f"{issue_type.upper().replace('_', ' ')}: {len(issue_list)} issues")
            report.append("-" * 40)
            for issue in sorted(issue_list):
                report.append(f"  • {issue}")
            report.append("")
        
        return "\n".join(report)

def main():
    """Main entry point for the audit script."""
    auditor = CodeQualityAuditor()
    print("Starting comprehensive Python code quality audit...")
    
    issues = auditor.run_audit()
    report = auditor.generate_report(issues)
    
    # Print report to console
    print("\n" + report)
    
    # Save report to file
    with open("audit_report.txt", "w") as f:
        f.write(report)
    
    print(f"\nAudit complete! Report saved to audit_report.txt")
    
    # Exit with error code if issues found
    if issues:
        sys.exit(1)
    else:
        sys.exit(0)

if __name__ == "__main__":
    main()