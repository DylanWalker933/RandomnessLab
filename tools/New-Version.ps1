[CmdletBinding()]
param(
    [Parameter(Mandatory, Position = 0)]
    [ValidatePattern('^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?$')]
    [string]$Version,

    [string]$BaseRef = 'main'
)

$ErrorActionPreference = 'Stop'

$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$versionsPath = Join-Path $root 'versions'
$versionPath = Join-Path $versionsPath "v$Version"
$branch = "release/v$Version"

if (Test-Path -LiteralPath $versionPath) {
    throw "Version worktree already exists: $versionPath"
}

& git -C $root rev-parse --verify --quiet $BaseRef
if ($LASTEXITCODE -ne 0) {
    throw "Unknown Git revision: $BaseRef"
}

& git -C $root show-ref --verify --quiet "refs/heads/$branch"
if ($LASTEXITCODE -eq 0) {
    throw "Branch already exists: $branch"
}

New-Item -ItemType Directory -Force -Path $versionsPath | Out-Null
& git -C $root worktree add -b $branch $versionPath $BaseRef
if ($LASTEXITCODE -ne 0) {
    throw "Could not create version worktree: $versionPath"
}

Write-Host "Created $versionPath on branch $branch from $BaseRef"
Write-Host "Next: Set-Location '$versionPath'"
