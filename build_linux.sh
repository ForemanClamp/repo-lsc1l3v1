#!/usr/bin/env bash
# Build IELTS Vocabulary Studio for Linux using PyInstaller.
set -e

echo "=== Creating / activating virtual environment ==="
if [ ! -d ".venv" ]; then
    python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate

echo "=== Installing dependencies ==="
python -m pip install --upgrade pip
pip install -r requirements.txt

echo "=== Building with PyInstaller ==="
pyinstaller --noconfirm --clean IELTS_Vocabulary_Studio.spec

echo ""
echo "Build complete. Launch by double-clicking (or running):"
echo "  ./dist/IELTS Vocabulary Studio/IELTS Vocabulary Studio"
