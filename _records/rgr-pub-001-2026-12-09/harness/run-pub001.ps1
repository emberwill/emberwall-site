param(
    [Parameter(Mandatory = $true)][string]$Command,
    [Parameter(ValueFromRemainingArguments = $true)][string[]]$Arguments
)
$ErrorActionPreference = 'Stop'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONIOENCODING = 'utf-8'
$taskTempPath = Join-Path $PSScriptRoot 'work\tmp'
New-Item -ItemType Directory -Force -Path $taskTempPath | Out-Null
$env:TEMP = $taskTempPath
$env:TMP = $taskTempPath
Push-Location $PSScriptRoot
try {
    python -B (Join-Path $PSScriptRoot 'runtime_k.py') harness $Command @Arguments
    $taskExitCode = $LASTEXITCODE
} finally {
    Pop-Location
}
exit $taskExitCode
