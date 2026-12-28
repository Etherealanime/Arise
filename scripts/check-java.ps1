#requires -Version 5.1
<#
.SYNOPSIS
    Compile-check the pure-JDK Arise native bridge (Java 21) and run the JNI
    smoke test against the Rust release library in loaded and degraded modes.

.DESCRIPTION
    The Minecraft/Fabric shell is compiled by Loom (see build.gradle and the
    Gradle wrapper). This script is the fast, offline-only JDK 21 check that
    needs no Gradle cache: it compiles NativeBridge.java + NativeJson.java +
    tools/jni_smoke/NativeBridgeSmokeTest.java with javac --release 21, then:
      1. runs the smoke test with -Djava.library.path=rust/target/release
         (all 13 native exports, golden parity values, error JSON paths);
      2. runs the same test with --degraded and an empty library path to prove
         a missing native library never throws and every wrapper falls back.

    Prerequisites:
      * JDK 21. Pass -JdkHome or set JAVA_HOME.
      * cargo build --release --manifest-path rust/Cargo.toml
        (produces rust/target/release/arise_core.dll or libarise_core.so).
#>
[CmdletBinding()]
param(
    [string]$JdkHome = $env:JAVA_HOME,
    [switch]$SkipDegraded
)

$ErrorActionPreference = 'Stop'

$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$repo = Split-Path -Parent $here
$bridgeSrc = Join-Path $repo 'src/main/java/com/arise/mod/nativebridge'
$smokeSrc = Join-Path $repo 'tools/jni_smoke'
$build = Join-Path $env:TEMP 'arise-java-check'
$classes = Join-Path $build 'classes'
$emptyLib = Join-Path $build 'empty-lib'
$rustRelease = Join-Path $repo 'rust/target/release'

function Find-JdkTool {
    param([string]$Tool)
    if ($JdkHome) {
        $candidate = Join-Path (Join-Path $JdkHome 'bin') $Tool
        if (Test-Path $candidate) { return $candidate }
    }
    $fallback = Join-Path $env:LOCALAPPDATA "Programs/Microsoft/jdk-21.0.13.103-hotspot/bin/$Tool"
    if (Test-Path $fallback) { return $fallback }
    $cmd = Get-Command $Tool -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    return $null
}

$javac = Find-JdkTool 'javac.exe'
if (-not $javac) { $javac = Find-JdkTool 'javac' }
$java = Find-JdkTool 'java.exe'
if (-not $java) { $java = Find-JdkTool 'java' }
if (-not $javac -or -not $java) {
    Write-Error "JDK 21 tools not found. Set JAVA_HOME or pass -JdkHome <jdk>."
    exit 2
}

if (Test-Path $build) { Remove-Item -Recurse -Force $build }
New-Item -ItemType Directory -Path $classes -Force | Out-Null
New-Item -ItemType Directory -Path $emptyLib -Force | Out-Null

$sources = @(
    (Join-Path $bridgeSrc 'NativeBridge.java'),
    (Join-Path $bridgeSrc 'NativeJson.java'),
    (Join-Path $smokeSrc 'NativeBridgeSmokeTest.java')
)

Write-Host "[check-java] javac: $javac"
Write-Host "[check-java] compiling NativeBridge + NativeJson + NativeBridgeSmokeTest (--release 21)"
& $javac --release 21 -encoding UTF-8 -Xlint:all,-serial -d $classes @sources
if ($LASTEXITCODE -ne 0) {
    Write-Host "[check-java] FAILED: stub compile errors"
    exit 1
}
Write-Host "[check-java] Java 21 stub compile OK ($($sources.Count) files, pure JDK, no Minecraft imports)"

$isWindows = ($env:OS -eq 'Windows_NT')
$libName = if ($isWindows) {
    'arise_core.dll'
} elseif ($IsMacOS) {
    'libarise_core.dylib'
} else {
    'libarise_core.so'
}
$libPath = Join-Path $rustRelease $libName
if (-not (Test-Path $libPath)) {
    Write-Host "[check-java] FAILED: native library not found at $libPath"
    Write-Host "             Build it first: cargo build --release --manifest-path rust/Cargo.toml"
    exit 3
}

Write-Host "[check-java] running NativeBridgeSmokeTest (loaded mode) with -Djava.library.path=$rustRelease"
Push-Location $repo
try {
    & $java "-Djava.library.path=$rustRelease" -cp $classes com.arise.mod.nativebridge.NativeBridgeSmokeTest
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[check-java] FAILED: JNI smoke test (loaded) exited with $LASTEXITCODE"
        exit 1
    }
    if (-not $SkipDegraded) {
        Write-Host "[check-java] running NativeBridgeSmokeTest (--degraded) with empty java.library.path"
        & $java "-Djava.library.path=$emptyLib" -cp $classes com.arise.mod.nativebridge.NativeBridgeSmokeTest --degraded
        if ($LASTEXITCODE -ne 0) {
            Write-Host "[check-java] FAILED: JNI smoke test (degraded) exited with $LASTEXITCODE"
            exit 1
        }
    }
} finally {
    Pop-Location
}

Write-Host "[check-java] OK"
exit 0
