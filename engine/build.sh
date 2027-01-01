#!/bin/sh
# Builds the animation engine: home.wasm and home.bin. Needs Go 1.27.5 and gzip.
set -e
cd "$(dirname "$0")"
export GOTOOLCHAIN=local GOFLAGS= CGO_ENABLED=0
GOOS=js GOARCH=wasm "${GO:-go}" build -trimpath -ldflags '-s -w' -o home.wasm .
gzip -9 -n -c home.wasm > home.bin
ls -l home.wasm home.bin
