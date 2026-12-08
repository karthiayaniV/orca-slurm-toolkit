#!/usr/bin/env bash
set -euo pipefail
# Usage: bash scripts/orca_opt.sh structure.xyz charge multiplicity RKS/UKS [options]
exec bash "$(dirname "${BASH_SOURCE[0]}")/submit.sh" opt "$@"
