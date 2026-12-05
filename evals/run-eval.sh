#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
#
# Runs `claude plugin eval` billed to the eval API key. The key is set only in
# the environment of the eval command and is never printed.
# CUPID_EVAL_KEY_FILE names a file that holds only the key.
#
# Example:
#   CUPID_EVAL_KEY_FILE=<path> evals/run-eval.sh --case <glob> --runs 1 --ablation none ...
set -euo pipefail
: "${CUPID_EVAL_KEY_FILE:?Set CUPID_EVAL_KEY_FILE to the path of a file that holds only the eval API key.}"
if [ ! -f "$CUPID_EVAL_KEY_FILE" ]; then
  echo "CUPID_EVAL_KEY_FILE does not name an existing file." >&2
  exit 1
fi
cd "$(dirname "$0")/.."
ANTHROPIC_API_KEY="$(tr -d '[:space:]' < "$CUPID_EVAL_KEY_FILE")" \
  claude plugin eval . --trust-plugin "$@"
