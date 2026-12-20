#!/usr/bin/env bash
# Each command reuses the same sequential trial checkpoints and fixed 10+10 videos.
set -euo pipefail
cd "$(dirname "$0")/.."
for mode in Sequential 'MPI Static' 'MPI Dynamic' Multiprocessing; do
  workers=(2)
  if [[ "$mode" == Multiprocessing ]]; then workers=(1 2 4 6 12); fi
  for n in "${workers[@]}"; do
    folder="artifacts/cpu20/${mode// /-}-$n"
    ./run_benchmarks.sh --subset 20 --repeats 3 --mode "$mode" --workers "$n" --output "$folder/benchmark.json"
  done
done
