#!/usr/bin/env python3
"""Inspect ORCA single-job output markers; not a scientific certification."""
import argparse
import re
from pathlib import Path

def inspect(path):
    text = Path(path).read_text(errors="replace")
    return {
        "normal": "ORCA TERMINATED NORMALLY" in text,
        "optimized": "THE OPTIMIZATION HAS CONVERGED" in text,
        "frequency": bool(re.search(r"^\s*VIBRATIONAL FREQUENCIES\s*$", text, re.M)),
        "imaginary_cm-1": [float(x) for x in re.findall(r"^\s*\d+:\s*(-\d+(?:\.\d+)?)\s*cm\*\*-1", text, re.M)],
    }

def successful(status, mode):
    return status["normal"] and (mode not in ("opt", "optfreq", "ts") or status["optimized"]) and (mode not in ("freq", "optfreq") or status["frequency"])

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output"); p.add_argument("--mode", choices=["opt", "freq", "sp", "optfreq", "ts"], default="sp")
    a = p.parse_args()
    try:
        s = inspect(a.output)
        for key, value in s.items(): print(f"{key}: {value}")
        raise SystemExit(0 if successful(s, a.mode) else 1)
    except OSError as e:
        p.error(str(e))
