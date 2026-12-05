$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjDir = Join-Path $Root "Tsukihime_HD"

function Resolve-RenpySdk {
    $candidates = [System.Collections.Generic.List[string]]::new()

    if ($env:RENPY_SDK -and (Test-Path -LiteralPath (Join-Path $env:RENPY_SDK "renpy.exe"))) {
        return $env:RENPY_SDK
    }

    $searchRoots = @(
        "A:\tools",
        (Join-Path $Root "tools\renpy_sdk")
    )

    foreach ($pattern in @("renpy-8.6.*-sdk", "renpy-8.*-sdk")) {
        foreach ($sr in $searchRoots) {
            if (-not (Test-Path -LiteralPath $sr)) { continue }
            Get-ChildItem -LiteralPath $sr -Directory -Filter $pattern -ErrorAction SilentlyContinue |
                Sort-Object Name -Descending |
                ForEach-Object {
                    if (Test-Path -LiteralPath (Join-Path $_.FullName "renpy.exe")) {
                        $candidates.Add($_.FullName)
                    }
                }
        }
        if ($candidates.Count -gt 0) {
            return $candidates[0]
        }
    }

    return $null
}

$SdkDir = Resolve-RenpySdk
if (-not $SdkDir) {
    Write-Error "Ren'Py 8.6.x SDK not found. Set RENPY_SDK or extract renpy-8.6.x-sdk into A:\tools\ or tools\renpy_sdk\."
    exit 1
}

$RenpyExe = Join-Path $SdkDir "renpy.exe"
Write-Host "Using Ren'Py SDK: $SdkDir"
& $RenpyExe $ProjDir
