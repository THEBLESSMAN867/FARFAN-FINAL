#!/usr/bin/env python3
"""
Utility to generate MD5 hashes for all Python files in the FARFAN project directory.
Recursively traverses subdirectories and outputs to file_hashes.txt for change tracking.
"""

#!/usr/bin/env python3
"""
Utility to generate MD5 hashes for all Python files in the FARFAN project directory.
Recursively traverses subdirectories and outputs to file_hashes.txt for change tracking.
"""

import hashlib
import os
import sys
import time
from pathlib import Path


def calculate_md5(file_path):
    """Calculate MD5 hash for a given file."""
    hash_md5 = hashlib.md5()
    try:
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    except PermissionError:
        return None
    except (IOError, OSError) as e:
        print(f"Warning: Could not read {file_path}: {e}", file=sys.stderr)
        return None


def find_python_files(root_dir):
    """Recursively find all Python files in the project directory."""
    python_files = []
    root_path = Path(root_dir)
    
    for file_path in root_path.rglob("*.py"):
        if file_path.is_file():
            python_files.append(file_path)
    
    return sorted(python_files)


def generate_file_hashes(root_dir="."):
    """Generate MD5 hashes for all Python files and write to file_hashes.txt."""
    python_files = find_python_files(root_dir)
    output_file = Path(root_dir) / "file_hashes.txt"
    
    processed_count = 0
    error_count = 0
    
    try:
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(f"# MD5 hashes for Python files in FARFAN project\n")
            f.write(f"# Generated on: {time.asctime()}\n")
            f.write(f"# Format: <hash> <file_path>\n\n")
            
            for file_path in python_files:
                relative_path = file_path.relative_to(root_dir)
                md5_hash = calculate_md5(file_path)
                
                if md5_hash is not None:
                    f.write(f"{md5_hash}  {relative_path}\n")
                    processed_count += 1
                else:
                    f.write(f"# ERROR: Could not read {relative_path}\n")
                    error_count += 1
                    
        print(f"Successfully processed {processed_count} Python files")
        if error_count > 0:
            print(f"Warning: {error_count} files could not be processed due to permission or I/O errors")
        print(f"Hashes written to: {output_file}")
        
    except (IOError, OSError) as e:
        print(f"Error: Could not write to output file {output_file}: {e}", file=sys.stderr)
        return 1
    
    return 0


if __name__ == "__main__":
    # Allow specifying a different root directory as command line argument
    root_directory = sys.argv[1] if len(sys.argv) > 1 else "."
    
    if not Path(root_directory).is_dir():
        print(f"Error: {root_directory} is not a valid directory", file=sys.stderr)
        sys.exit(1)
    
    sys.exit(generate_file_hashes(root_directory))