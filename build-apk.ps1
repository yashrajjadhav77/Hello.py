# Builds the Jarvis Android APK (debug-signed, universal) on Windows.
# Needs: JDK 17+, the Android SDK (platform 37, NDK 27), Node 22.22+, Rust 1.89+.
# Set ANDROID_HOME and NDK_HOME first, e.g.:
#   $env:ANDROID_HOME = "$env:LOCALAPPDATA\Android\Sdk"
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$mode = if ($args -contains "-release") { @() } else { @("--debug") }

if (-not $env:ANDROID_HOME) { $env:ANDROID_HOME = "$env:LOCALAPPDATA\Android\Sdk" }
Write-Host "== 1/3 web UI =="
Push-Location "$root\frontend"
npm install
npm run build:tauri
Pop-Location

Write-Host "== 2/3 Rust Android targets =="
rustup target add aarch64-linux-android armv7-linux-androideabi x86_64-linux-android i686-linux-android

Write-Host "== 3/3 APK =="
Push-Location "$root\android"
& "$root\frontend\node_modules\.bin\tauri.cmd" android build --apk @mode
Pop-Location

$apk = "$root\android\src-tauri\gen\android\app\build\outputs\apk"
Write-Host "APK in: $apk"
Get-ChildItem -Recurse $apk -Filter *.apk | Select-Object FullName, Length
