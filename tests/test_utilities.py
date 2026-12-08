import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "utilities"))
from validate_electronic_state import validate
from extract_energy import energy
from interaction_energy import interaction
from check_convergence import inspect, successful
from submit import DEFAULTS, render, check_config

class ToolkitTests(unittest.TestCase):
    def test_water(self):
        xyz = ROOT / "examples/water.xyz"
        self.assertEqual(validate(xyz, 0, 1, "RKS"), 10)
        self.assertEqual(validate(xyz, 1, 2, "UKS"), 9)
        for charge, mult, scf in [(0,2,"UKS"), (1,2,"RKS"), (0,13,"UKS")]:
            with self.assertRaises(ValueError): validate(xyz, charge, mult, scf)

    def test_render(self):
        for mode, keyword in [("opt","Opt"),("freq","Freq"),("sp","SP"),("optfreq","Opt Freq"),("ts","OptTS")]:
            result = render(mode, 0, 1, "RKS", DEFAULTS)
            self.assertIn(keyword, result.splitlines()[0])
            self.assertIn("CPCM(Water) HIRSHFELD MBIS", result)
            self.assertIn("* xyzfile 0 1 geometry.xyz", result)
        self.assertIn("Calc_Hess true", render("ts", 0, 1, "RKS", DEFAULTS))
        self.assertNotIn("%geom", render("sp", 0, 1, "RKS", DEFAULTS))

    def test_memory(self):
        check_config(DEFAULTS)
        with self.assertRaises(ValueError): check_config(DEFAULTS | {"MAXCORE":"10000"})

    def test_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "a.out"
            out.write_text("FINAL SINGLE POINT ENERGY -75.0\nFINAL SINGLE POINT ENERGY -76.1\n")
            with self.assertRaises(ValueError): energy(out)
            self.assertEqual(energy(out, True), -76.1)
            out.write_text(out.read_text() + "THE OPTIMIZATION HAS CONVERGED\nVIBRATIONAL FREQUENCIES\n  6: -123.4 cm**-1\nORCA TERMINATED NORMALLY\n")
            self.assertEqual(energy(out), -76.1)
            self.assertTrue(successful(inspect(out), "optfreq"))
            self.assertEqual(inspect(out)["imaginary_cm-1"], [-123.4])
            self.assertAlmostEqual(interaction(-100.1, [-70,-30]), -0.1)

    def test_dry_runs_and_mock_scheduler(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            fake = folder / "sbatch"
            fake.write_text('#!/bin/bash\nprintf "%s\\n" "$@" > "$MOCK_ARGS"\necho 12345\n')
            fake.chmod(0o755)
            env = os.environ | {"PATH": str(folder)+":"+os.environ["PATH"], "MOCK_ARGS":str(folder/"args")}
            config = folder / "config.sh"
            executable = folder / "orca"
            executable.write_text('#!/bin/bash\necho "FINAL SINGLE POINT ENERGY -76.1"\necho "THE OPTIMIZATION HAS CONVERGED"\necho "ORCA TERMINATED NORMALLY"\n')
            executable.chmod(0o755)
            config.write_text(f'ORCA_BIN="{executable}"\nORCA_MODULE=""\n')
            args = ["bash", str(ROOT/"scripts/orca_opt.sh"), str(ROOT/"examples/water.xyz"), "0","1","rks","--runs-dir",str(folder/"runs"),"--config",str(config)]
            subprocess.run(args+["--dry-run"], env=env, check=True, capture_output=True)
            self.assertFalse((folder/"args").exists())
            subprocess.run(args, env=env, check=True, capture_output=True)
            self.assertIn("--job-name=water_opt", (folder/"args").read_text())
            jobs = list((folder/"runs").glob("*/job.sh"))
            self.assertEqual(len(jobs), 2)
            for job in jobs:
                subprocess.run(["bash","-n",str(job)], check=True)
                subprocess.run(["bash",str(job)], check=True, capture_output=True)
                self.assertTrue((job.parent/"water_opt.out").exists())

if __name__ == "__main__": unittest.main()
