#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
[[ -f .runtime/pid ]] || exit 0
pid=$(cat .runtime/pid)
if [[ "$pid" =~ ^[0-9]+$ ]] && [[ -r "/proc/$pid/cmdline" ]] && tr '\0' ' ' < "/proc/$pid/cmdline" | grep -Fq 'uvicorn backend.api:app' && [[ "$(readlink "/proc/$pid/cwd")" == "$PWD" ]]; then kill "$pid"; fi
rm -f .runtime/pid .runtime/url
