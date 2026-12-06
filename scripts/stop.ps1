$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot
foreach ($name in @('web','api-8000','api-8001')) {
  $pidFile = Join-Path $projectRoot ".local\$name.pid"
  if (Test-Path -LiteralPath $pidFile) {
    $servicePid = [int](Get-Content -LiteralPath $pidFile)
    $serviceProcess = Get-CimInstance Win32_Process -Filter "ProcessId=$servicePid" -ErrorAction SilentlyContinue
    if ($serviceProcess -and (($serviceProcess.ExecutablePath -like "$projectRoot\*") -or ($serviceProcess.Name -eq 'node.exe' -and $serviceProcess.CommandLine -like '*node_modules/vite/bin/vite.js*'))) {
      Stop-Process -Id $servicePid
    }
    Remove-Item -LiteralPath $pidFile
  }
}
docker compose stop
Write-Output 'App stopped. Database volume and local models are preserved.'
