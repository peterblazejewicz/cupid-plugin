#!/usr/bin/env bash
# Clone the pinned agent-framework checkout into the run's workspace.
# The scaffold runs with HOME set to the run's own home, so find the user's real home.
set -euo pipefail
pin=567e4d458b59b83ac9b19088a43a2853094c6df1
home="$(getent passwd "$(id -un)" | cut -d: -f6)"
src="$home/develop/agent-framework"
test "$(git -C "$src" rev-parse HEAD)" = "$pin"
test -z "$(git -C "$src" status --porcelain)"
git clone -q --depth 1 "file://$src" .
test "$(git rev-parse HEAD)" = "$pin"
