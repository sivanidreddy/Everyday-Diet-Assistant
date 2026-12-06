$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot
if (!(Test-Path '.venv\Scripts\python.exe')) { python -m venv .venv }
$requirements = if (Test-Path 'backend\requirements.lock.txt') { 'backend\requirements.lock.txt' } else { 'backend\requirements.txt' }
& .\.venv\Scripts\python.exe -m pip install -r $requirements
if ($LASTEXITCODE -ne 0) { throw 'Python dependency installation failed.' }
Push-Location frontend
try { npm.cmd ci; if ($LASTEXITCODE -ne 0) { throw 'Frontend dependency installation failed.' } } finally { Pop-Location }
ollama pull qwen3:4b-instruct
if ($LASTEXITCODE -ne 0) { throw 'Chat model download failed.' }
ollama pull nomic-embed-text:v1.5
if ($LASTEXITCODE -ne 0) { throw 'Embedding model download failed.' }
Write-Output 'Ready. Start Docker Desktop, then run .\scripts\start.ps1'
