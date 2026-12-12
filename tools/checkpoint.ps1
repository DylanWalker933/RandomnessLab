param([string]$Notes,[switch]$Installer,[switch]$ReuseEngine)
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$venv="$env:TEMP/RandomnessLab-build-env/Scripts/python.exe"
if (!(Test-Path $venv)) { $venv='python' }
./tools/desktop.ps1 -Python $venv -Installer:$Installer -ReuseEngine:$ReuseEngine
node tools/smoke.mjs
node tools/ui.mjs
./tools/archive.ps1 -Notes $Notes -Installer:$Installer
