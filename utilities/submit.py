#!/usr/bin/env python3
"""Generate isolated ORCA runs and submit them through Slurm."""
import argparse
import datetime
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import tempfile

from validate_electronic_state import validate

ROOT = Path(__file__).resolve().parents[1]
MODES = {"opt": "Opt", "freq": "Freq", "sp": "SP", "optfreq": "Opt Freq", "ts": "OptTS"}
DEFAULTS = dict(ORCA_BIN="orca", ORCA_MODULE="", PARTITION="", ACCOUNT="", NPROCS="16",
                MEM_MB="65536", MAXCORE="3000", WALLTIME="72:00:00", FUNCTIONAL="PBE",
                BASIS="def2-SVP", AUX_BASIS="def2/J", RI_KEYWORD="RI", DISPERSION="D4",
                SOLVENT="Water", POPULATION="1", SCF_ITER="300", GEOM_ITER="300")

def configuration(path):
    cfg = DEFAULTS | {k: os.environ[k] for k in DEFAULTS if k in os.environ}
    if path:
        # Source only a user-selected, trusted shell file; export known variables.
        script = 'set -e; set -a; source "$1"; env -0'
        raw = subprocess.check_output(["bash", "-c", script, "bash", str(Path(path).resolve())])
        env = dict(x.decode().split("=", 1) for x in raw.split(b"\0") if b"=" in x)
        cfg.update({k: env[k] for k in DEFAULTS if k in env})
    return cfg

def render(mode, charge, mult, scf, cfg, geometry="geometry.xyz"):
    keywords = [scf, cfg["FUNCTIONAL"], cfg["DISPERSION"], cfg["BASIS"], cfg["AUX_BASIS"],
                cfg["RI_KEYWORD"], MODES[mode], "TightSCF", "SlowConv"]
    if cfg["SOLVENT"]: keywords.append(f'CPCM({cfg["SOLVENT"]})')
    if cfg["POPULATION"] == "1": keywords.extend(["HIRSHFELD", "MBIS"])
    result = "! " + " ".join(k for k in keywords if k) + "\n\n"
    result += f'%pal\n  nprocs {cfg["NPROCS"]}\nend\n\n%maxcore {cfg["MAXCORE"]}\n\n%scf\n  MaxIter {cfg["SCF_ITER"]}\nend\n'
    if mode in ("opt", "optfreq", "ts"):
        result += f'\n%geom\n  MaxIter {cfg["GEOM_ITER"]}\n'
        if mode == "ts": result += "  Calc_Hess true\n"
        result += "end\n"
    if cfg["POPULATION"] == "1":
        result += "\n%output\n" + "".join(f"  Print[{x}] 1\n" for x in (
            "P_MOs", "P_AtCharges_M", "P_AtCharges_L", "P_ReducedOrbPop_M", "P_ReducedOrbPop_L")) + "end\n"
    return result + f"\n* xyzfile {charge} {mult} {geometry}\n"

def check_config(cfg):
    for k in ("NPROCS", "MEM_MB", "MAXCORE", "SCF_ITER", "GEOM_ITER"):
        if not re.fullmatch(r"[1-9][0-9]*", cfg[k]): raise ValueError(f"{k} must be positive integer")
    if int(cfg["NPROCS"]) * int(cfg["MAXCORE"]) > 0.75 * int(cfg["MEM_MB"]):
        raise ValueError("NPROCS * MAXCORE must not exceed 75% of requested memory")
    for k in ("FUNCTIONAL", "BASIS", "AUX_BASIS", "RI_KEYWORD", "DISPERSION", "SOLVENT"):
        if not re.fullmatch(r"[A-Za-z0-9_+./(),-]*", cfg[k]): raise ValueError(f"Invalid keyword in {k}")
    if not cfg["FUNCTIONAL"] or not cfg["BASIS"]: raise ValueError("Functional and basis required")
    if cfg["POPULATION"] not in ("0", "1"): raise ValueError("POPULATION must be 0 or 1")

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=MODES); p.add_argument("xyz", type=Path)
    p.add_argument("charge", type=int); p.add_argument("multiplicity", type=int)
    p.add_argument("scf", type=str.upper, choices=["RKS", "UKS"])
    p.add_argument("--config", default=os.environ.get("ORCA_TOOLKIT_CONFIG"))
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--runs-dir", type=Path, default=Path("runs"))
    p.add_argument("--name", help="Output basename (safe characters only)")
    for key in ("functional", "basis", "aux-basis", "ri-keyword", "dispersion", "solvent", "nprocs", "mem-mb", "maxcore", "walltime", "partition", "account"):
        p.add_argument("--" + key)
    p.add_argument("--no-population", action="store_true")
    a = p.parse_args()
    try:
        if a.xyz.suffix.lower() != ".xyz": raise ValueError("Expected .xyz file")
        electrons = validate(a.xyz, a.charge, a.multiplicity, a.scf)
        cfg = configuration(a.config)
        for k in cfg:
            value = getattr(a, k.lower(), None)
            if value is not None: cfg[k] = value
        if a.no_population: cfg["POPULATION"] = "0"
        check_config(cfg)
        name = a.name or re.sub(r"[^A-Za-z0-9_.-]", "_", a.xyz.stem) + "_" + a.mode
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,99}", name): raise ValueError("Invalid output basename")
        a.runs_dir.mkdir(parents=True, exist_ok=True)
        run = Path(tempfile.mkdtemp(prefix=name + "_", dir=a.runs_dir)).resolve()
        shutil.copyfile(a.xyz, run / "geometry.xyz")
        (run / (name + ".inp")).write_text(render(a.mode, a.charge, a.multiplicity, a.scf, cfg))
        q = shlex.quote
        batch = "#!/usr/bin/env bash\nset -euo pipefail\n"
        batch += 'cd -- ' + q(str(run)) + '\n'
        if cfg["ORCA_MODULE"]: batch += "module purge\nmodule load " + q(cfg["ORCA_MODULE"]) + "\n"
        batch += "export OMP_NUM_THREADS=1\n"
        batch += 'orca=$(command -v -- ' + q(cfg["ORCA_BIN"]) + ')\n'
        batch += 'orca=$(realpath "$orca")\n'
        batch += 'echo "Job ID: ${SLURM_JOB_ID:-local}; start: $(date)"\n'
        batch += '"$orca" ' + q(name + ".inp") + " > " + q(name + ".out") + "\n"
        batch += "python3 " + q(str(ROOT / "utilities/check_convergence.py")) + " " + q(name + ".out") + " --mode " + a.mode + "\n"
        batch += 'echo "End: $(date)"\n'
        (run / "job.sh").write_text(batch)
        cmd = ["sbatch", "--parsable", "--job-name="+name, "--nodes=1", "--ntasks="+cfg["NPROCS"],
               "--cpus-per-task=1", "--mem="+cfg["MEM_MB"]+"M", "--time="+cfg["WALLTIME"],
               "--chdir="+str(run), "--output=slurm-%j.out", "--error=slurm-%j.err"]
        for k in ("PARTITION", "ACCOUNT"):
            if cfg[k]: cmd.append("--"+k.lower()+"="+cfg[k])
        cmd.append(str(run / "job.sh"))
        print(f"Run directory: {run}\nElectrons: {electrons}\nCommand: {shlex.join(cmd)}", flush=True)
        if not a.dry_run:
            subprocess.run(cmd, check=True)
        else: print("Dry run: no job submitted")
    except (OSError, ValueError, subprocess.CalledProcessError) as e:
        p.error(str(e))

if __name__ == "__main__": main()
