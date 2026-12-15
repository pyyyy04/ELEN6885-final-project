#!/usr/bin/env bash
# Run from a checkout with Tectonic available. All extra arguments go to Tectonic.
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
mkdir -p "$work/paper" "$work/pdf"
cp -R paper_source/. "$work/paper/"
cp cvtsc-signal-control/figs/fig_*.pdf cvtsc-signal-control/figs/training_diagnostics.pdf cvtsc-signal-control/figs/table_*.tex "$work/paper/"
tectonic --untrusted "$@" -o "$work/pdf" "$work/paper/main_inl.tex"
cp "$work/pdf/main_inl.pdf" paper_source/main_inl.pdf
