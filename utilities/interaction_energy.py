#!/usr/bin/env python3
"""Compute uncorrected electronic interaction/association energy."""
import argparse
from extract_energy import energy, HARTREE_TO_KCAL

def interaction(complex_energy, fragment_energies):
    return complex_energy - sum(fragment_energies)

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("complex"); p.add_argument("fragments", nargs="+")
    a = p.parse_args()
    try:
        delta = interaction(energy(a.complex), [energy(x) for x in a.fragments])
        print(f"Delta E = {delta:.12f} Eh = {delta * HARTREE_TO_KCAL:.6f} kcal/mol")
    except (ValueError, OSError) as e:
        p.error(str(e))
