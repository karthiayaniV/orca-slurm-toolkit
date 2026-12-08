#!/usr/bin/env bash
set -euo pipefail
# Usage: batch_submit.sh mode charge multiplicity RKS/UKS directory [options]
if (( $# < 5 )); then echo "Usage: $0 mode charge multiplicity RKS/UKS directory [options]" >&2; exit 2; fi
mode=$1 charge=$2 mult=$3 scf=$4 folder=$5
shift 5
shopt -s nullglob
files=("$folder"/*.xyz)
(( ${#files[@]} )) || { echo "No XYZ files found" >&2; exit 2; }
for xyz in "${files[@]}"; do
  bash "$(dirname "${BASH_SOURCE[0]}")/submit.sh" "$mode" "$xyz" "$charge" "$mult" "$scf" "$@"
done
