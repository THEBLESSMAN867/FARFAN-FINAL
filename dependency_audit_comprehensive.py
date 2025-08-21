#!/usr/bin/env python3
"""
Comprehensive Dependency Audit Script for Python Projects

This script:
1. Scans all Python files to extract imported libraries
2. Cross-references against requirements.txt and requirements_frozen.txt
3. Identifies version conflicts and missing dependencies
4. Generates pip-compile compatible requirements.in
5. Identifies deprecated libraries and suggests modern replacements
6. Creates comprehensive dependency report with upgrade recommendations
7. Detects circular dependencies and maps imports to source files
"""

import ast
import os
import re
import sys
import json
import subprocess
from pathlib import Path
from collections import defaultdict, deque
from typing import Dict, List, Set, Tuple, Optional, Any
import logging
from dataclasses import dataclass, field
import importlib.metadata as metadata
try:
    from pkg_resources import parse_requirements, Requirement
    import pkg_resources
    HAS_PKG_RESOURCES = True
except ImportError:
    HAS_PKG_RESOURCES = False
    # Fallback parsing for requirements
    def parse_requirement_line(line):
        """Simple requirement parsing fallback"""
        import re
        # Extract package name before any version specifiers
        match = re.match(r'^([a-zA-Z0-9_-]+)', line.strip())
        return match.group(1) if match else line.strip()

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

@dataclass
class ImportInfo:
    """Information about an imported package"""
    module: str
    import_type: str  # 'import', 'from_import', 'relative'
    alias: Optional[str] = None
    level: int = 0  # For relative imports
    source_files: Set[str] = field(default_factory=set)
    line_numbers: Dict[str, List[int]] = field(default_factory=lambda: defaultdict(list))

@dataclass
class PackageInfo:
    """Information about a package"""
    name: str
    current_version: Optional[str] = None
    latest_version: Optional[str] = None
    required_version: Optional[str] = None
    is_deprecated: bool = False
    replacement: Optional[str] = None
    security_issues: List[str] = field(default_factory=list)
    usage_count: int = 0
    source_files: Set[str] = field(default_factory=set)

@dataclass
class CircularDependency:
    """Information about circular dependencies"""
    cycle: List[str]
    files_involved: Set[str]

class DependencyAuditScript:
    """Comprehensive dependency audit tool"""
    
    # Known deprecated packages and their replacements
    DEPRECATED_PACKAGES = {
        'pydantic[dotenv]': 'pydantic-settings',
        'pkg_resources': 'importlib.metadata',
        'imp': 'importlib',
        'distutils': 'setuptools',
        'collections': 'collections.abc (for ABC classes)',
        'typing': 'typing_extensions (for newer features)',
        'yaml': 'pyyaml',
        'ConfigParser': 'configparser',
        'StringIO': 'io.StringIO',
        'cPickle': 'pickle',
        'httplib': 'http.client',
        'urlparse': 'urllib.parse',
        'urllib2': 'urllib.request',
        'BaseHTTPServer': 'http.server',
        'SimpleHTTPServer': 'http.server',
        'CGIHTTPServer': 'http.server',
    }
    
    # Packages with known security issues
    SECURITY_ISSUES = {
        'pyyaml': ['CVE-2017-18342: yaml.load() allows arbitrary code execution'],
        'pillow': ['Various CVEs - ensure latest version'],
        'requests': ['CVE-2018-18074: HTTP request smuggling'],
        'urllib3': ['Various CVEs - ensure latest version'],
        'jinja2': ['CVE-2019-10906: Sandbox escape'],
    }
    
    def __init__(self, project_root: str = "."):
        self.project_root = Path(project_root)
        self.imports = defaultdict(ImportInfo)
        self.packages = {}
        self.circular_deps = []
        self.python_files = []
        self.requirements_txt = set()
        self.requirements_frozen = set()
        
    def scan_python_files(self) -> List[Path]:
        """Scan for all Python files in the project"""
        logger.info("Scanning for Python files...")
        
        exclude_dirs = {
            '.git', '.venv', 'venv', '__pycache__', '.pytest_cache',
            'node_modules', '.idea', 'dist', 'build', '.tox'
        }
        
        python_files = []
        for root, dirs, files in os.walk(self.project_root):
            # Remove excluded directories
            dirs[:] = [d for d in dirs if d not in exclude_dirs]
            
            for file in files:
                if file.endswith('.py'):
                    python_files.append(Path(root) / file)
        
        logger.info(f"Found {len(python_files)} Python files")
        self.python_files = python_files
        return python_files
    
    def extract_imports_from_file(self, file_path: Path) -> List[ImportInfo]:
        """Extract all imports from a Python file"""
        imports = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            tree = ast.parse(content, filename=str(file_path))
            
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        import_info = ImportInfo(
                            module=alias.name,
                            import_type='import',
                            alias=alias.asname
                        )
                        import_info.source_files.add(str(file_path))
                        import_info.line_numbers[str(file_path)].append(node.lineno)
                        imports.append(import_info)
                
                elif isinstance(node, ast.ImportFrom):
                    module = node.module or ''
                    level = node.level
                    
                    for alias in node.names:
                        import_info = ImportInfo(
                            module=f"{module}.{alias.name}" if module else alias.name,
                            import_type='from_import' if level == 0 else 'relative',
                            alias=alias.asname,
                            level=level
                        )
                        import_info.source_files.add(str(file_path))
                        import_info.line_numbers[str(file_path)].append(node.lineno)
                        imports.append(import_info)
        
        except (SyntaxError, UnicodeDecodeError) as e:
            logger.warning(f"Could not parse {file_path}: {e}")
        
        return imports
    
    def get_package_from_module(self, module_name: str) -> str:
        """Extract package name from module name"""
        # Handle common cases
        if '.' in module_name:
            parts = module_name.split('.')
            # Try different combinations
            for i in range(len(parts), 0, -1):
                potential_package = '.'.join(parts[:i])
                try:
                    metadata.distribution(potential_package)
                    return potential_package
                except:
                    continue
            
            # Return the root package if nothing found
            return parts[0]
        
        return module_name
    
    def load_requirements_files(self):
        """Load existing requirements files"""
        logger.info("Loading requirements files...")
        
        # Load requirements.txt
        req_file = self.project_root / 'requirements.txt'
        if req_file.exists():
            with open(req_file, 'r') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#'):
                        try:
                            if HAS_PKG_RESOURCES:
                                req = next(parse_requirements([line]))
                                self.requirements_txt.add(req.project_name.lower())
                            else:
                                pkg_name = parse_requirement_line(line)
                                self.requirements_txt.add(pkg_name.lower())
                        except:
                            # Handle complex requirements
                            pkg_name = re.split(r'[>=<!=~]', line)[0].strip()
                            if pkg_name:
                                self.requirements_txt.add(pkg_name.lower())
        
        # Load requirements_frozen.txt
        frozen_file = self.project_root / 'requirements_frozen.txt'
        if frozen_file.exists():
            with open(frozen_file, 'r') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#'):
                        try:
                            if HAS_PKG_RESOURCES:
                                req = next(parse_requirements([line]))
                                self.requirements_frozen.add(req.project_name.lower())
                            else:
                                pkg_name = parse_requirement_line(line)
                                self.requirements_frozen.add(pkg_name.lower())
                        except:
                            pkg_name = re.split(r'[>=<!=~]', line)[0].strip()
                            if pkg_name:
                                self.requirements_frozen.add(pkg_name.lower())
    
    def get_installed_packages(self) -> Dict[str, str]:
        """Get currently installed packages and their versions"""
        try:
            result = subprocess.run(['pip', 'list', '--format=json'], 
                                  capture_output=True, text=True, check=True)
            packages = json.loads(result.stdout)
            return {pkg['name'].lower(): pkg['version'] for pkg in packages}
        except:
            logger.warning("Could not get installed packages list")
            return {}
    
    def get_latest_versions(self, package_names: List[str]) -> Dict[str, str]:
        """Get latest versions for packages from PyPI"""
        logger.info("Fetching latest versions from PyPI...")
        latest_versions = {}
        
        for pkg_name in package_names:
            try:
                result = subprocess.run(['pip', 'index', 'versions', pkg_name], 
                                      capture_output=True, text=True, timeout=10)
                if result.returncode == 0:
                    lines = result.stdout.split('\n')
                    for line in lines:
                        if line.startswith('Available versions:'):
                            versions = line.replace('Available versions:', '').strip().split(', ')
                            if versions and versions[0]:
                                latest_versions[pkg_name] = versions[0]
                            break
            except:
                logger.warning(f"Could not get latest version for {pkg_name}")
        
        return latest_versions
    
    def detect_circular_dependencies(self) -> List[CircularDependency]:
        """Detect circular import dependencies"""
        logger.info("Detecting circular dependencies...")
        
        # Build dependency graph
        graph = defaultdict(set)
        file_imports = defaultdict(set)
        
        for file_path in self.python_files:
            imports = self.extract_imports_from_file(file_path)
            for imp in imports:
                if imp.import_type == 'relative' or '.' in imp.module:
                    # Only consider internal dependencies
                    file_imports[str(file_path)].add(imp.module)
        
        # Find cycles using DFS
        def dfs(node, visited, rec_stack, path):
            visited.add(node)
            rec_stack.add(node)
            path.append(node)
            
            for neighbor in graph[node]:
                if neighbor not in visited:
                    cycle = dfs(neighbor, visited, rec_stack, path)
                    if cycle:
                        return cycle
                elif neighbor in rec_stack:
                    # Found cycle
                    cycle_start = path.index(neighbor)
                    return path[cycle_start:] + [neighbor]
            
            path.pop()
            rec_stack.remove(node)
            return None
        
        # Build graph from file imports
        for file_path, imports in file_imports.items():
            for imp in imports:
                # Map imports to files that might contain them
                for other_file in self.python_files:
                    if imp in str(other_file) or str(other_file).endswith(f"{imp.replace('.', '/')}.py"):
                        graph[file_path].add(str(other_file))
        
        circular_deps = []
        visited = set()
        
        # Convert to list to avoid dictionary changed size during iteration
        nodes = list(graph.keys())
        for node in nodes:
            if node not in visited:
                cycle = dfs(node, visited, set(), [])
                if cycle:
                    files_involved = set(cycle)
                    circular_deps.append(CircularDependency(cycle, files_involved))
        
        self.circular_deps = circular_deps
        return circular_deps
    
    def analyze_dependencies(self):
        """Main dependency analysis"""
        logger.info("Starting comprehensive dependency analysis...")
        
        # Scan files and extract imports
        python_files = self.scan_python_files()
        all_imports = []
        
        for file_path in python_files:
            imports = self.extract_imports_from_file(file_path)
            all_imports.extend(imports)
        
        # Group imports by package
        package_usage = defaultdict(list)
        for imp in all_imports:
            package = self.get_package_from_module(imp.module)
            package_usage[package].append(imp)
            
            # Update or create import info
            key = f"{imp.module}:{imp.import_type}"
            if key in self.imports:
                self.imports[key].source_files.update(imp.source_files)
                for file_path, lines in imp.line_numbers.items():
                    self.imports[key].line_numbers[file_path].extend(lines)
            else:
                self.imports[key] = imp
        
        # Load requirements files
        self.load_requirements_files()
        
        # Get installed packages
        installed = self.get_installed_packages()
        
        # Get latest versions
        package_names = list(package_usage.keys())
        latest_versions = self.get_latest_versions(package_names)
        
        # Analyze each package
        for package_name, imports_list in package_usage.items():
            package_info = PackageInfo(name=package_name)
            package_info.usage_count = len(imports_list)
            package_info.source_files = set()
            
            for imp in imports_list:
                package_info.source_files.update(imp.source_files)
            
            # Check current version
            if package_name.lower() in installed:
                package_info.current_version = installed[package_name.lower()]
            
            # Check latest version
            if package_name in latest_versions:
                package_info.latest_version = latest_versions[package_name]
            
            # Check if deprecated
            if package_name in self.DEPRECATED_PACKAGES:
                package_info.is_deprecated = True
                package_info.replacement = self.DEPRECATED_PACKAGES[package_name]
            
            # Check security issues
            if package_name.lower() in self.SECURITY_ISSUES:
                package_info.security_issues = self.SECURITY_ISSUES[package_name.lower()]
            
            self.packages[package_name] = package_info
        
        # Detect circular dependencies
        self.detect_circular_dependencies()
    
    def generate_requirements_in(self) -> str:
        """Generate consolidated requirements.in file"""
        logger.info("Generating consolidated requirements.in...")
        
        requirements_in_content = [
            "# Consolidated requirements.in generated by dependency audit",
            "# Compatible with Python 3.8+",
            "",
            "# Core dependencies with latest stable versions"
        ]
        
        # Group packages by category
        categories = {
            'web': ['fastapi', 'uvicorn', 'gunicorn', 'starlette', 'httpx', 'requests'],
            'data': ['pandas', 'numpy', 'scipy', 'scikit-learn'],
            'ml': ['tensorflow', 'torch', 'transformers', 'sentence-transformers'],
            'cloud': ['google-cloud-storage', 'google-cloud-bigquery', 'boto3'],
            'database': ['sqlalchemy', 'psycopg2-binary', 'redis'],
            'pdf': ['PyMuPDF', 'pdfplumber', 'pypdf2'],
            'nlp': ['spacy', 'nltk', 'textstat'],
            'config': ['pydantic', 'pydantic-settings', 'python-dotenv'],
            'monitoring': ['prometheus-client', 'structlog'],
            'testing': ['pytest', 'pytest-cov', 'hypothesis'],
            'dev': ['black', 'isort', 'ruff', 'mypy', 'pre-commit']
        }
        
        categorized = defaultdict(list)
        uncategorized = []
        
        for package_name, package_info in self.packages.items():
            categorized_pkg = False
            for category, cat_packages in categories.items():
                if package_name.lower() in [p.lower() for p in cat_packages]:
                    if package_info.is_deprecated and package_info.replacement:
                        categorized[category].append(f"# {package_name} -> {package_info.replacement}")
                        categorized[category].append(package_info.replacement)
                    else:
                        version_spec = ""
                        if package_info.latest_version:
                            version_spec = f">={package_info.latest_version}"
                        categorized[category].append(f"{package_name}{version_spec}")
                    categorized_pkg = True
                    break
            
            if not categorized_pkg:
                if package_info.is_deprecated and package_info.replacement:
                    uncategorized.append(f"# {package_name} -> {package_info.replacement}")
                    uncategorized.append(package_info.replacement)
                else:
                    version_spec = ""
                    if package_info.latest_version:
                        version_spec = f">={package_info.latest_version}"
                    uncategorized.append(f"{package_name}{version_spec}")
        
        # Add categorized packages
        for category, packages in categorized.items():
            if packages:
                requirements_in_content.extend([
                    f"",
                    f"# {category.title()} packages"
                ])
                requirements_in_content.extend(sorted(packages))
        
        # Add uncategorized packages
        if uncategorized:
            requirements_in_content.extend([
                "",
                "# Other packages"
            ])
            requirements_in_content.extend(sorted(uncategorized))
        
        return '\n'.join(requirements_in_content)
    
    def run_pip_compile(self, requirements_in_content: str):
        """Run pip-compile on the generated requirements.in"""
        logger.info("Running pip-compile...")
        
        # Write requirements.in
        req_in_path = self.project_root / 'requirements.in'
        with open(req_in_path, 'w') as f:
            f.write(requirements_in_content)
        
        try:
            # Install pip-tools if needed
            subprocess.run(['pip', 'install', 'pip-tools'], check=True, capture_output=True)
            
            # Run pip-compile
            result = subprocess.run([
                'pip-compile',
                '--upgrade',
                '--generate-hashes',
                '--resolver=backtracking',
                str(req_in_path)
            ], capture_output=True, text=True, timeout=300)
            
            if result.returncode == 0:
                logger.info("pip-compile completed successfully")
                return True
            else:
                logger.error(f"pip-compile failed: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"Error running pip-compile: {e}")
            return False
    
    def generate_report(self) -> Dict[str, Any]:
        """Generate comprehensive dependency report"""
        logger.info("Generating comprehensive dependency report...")
        
        # Missing dependencies
        missing_deps = []
        for package_name in self.packages:
            if (package_name.lower() not in self.requirements_txt and 
                package_name.lower() not in self.requirements_frozen):
                missing_deps.append(package_name)
        
        # Version conflicts
        version_conflicts = []
        installed = self.get_installed_packages()
        for package_name, package_info in self.packages.items():
            if (package_info.current_version and package_info.latest_version and 
                package_info.current_version != package_info.latest_version):
                version_conflicts.append({
                    'package': package_name,
                    'current': package_info.current_version,
                    'latest': package_info.latest_version
                })
        
        # Import mapping
        import_mapping = {}
        for import_key, import_info in self.imports.items():
            import_mapping[import_key] = {
                'module': import_info.module,
                'type': import_info.import_type,
                'files': list(import_info.source_files),
                'line_numbers': dict(import_info.line_numbers)
            }
        
        # Upgrade recommendations
        upgrade_recommendations = []
        for package_name, package_info in self.packages.items():
            recommendations = []
            
            if package_info.is_deprecated:
                recommendations.append(f"DEPRECATED: Replace with {package_info.replacement}")
            
            if package_info.security_issues:
                recommendations.append(f"SECURITY: {', '.join(package_info.security_issues)}")
            
            if (package_info.current_version and package_info.latest_version and
                package_info.current_version != package_info.latest_version):
                recommendations.append(f"UPDATE: {package_info.current_version} -> {package_info.latest_version}")
            
            if recommendations:
                upgrade_recommendations.append({
                    'package': package_name,
                    'recommendations': recommendations,
                    'usage_count': package_info.usage_count,
                    'files': list(package_info.source_files)
                })
        
        # Circular dependencies
        circular_deps_info = []
        for circ_dep in self.circular_deps:
            circular_deps_info.append({
                'cycle': circ_dep.cycle,
                'files_involved': list(circ_dep.files_involved)
            })
        
        report = {
            'summary': {
                'total_python_files': len(self.python_files),
                'total_imports': len(self.imports),
                'total_packages': len(self.packages),
                'missing_dependencies': len(missing_deps),
                'version_conflicts': len(version_conflicts),
                'deprecated_packages': sum(1 for p in self.packages.values() if p.is_deprecated),
                'security_issues': sum(1 for p in self.packages.values() if p.security_issues),
                'circular_dependencies': len(self.circular_deps)
            },
            'missing_dependencies': missing_deps,
            'version_conflicts': version_conflicts,
            'deprecated_packages': [
                {
                    'package': name,
                    'replacement': info.replacement,
                    'usage_count': info.usage_count,
                    'files': list(info.source_files)
                }
                for name, info in self.packages.items() if info.is_deprecated
            ],
            'security_issues': [
                {
                    'package': name,
                    'issues': info.security_issues,
                    'current_version': info.current_version,
                    'latest_version': info.latest_version
                }
                for name, info in self.packages.items() if info.security_issues
            ],
            'circular_dependencies': circular_deps_info,
            'import_mapping': import_mapping,
            'upgrade_recommendations': upgrade_recommendations,
            'package_details': {
                name: {
                    'current_version': info.current_version,
                    'latest_version': info.latest_version,
                    'usage_count': info.usage_count,
                    'source_files': list(info.source_files),
                    'is_deprecated': info.is_deprecated,
                    'replacement': info.replacement,
                    'security_issues': info.security_issues
                }
                for name, info in self.packages.items()
            }
        }
        
        return report
    
    def save_report(self, report: Dict[str, Any], filename: str = "dependency_audit_report.json"):
        """Save the dependency report"""
        report_path = self.project_root / filename
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2)
        logger.info(f"Report saved to {report_path}")
    
    def print_summary(self, report: Dict[str, Any]):
        """Print a summary of the audit results"""
        summary = report['summary']
        
        print("\n" + "="*60)
        print("DEPENDENCY AUDIT SUMMARY")
        print("="*60)
        print(f"Total Python files scanned: {summary['total_python_files']}")
        print(f"Total imports found: {summary['total_imports']}")
        print(f"Total packages identified: {summary['total_packages']}")
        print(f"Missing dependencies: {summary['missing_dependencies']}")
        print(f"Version conflicts: {summary['version_conflicts']}")
        print(f"Deprecated packages: {summary['deprecated_packages']}")
        print(f"Security issues: {summary['security_issues']}")
        print(f"Circular dependencies: {summary['circular_dependencies']}")
        
        if report['missing_dependencies']:
            print(f"\n🚨 MISSING DEPENDENCIES ({len(report['missing_dependencies'])}):")
            for dep in report['missing_dependencies'][:10]:  # Show first 10
                print(f"  - {dep}")
            if len(report['missing_dependencies']) > 10:
                print(f"  ... and {len(report['missing_dependencies']) - 10} more")
        
        if report['deprecated_packages']:
            print(f"\n⚠️  DEPRECATED PACKAGES ({len(report['deprecated_packages'])}):")
            for dep_pkg in report['deprecated_packages']:
                print(f"  - {dep_pkg['package']} -> {dep_pkg['replacement']}")
        
        if report['security_issues']:
            print(f"\n🔒 SECURITY ISSUES ({len(report['security_issues'])}):")
            for sec_issue in report['security_issues']:
                print(f"  - {sec_issue['package']}: {len(sec_issue['issues'])} issue(s)")
        
        if report['version_conflicts']:
            print(f"\n📦 VERSION CONFLICTS ({len(report['version_conflicts'])}):")
            for conflict in report['version_conflicts'][:5]:  # Show first 5
                print(f"  - {conflict['package']}: {conflict['current']} -> {conflict['latest']}")
        
        print("\n" + "="*60)

def main():
    """Main function"""
    if len(sys.argv) > 1:
        project_root = sys.argv[1]
    else:
        project_root = "."
    
    audit = DependencyAuditScript(project_root)
    
    try:
        # Run the analysis
        audit.analyze_dependencies()
        
        # Generate requirements.in
        requirements_in_content = audit.generate_requirements_in()
        
        # Save requirements.in
        with open(audit.project_root / 'requirements.in', 'w') as f:
            f.write(requirements_in_content)
        logger.info("Generated requirements.in")
        
        # Run pip-compile
        pip_compile_success = audit.run_pip_compile(requirements_in_content)
        
        # Generate comprehensive report
        report = audit.generate_report()
        report['pip_compile_success'] = pip_compile_success
        
        # Save report
        audit.save_report(report)
        
        # Print summary
        audit.print_summary(report)
        
        print(f"\n✅ Audit completed! Check 'dependency_audit_report.json' for full details.")
        print(f"📄 Generated 'requirements.in' for pip-compile")
        
        if pip_compile_success:
            print(f"🔧 Successfully ran pip-compile - check 'requirements.txt'")
        else:
            print(f"⚠️  pip-compile failed - check logs for details")
            
    except KeyboardInterrupt:
        logger.info("Audit interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Audit failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()