#!/usr/bin/env bash
# Builds the Jarvis Android APK (debug-signed, universal) on Linux or macOS.
# Needs: JDK 17+, the Android SDK (platform 37, NDK 27), Node 22.22+, Rust 1.89+.
# Set ANDROID_HOME and NDK_HOME first.
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd)"
mode=(--debug)
[[ "${1:-}" == "-release" ]] && mode=()

echo "== 1/3 web UI =="
(cd "$root/frontend" && npm install && npm run build:tauri)

echo "== 2/3 Rust Android targets =="
rustup target add aarch64-linux-android armv7-linux-androideabi x86_64-linux-android i686-linux-android

echo "== 3/3 APK =="
(cd "$root/android" && "$root/frontend/node_modules/.bin/tauri" android build --apk "${mode[@]}")

echo "APK in: $root/android/src-tauri/gen/android/app/build/outputs/apk"
find "$root/android/src-tauri/gen/android/app/build/outputs/apk" -name '*.apk'
