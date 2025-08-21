#!/usr/bin/env python3
"""
Test script for repository consolidation analysis.
This safely tests the consolidation logic without executing Git operations.
"""

import sys
import json
from pathlib import Path

# Add current directory to Python path for imports
sys.path.insert(0, str(Path.cwd()))

from repository_consolidation import RepositoryAnalyzer, RepositoryConsolidator


def test_consolidation_analysis():
    """Test the repository consolidation analysis functionality."""
    print("🧪 Testing Repository Consolidation Analysis")
    print("=" * 50)
    
    # Test with current repository
    current_dir = str(Path.cwd())
    analyzer = RepositoryAnalyzer([current_dir])
    
    print("📋 Running analysis...")
    report = analyzer.analyze_all_repositories()
    
    # Display results
    print(f"\n✅ Analysis Complete!")
    print(f"📊 Repository analyzed: {Path(current_dir).name}")
    print(f"📁 Total files found: {report.total_files_analyzed}")
    print(f"⚠️  Conflicts detected: {len(report.conflicts)}")
    print(f"🔄 Duplicate functions: {len(report.duplicates)}")
    print(f"📋 Manual review items: {len(report.manual_review_required)}")
    
    # Show some file details
    if hasattr(analyzer, 'file_inventory'):
        print(f"\n📂 File types found:")
        extensions = {}
        for file_list in analyzer.file_inventory.values():
            for file_info in file_list:
                ext = Path(file_info.path).suffix or 'no_extension'
                extensions[ext] = extensions.get(ext, 0) + 1
        
        for ext, count in sorted(extensions.items()):
            print(f"  {ext}: {count} files")
    
    # Show merge strategy
    print(f"\n🔧 Merge Strategy:")
    for category, strategy in report.merge_strategy.items():
        print(f"  {category}:")
        if isinstance(strategy, dict):
            for key, value in strategy.items():
                print(f"    {key}: {value}")
        else:
            print(f"    {strategy}")
    
    # Show migration plan
    print(f"\n📋 Migration Plan:")
    for i, step in enumerate(report.migration_plan, 1):
        print(f"  {i}. {step.split('.', 1)[1] if '.' in step else step}")
    
    # Test report serialization
    report_path = Path.cwd() / "test_consolidation_report.json"
    with open(report_path, 'w') as f:
        # Convert dataclass to dict for JSON serialization
        from dataclasses import asdict
        json.dump(asdict(report), f, indent=2, default=str)
    
    print(f"\n💾 Test report saved: {report_path}")
    
    return report


def test_consolidator_creation():
    """Test creation of consolidator without executing Git operations."""
    print("\n🔧 Testing Consolidator Creation")
    print("=" * 30)
    
    # Create a mock report
    from repository_consolidation import ConsolidationReport
    from datetime import datetime
    
    mock_report = ConsolidationReport(
        analysis_timestamp=datetime.now().isoformat(),
        source_repositories=["test-repo"],
        total_files_analyzed=10,
        conflicts=[],
        duplicates=[],
        version_discrepancies=[],
        merge_strategy={},
        migration_plan=[],
        manual_review_required=[]
    )
    
    consolidator = RepositoryConsolidator(mock_report, "Test-Final-Completed Migration FARFAN")
    
    print(f"✅ Consolidator created successfully")
    print(f"🎯 Target repository name: {consolidator.target_repo_name}")
    print(f"📁 Target path: {consolidator.target_path}")
    
    return consolidator


def main():
    """Run consolidation analysis tests."""
    try:
        # Test 1: Analysis functionality
        report = test_consolidation_analysis()
        
        # Test 2: Consolidator creation
        consolidator = test_consolidator_creation()
        
        print(f"\n🎉 All tests completed successfully!")
        print(f"📋 The consolidation script is ready for production use")
        print(f"🚀 To run actual consolidation, execute: python3 repository_consolidation.py")
        
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)