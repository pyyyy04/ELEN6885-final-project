#!/usr/bin/env bash
# Usage: bash run_all.sh [N_PARALLEL]. Resume from completed run files.
set -euo pipefail
cd "$(dirname "$0")"
N=${1:-$(python -c 'import os; print(max(1, (os.cpu_count() or 2) - 2))')}
if [[ ! "$N" =~ ^[1-9][0-9]*$ ]]; then
    echo 'N_PARALLEL must be a positive integer.' >&2
    exit 2
fi

SUMO_HOME=$(python -c 'import sumo; print(sumo.SUMO_HOME)')
export SUMO_HOME
[[ -s net/one.net.xml ]] || python gen_net.py
jobs=$(mktemp ./jobs.txt.XXXXXX)
trap 'rm -f -- "$jobs"' EXIT
python make_jobs.py > "$jobs"
[[ -s "$jobs" ]] || { echo 'No jobs generated.' >&2; exit 1; }
mv "$jobs" jobs.txt
echo "$(wc -l < jobs.txt) jobs, $N parallel"
# Run Python directly so xargs propagates a worker failure to this shell.
xargs -P "$N" -L 1 python run_experiment.py < jobs.txt
python aggregate.py
