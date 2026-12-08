#!/usr/bin/env python3
"""Extract the last reported electronic energy, in hartree."""
import argparse
import re
from pathlib import Path

HARTREE_TO_KCAL = 627.509474
PATTERN = re.compile(r"^\s*FINAL SINGLE POINT ENERGY\s+([-+]?\d+(?:\.\d+)?(?:[EeDd][-+]?\d+)?)\s*$", re.M)

def energy(path, allow_incomplete=False):
    text = Path(path).read_text(errors="replace")
    if not allow_incomplete and "ORCA TERMINATED NORMALLY" not in text:
        raise ValueError(f"{path}: normal termination missing")
    values = PATTERN.findall(text)
    if not values: raise ValueError(f"{path}: no final single point energy found")
    return float(values[-1].replace("D", "E").replace("d", "e"))

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("outputs", nargs="+"); p.add_argument("--allow-incomplete", action="store_true")
    a = p.parse_args()
    try:
        for path in a.outputs: print(f"{path}\t{energy(path, a.allow_incomplete):.12f} Eh")
    except (ValueError, OSError) as e:
        p.error(str(e))
