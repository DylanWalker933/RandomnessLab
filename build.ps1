param(
    [string]$BuildPython = '',
    [string]$Version = ''
)
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    if (!$Version) {
        $catalog = Get-Content -Raw -LiteralPath (Join-Path $PSScriptRoot 'rnglab/catalog.py')
        $versionMatch = [regex]::Match($catalog, '(?m)^VERSION\s*=\s*"([^"]+)"')
        if (!$versionMatch.Success) {
            throw 'Could not read VERSION from rnglab/catalog.py'
        }
        $Version = $versionMatch.Groups[1].Value
    }
    $Version = $Version -replace '^v', ''
    if ($Version -notmatch '^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?$') {
        throw "Invalid version: $Version"
    }

    $artifactRoot = Join-Path $PSScriptRoot (Join-Path 'artifacts' "v$Version")
    $workPath = Join-Path $artifactRoot 'build'
    $distPath = Join-Path $artifactRoot 'dist'
    $assetsPath = Join-Path $PSScriptRoot 'assets'
    $iconPath = Join-Path $assetsPath 'RandomnessLab.ico'
    if (!(Test-Path -LiteralPath $iconPath)) {
        throw "Missing application icon: $iconPath"
    }
    New-Item -ItemType Directory -Force -Path $workPath, $distPath | Out-Null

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
    & $BuildPython -m PyInstaller --noconfirm --clean --onefile --windowed --name RandomnessLab --icon $iconPath --add-data "$assetsPath;assets" --distpath $distPath --workpath $workPath --specpath $artifactRoot --exclude-module torch --exclude-module matplotlib --exclude-module pandas --exclude-module pytest main.py
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed with exit code $LASTEXITCODE" }
    & $BuildPython package_release.py --dist $distPath --archive-name "RandomnessLab-v$Version.zip"
    if ($LASTEXITCODE -ne 0) { throw 'Could not create the release archive' }
    Write-Host "Build artifacts: $distPath"
} finally {
    Pop-Location
}
