# The release for Windows (x64): the app and the plugin (VST3, CLAP) in one zip, signed when a signing identity is set
# (packaging\sign-windows.ps1: WISHES_SIGN_*; none: not signed, as until 2.1).
#   packaging\windows.ps1  -> target\release-windows\Wishes-VERSION-windows-x64.zip and its .sha256
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
$version = (Get-Content -Raw "..\VERSION").Trim()
$env:WISHES_VERSION = $version
$env:CARGO_TARGET_DIR = $null

cargo build --release -p dn2app -p dn2d
if ($LASTEXITCODE -ne 0) { throw "the app did not build: $LASTEXITCODE" }
& "crates\dn2plug\package.ps1"
Set-Location (Join-Path $PSScriptRoot "..") # that script moves to its own folder

$out = "target\release-windows"
$name = "Wishes-$version-windows-x64"
$dir = Join-Path $out $name
if (Test-Path $out) { Remove-Item -Recurse -Force $out }
New-Item -ItemType Directory -Force (Join-Path $dir "VST3") | Out-Null
Copy-Item "target\release\dn2app.exe" (Join-Path $dir "Wishes.exe")
Copy-Item "target\release\dn2d.exe" $dir
$plug = "crates\dn2plug\target\dist"
Copy-Item -Recurse (Join-Path $plug "Wishes.vst3") (Join-Path $dir "VST3\Wishes.vst3")
Copy-Item -Recurse (Join-Path $plug "CLAP") (Join-Path $dir "CLAP")
$signed = [bool]($env:WISHES_SIGN_PFX -or $env:WISHES_SIGN_THUMBPRINT -or $env:WISHES_SIGN_DLIB)
$signNote = if ($signed) { "It is signed." } else { "It is not signed: Windows asks before it starts it." }
(Get-Content -Raw "packaging\readme-windows.txt").Replace("@VERSION@", $version).Replace("@SIGNED@", $signNote) | Set-Content -Encoding utf8 (Join-Path $dir "Read me.txt")
& "packaging\sign-windows.ps1" $dir   # (2.2.0) the programs signed before they are zipped, or "not signed"
Push-Location "crates\dn2plug"
cargo xtask licences (Join-Path $PSScriptRoot "..\$dir\Licences.txt")
Pop-Location
if ($LASTEXITCODE -ne 0) { throw "no licence list: $LASTEXITCODE" }
$zip = Join-Path $out "$name.zip"
Compress-Archive -Path $dir -DestinationPath $zip
Remove-Item -Recurse -Force $dir
$sum = (Get-FileHash $zip -Algorithm SHA256).Hash.ToLower()
"$sum  $name.zip" | Set-Content -Encoding ascii "$zip.sha256"
Get-Content "$zip.sha256"
