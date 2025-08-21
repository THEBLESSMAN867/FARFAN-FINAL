#!/bin/bash
# 
# Shell script to generate MD5 hashes for all Python files in the FARFAN project
# Recursively traverses subdirectories and outputs to file_hashes.txt for change tracking.
#

set -euo pipefail

# Default root directory is current directory
ROOT_DIR="${1:-.}"
OUTPUT_FILE="$ROOT_DIR/file_hashes.txt"

# Check if root directory exists
if [ ! -d "$ROOT_DIR" ]; then
    echo "Error: $ROOT_DIR is not a valid directory" >&2
    exit 1
fi

# Create output file with header
cat > "$OUTPUT_FILE" << EOF
# MD5 hashes for Python files in FARFAN project
# Generated on: $(date)
# Format: <hash> <file_path>

EOF

# Initialize counters
processed_count=0
error_count=0

# Find all Python files and process them
while IFS= read -r -d '' file; do
    # Get relative path from root directory
    relative_path="${file#$ROOT_DIR/}"
    
    # Calculate MD5 hash
    if hash=$(md5sum "$file" 2>/dev/null | cut -d' ' -f1); then
        echo "$hash  $relative_path" >> "$OUTPUT_FILE"
        ((processed_count++))
    else
        echo "# ERROR: Could not read $relative_path" >> "$OUTPUT_FILE"
        echo "Warning: Could not read $file" >&2
        ((error_count++))
    fi
done < <(find "$ROOT_DIR" -name "*.py" -type f -print0 | sort -z)

echo "Successfully processed $processed_count Python files"
if [ $error_count -gt 0 ]; then
    echo "Warning: $error_count files could not be processed due to permission or I/O errors"
fi
echo "Hashes written to: $OUTPUT_FILE"