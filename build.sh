#!/usr/bin/env bash
# build.sh -- Build standalone executable for oral-math-practice
#
# Prerequisites:
#   pip install pyinstaller
#
# Usage:
#   bash build.sh           # Build executable
#   bash build.sh --clean   # Clean and rebuild
#
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
DIST_DIR="$PROJECT_DIR/dist"
BUILD_DIR="$PROJECT_DIR/build"
SPEC_FILE="$PROJECT_DIR/oral-math-practice.spec"

clean() {
    echo "[CLEAN] Removing build artifacts..."
    rm -rf "$DIST_DIR" "$BUILD_DIR"
    find "$PROJECT_DIR" -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
    echo "[CLEAN] Done."
}

if [[ "${1:-}" == "--clean" ]]; then
    clean
    exit 0
fi

echo "================================================"
echo "  口算练习软件 - 可执行程序构建脚本"
echo "================================================"
echo ""

# Check Python
echo "[CHECK] Python version..."
python3 --version

# Check PyInstaller
if ! python3 -c "import PyInstaller" 2>/dev/null; then
    echo "[INSTALL] Installing PyInstaller..."
    pip3 install pyinstaller
fi

# Ensure data directory exists
mkdir -p "$PROJECT_DIR/data/exercise_books"
mkdir -p "$PROJECT_DIR/data/practice_records"

# Run tests first
echo ""
echo "[TEST] Running test suite..."
python3 -m pytest "$PROJECT_DIR/tests/" -q --tb=short

# Build
echo ""
echo "[BUILD] Building standalone executable..."
cd "$PROJECT_DIR"
python3 -m PyInstaller \
    --name "oral-math-practice" \
    --add-data "data:data" \
    --console \
    --clean \
    --noconfirm \
    src/main.py

echo ""
echo "================================================"
echo "  [SUCCESS] Build complete!"
echo "  Executable: $DIST_DIR/oral-math-practice/oral-math-practice"
echo ""
echo "  To distribute: copy the entire dist/oral-math-practice/ folder"
echo "  to the target machine and run ./oral-math-practice"
echo "================================================"
