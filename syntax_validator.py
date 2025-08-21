#!/usr/bin/env python3
"""
Python Syntax Validator Script

This script scans Python files for syntax errors that would inhibit compiling
and optionally executes a corrective route to fix common issues, then re-validates.

Usage examples:
  - Scan entire repo:        python syntax_validator.py
  - Scan with fixes:         python syntax_validator.py --fix
  - Limit to paths:          python syntax_validator.py --paths src tests
  - Exclude directories:     python syntax_validator.py --exclude node_modules .venv
  - Output JSON report:      python syntax_validator.py --json syntax_report.json

The script also writes:
  - compilation_errors.log      (list of errors with file:line: message)
  - syntax_errors_count.txt     (single integer count of errors)
"""

import sys
import os
import argparse
import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import List, Dict, Tuple, Optional, Set

DEFAULT_EXCLUDES = {'.git', 'node_modules', 'venv', '.venv', '__pycache__', 'build', 'dist',
                    '.mypy_cache', '.pytest_cache'}


@dataclass
class ErrorRecord:
    file: str
    line: Optional[int]
    message: str


def iter_python_files(paths: List[Path], excludes: Set[str]) -> List[Path]:
    files: List[Path] = []
    for base in paths:
        base = base.resolve()
        if base.is_file() and base.suffix == '.py':
            files.append(base)
            continue
        for p in base.rglob('*.py'):
            # Skip excluded directories
            rel_parts = set(p.parts)
            if rel_parts & excludes:
                continue
            files.append(p)
    # De-duplicate while preserving order
    seen = set()
    ordered: List[Path] = []
    for f in files:
        if f not in seen:
            seen.add(f)
            ordered.append(f)
    return ordered


def read_text_lossy(path: Path) -> str:
    try:
        return path.read_text(encoding='utf-8')
    except UnicodeDecodeError:
        # Fallback: decode as UTF-8 ignoring errors
        return path.read_bytes().decode('utf-8', errors='ignore')


def normalize_content(text: str) -> str:
    # Normalize newlines
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    # Remove null bytes
    text = text.replace('\x00', '')
    # Replace non-breaking spaces with normal spaces
    text = text.replace('\u00A0', ' ')
    # Ensure trailing newline if file is non-empty
    if text and not text.endswith('\n'):
        text += '\n'
    return text


def try_external_fixers(path: Path, verbose: bool = False) -> None:
    # Attempt to run available formatters/linters with auto-fix
    def run(cmd: List[str]):
        try:
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        except Exception:
            if verbose:
                print(f"Warning: failed to run fixer: {' '.join(cmd)}", file=sys.stderr)

    # ruff
    ruff = shutil.which('ruff')
    if ruff:
        run([ruff, 'check', '--fix', str(path)])
    # black
    black = shutil.which('black')
    if black:
        run([black, '--quiet', str(path)])
    # autopep8
    autopep8 = shutil.which('autopep8')
    if autopep8:
        run([autopep8, '--in-place', '--aggressive', '--aggressive', str(path)])


def fix_file_in_place(path: Path, verbose: bool = False) -> bool:
    """
    Apply safe, non-destructive textual fixes that can resolve common compile blockers.
    Returns True if the file was modified.
    """
    original = read_text_lossy(path)
    fixed = normalize_content(original)
    if fixed != original:
        path.write_text(fixed, encoding='utf-8')
        changed = True
    else:
        changed = False

    # Optionally try external fixers if available
    try_external_fixers(path, verbose=verbose)
    return changed


def compile_check(path: Path) -> Tuple[bool, Optional[int], Optional[str]]:
    try:
        source = read_text_lossy(path)
        compile(source, str(path), 'exec')
        return True, None, None
    except SyntaxError as e:
        return False, (e.lineno or None), e.msg or 'SyntaxError'
    except Exception as e:
        # Other unexpected issues still mark as error for compile viability
        return False, None, f"{type(e).__name__}: {e}"


def write_logs(error_records: List[ErrorRecord], log_path: Path, count_path: Path) -> None:
    # Write compilation_errors.log
    lines = []
    for rec in error_records:
        loc = rec.line if rec.line is not None else 'unknown'
        lines.append(f"{rec.file}:{loc}: {rec.message}")
    log_path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding='utf-8')
    # Write syntax_errors_count.txt
    count_path.write_text(str(len(error_records)) + "\n", encoding='utf-8')


def validate_python_files(paths: List[str], excludes: List[str], do_fix: bool, json_out: Optional[str], verbose: bool) -> Tuple[int, int, int]:
    project_paths = [Path(p) for p in (paths or ['.'])]
    exclude_set = set(excludes) | DEFAULT_EXCLUDES
    py_files = iter_python_files(project_paths, exclude_set)

    total_files = 0
    error_records: List[ErrorRecord] = []

    print(f"Found {len(py_files)} Python files to validate...")
    print()

    for py_file in py_files:
        total_files += 1
        ok, line, msg = compile_check(py_file)
        if not ok and do_fix:
            # Attempt to fix and re-check
            fix_file_in_place(py_file, verbose=verbose)
            ok, line, msg = compile_check(py_file)
        if not ok:
            error_records.append(ErrorRecord(file=str(py_file), line=line, message=msg or 'SyntaxError'))
            print(f"{py_file}:{line if line is not None else 'unknown'}")

    files_with_errors = len({rec.file for rec in error_records})
    total_errors = len(error_records)

    # Write logs to repo root
    write_logs(error_records, Path('compilation_errors.log'), Path('syntax_errors_count.txt'))

    # Optional JSON output
    if json_out:
        report = {
            'total_files': total_files,
            'files_with_errors': files_with_errors,
            'total_errors': total_errors,
            'errors': [rec.__dict__ for rec in error_records],
        }
        Path(json_out).write_text(json.dumps(report, indent=2), encoding='utf-8')

    return total_files, files_with_errors, total_errors


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description='Scan Python files for syntax errors and optionally fix common issues.')
    parser.add_argument('--paths', nargs='*', default=['.'], help='Paths to scan (files or directories). Default: current directory')
    parser.add_argument('--exclude', nargs='*', default=[], help='Directories to exclude from scanning.')
    parser.add_argument('--fix', action='store_true', help='Attempt to fix common issues and re-validate.')
    parser.add_argument('--json', dest='json_out', help='Path to write JSON report.')
    parser.add_argument('--verbose', action='store_true', help='Verbose output for fixer steps.')
    args = parser.parse_args(argv)

    print("Python Syntax Validator")
    print("=" * 50)

    total_files, files_with_errors, total_errors = validate_python_files(
        paths=args.paths,
        excludes=args.exclude,
        do_fix=args.fix,
        json_out=args.json_out,
        verbose=args.verbose,
    )

    print()
    print("=" * 50)
    print("Validation Summary:")
    print(f"Total files checked: {total_files}")
    print(f"Files with syntax errors: {files_with_errors}")
    print(f"Total syntax errors found: {total_errors}")

    if total_errors == 0:
        print("✓ All Python files have valid syntax!")
        return 0
    else:
        if args.fix:
            print(f"✗ After attempting fixes, still found {total_errors} error(s) in {files_with_errors} file(s)")
        else:
            print(f"✗ Found {total_errors} syntax error(s) in {files_with_errors} file(s). Try running with --fix.")
        return 1


if __name__ == '__main__':
    sys.exit(main())