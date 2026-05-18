#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET_DIR="$HOME/.local/bin"

mkdir -p "$TARGET_DIR"
cp "$SCRIPT_DIR/envdiff.py" "$TARGET_DIR/envdiff"
chmod +x "$TARGET_DIR/envdiff"

echo "Installed envdiff to $TARGET_DIR/envdiff"

if ! echo "$PATH" | tr ':' '\n' | grep -qx "$TARGET_DIR"; then
    echo "Note: $TARGET_DIR is not in your PATH."
    echo "Add this to your shell profile:"
    echo "  export PATH=\"\$HOME/.local/bin:\$PATH\""
fi
