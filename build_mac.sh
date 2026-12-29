#!/bin/bash
# Build dist/Raptor.app and a zip of it. Run on macOS, see BUILDING.txt.
set -euo pipefail
cd "$(dirname "$0")"

[ "$(uname -s)" = Darwin ] || { echo "This script must run on macOS." >&2; exit 1; }
for tool in ffmpeg ffprobe deno; do
    command -v "$tool" >/dev/null || { echo "$tool missing: brew install ffmpeg deno" >&2; exit 1; }
done

PYTHON="${PYTHON:-python3}"
"$PYTHON" -c "import tkinter" || { echo "tkinter missing: brew install python-tk" >&2; exit 1; }
[ -d .venv ] || "$PYTHON" -m venv .venv
.venv/bin/python -m pip install -r requirements-build.txt
.venv/bin/python -m PyInstaller --noconfirm --clean Raptor.spec

# The bundled tools must start and must not depend on Homebrew's folders.
BIN=dist/Raptor.app/Contents/Frameworks/bin
"$BIN/ffmpeg" -version | sed -n 1p
"$BIN/ffprobe" -version | sed -n 1p
"$BIN/deno" --version
for tool in ffmpeg ffprobe deno; do
    if otool -L "$BIN/$tool" | grep -E '/opt/homebrew|/usr/local'; then
        echo "$tool still links to Homebrew libraries" >&2; exit 1
    fi
done
codesign --verify --deep dist/Raptor.app

ZIP="dist/Raptor-macos-$(uname -m).zip"
rm -f "$ZIP"
ditto -c -k --keepParent dist/Raptor.app "$ZIP"
echo "Done: dist/Raptor.app and $ZIP"
