# AIBOT Global Stock Research Windows launcher; no automatic downloads or account changes.
param([Parameter(ValueFromRemainingArguments = $true)][string[]]$ToolArgs)
$ErrorActionPreference = 'Stop'
$scriptPath = Join-Path $PSScriptRoot 'stock.py'
if (Get-Command py -ErrorAction SilentlyContinue) {
    & py -3 $scriptPath @ToolArgs
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    & python $scriptPath @ToolArgs
} else {
    Write-Error '未检测到 Python 3.11+。请先安装 Python，确保勾选 PATH 或 Python Launcher。'
    exit 3
}
exit $LASTEXITCODE
