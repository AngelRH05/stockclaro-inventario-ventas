$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$pythonProyecto = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $pythonProyecto)) {
    Write-Host 'Primero crea el entorno virtual siguiendo README.md.'
    exit 1
}
& $pythonProyecto manage.py runserver 127.0.0.1:8011 --noreload

