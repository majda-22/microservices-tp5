#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
for f in .runtime/*.pid;do [ -f "$f" ] || continue;kill "$(cat "$f")" 2>/dev/null || true;rm -f "$f";done
docker compose down
