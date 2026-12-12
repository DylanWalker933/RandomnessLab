param([Parameter(Mandatory)][string]$Notes,[string]$Root='E:\BigCreate\versions',[switch]$Installer)
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
Set-Location "$PSScriptRoot/.."
$ver = 'v'+ (Get-Content src-tauri/tauri.conf.json -Raw | ConvertFrom-Json).version
if ($ver -notmatch '^v2\.\d+\.\d+(-[a-z]+\.\d+)?$') {throw 'Invalid version'}
$folder = Join-Path $Root $ver
if (Test-Path $folder) { throw "Already archived $ver" }
$dist = "$folder/artifacts/$ver/dist"
$release = 'src-tauri/target/release'
if (!(Test-Path "$release/engine/lab-engine.exe")) {throw 'Build desktop first'}
git diff --check
git add -- .
git commit -m "$ver $Notes"
New-Item -Type Directory -Path $dist | Out-Null
git archive --format=zip -o "$folder/source.zip" HEAD
Copy-Item "$release/RandomnessLab.exe" $dist
Copy-Item -Recurse "$release/engine" $dist
Copy-Item -LiteralPath '快速开始.txt' -Destination $dist
tar.exe -a -cf "$dist/RandomnessLab-$ver.zip" -C $dist RandomnessLab.exe engine 快速开始.txt
if ($Installer) { Copy-Item -LiteralPath "$release/bundle/nsis/RandomnessLab_$($ver.Substring(1))_x64-setup.exe" -Destination $dist }
$hashes = Get-FileHash "$dist/*.zip","$folder/source.zip","$dist/*.exe" | ForEach-Object { "$($_.Hash)  $(Split-Path $_.Path -Leaf)" }
@("RandomnessLab $ver",$Notes,(git rev-parse HEAD),'SHA-256')+$hashes | Set-Content -Encoding UTF8 -LiteralPath "$folder/版本记录.txt"
Get-Content "$folder/版本记录.txt"
