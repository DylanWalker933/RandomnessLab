param([string]$BuildPython = '')
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    if (!$BuildPython) {
        $venv = Join-Path $env:TEMP 'RandomnessLab-build-env'
        $BuildPython = Join-Path $venv 'Scripts/python.exe'
        if (!(Test-Path -LiteralPath $BuildPython)) {
            python -m venv $venv
            if ($LASTEXITCODE -ne 0) { throw 'Could not create the build environment' }
        }
        & $BuildPython -m pip install -r requirements.txt
        if ($LASTEXITCODE -ne 0) { throw 'Could not install the build dependencies' }
    }
    & $BuildPython -m PyInstaller --noconfirm --clean --onefile --windowed --name RandomnessLab --exclude-module torch --exclude-module matplotlib --exclude-module pandas --exclude-module pytest main.py
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed with exit code $LASTEXITCODE" }
    & $BuildPython -m package_release
    if ($LASTEXITCODE -ne 0) { throw 'Could not create the release archive' }
} finally {
    Pop-Location
}
