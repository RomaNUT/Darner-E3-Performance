#Requires -Version 7.0
param([switch]$TestOnly)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$root = $PSScriptRoot
$work = Join-Path ([IO.Path]::GetTempPath()) ('e3-' + [guid]::NewGuid().ToString('N').Substring(0,8))
if ($env:RUNNER_TEMP) { $work = Join-Path $env:RUNNER_TEMP 'e3-build' }
$env:RUSTUP_TOOLCHAIN = '1.98.1-x86_64-pc-windows-msvc'
$env:DARNER_BUILD = 'v2026.12.30.01-E3-Trim4-RC2'
$env:DARNER_COMMIT = 'ff37fe3ab4c2653c641c1792d7e5d363b0c464c4+e3trim4rc2'
$target = 'x86_64-pc-windows-msvc'
function Invoke-BuildStep {
    param([string]$Tool, [string[]]$Params)
    & $Tool @Params
    if ($LASTEXITCODE -ne 0) { throw "$Tool failed with code $LASTEXITCODE" }
}
if (!$TestOnly -and (Test-Path (Join-Path $root 'dist'))) { throw 'Move the previous dist folder before building.' }
Invoke-BuildStep python @("$root/prepare.py", $work)
Invoke-BuildStep python @("$root/preload.py", $work)
$env:DARNER_NATIVE_USUAL = Join-Path $work 'usual.bin'
$env:DARNER_NATIVE_LIST = Join-Path $work 'render.pipelines'
Push-Location $work
try {
    Invoke-BuildStep python @("$root/test_pool.py")
    Invoke-BuildStep rustc @('--edition', '2024', '--test', 'logic.rs', '-o', 'pool-test.exe')
    Invoke-BuildStep "$work/pool-test.exe" @()
    Invoke-BuildStep rustc @('--edition', '2024', '--test', 'preload_test.rs', '-o', 'preload-test.exe')
    Invoke-BuildStep "$work/preload-test.exe" @()
    if ($TestOnly) { return }
    $env:CARGO_TARGET_DIR = "$work/native-target"
    Set-Location "$work/darner/native"
    Invoke-BuildStep cargo @('build','--release','--locked','-p','darner-native','--target',$target)
    $env:DARNER_NATIVE_DIR = "$env:CARGO_TARGET_DIR/$target/release"
    $env:CARGO_TARGET_DIR = "$work/launcher-target"
    Set-Location "$work/darner"
    Invoke-BuildStep cargo @('build','--release','--locked','-p','darner','--target',$target)
    Set-Location $work
    Invoke-BuildStep python @("$root/verify.py")
} finally {
    Pop-Location
    Write-Host "Build directory $work"
}
