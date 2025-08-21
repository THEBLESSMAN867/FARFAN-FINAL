#!/usr/bin/env python3
"""
Validate the reorganized F.A.R.F.A.N project structure without dependencies
"""

import sys
from pathlib import Path
import importlib.util
import ast


def check_file_exists(file_path: Path) -> bool:
    """Check if file exists and is readable"""
    return file_path.exists() and file_path.is_file()


def check_directory_structure():
    """Check that the expected directory structure exists"""
    expected_structure = {
        "farfan": True,
        "farfan/core": True,
        "farfan/core/auth": True, 
        "farfan/core/causal_detection": True,
        "farfan/core/ingestion_engine": True,
        "farfan/core/nlp_engine": True,
        "farfan/core/retrieval_engine": True,
        "farfan/core/semantic_reranking": True,
        "farfan/microservices": True,
        "farfan/microservices/framework": True,
        "farfan/microservices/orchestration": True,
        "farfan/microservices/monitoring": True,
        "farfan/microservices/tracing": True,
        "farfan/adapters": True,
        "farfan/adapters/dashboard": True,
        "farfan/adapters/processing": True,
        "farfan/schemas": True,
        "farfan/utils": True,
        "config_consolidated": True,
        "tests_consolidated": True,
        "examples_consolidated": True,
        "scripts_consolidated": True,
    }
    
    missing_dirs = []
    for dir_path in expected_structure:
        if not Path(dir_path).exists():
            missing_dirs.append(dir_path)
    
    return missing_dirs


def check_init_files():
    """Check for __init__.py files in package directories"""
    package_dirs = [
        "farfan",
        "farfan/core", 
        "farfan/core/auth",
        "farfan/core/causal_detection",
        "farfan/core/ingestion_engine",
        "farfan/core/nlp_engine",
        "farfan/core/retrieval_engine", 
        "farfan/core/semantic_reranking",
        "farfan/microservices",
        "farfan/microservices/framework",
        "farfan/microservices/orchestration",
        "farfan/microservices/monitoring",
        "farfan/microservices/tracing",
        "farfan/adapters",
        "farfan/adapters/dashboard",
        "farfan/adapters/processing",
        "farfan/schemas",
        "farfan/utils",
        "config_consolidated",
        "tests_consolidated"
    ]
    
    missing_init_files = []
    for dir_path in package_dirs:
        init_file = Path(dir_path) / "__init__.py"
        if not init_file.exists():
            missing_init_files.append(str(init_file))
    
    return missing_init_files


def check_new_modules():
    """Check that new modules were created"""
    new_modules = [
        "farfan/core/mapping.py",
        "farfan/core/validation.py", 
        "farfan/core/catalog.py",
        "farfan/core/predictive_system.py",
        "farfan/utils/common.py"
    ]
    
    missing_modules = []
    for module_path in new_modules:
        if not Path(module_path).exists():
            missing_modules.append(module_path)
    
    return missing_modules


def check_syntax(file_path: Path) -> bool:
    """Check Python file syntax"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            source = f.read()
        ast.parse(source)
        return True
    except SyntaxError:
        return False
    except Exception:
        return False


def validate_syntax_in_directory(directory: Path):
    """Validate syntax of all Python files in directory"""
    syntax_errors = []
    
    for py_file in directory.rglob("*.py"):
        if not check_syntax(py_file):
            syntax_errors.append(str(py_file))
    
    return syntax_errors


def main():
    """Main validation function"""
    print("🔍 Validating F.A.R.F.A.N reorganized project structure...")
    
    # Check directory structure
    print("\n📁 Checking directory structure...")
    missing_dirs = check_directory_structure()
    if missing_dirs:
        print(f"❌ Missing directories: {missing_dirs}")
    else:
        print("✅ All expected directories present")
    
    # Check __init__.py files
    print("\n📄 Checking __init__.py files...")
    missing_inits = check_init_files()
    if missing_inits:
        print(f"❌ Missing __init__.py files: {missing_inits}")
    else:
        print("✅ All __init__.py files present")
    
    # Check new modules
    print("\n🆕 Checking new modules...")
    missing_modules = check_new_modules()
    if missing_modules:
        print(f"❌ Missing new modules: {missing_modules}")
    else:
        print("✅ All new modules created")
    
    # Check syntax
    print("\n🔧 Checking Python syntax...")
    farfan_dir = Path("farfan")
    if farfan_dir.exists():
        syntax_errors = validate_syntax_in_directory(farfan_dir)
        if syntax_errors:
            print(f"❌ Syntax errors in: {syntax_errors}")
        else:
            print("✅ No syntax errors in farfan package")
    
    config_dir = Path("config_consolidated")
    if config_dir.exists():
        config_syntax_errors = validate_syntax_in_directory(config_dir)
        if config_syntax_errors:
            print(f"❌ Syntax errors in config: {config_syntax_errors}")
        else:
            print("✅ No syntax errors in config")
    
    # Check key files
    print("\n📋 Checking key files...")
    key_files = [
        "main_new.py",
        "setup_new.py", 
        "pyproject_new.toml",
        "farfan/__init__.py",
        "farfan/core/__init__.py",
        "farfan/core/mapping.py",
        "farfan/core/validation.py",
        "farfan/core/catalog.py",
        "farfan/core/predictive_system.py"
    ]
    
    missing_files = []
    for file_path in key_files:
        if not Path(file_path).exists():
            missing_files.append(file_path)
    
    if missing_files:
        print(f"❌ Missing key files: {missing_files}")
    else:
        print("✅ All key files present")
    
    # Summary
    print("\n📊 Validation Summary:")
    total_issues = len(missing_dirs) + len(missing_inits) + len(missing_modules) + len(missing_files)
    
    if total_issues == 0:
        print("🎉 Reorganization completed successfully! No issues found.")
        print("\n📝 Next steps:")
        print("1. Install dependencies: pip install -r requirements.txt")
        print("2. Test imports: python -c 'import farfan; print(\"Import successful!\")'")
        print("3. Run tests: python -m pytest tests_consolidated/")
        print("4. Start server: python main_new.py")
        return 0
    else:
        print(f"⚠️  Found {total_issues} issues that need to be addressed")
        return 1


if __name__ == "__main__":
    sys.exit(main())