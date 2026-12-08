# ORCA Slurm Toolkit

A lightweight Bash/Python workflow for reproducible ORCA quantum chemistry jobs on Slurm HPC systems. Version 0.1.0, authored by Karthiayani Vijai.

## Requirements

- Linux, Bash, Python 3.9+ (standard library only).
- Slurm and a separately installed, licensed ORCA 6.1.x distribution with its compatible MPI environment for real jobs. No ORCA binaries included.
- Repository, Python and run folders accessible on compute nodes. Configure the module or absolute executable path according to your cluster.

## Setup

```bash
unzip orca-slurm-toolkit-v0.1.0.zip
cd orca-slurm-toolkit
cp config/cluster_config.example.sh config/cluster_config.sh
# Edit the private configuration for your cluster.
export ORCA_TOOLKIT_CONFIG="$PWD/config/cluster_config.sh"
```

Alternatively use `--config path/to/config.sh`; omit config for defaults and an ORCA executable already on PATH. Configuration files are trusted executable shell code, not untrusted input. Precedence: defaults < environment < config < CLI.

## Commands

Run the wrappers on the login node with Bash, **not sbatch**. They invoke sbatch internally after validation, which sets the job name even while pending.

```bash
bash scripts/orca_opt.sh examples/water.xyz 0 1 RKS --dry-run
bash scripts/orca_opt.sh examples/water.xyz 0 1 RKS
bash scripts/orca_freq.sh optimized.xyz 0 1 RKS
bash scripts/orca_sp.sh radical.xyz -1 2 UKS
bash scripts/orca_optfreq.sh examples/water.xyz 0 1 RKS
bash scripts/orca_ts.sh ts_guess.xyz 0 1 RKS
bash scripts/batch_submit.sh opt 0 1 RKS geometries/ --dry-run
```

Arguments: XYZ, total charge, spin multiplicity (2S+1), RKS/UKS (case insensitive). Only standard single-frame XYZ files with element symbols and Cartesian coordinates in angstrom are accepted. Electron parity validation is necessary but does not prove the physical spin state; special atom labels, ghost atoms, fractional charges and multi-frame files are unsupported.

| Wrapper | ORCA calculation |
|---|---|
| orca_opt.sh | Geometry optimization |
| orca_freq.sh | Frequency calculation at supplied geometry |
| orca_sp.sh | Single-point electronic energy |
| orca_optfreq.sh | Optimization followed by frequencies |
| orca_ts.sh | Transition-state optimization from a suitable guess, initial Hessian |

TS jobs require a subsequent frequency calculation and mode/IRC verification. A converged saddle search alone is not a validated transition state.

## Defaults and overrides

PBE-D4/def2-SVP, def2/J, RI, TightSCF, SlowConv, CPCM(Water), HIRSHFELD, MBIS and Mulliken/Löwdin orbital-print options. 16 MPI processes, 3000 MB maxcore per process, 65536 MB requested memory, 72-hour walltime; SCF and geometry maximum iterations 300. The toolkit rejects maxcore × nprocs above 75% of requested memory; actual ORCA memory use can exceed maxcore. Choose resources based on your system.

```bash
bash scripts/orca_sp.sh examples/water.xyz 0 1 RKS \
  --functional B3LYP --basis def2-TZVP --ri-keyword RIJCOSX \
  --dispersion D3BJ --solvent "" --no-population --dry-run
bash scripts/orca_opt.sh --help
```

Use empty values to disable auxiliary basis, RI, dispersion or solvent as appropriate. Functional, basis and approximation compatibility is the user's responsibility; the toolkit checks keyword format, not all ORCA method combinations. Population output can be very large.

## Outputs and monitoring

Every invocation creates a unique directory under runs/ (override with --runs-dir), containing geometry.xyz, a generated .inp, and job.sh. Use --name to set output basename; by default water.xyz optimization uses water_opt. No existing calculation files are overwritten by submissions. Dry runs write these files but never call sbatch. Real jobs add .out, ORCA-produced files and Slurm logs. Do not manually rerun an existing job.sh unless overwriting its outputs is intended.

```bash
squeue -u "$USER" -o "%.12i %.10P %.45j %.8T %.12M %.6D %R"
```

The Slurm JOBID column already shows the identifier; NAME displays the input basename and mode, including pending jobs. The toolkit does not duplicate the ID in NAME. Each submission prints its unique run directory and Slurm submission ID.

## Post-processing

```bash
python3 utilities/validate_electronic_state.py examples/water.xyz 0 1 RKS
python3 utilities/check_convergence.py calculation.out --mode opt
python3 utilities/extract_energy.py a.out b.out
python3 utilities/interaction_energy.py complex.out fragment_A.out fragment_B.out
```

Energy extraction returns the last FINAL SINGLE POINT ENERGY in hartree and requires a normal termination marker by default; --allow-incomplete deliberately bypasses that check. It does not guarantee geometry convergence or identify the desired energy in compound/multi-job outputs. The interaction utility calculates E(complex) − sum(E(fragments)) and converts to kcal/mol using 627.509474 kcal/mol per hartree. Use consistent levels of theory, fragment electronic states and geometry conventions. Frozen fragments yield uncorrected interaction energy; relaxed fragments include deformation energy. This is not a BSSE correction, ZPE, or binding free energy.

## Verification

```bash
for f in scripts/*.sh config/*.sh; do bash -n "$f" || exit; done
python3 -m unittest discover -s tests -v
```

Tests exercise validation, input rendering, memory checks, parsers, directory isolation, dry runs, and mock sbatch/ORCA execution. These tests do not execute actual ORCA or Slurm. Output-marker tests use synthetic fixtures and may need adaptation to unfamiliar ORCA versions. Frequency checks report negative modes, but do not certify a minimum or saddle. Before production, run water on your cluster and inspect SCF, geometry, frequencies and resource utilization. No automated restart, NEB, IRC, or chained high-level single-point dependency workflow is implemented in this initial release.

## References

- [ORCA 6.1 manual](https://www.faccts.de/docs/orca/6.1/manual/), especially coordinates, parallelization and transition-state optimization.
- [Slurm sbatch reference](https://slurm.schedmd.com/sbatch.html).
- [ORCA frequency tutorial](https://www.faccts.de/docs/orca/6.1/tutorials/prop/freq.html).

MIT licensed; see LICENSE. ORCA and Slurm are separate projects subject to their respective licenses.
