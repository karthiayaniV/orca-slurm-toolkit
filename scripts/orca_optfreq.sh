#!/usr/bin/env bash
set -euo pipefail
# Usage: bash scripts/orca_optfreq.sh structure.xyz charge multiplicity RKS/UKS [options]
exec bash "$(dirname "${BASH_SOURCE[0]}")/submit.sh" optfreq "$@"
