#!/usr/bin/env bash
# Backwards-compatible entry point for the generic ISO inspector/builder.
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
exec "$ROOT/tools/build-from-iso.sh" "$@"
