# Launch from any working directory. Stop with Ctrl+C.
$ErrorActionPreference = 'Stop'
$TerminalPython = if ($env:AQ_TERMINAL_PYTHON) { $env:AQ_TERMINAL_PYTHON } else { 'python' }
Push-Location (Join-Path $PSScriptRoot '..')
try {
    & $TerminalPython -m azworxquant.v6.terminal @args
    $ExitCode = $LASTEXITCODE
} finally {
    Pop-Location
}
exit $ExitCode
