#!/bin/bash
# verify-lf.sh - Verify LF line endings in the repository
# Usage: ./verify-lf.sh

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_info() { echo -e "${GREEN}[INFO]${NC} $1"; }
print_warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
print_error() { echo -e "${RED}[ERROR]${NC} $1"; }

print_info "=== LF Line Ending Verification ==="
echo ""

# Check if we're in a git repository
if [ ! -d ".git" ]; then
    print_error "Not a git repository"
    exit 1
fi

# WikiInsight: 提示应在仓库根目录执行
if [ ! -d "back_end" ] || [ ! -d "front_end" ]; then
    print_warn "当前目录缺少 back_end/ 或 front_end/，可能不在 WikiInsight 仓库根目录"
fi

# Get list of tracked files
TRACKED_FILES=$(git ls-files)

if [ -z "$TRACKED_FILES" ]; then
    print_warn "No tracked files found"
    exit 0
fi

print_info "Found $(echo "$TRACKED_FILES" | wc -l) tracked files"
echo ""

# Check if 'file' command is available
if ! command -v file &> /dev/null; then
    print_warn "'file' command not available"
    print_warn "This script requires the 'file' command to detect line endings"
    print_warn "Install it via: apt install file (Linux) or use Git Bash/WSL (Windows)"
    echo ""
    print_info "Falling back to basic checks..."
    echo ""

    # Basic check: look for CRLF in files (not very reliable)
    print_warn "Basic check: Searching for potential CRLF patterns..."
    CANDIDATES=$(echo "$TRACKED_FILES" | grep -E "\.(py|js|ts|jsx|tsx|c|h|cpp|hpp|java|go|rs|sh|yml|yaml|json|md|txt|xml|toml)$" || true)

    if [ -n "$CANDIDATES" ]; then
        echo "$CANDIDATES" | while read -r file; do
            if [ -f "$file" ]; then
                # Check for CRLF pattern (simple heuristic)
                if grep -q $'\r' "$file" 2>/dev/null; then
                    # Check if it's not a file that should be CRLF
                    if ! echo "$file" | grep -qE "\.(bat|cmd|ps1)$"; then
                        print_warn "Potential CRLF: $file"
                    fi
                fi
            fi
        done
    fi

    echo ""
    print_info "Basic check complete"
    print_info "For accurate results, install 'file' command and re-run"
    exit 0
fi

# Use 'file' command to detect line endings
print_info "Scanning files for line endings..."
echo ""

CRLF_COUNT=0
LF_COUNT=0
BINARY_COUNT=0
INTENTIONAL_CRLF_COUNT=0

echo "$TRACKED_FILES" | while read -r file; do
    if [ -f "$file" ]; then
        FILE_INFO=$(file "$file" 2>/dev/null || echo "unknown")

        if echo "$FILE_INFO" | grep -q "CRLF"; then
            # Check if it's a file that should be CRLF (.bat, .cmd, .ps1)
            if echo "$file" | grep -qE "\.(bat|cmd|ps1)$"; then
                print_info "✓ Intentional CRLF: $file"
                INTENTIONAL_CRLF_COUNT=$((INTENTIONAL_CRLF_COUNT + 1))
            else
                print_error "✗ Unexpected CRLF: $file"
                CRLF_COUNT=$((CRLF_COUNT + 1))
            fi
        elif echo "$FILE_INFO" | grep -q "LF"; then
            LF_COUNT=$((LF_COUNT + 1))
        elif echo "$FILE_INFO" | grep -q "binary"; then
            BINARY_COUNT=$((BINARY_COUNT + 1))
        fi
    fi
done

echo ""
print_info "=== Summary ==="
echo ""
echo "LF files: $LF_COUNT"
echo "Binary files: $BINARY_COUNT"
echo "Intentional CRLF files (.bat, .cmd, .ps1): $INTENTIONAL_CRLF_COUNT"
echo "Unexpected CRLF files: $CRLF_COUNT"
echo ""

if [ $CRLF_COUNT -gt 0 ]; then
    print_error "Found $CRLF_COUNT files with unexpected CRLF line endings"
    echo ""
    print_info "To fix, run:"
    echo "  git config core.autocrlf false"
    echo "  git add --renormalize ."
    echo "  git commit -m \"Normalize line endings to LF\""
    echo ""
    exit 1
else
    print_info "✓ All files have correct line endings!"
    echo ""
    print_info "Repository is compliant with LF-only policy"
    exit 0
fi
