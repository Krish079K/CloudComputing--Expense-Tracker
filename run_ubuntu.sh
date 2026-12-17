#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

PORT="${PORT:-8080}"
echo "Starting Cloud-Based Expense Tracker on http://localhost:${PORT} ..."
python3 app.py
