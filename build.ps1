param([string]$BuildPython='python', [switch]$Installer)
& "$PSScriptRoot/tools/desktop.ps1" -Python $BuildPython -Installer:$Installer
