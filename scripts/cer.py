#!/usr/bin/env python3
"""Entry point for the installed plugin's internal utilities."""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
if sys.version_info < (3, 10):
    sys.exit("CER requires Python 3.10 or later")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cer.cli import main

if __name__ == "__main__":
    sys.exit(main())
