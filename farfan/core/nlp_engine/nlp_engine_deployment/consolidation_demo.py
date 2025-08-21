#!/usr/bin/env python3
"""
Demo script showing repository consolidation capabilities for DNP Question Mapping System.
This demonstrates how the consolidation script would handle multiple repositories.
"""

import sys
import json
import tempfile
import shutil
from pathlib import Path

# Add current directory to Python path for imports
sys.path.insert(0, str(Path.cwd()))

from repository_consolidation import RepositoryAnalyzer, RepositoryConsolidator, ConsolidationReport


def create_demo_repositories():
    """Create demo repositories to demonstrate consolidation."""
    print("🏗️  Creating demo repositories...")
    
    temp_dir = Path(tempfile.mkdtemp(prefix="dnp_consolidation_demo_"))
    
    # Repository 1: Core DNP System
    repo1 = temp_dir / "dnp-core-system"
    repo1.mkdir()
    
    (repo1 / "src").mkdir()
    (repo1 / "src" / "mapping").mkdir()
    
    # Core mapping file
    with open(repo1 / "src" / "mapping" / "dnp_question_mapping.py", 'w') as f:
        f.write('''"""Core DNP Question Mapping System - Version 1.0"""

class DNPQuestionMappingSystem:
    def __init__(self):
        self.mappings = {}
        self.version = "1.0.0"
    
    def add_mapping(self, question_id, decalogo_point, value_chain_position):
        """Add a new question mapping."""
        self.mappings[question_id] = {
            'decalogo_point': decalogo_point,
            'value_chain_position': value_chain_position
        }
    
    def get_mapping(self, question_id):
        """Get mapping for a question."""
        return self.mappings.get(question_id)
''')
    
    with open(repo1 / "requirements.txt", 'w') as f:
        f.write('''pandas>=1.5.0
dataclasses
typing_extensions>=4.0.0
''')
    
    # Repository 2: Enhanced Validation System  
    repo2 = temp_dir / "dnp-validation-enhanced"
    repo2.mkdir()
    
    (repo2 / "src").mkdir()
    (repo2 / "src" / "validation").mkdir()
    (repo2 / "src" / "mapping").mkdir()
    
    # Enhanced mapping file (newer version)
    with open(repo2 / "src" / "mapping" / "dnp_question_mapping.py", 'w') as f:
        f.write('''"""Enhanced DNP Question Mapping System - Version 2.0"""

class DNPQuestionMappingSystem:
    def __init__(self):
        self.mappings = {}
        self.validation_rules = {}
        self.version = "2.0.0"
    
    def add_mapping(self, question_id, decalogo_point, value_chain_position):
        """Add a new question mapping with validation."""
        if not self._validate_mapping(decalogo_point, value_chain_position):
            raise ValueError("Invalid mapping parameters")
        
        self.mappings[question_id] = {
            'decalogo_point': decalogo_point,
            'value_chain_position': value_chain_position,
            'validated': True
        }
    
    def get_mapping(self, question_id):
        """Get mapping for a question."""
        return self.mappings.get(question_id)
    
    def _validate_mapping(self, decalogo_point, value_chain_position):
        """Enhanced validation logic."""
        return 1 <= decalogo_point <= 11 and value_chain_position in [
            'inputs', 'activities', 'products', 'results', 'impacts'
        ]
    
    def get_validation_score(self):
        """Calculate overall validation score."""
        if not self.mappings:
            return 0
        validated_count = sum(1 for m in self.mappings.values() if m.get('validated', False))
        return (validated_count / len(self.mappings)) * 100
''')
    
    # Validation module
    with open(repo2 / "src" / "validation" / "mapping_validator.py", 'w') as f:
        f.write('''"""Advanced Validation Module"""

class MappingValidator:
    def __init__(self, mapping_system):
        self.mapping_system = mapping_system
    
    def validate_comprehensive(self):
        """Perform comprehensive validation."""
        return {
            'overall_score': self.mapping_system.get_validation_score(),
            'total_mappings': len(self.mapping_system.mappings),
            'validated_mappings': sum(1 for m in self.mapping_system.mappings.values() 
                                    if m.get('validated', False))
        }
''')
    
    with open(repo2 / "requirements.txt", 'w') as f:
        f.write('''pandas>=1.5.0
pytest>=7.0.0
dataclasses
typing_extensions>=4.0.0
''')
    
    # Repository 3: Analytics and Reporting
    repo3 = temp_dir / "dnp-analytics-reports"
    repo3.mkdir()
    
    (repo3 / "src").mkdir()
    (repo3 / "src" / "analytics").mkdir()
    (repo3 / "src" / "mapping").mkdir()  # Duplicate functionality
    
    # Analytics module
    with open(repo3 / "src" / "analytics" / "report_generator.py", 'w') as f:
        f.write('''"""Analytics and Reporting Module"""

class ReportGenerator:
    def __init__(self, mapping_system):
        self.mapping_system = mapping_system
    
    def generate_coverage_report(self):
        """Generate coverage analysis report."""
        decalogo_coverage = {}
        for mapping in self.mapping_system.mappings.values():
            point = mapping['decalogo_point']
            decalogo_coverage[point] = decalogo_coverage.get(point, 0) + 1
        
        return {
            'total_questions': len(self.mapping_system.mappings),
            'decalogo_coverage': decalogo_coverage,
            'coverage_percentage': len(decalogo_coverage) / 11 * 100
        }
    
    def export_to_excel(self, filename):
        """Export mappings to Excel format."""
        # Implementation would use pandas
        pass
''')
    
    # Duplicate mapping functionality (older version)
    with open(repo3 / "src" / "mapping" / "dnp_question_mapping.py", 'w') as f:
        f.write('''"""Basic DNP Question Mapping - Legacy Version 0.9"""

class DNPQuestionMappingSystem:
    def __init__(self):
        self.mappings = {}
        self.version = "0.9.0"
    
    def add_mapping(self, question_id, decalogo_point, value_chain_position):
        """Basic mapping functionality."""
        self.mappings[question_id] = {
            'decalogo_point': decalogo_point,
            'value_chain_position': value_chain_position
        }
    
    def get_mapping(self, question_id):
        """Get mapping for a question."""
        return self.mappings.get(question_id)
    
    def list_questions(self):
        """List all question IDs."""
        return list(self.mappings.keys())
''')
    
    with open(repo3 / "requirements.txt", 'w') as f:
        f.write('''pandas>=1.3.0
openpyxl>=3.0.0
dataclasses
''')
    
    return [str(repo1), str(repo2), str(repo3)]


def demonstrate_consolidation():
    """Demonstrate the full consolidation process."""
    print("🎭 DNP Repository Consolidation Demonstration")
    print("=" * 60)
    
    # Create demo repositories
    repo_paths = create_demo_repositories()
    
    print(f"📁 Created {len(repo_paths)} demo repositories:")
    for path in repo_paths:
        print(f"  - {Path(path).name}")
    
    # Analyze repositories
    print(f"\n🔍 Analyzing repositories for consolidation...")
    analyzer = RepositoryAnalyzer(repo_paths)
    report = analyzer.analyze_all_repositories()
    
    # Display analysis results
    print(f"\n📊 Analysis Results:")
    print(f"  • Total files analyzed: {report.total_files_analyzed}")
    print(f"  • Conflicts found: {len(report.conflicts)}")
    print(f"  • Duplicate functions: {len(report.duplicates)}")
    print(f"  • Version discrepancies: {len(report.version_discrepancies)}")
    
    # Show conflicts
    if report.conflicts:
        print(f"\n⚠️  File Conflicts Detected:")
        for conflict in report.conflicts:
            print(f"    • {conflict.file_path}")
            print(f"      - Type: {conflict.conflict_type}")
            print(f"      - Repositories: {', '.join(conflict.repositories)}")
            print(f"      - Resolution: {conflict.resolution_strategy}")
    
    # Show duplicates
    if report.duplicates:
        print(f"\n🔄 Duplicate Functionality Found:")
        for duplicate in report.duplicates:
            print(f"    • Function: {duplicate.function_name}")
            print(f"      - Found in: {', '.join(duplicate.repositories)}")
            print(f"      - Recommended source: {duplicate.recommended_source}")
    
    # Show version analysis
    print(f"\n📋 Version Analysis:")
    for repo_name, version_info in report.version_discrepancies:
        if isinstance(version_info, dict) and 'repository' in version_info:
            print(f"    • {version_info['repository']}:")
            if version_info.get('python_requirements'):
                print(f"      - Python deps: {len(version_info['python_requirements'])} packages")
            if version_info.get('setup_py', {}).get('version'):
                print(f"      - Version: {version_info['setup_py']['version']}")
    
    # Show merge strategy
    print(f"\n🔧 Automated Merge Strategy:")
    for category, strategies in report.merge_strategy.items():
        print(f"    • {category.replace('_', ' ').title()}:")
        if isinstance(strategies, dict):
            for strategy, action in strategies.items():
                print(f"      - {strategy}: {action}")
        else:
            print(f"      - {strategies}")
    
    # Show manual review items
    if report.manual_review_required:
        print(f"\n👥 Manual Review Required:")
        for item in report.manual_review_required:
            print(f"    • {item}")
    
    # Save detailed report
    report_path = Path.cwd() / "demo_consolidation_report.json"
    with open(report_path, 'w') as f:
        from dataclasses import asdict
        json.dump(asdict(report), f, indent=2, default=str)
    
    print(f"\n💾 Detailed report saved: {report_path}")
    
    # Demonstrate consolidation strategy
    print(f"\n🚀 Consolidation Strategy for 'Final-Completed Migration FARFAN':")
    print(f"    1. Create new repository with name: 'Final-Completed Migration FARFAN'")
    print(f"    2. Merge enhanced validation system (dnp-validation-enhanced) as primary")
    print(f"    3. Add analytics capabilities from dnp-analytics-reports")  
    print(f"    4. Preserve Git history from all source repositories")
    print(f"    5. Resolve conflicts automatically where possible")
    print(f"    6. Generate migration documentation")
    print(f"    7. Archive source repositories with redirect documentation")
    
    # Show what the final structure would look like
    print(f"\n📁 Final Consolidated Structure:")
    print(f"    Final-Completed Migration FARFAN/")
    print(f"    ├── src/")
    print(f"    │   ├── mapping/")
    print(f"    │   │   └── dnp_question_mapping.py  (v2.0 - Enhanced)")
    print(f"    │   ├── validation/")
    print(f"    │   │   └── mapping_validator.py")
    print(f"    │   └── analytics/")
    print(f"    │       └── report_generator.py")
    print(f"    ├── requirements.txt  (Merged dependencies)")
    print(f"    ├── MIGRATION_REPORT.md")
    print(f"    └── README.md  (Consolidated documentation)")
    
    # Cleanup demo repositories
    import shutil
    shutil.rmtree(Path(repo_paths[0]).parent)
    
    print(f"\n✅ Consolidation demonstration complete!")
    print(f"🎯 The script is ready to consolidate real repositories into:")
    print(f"    'Final-Completed Migration FARFAN'")


if __name__ == "__main__":
    demonstrate_consolidation()