$ErrorActionPreference = "Stop"

$python = ".\.venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    throw "No se encontro .venv. Crea el entorno virtual e instala requirements.txt primero."
}

& $python -m PyInstaller --noconfirm --clean Markdown-All.spec

if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

if (Get-Command ie4uinit.exe -ErrorAction SilentlyContinue) {
    ie4uinit.exe -show | Out-Null
}
Write-Host "Compilacion completada: dist\Markdown-All.exe"
