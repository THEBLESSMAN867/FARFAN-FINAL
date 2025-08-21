#!/usr/bin/env python3
"""
Simple Dependency Audit Script for Python Projects
Focused on essential features with efficient execution
"""

import ast
import os
import re
import json
import subprocess
from pathlib import Path
from collections import defaultdict
from typing import Dict, List, Set, Optional, Any
import logging

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class DependencyAuditor:
    """Simple dependency audit tool"""
    
    # Known deprecated packages and their replacements
    DEPRECATED_PACKAGES = {
        'pydantic[dotenv]': 'pydantic-settings',
        'pkg_resources': 'importlib.metadata',
        'imp': 'importlib',
        'distutils': 'setuptools',
        'yaml': 'pyyaml',
        'ConfigParser': 'configparser',
        'StringIO': 'io.StringIO',
        'cPickle': 'pickle',
        'httplib': 'http.client',
        'urlparse': 'urllib.parse',
        'urllib2': 'urllib.request',
    }
    
    def __init__(self, project_root: str = "."):
        self.project_root = Path(project_root)
        self.found_imports = set()
        self.requirements_txt = set()
        self.requirements_frozen = set()
        self.installed_packages = {}
        
    def scan_python_files(self) -> List[Path]:
        """Scan for Python files, excluding common non-source directories"""
        logger.info("Scanning for Python files...")
        
        exclude_dirs = {
            '.git', '.venv', 'venv', '__pycache__', '.pytest_cache',
            'node_modules', '.idea', 'dist', 'build', '.tox', 'env'
        }
        
        python_files = []
        for root, dirs, files in os.walk(self.project_root):
            # Remove excluded directories from search
            dirs[:] = [d for d in dirs if d not in exclude_dirs]
            
            for file in files:
                if file.endswith('.py') and not file.startswith('.'):
                    python_files.append(Path(root) / file)
        
        logger.info(f"Found {len(python_files)} Python files")
        return python_files
    
    def extract_imports_from_file(self, file_path: Path) -> Set[str]:
        """Extract package names from a Python file"""
        imports = set()
        
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            tree = ast.parse(content, filename=str(file_path))
            
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        package = alias.name.split('.')[0]
                        imports.add(package)
                
                elif isinstance(node, ast.ImportFrom):
                    if node.module and node.level == 0:  # Skip relative imports
                        package = node.module.split('.')[0]
                        imports.add(package)
        
        except (SyntaxError, UnicodeDecodeError, PermissionError):
            # Skip files that can't be parsed
            pass
        
        return imports
    
    def load_requirements_files(self):
        """Load existing requirements files"""
        logger.info("Loading requirements files...")
        
        # Load requirements.txt
        req_file = self.project_root / 'requirements.txt'
        if req_file.exists():
            with open(req_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and not line.startswith('-'):
                        # Extract package name before version specifiers
                        pkg_name = re.split(r'[>=<!=~\[\s]', line)[0].strip()
                        if pkg_name:
                            self.requirements_txt.add(pkg_name.lower())
        
        # Load requirements_frozen.txt
        frozen_file = self.project_root / 'requirements_frozen.txt'
        if frozen_file.exists():
            with open(frozen_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and not line.startswith('-'):
                        pkg_name = re.split(r'[>=<!=~\[\s]', line)[0].strip()
                        if pkg_name:
                            self.requirements_frozen.add(pkg_name.lower())
    
    def get_installed_packages(self) -> Dict[str, str]:
        """Get currently installed packages"""
        try:
            result = subprocess.run(['pip', 'list', '--format=json'], 
                                  capture_output=True, text=True, check=True)
            packages = json.loads(result.stdout)
            return {pkg['name'].lower(): pkg['version'] for pkg in packages}
        except:
            logger.warning("Could not get installed packages list")
            return {}
    
    def filter_stdlib_modules(self, imports: Set[str]) -> Set[str]:
        """Filter out standard library modules"""
        stdlib_modules = {
            'os', 'sys', 'json', 'datetime', 'time', 'pathlib', 'logging',
            'typing', 'collections', 'itertools', 'functools', 'operator',
            'math', 'random', 'hashlib', 'uuid', 'io', 'csv', 'sqlite3',
            'urllib', 'http', 'email', 'html', 'xml', 'unittest', 'ast',
            'inspect', 'traceback', 'warnings', 'contextlib', 'threading',
            'multiprocessing', 'concurrent', 'asyncio', 'queue', 'socket',
            'subprocess', 'shutil', 'glob', 'fnmatch', 're', 'string',
            'textwrap', 'unicodedata', 'codecs', 'locale', 'calendar',
            'base64', 'binascii', 'struct', 'pickle', 'copy', 'pprint',
            'enum', 'dataclasses', 'abc', 'weakref', 'gc', 'platform',
            'signal', 'errno', 'ctypes', 'mmap', 'array', 'fractions',
            'decimal', 'numbers', 'cmath', 'statistics', 'zlib', 'gzip',
            'bz2', 'lzma', 'zipfile', 'tarfile', 'tempfile', 'shlex',
            'configparser', 'argparse', 'getpass', 'pwd', 'grp', 'termios',
            'tty', 'pty', 'fcntl', 'pipes', 'resource', 'sysconfig',
            'site', 'user', 'builtins', '__future__', '__main__'
        }
        
        return {imp for imp in imports if imp.lower() not in stdlib_modules}
    
    def analyze_dependencies(self):
        """Main dependency analysis"""
        logger.info("Starting dependency analysis...")
        
        # Scan all Python files
        python_files = self.scan_python_files()
        
        # Extract imports
        all_imports = set()
        for file_path in python_files:
            imports = self.extract_imports_from_file(file_path)
            all_imports.update(imports)
        
        # Filter out standard library modules
        self.found_imports = self.filter_stdlib_modules(all_imports)
        logger.info(f"Found {len(self.found_imports)} third-party packages")
        
        # Load requirements files
        self.load_requirements_files()
        
        # Get installed packages
        self.installed_packages = self.get_installed_packages()
    
    def generate_requirements_in(self) -> str:
        """Generate consolidated requirements.in"""
        logger.info("Generating requirements.in...")
        
        content = [
            "# Consolidated requirements.in - Generated by dependency audit",
            "# Compatible with Python 3.8+",
            "",
            "# Core configuration and data processing"
        ]
        
        # Categorize common packages
        categories = {
            'config': ['pydantic', 'pydantic-settings', 'python-dotenv', 'pyyaml'],
            'web': ['fastapi', 'uvicorn', 'gunicorn', 'starlette', 'httpx', 'requests'],
            'data': ['pandas', 'numpy', 'scipy', 'scikit-learn', 'pyarrow'],
            'ml': ['tensorflow', 'torch', 'transformers', 'sentence-transformers'],
            'cloud': ['google-cloud-storage', 'google-cloud-bigquery', 'boto3'],
            'database': ['sqlalchemy', 'psycopg2-binary', 'redis', 'pymongo'],
            'pdf': ['pymupdf', 'pdfplumber', 'pypdf2'],
            'nlp': ['spacy', 'nltk', 'textstat'],
            'monitoring': ['prometheus-client', 'structlog'],
        }
        
        # Add found imports by category
        categorized = defaultdict(list)
        uncategorized = []
        
        for pkg in sorted(self.found_imports):
            pkg_lower = pkg.lower()
            
            # Check for deprecated packages
            replacement = None
            for deprecated, repl in self.DEPRECATED_PACKAGES.items():
                if pkg_lower == deprecated.lower() or pkg_lower in deprecated.lower():
                    replacement = repl
                    break
            
            if replacement:
                categorized['deprecated'].append(f"# {pkg} -> {replacement}")
                categorized['deprecated'].append(replacement)
                continue
            
            # Categorize by known patterns
            placed = False
            for category, cat_packages in categories.items():
                if any(pkg_lower == cp.lower() or pkg_lower.startswith(cp.lower().replace('-', '_')) 
                      for cp in cat_packages):
                    categorized[category].append(pkg)
                    placed = True
                    break
            
            if not placed:
                uncategorized.append(pkg)
        
        # Add categorized packages to content
        for category, packages in categorized.items():
            if packages:
                content.extend([
                    f"",
                    f"# {category.title()} packages"
                ])
                content.extend(sorted(packages))
        
        # Add uncategorized packages
        if uncategorized:
            content.extend([
                "",
                "# Other packages"
            ])
            content.extend(sorted(uncategorized))
        
        return '\n'.join(content)
    
    def run_pip_compile(self, requirements_in_content: str) -> bool:
        """Run pip-compile on generated requirements.in"""
        logger.info("Running pip-compile...")
        
        # Write requirements.in
        req_in_path = self.project_root / 'requirements.in'
        with open(req_in_path, 'w', encoding='utf-8') as f:
            f.write(requirements_in_content)
        
        try:
            # Install pip-tools if needed
            subprocess.run(['pip', 'install', 'pip-tools'], 
                         check=True, capture_output=True)
            
            # Run pip-compile with timeout
            result = subprocess.run([
                'pip-compile',
                '--upgrade',
                '--resolver=backtracking',
                str(req_in_path)
            ], capture_output=True, text=True, timeout=300)
            
            if result.returncode == 0:
                logger.info("pip-compile completed successfully")
                return True
            else:
                logger.error(f"pip-compile failed: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            logger.error("pip-compile timed out")
            return False
        except Exception as e:
            logger.error(f"Error running pip-compile: {e}")
            return False
    
    def generate_report(self) -> Dict[str, Any]:
        """Generate dependency audit report"""
        logger.info("Generating audit report...")
        
        # Missing dependencies
        missing_deps = []
        for pkg in self.found_imports:
            if (pkg.lower() not in self.requirements_txt and 
                pkg.lower() not in self.requirements_frozen):
                missing_deps.append(pkg)
        
        # Version conflicts
        version_conflicts = []
        for pkg in self.found_imports:
            if pkg.lower() in self.installed_packages:
                current_version = self.installed_packages[pkg.lower()]
                # Simple version comparison would go here
                # For now, just flag packages with versions
                version_conflicts.append({
                    'package': pkg,
                    'current_version': current_version
                })
        
        # Deprecated packages
        deprecated_packages = []
        for pkg in self.found_imports:
            if pkg.lower() in [d.lower() for d in self.DEPRECATED_PACKAGES]:
                replacement = self.DEPRECATED_PACKAGES.get(pkg, 'Unknown')
                deprecated_packages.append({
                    'package': pkg,
                    'replacement': replacement
                })
        
        return {
            'summary': {
                'total_imports': len(self.found_imports),
                'missing_dependencies': len(missing_deps),
                'deprecated_packages': len(deprecated_packages),
                'installed_packages': len(self.installed_packages)
            },
            'found_imports': sorted(list(self.found_imports)),
            'missing_dependencies': sorted(missing_deps),
            'deprecated_packages': deprecated_packages,
            'requirements_txt_packages': sorted(list(self.requirements_txt)),
            'requirements_frozen_packages': sorted(list(self.requirements_frozen)),
            'installed_packages': dict(sorted(self.installed_packages.items()))
        }
    
    def print_summary(self, report: Dict[str, Any]):
        """Print audit summary"""
        summary = report['summary']
        
        print("\n" + "="*60)
        print("DEPENDENCY AUDIT SUMMARY")
        print("="*60)
        print(f"Total third-party imports found: {summary['total_imports']}")
        print(f"Missing from requirements: {summary['missing_dependencies']}")
        print(f"Deprecated packages: {summary['deprecated_packages']}")
        print(f"Currently installed: {summary['installed_packages']}")
        
        if report['missing_dependencies']:
            print(f"\n🚨 MISSING DEPENDENCIES:")
            for dep in report['missing_dependencies'][:15]:
                print(f"  - {dep}")
            if len(report['missing_dependencies']) > 15:
                print(f"  ... and {len(report['missing_dependencies']) - 15} more")
        
        if report['deprecated_packages']:
            print(f"\n⚠️  DEPRECATED PACKAGES:")
            for dep_pkg in report['deprecated_packages']:
                print(f"  - {dep_pkg['package']} -> {dep_pkg['replacement']}")
        
        print("\n" + "="*60)

def main():
    """Main function"""
    import sys
    
    project_root = sys.argv[1] if len(sys.argv) > 1 else "."
    
    auditor = DependencyAuditor(project_root)
    
    try:
        # Run analysis
        auditor.analyze_dependencies()
        
        # Generate requirements.in
        requirements_in_content = auditor.generate_requirements_in()
        
        # Save requirements.in
        req_in_path = auditor.project_root / 'requirements.in'
        with open(req_in_path, 'w', encoding='utf-8') as f:
            f.write(requirements_in_content)
        logger.info(f"Generated {req_in_path}")
        
        # Run pip-compile
        pip_compile_success = auditor.run_pip_compile(requirements_in_content)
        
        # Generate and save report
        report = auditor.generate_report()
        report['pip_compile_success'] = pip_compile_success
        
        report_path = auditor.project_root / 'dependency_audit_report.json'
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2)
        logger.info(f"Report saved to {report_path}")
        
        # Print summary
        auditor.print_summary(report)
        
        print(f"\n✅ Dependency audit completed!")
        print(f"📄 Generated '{req_in_path.name}' for pip-compile")
        print(f"📊 Full report saved to '{report_path.name}'")
        
        if pip_compile_success:
            print(f"🔧 pip-compile ran successfully")
        else:
            print(f"⚠️  pip-compile encountered issues")
            
    except KeyboardInterrupt:
        logger.info("Audit interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Audit failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()