#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "$0")/.." && pwd)"
cd "$root/native/blood"
blood --version
blood test --engine native
blood check
blood lint
mkdir -p "$root/native/blood/build"
blood build contextforge_native.main -o "$root/native/blood/build/contextforge-native"
case "$(uname -s)" in
  Darwin) suffix=dylib ;;
  Linux) suffix=so ;;
  *) echo "Unsupported native build host" >&2; exit 1 ;;
esac
blood build contextforge_native --emit cdylib --emit-header "$root/native/blood/build/contextforge.h" -o "$root/native/blood/build/libcontextforge.$suffix"
printf 'Native executable: %s\n' "$root/native/blood/build/contextforge-native"

# Event watcher uses the separately pinned upstream watch/walk dependencies.
cd "$root/native/watch"
blood pkg fetch
blood check
blood lint
blood build contextforge_watch.main -o "$root/native/blood/build/contextforge-watch"
