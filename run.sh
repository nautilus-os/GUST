#!/usr/bin/env bash
# One command: launch index.html from file:// in vanilla Chromium, screenshot,
# and print the un-proxied request count.  See run.py for the options.
#
# NOTE: the .build/ sections are gitignored AND currently STALE — they no longer
# match the committed index.html, so running .build/build.sh silently rolls the
# app back to an older state (crash-loop breaker, relay-health and wispBenchDue
# gating all revert). index.html is the source of truth. Rebuilding is therefore
# opt-in: set GUST_BUILD=1 only after re-syncing the sections.
set -e
cd "$(dirname "$0")"
[ "${GUST_BUILD:-0}" = "1" ] && [ -x .build/build.sh ] && .build/build.sh
exec python3 run.py "$@"
