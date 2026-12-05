# SPDX-License-Identifier: MIT

<#
.SYNOPSIS
Runs `claude plugin eval` billed to the eval API key, then removes the key from
the environment.

.DESCRIPTION
Each eval run is a `claude -p` child, and `-p` always uses ANTHROPIC_API_KEY
when it is set. This script sets the key for this process only, passes every
argument through to `claude plugin eval .`, and removes the variable in a
finally block, so the key never outlives the eval, even when the eval fails or
is interrupted. The key is never printed.

CUPID_EVAL_KEY_FILE is required. It names a file that holds only the key. The
script stops before running anything when the variable is not set or the file
does not exist.

.EXAMPLE
$env:CUPID_EVAL_KEY_FILE = '<path to the file that holds the eval API key>'
./evals/run-eval.ps1 --case t1-csharp-invoice-number --runs 1 --ablation none --allow-tools Write Edit --no-publish --model claude-opus-5-5 --judge-model claude-sonnet-5-5
#>
param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]] $EvalArgs
)

$ErrorActionPreference = 'Stop'
if (-not $env:CUPID_EVAL_KEY_FILE) {
    throw 'Set CUPID_EVAL_KEY_FILE to the path of a file that holds only the eval API key.'
}
$keyFile = $env:CUPID_EVAL_KEY_FILE
$pluginRoot = Split-Path -Parent $PSScriptRoot

if (-not (Test-Path -LiteralPath $keyFile -PathType Leaf)) {
    throw "CUPID_EVAL_KEY_FILE does not name an existing file: $keyFile"
}

try {
    $env:ANTHROPIC_API_KEY = (Get-Content -Raw $keyFile).Trim()
    Push-Location $pluginRoot
    & claude plugin eval . --trust-plugin @EvalArgs
    $evalExit = $LASTEXITCODE
}
finally {
    Pop-Location -ErrorAction SilentlyContinue
    Remove-Item Env:ANTHROPIC_API_KEY -ErrorAction SilentlyContinue
}

exit $evalExit
