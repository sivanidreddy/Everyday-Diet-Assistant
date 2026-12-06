param([switch]$TestInstance)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot
$pythonPath = Join-Path $projectRoot '.venv\Scripts\python.exe'
if (!(Test-Path -LiteralPath $pythonPath)) { throw 'Run scripts\setup.ps1 first.' }
docker compose up -d --wait
if ($LASTEXITCODE -ne 0) { throw 'Start Docker Desktop, then retry.' }
& $pythonPath -m alembic -c backend/alembic.ini upgrade head
if ($LASTEXITCODE -ne 0) { throw 'Database migration failed.' }
New-Item -ItemType Directory -Path '.local' -Force | Out-Null
$apiPort = if ($TestInstance) { 8001 } else { 8000 }
if ($TestInstance) { $env:LOCAL_USER_ID = 'browser-test-user' }
$listener = Get-NetTCPConnection -LocalPort $apiPort -State Listen -ErrorAction SilentlyContinue
if (!$listener) {
  $backendProcess = Start-Process -FilePath $pythonPath -ArgumentList @('-m','uvicorn','app.main:app','--app-dir','backend','--host','127.0.0.1','--port',"$apiPort") -WorkingDirectory $projectRoot -WindowStyle Hidden -PassThru -RedirectStandardOutput ".local\api-$apiPort.log" -RedirectStandardError ".local\api-$apiPort.err.log"
  $backendProcess.Id | Set-Content ".local\api-$apiPort.pid"
}
for ($attempt = 0; $attempt -lt 30; $attempt++) {
  try { Invoke-RestMethod "http://127.0.0.1:$apiPort/api/v1/health" -TimeoutSec 4 | Out-Null; break }
  catch { if ($attempt -eq 29) { throw "API did not start. Read .local\api-$apiPort.err.log" }; Start-Sleep -Seconds 1 }
}
if ($TestInstance) { Remove-Item Env:LOCAL_USER_ID; Write-Output 'Test API: http://127.0.0.1:8001'; exit }
$frontendListener = Get-NetTCPConnection -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue
if (!$frontendListener) {
  $nodePath = (Get-Command node.exe).Source
  $frontendProcess = Start-Process -FilePath $nodePath -ArgumentList @('node_modules/vite/bin/vite.js','--host','127.0.0.1') -WorkingDirectory (Join-Path $projectRoot 'frontend') -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $projectRoot '.local\web.log') -RedirectStandardError (Join-Path $projectRoot '.local\web.err.log')
  $frontendProcess.Id | Set-Content '.local\web.pid'
}
Write-Output 'Everyday: http://127.0.0.1:5173'
Write-Output 'API docs: http://127.0.0.1:8000/docs'
