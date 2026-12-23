#!/bin/bash
# Cloud sessions: install the pinned OpenSpec CLI so tools/check.sh runs. Blender is installed when a build needs it.
set -euo pipefail
[ "${CLAUDE_CODE_REMOTE:-}" = "true" ] || exit 0
V=1.14.0
[ "$(openspec --version 2>/dev/null)" = "$V" ] || npm install -g "@fission-ai/openspec@$V" >/dev/null 2>&1 || echo "OpenSpec did not install" >&2
