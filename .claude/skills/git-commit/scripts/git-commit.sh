#!/bin/bash
# git-commit.sh - Commit with LF line ending enforcement (cross-platform)
# Usage: ./git-commit.sh "commit message"
#
# WikiInsight: 须在仓库根目录执行（含 back_end/ 与 front_end/）。
# 提交前先按改动路径分类，再验证：
#   仅 docs/ 或 .claude/skills/：跳过产品测试
#   后端: source ~/agent_venv/bin/activate && pytest back_end/ -v
#   前端: cd front_end && npm run lint && npm test && npm run build
#
# This script ensures consistent LF line endings across Windows/Linux/Mac
# Works in Git Bash (Windows) and Bash (Linux/macOS)

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_info() { echo -e "${GREEN}[INFO]${NC} $1"; }
print_warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
print_error() { echo -e "${RED}[ERROR]${NC} $1"; }

# Check if commit message is provided
if [ -z "$1" ]; then
    print_error "Commit message is required"
    echo "Usage: $0 \"commit message\""
    exit 1
fi

COMMIT_MSG="$1"

if [ ! -d ".git" ]; then
    print_error "Not a git repository — 请在 WikiInsight 仓库根目录执行"
    exit 1
fi

if [ ! -d "back_end" ] || [ ! -d "front_end" ]; then
    print_warn "当前目录缺少 back_end/ 或 front_end/，可能不在仓库根目录"
fi

print_info "=== Git Commit with LF Normalization ==="
echo ""

# Step 1: Check Git configuration
print_info "Step 1: Checking Git configuration..."

AUTOCRLF=$(git config core.autocrlf)
if [ "$AUTOCRLF" = "true" ]; then
    print_warn "core.autocrlf is set to 'true'"
    print_warn "This conflicts with .gitattributes that enforce LF"
    echo ""
    read -p "Do you want to set core.autocrlf to false? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        git config core.autocrlf false
        print_info "Set core.autocrlf to false"
    else
        print_warn "Skipping autocrlf configuration"
    fi
elif [ -z "$AUTOCRLF" ]; then
    print_warn "core.autocrlf is not set"
    print_info "Setting core.autocrlf to false for LF consistency"
    git config core.autocrlf false
else
    print_info "✓ core.autocrlf is correctly set to: $AUTOCRLF"
fi

EOL=$(git config core.eol)
if [ "$EOL" = "lf" ]; then
    print_info "✓ core.eol is set to: lf"
elif [ -z "$EOL" ]; then
    print_info "core.eol is not set (optional, .gitattributes will override)"
else
    print_warn "core.eol is set to: $EOL (should be 'lf' or unset)"
fi

echo ""

# Step 2: Check .gitattributes
print_info "Step 2: Checking .gitattributes..."

if [ ! -f ".gitattributes" ]; then
    print_warn ".gitattributes not found"
    echo ""
    read -p "Do you want to create .gitattributes with LF rules? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        cat > .gitattributes << 'EOF'
# Auto detect text files and normalize line endings to LF
* text=auto eol=lf

# Explicitly declare text files
*.c text
*.h text
*.py text
*.js text
*.ts text
*.tsx text
*.jsx text
*.json text
*.md text
*.txt text
*.yaml text
*.yml text
*.toml text
*.xml text
*.sh text

# Declare files that will always have CRLF line endings on checkout
*.bat text eol=crlf
*.cmd text eol=crlf
*.ps1 text eol=crlf

# Denote all files that are truly binary and should not be modified
*.png binary
*.jpg binary
*.jpeg binary
*.gif binary
*.ico binary
*.mo binary
*.pdf binary
*.exe binary
*.dll binary
*.so binary
EOF
        print_info "Created .gitattributes with LF rules"
        git add .gitattributes
    fi
else
    if grep -q "eol=lf" .gitattributes; then
        print_info "✓ .gitattributes contains LF rules"
    else
        print_warn ".gitattributes exists but may not have LF rules"
    fi
fi

echo ""

# Step 3: Check for staged changes
print_info "Step 3: Checking for staged changes..."

if [ -z "$(git diff --cached --name-only)" ]; then
    print_warn "No staged changes found"
    echo ""
    read -p "Do you want to stage all changes? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        git add .
        print_info "Staged all changes"
    else
        print_error "Nothing to commit"
        exit 1
    fi
fi

echo ""

# Step 4: Normalize line endings
print_info "Step 4: Normalizing line endings..."
print_info "Running: git add --renormalize ."

git add --renormalize .

print_info "✓ Line endings normalized"

echo ""

# Step 5: Check what will be committed
print_info "Step 5: Reviewing changes..."

echo ""
echo "Files to be committed:"
git diff --cached --name-only
echo ""

print_info "Checking for CRLF files in commit..."
# This is a simple check; on Windows, file command may not be available
if command -v file &> /dev/null; then
    CRLF_FILES=$(git diff --cached --name-only | xargs file 2>/dev/null | grep "CRLF" | grep -v "\.bat$\|\.cmd$\|\.ps1$" || true)
    if [ -n "$CRLF_FILES" ]; then
        print_warn "Found files with CRLF (excluding .bat, .cmd, .ps1):"
        echo "$CRLF_FILES" | grep -v "\.bat$\|\.cmd$\|\.ps1$" || true
        echo ""
        read -p "Continue with commit anyway? (y/n) " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            print_info "Commit cancelled"
            exit 0
        fi
    else
        print_info "✓ No unexpected CRLF files found"
    fi
else
    print_warn "'file' command not available, skipping CRLF check"
fi

echo ""

# Step 6: Commit
print_info "Step 6: Committing changes..."
echo ""
git commit -m "$COMMIT_MSG"

if [ $? -eq 0 ]; then
    echo ""
    print_info "✓ Commit successful!"
    echo ""
    print_info "Commit details:"
    git log -1 --oneline
    echo ""
    print_info "To push changes: git push"
else
    print_error "Commit failed"
    exit 1
fi
