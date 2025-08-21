#!/usr/bin/env python3
"""
Documentation Audit Script for F.A.R.F.A.N

Goal:
- Detect extra, repeated, old/annulled/useless docs and recommend keeping only essential ones.
- Non-destructive by default (dry run). Can optionally delete flagged files with --apply.

What it does:
- Scans for documentation files: *.md, *.txt in repo root, docs/, and other conventional locations.
- Normalizes content and computes:
  * Exact duplicates (hash-based) across docs.
  * Near-duplicates via similarity ratio (difflib).
  * Old versions/annulled via filename heuristics and content cues.
  * Useless/placeholder via length thresholds and placeholder patterns.
  * Not-referenced files (not mentioned in any other file, especially README.md).
- Produces two reports:
  * docs_audit_report.json (structured data)
  * docs_audit_report.md (human-readable summary with recommendations)

Usage:
  python docs_audit.py            # dry run, produce reports
  python docs_audit.py --apply    # delete files flagged with action == "delete" (use with caution)

This script is intentionally conservative: it will not delete anything unless --apply is provided.
"""

import os
import re
import sys
import json
import hashlib
import argparse
from pathlib import Path
from typing import List, Dict, Any, Tuple
import difflib
from collections import defaultdict

ROOT = Path(__file__).parent

DOC_DIR_CANDIDATES = [
    ROOT,
    ROOT / "docs",
    ROOT / "documentation",
    ROOT / "examples",
    ROOT / "examples_consolidated",
    ROOT / "scripts",
    ROOT / "scripts_consolidated",
]

DOC_EXTS = {".md", ".markdown", ".rst", ".txt"}

# Patterns that indicate potential deprecation / old versions
DEPRECATION_PATTERNS = [
    r"\bdeprecated\b",
    r"\bdeprecate\w*\b",
    r"\bold\b",
    r"\bbackup\b",
    r"\bbak\b",
    r"\barchive\b",
    r"\barchived\b",
    r"\bobsolete\b",
    r"\banulled\b|\banulado\b",
    r"\bdo\s*not\s*use\b",
]

# Placeholder/useless content cues
PLACEHOLDER_PATTERNS = [
    r"\bTBD\b",
    r"\bTODO\b",
    r"\bWIP\b",
    r"\blorem\s+ipsum\b",
    r"under\s+construction",
    r"to\s+be\s+filled",
]

# Minimum length for a doc to be considered substantive
MIN_SUBSTANTIVE_CHARS = 250

# Similarity threshold for near-duplicates (0..1)
NEAR_DUP_THRESHOLD = 0.90

# Title normalization helper
def normalize_text(s: str) -> str:
    s = s.lower()
    s = re.sub(r"[\W_]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def iter_doc_files() -> List[Path]:
    files: List[Path] = []
    seen = set()
    for d in DOC_DIR_CANDIDATES:
        if not d.exists():
            continue
        for p in d.rglob("*"):
            if p.is_file() and p.suffix.lower() in DOC_EXTS:
                # Skip typical non-doc text files that are logs or test artifacts
                if p.name.endswith((".log", ".out")):
                    continue
                # Exclude node_modules and venv-like
                if any(part in {"node_modules", "venv", ".git", "__pycache__"} for part in p.parts):
                    continue
                key = str(p.resolve())
                if key not in seen:
                    seen.add(key)
                    files.append(p)
    return files


def file_hash(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return ""


def extract_title(text: str) -> str:
    # Try Markdown H1
    for line in text.splitlines():
        if line.strip().startswith("#"):
            # return the first header line sans leading hashes
            return re.sub(r"^#+\s*", "", line).strip()
    # Fallback: first non-empty line
    for line in text.splitlines():
        if line.strip():
            return line.strip()[:120]
    return ""


def detect_flags_for_file(path: Path, content: str) -> Dict[str, Any]:
    flags: Dict[str, Any] = {
        "is_placeholder": False,
        "is_deprecated": False,
        "is_short": False,
        "version_hint": None,
        "reasons": [],
    }

    # Placeholder
    low = content.lower()
    for pat in PLACEHOLDER_PATTERNS:
        if re.search(pat, low):
            flags["is_placeholder"] = True
            flags["reasons"].append(f"placeholder_pattern:{pat}")
            break

    # Deprecated/annulled
    for pat in DEPRECATION_PATTERNS:
        if re.search(pat, low):
            flags["is_deprecated"] = True
            flags["reasons"].append(f"deprecation_pattern:{pat}")
            break

    # Short/likely useless
    if len(normalize_text(content)) < MIN_SUBSTANTIVE_CHARS:
        flags["is_short"] = True
        flags["reasons"].append("too_short")

    # Version hint in filename
    name = path.name.lower()
    m = re.search(r"(v\d+(?:\.\d+)*)|((19|20)\d{2}[-_]?\d{0,2}[-_]?\d{0,2})|\b(old|backup|bak)\b", name)
    if m:
        flags["version_hint"] = m.group(0)
        flags["reasons"].append(f"version_hint:{flags['version_hint']}")

    return flags


def build_reference_index(all_files: List[Path]) -> Dict[str, int]:
    # Count references to each filename across all text files in the repo (code and docs)
    # To keep it cheap and safe, search only common text-bearing files.
    ref_counts: Dict[str, int] = defaultdict(int)

    # Gather text files quickly
    candidates: List[Path] = []
    for p in ROOT.rglob("*"):
        if not p.is_file():
            continue
        if any(part in {"node_modules", ".git", "__pycache__", "venv"} for part in p.parts):
            continue
        if p.suffix.lower() in DOC_EXTS or p.suffix.lower() in {".py", ".yml", ".yaml", ".json", ".toml", ".md"}:
            candidates.append(p)

    names = [f.name for f in all_files]
    pattens = {n: re.compile(re.escape(n), re.IGNORECASE) for n in names}

    for c in candidates:
        try:
            txt = c.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        low = txt.lower()
        for n, pat in pattens.items():
            if pat.search(low):
                ref_counts[n] += 1
    return ref_counts


def compute_similarity(a: str, b: str) -> float:
    return difflib.SequenceMatcher(a=normalize_text(a), b=normalize_text(b)).ratio()


def group_near_duplicates(files: List[Tuple[Path, str]]) -> List[List[Path]]:
    groups: List[List[Path]] = []
    used = set()
    for i, (pi, ci) in enumerate(files):
        if i in used:
            continue
        group = [pi]
        used.add(i)
        for j in range(i + 1, len(files)):
            if j in used:
                continue
            pj, cj = files[j]
            if compute_similarity(ci, cj) >= NEAR_DUP_THRESHOLD:
                group.append(pj)
                used.add(j)
        if len(group) > 1:
            groups.append(group)
    return groups


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser(description="Audit documentation for redundancy and obsolescence")
    ap.add_argument("--apply", action="store_true", help="Apply deletions for files flagged as removable")
    args = ap.parse_args(argv)

    doc_files = iter_doc_files()
    items: List[Dict[str, Any]] = []

    # Preload contents and metadata
    for p in doc_files:
        content = load_text(p)
        title = extract_title(content)
        flags = detect_flags_for_file(p, content)
        items.append({
            "path": str(p.relative_to(ROOT)),
            "name": p.name,
            "size": p.stat().st_size,
            "mtime": p.stat().st_mtime,
            "hash": file_hash(p),
            "title": title,
            "flags": flags,
            "content": content,  # kept temporarily for grouping; removed in JSON dump
        })

    # Exact duplicate detection by hash
    by_hash: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for it in items:
        by_hash[it["hash"]].append(it)

    exact_dups = [v for v in by_hash.values() if len(v) > 1]

    # Near-duplicate grouping
    for it in items:
        it["_norm"] = normalize_text(it.get("content", ""))
    near_groups: List[List[Path]] = group_near_duplicates([(ROOT / it["path"], it.get("content", "")) for it in items])

    # Build reference index
    ref_counts = build_reference_index([ROOT / it["path"] for it in items])

    # Decide recommendations
    recommendations: List[Dict[str, Any]] = []

    # Helper to mark a file for deletion with reasons
    def mark_delete(it: Dict[str, Any], reasons: List[str]):
        recommendations.append({
            "path": it["path"],
            "action": "delete",
            "reasons": reasons,
        })

    # Helper to mark keep
    def mark_keep(it: Dict[str, Any], reasons: List[str]):
        recommendations.append({
            "path": it["path"],
            "action": "keep",
            "reasons": reasons,
        })

    # First, resolve exact duplicates: keep the most recent and referenced one
    handled = set()
    for group in exact_dups:
        # choose keep candidate by: highest ref count, then latest mtime, then largest size
        def key(it):
            return (ref_counts.get(it["name"], 0), it["mtime"], it["size"])
        keep_it = sorted(group, key=key, reverse=True)[0]
        for it in group:
            if it is keep_it:
                mark_keep(it, ["exact_group_keep", "highest_reference_or_latest"])
            else:
                mark_delete(it, ["exact_duplicate", f"duplicate_of:{keep_it['path']}"])
            handled.add(it["path"])

    # Near-duplicate groups: pick one to keep using similar heuristic
    # Flatten groups into path lists for quick membership
    near_group_paths = set()
    for grp in near_groups:
        for p in grp:
            near_group_paths.add(str(p.relative_to(ROOT)))

    # Map path -> item
    item_by_path = {it["path"]: it for it in items}

    processed_near = set()
    for grp in near_groups:
        group_items = [item_by_path[str(p.relative_to(ROOT))] for p in grp]
        def key2(it):
            return (ref_counts.get(it["name"], 0), it["mtime"], it["size"]) 
        keep_it = sorted(group_items, key=key2, reverse=True)[0]
        for it in group_items:
            if it["path"] in handled:
                continue
            if it is keep_it:
                mark_keep(it, ["near_group_keep", "highest_reference_or_latest"])
            else:
                mark_delete(it, ["near_duplicate", f"similar_to:{keep_it['path']}"])
            processed_near.add(it["path"])

    # Singletons and remaining docs: flag placeholders/too short/deprecated/unreferenced
    for it in items:
        if it["path"] in handled or it["path"] in processed_near:
            continue
        flags = it["flags"]
        name = it["name"].lower()
        reasons = []

        # Heuristics
        if flags.get("is_deprecated"):
            reasons.append("deprecated_content")
        if flags.get("is_placeholder"):
            reasons.append("placeholder_content")
        if flags.get("is_short"):
            reasons.append("too_short")
        if flags.get("version_hint"):
            reasons.append("filename_version_hint")

        refs = ref_counts.get(it["name"], 0)
        if refs == 0:
            reasons.append("not_referenced_anywhere")

        # Decide
        if (flags.get("is_placeholder") or flags.get("is_deprecated")) and refs == 0:
            mark_delete(it, reasons or ["low_value_unreferenced"])
        elif flags.get("is_short") and refs == 0:
            # weak delete recommendation
            mark_delete(it, reasons)
        else:
            mark_keep(it, reasons or ["no_issues_detected"])

    # Build JSON report
    json_items = []
    for it in items:
        d = dict(it)
        d.pop("content", None)
        d.pop("_norm", None)
        d["references"] = ref_counts.get(it["name"], 0)
        json_items.append(d)

    report = {
        "summary": {
            "total_docs": len(items),
            "exact_duplicate_groups": len(exact_dups),
            "near_duplicate_groups": len(near_groups),
        },
        "recommendations": recommendations,
        "items": json_items,
    }

    # Save JSON
    with open(ROOT / "docs_audit_report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    # Save Markdown summary
    lines = []
    lines.append("# Documentation Audit Report")
    lines.append("")
    lines.append(f"Total documents scanned: {len(items)}")
    lines.append(f"Exact duplicate groups: {len(exact_dups)}")
    lines.append(f"Near-duplicate groups: {len(near_groups)}")
    lines.append("")

    dels = [r for r in recommendations if r["action"] == "delete"]
    keeps = [r for r in recommendations if r["action"] == "keep"]

    lines.append(f"Proposed deletions: {len(dels)}")
    lines.append(f"Recommended keeps: {len(keeps)}")
    lines.append("")

    if exact_dups:
        lines.append("## Exact Duplicates")
        for group in exact_dups:
            lines.append("- Group:")
            for it in group:
                lines.append(f"  - {it['path']} (refs={ref_counts.get(it['name'], 0)})")
        lines.append("")

    if near_groups:
        lines.append("## Near Duplicates (Similarity >= {:.0%})".format(NEAR_DUP_THRESHOLD))
        for grp in near_groups:
            lines.append("- Group:")
            for p in grp:
                rel = str(p.relative_to(ROOT))
                nm = item_by_path[rel]["name"]
                lines.append(f"  - {rel} (refs={ref_counts.get(nm, 0)})")
        lines.append("")

    if dels:
        lines.append("## Proposed Deletions")
        for r in dels:
            lines.append(f"- {r['path']}: {', '.join(r['reasons'])}")
        lines.append("")

    lines.append("## Recommended Keeps (for clarity)")
    for r in keeps:
        lines.append(f"- {r['path']}: {', '.join(r['reasons']) if r['reasons'] else 'retain'}")

    (ROOT / "docs_audit_report.md").write_text("\n".join(lines), encoding="utf-8")

    print("Documentation audit complete. Reports written to docs_audit_report.json and docs_audit_report.md")

    # Apply deletions if requested
    if args.apply:
        deleted = 0
        for r in recommendations:
            if r["action"] == "delete":
                target = ROOT / r["path"]
                if target.exists():
                    try:
                        target.unlink()
                        deleted += 1
                        print(f"Deleted: {target}")
                    except Exception as e:
                        print(f"Failed to delete {target}: {e}")
        print(f"Applied deletions: {deleted}")

    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
