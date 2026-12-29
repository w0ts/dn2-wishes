# Authenticode signing of the Windows release's programs (2.2.0; 2.1.0's known issue: "the Windows app is unsigned").
#   packaging\sign-windows.ps1 DIR   -> every .exe, .clap and the VST3's binary under DIR signed and verified, or nothing
#
# Which identity, from the environment (the first one set wins):
#   WISHES_SIGN_PFX (a .pfx file) and WISHES_SIGN_PWD     a certificate file (an OV code-signing certificate)
#   WISHES_SIGN_THUMBPRINT                                 a certificate in this user's store (an EV one on its token)
#   WISHES_SIGN_DLIB and WISHES_SIGN_DMDF                  a signing service's signtool plugin (Azure Trusted Signing:
#                                                          its Azure.CodeSigning.Dlib.dll and metadata.json)
# None set: nothing is signed and the script says so, unless WISHES_SIGN_REQUIRED is 1 (then it stops the build).
# WISHES_SIGN_TIMESTAMP: the RFC 3161 time-stamp server (default DigiCert's), so a signature outlives its certificate.
param([Parameter(Mandatory = $true)][string]$Dir)
$ErrorActionPreference = "Stop"
$Dir = (Resolve-Path $Dir).Path

function Find-SignTool {
    $onPath = Get-Command signtool.exe -ErrorAction SilentlyContinue
    if ($onPath) { return $onPath.Source }
    $kits = Join-Path ${env:ProgramFiles(x86)} "Windows Kits\10\bin"
    $found = Get-ChildItem -Path $kits -Recurse -Filter signtool.exe -ErrorAction SilentlyContinue |
        Where-Object { $_.FullName -match "\\x64\\" } | Sort-Object FullName -Descending | Select-Object -First 1
    if (-not $found) { throw "no signtool.exe: install the Windows SDK's signing tools on this machine" }
    return $found.FullName
}

function Sign-Arguments {
    $ts = if ($env:WISHES_SIGN_TIMESTAMP) { $env:WISHES_SIGN_TIMESTAMP } else { "http://timestamp.digicert.com" }
    $common = @("sign", "/fd", "SHA256", "/tr", $ts, "/td", "SHA256")
    if ($env:WISHES_SIGN_PFX) {
        if (-not (Test-Path $env:WISHES_SIGN_PFX)) { throw "WISHES_SIGN_PFX names no file: $env:WISHES_SIGN_PFX" }
        return $common + @("/f", $env:WISHES_SIGN_PFX, "/p", $env:WISHES_SIGN_PWD)
    }
    if ($env:WISHES_SIGN_THUMBPRINT) {
        return $common + @("/sha1", $env:WISHES_SIGN_THUMBPRINT)
    }
    if ($env:WISHES_SIGN_DLIB) {
        if (-not $env:WISHES_SIGN_DMDF) { throw "WISHES_SIGN_DLIB without WISHES_SIGN_DMDF (the service's metadata.json)" }
        return $common + @("/dlib", $env:WISHES_SIGN_DLIB, "/dmdf", $env:WISHES_SIGN_DMDF)
    }
    return $null
}

$targets = @(Get-ChildItem -Path $Dir -Recurse -File | Where-Object { $_.Extension -in @(".exe", ".clap", ".vst3") })
if ($targets.Count -eq 0) { throw "nothing to sign under $Dir" }
$signArgs = Sign-Arguments
if ($null -eq $signArgs) {
    if ($env:WISHES_SIGN_REQUIRED -eq "1") { throw "WISHES_SIGN_REQUIRED is 1 and no signing identity is set (WISHES_SIGN_*)" }
    "not signed: no WISHES_SIGN_PFX, WISHES_SIGN_THUMBPRINT or WISHES_SIGN_DLIB ($($targets.Count) files)"
    exit 0
}
$tool = Find-SignTool
foreach ($t in $targets) {
    & $tool @($signArgs + @($t.FullName))
    if ($LASTEXITCODE -ne 0) { throw "signtool could not sign $($t.FullName): $LASTEXITCODE" }
    & $tool verify /pa /q $t.FullName
    if ($LASTEXITCODE -ne 0) { throw "the signature of $($t.FullName) does not verify: $LASTEXITCODE" }
    "signed  $($t.FullName.Substring($Dir.Length).TrimStart('\'))"
}
"signed $($targets.Count) files"
