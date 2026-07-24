#!/bin/bash
set -euo pipefail

# Check for accidental secrets in tracked files
# Runs before deploy to ensure no .env content leaked into source.

RED='\033[0;31m'
GREEN='\033[0;32m'
NC='\033[0m'

FAIL=0

echo "Scanning tracked files for secrets patterns..."

# Suspicious patterns that should NEVER appear in tracked source files
PATTERNS=(
    'nvapi-[a-zA-Z0-9_-]{20,}'
    'sk-[a-zA-Z0-9]{20,}'
    'ghp_[a-zA-Z0-9]{36}'
    'gho_[a-zA-Z0-9]{36}'
    'ghu_[a-zA-Z0-9]{36}'
    'xox[bpras]-[0-9a-zA-Z-]{10,}'
    'AIza[0-9A-Za-z_-]{35}'
    'ya29\.[0-9A-Za-z_-]+'
    'AKIA[0-9A-Z]{16}'
)

# Files that are allowed to contain placeholder secrets
ALLOWLIST='\.env\.example|\.env\.production\.example|Makefile|\.gitignore|README'

for pattern in "${PATTERNS[@]}"; do
    matches=$(git grep -En "$pattern" -- ':!.env' ':!.env.production' ':!.env.example' ':!*.example' ':!*README*' ':!Makefile' ':!.gitignore' 2>/dev/null || true)
    if [ -n "$matches" ]; then
        echo -e "${RED}WARNING: Potential secret match for pattern: $pattern${NC}"
        echo "$matches"
        FAIL=1
    fi
done

if [ "$FAIL" -eq 0 ]; then
    echo -e "${GREEN}No secrets found in tracked files.${NC}"
else
    echo -e "${RED}Potential secrets detected. Review above before committing.${NC}"
    exit 1
fi
