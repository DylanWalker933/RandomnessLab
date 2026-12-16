param([switch]$ReuseEngine, [switch]$Installer, [string]$Python='python')
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
Set-Location "$PSScriptRoot/.."
. ./tools/build-env.ps1
if (!$ReuseEngine) {
    $data = (Resolve-Path 'rnglab/data').Path
    & $Python -m PyInstaller --log-level WARN --noconfirm --onedir --console --name lab-engine --add-data "${data};rnglab/data" --distpath artifacts/runtime --specpath artifacts --workpath artifacts/build --exclude-module tkinter --exclude-module torch --exclude-module matplotlib --exclude-module pandas --exclude-module pytest sidecar.py
    New-Item -Type Directory -Force src-tauri/engine | Out-Null
    Copy-Item -Recurse -Force artifacts/runtime/lab-engine/* src-tauri/engine/
}
if ($Installer) { npm.cmd run tauri -- build --bundles nsis }
else {
    npm.cmd run build
    cargo build --release --locked --features custom-protocol --manifest-path src-tauri/Cargo.toml
}
