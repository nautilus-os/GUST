#!/usr/bin/env bash
# One command: build index.html from .build/, launch vanilla Chromium, screenshot,
# and print the un-proxied request count.  See run.py for the options.
set -e
cd "$(dirname "$0")"
[ -x .build/build.sh ] && .build/build.sh
exec python3 run.py "$@"
