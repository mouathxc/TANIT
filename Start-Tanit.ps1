[CmdletBinding()]
param([switch]$Rebuild)
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath $PSScriptRoot
try {
    if ($Rebuild -or !(Test-Path -LiteralPath 'frontend/dist/index.html')) {
        npm.cmd --prefix frontend run build
        if ($LASTEXITCODE -ne 0) { throw 'TANIT production build failed.' }
    }
    Write-Host 'TANIT  http://127.0.0.1:8765/    API  http://127.0.0.1:8765/docs'
    & .\.venv\Scripts\python.exe -m uvicorn backend.main:local --factory --host 127.0.0.1 --port 8765 --workers 1
    if ($LASTEXITCODE -ne 0) { throw 'TANIT server exited with an error.' }
} finally {
    Pop-Location
}
