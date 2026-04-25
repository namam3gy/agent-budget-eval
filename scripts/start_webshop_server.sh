#!/usr/bin/env bash
# Start the WebShop FastAPI bridge with the right JAVA_HOME / PATH so
# pyserini can find the JVM. Foreground by default; pass `&` to background.
set -euo pipefail
WEBSHOP_DIR="${WEBSHOP_DIR:-/mnt/ddn/prod-runs/thyun.park/src/WebShop}"
JDK_DIR="${JDK_DIR:-jdk-11}"
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
exec env \
  JAVA_HOME="$WEBSHOP_DIR/$JDK_DIR" \
  PATH="$WEBSHOP_DIR/$JDK_DIR/bin:$PATH" \
  "$WEBSHOP_DIR/.venv/bin/python" "$PROJECT_ROOT/scripts/webshop_server.py" "$@"
