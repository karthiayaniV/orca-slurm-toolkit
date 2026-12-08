#!/usr/bin/env python3
"""Validate ordinary single-frame XYZ and all-electron spin parity."""
import argparse
import math
from pathlib import Path

ELEMENTS = ("H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn "
            "Ga Ge As Se Br Kr Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd "
            "Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn Fr Ra Ac Th "
            "Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc Lv Ts Og").split()
Z = {symbol: i for i, symbol in enumerate(ELEMENTS, 1)}

def read_xyz(path):
    lines = Path(path).read_text().splitlines()
    if len(lines) < 2:
        raise ValueError("XYZ requires atom count and comment line")
    n = int(lines[0].strip())
    atoms = [line.split() for line in lines[2:] if line.strip()]
    if n < 1 or len(atoms) != n:
        raise ValueError("XYZ atom count mismatch or multiple frames")
    for row in atoms:
        if len(row) != 4 or row[0] not in Z or not all(math.isfinite(float(x)) for x in row[1:]):
            raise ValueError("Expected element symbol and three finite Cartesian coordinates")
    return atoms

def validate(path, charge, multiplicity, scf):
    electrons = sum(Z[a[0]] for a in read_xyz(path)) - charge
    if electrons < 1 or multiplicity < 1 or multiplicity > electrons + 1 or (electrons - multiplicity + 1) % 2:
        raise ValueError("Electron count incompatible with multiplicity")
    if scf.upper() not in ("RKS", "UKS") or (scf.upper() == "RKS" and multiplicity != 1):
        raise ValueError("RKS requires a singlet; otherwise use UKS")
    return electrons

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("xyz"); p.add_argument("charge", type=int); p.add_argument("multiplicity", type=int)
    p.add_argument("scf", type=str.upper, choices=["RKS", "UKS"])
    a = p.parse_args()
    try:
        print(f"Valid electron-count parity: {validate(a.xyz, a.charge, a.multiplicity, a.scf)} electrons")
    except (ValueError, OSError) as e:
        p.error(str(e))
