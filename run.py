#!/usr/bin/env python3
"""Lanceur simple pour NoteTool. """

import sys
from pathlib import Path

# Ajouter src/ au PYTHONPATH
src_dir = Path(__file__).parent / "src"
sys.path.insert(0, str(src_dir))

from notetool.main import main

if __name__ == "__main__":
    main()
