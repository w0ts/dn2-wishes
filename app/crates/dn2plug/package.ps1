# Windows: build Wishes as VST3 and CLAP, with dn2d.exe where the plugin looks for it (src/locate.rs). Not signed.
#   package.ps1            -> target\dist\Wishes.vst3 (a folder), target\dist\CLAP\{Wishes.clap, dn2d.exe}
#   package.ps1 -Install   -> also into this user's plugin folders (%LOCALAPPDATA%\Programs\Common\{VST3,CLAP})
param([switch]$Install)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
# the bundler looks in .\target only
$env:CARGO_TARGET_DIR = $null
$target = "target"

function Run([string]$exe, [string[]]$arguments) {
    & $exe @arguments
    if ($LASTEXITCODE -ne 0) { throw "$exe $arguments failed: $LASTEXITCODE" }
}

Run cargo @("xtask", "bundle", "dn2plug", "--release")
Run cargo @("build", "--release", "-p", "dn2d", "--bin", "dn2d")

$dist = Join-Path $target "dist"
if (Test-Path $dist) { Remove-Item -Recurse -Force $dist }
New-Item -ItemType Directory -Force (Join-Path $dist "CLAP") | Out-Null
$helper = Join-Path $target "release\dn2d.exe"
Copy-Item -Recurse (Join-Path $target "bundled\Wishes.vst3") (Join-Path $dist "Wishes.vst3")
New-Item -ItemType Directory -Force (Join-Path $dist "Wishes.vst3\Contents\Helpers") | Out-Null
Copy-Item $helper (Join-Path $dist "Wishes.vst3\Contents\Helpers\dn2d.exe")
Copy-Item (Join-Path $target "bundled\Wishes.clap") (Join-Path $dist "CLAP\Wishes.clap")
Copy-Item $helper (Join-Path $dist "CLAP\dn2d.exe")

if ($Install) {
    $common = Join-Path $env:LOCALAPPDATA "Programs\Common"
    New-Item -ItemType Directory -Force (Join-Path $common "VST3"), (Join-Path $common "CLAP") | Out-Null
    $vst3 = Join-Path $common "VST3\Wishes.vst3"
    if (Test-Path $vst3) { Remove-Item -Recurse -Force $vst3 }
    Copy-Item -Recurse (Join-Path $dist "Wishes.vst3") $vst3
    Copy-Item -Force (Join-Path $dist "CLAP\*") (Join-Path $common "CLAP")
    "installed in $common"
}
Get-ChildItem -Recurse -File $dist | ForEach-Object { "{0,10} {1}" -f $_.Length, $_.FullName }
