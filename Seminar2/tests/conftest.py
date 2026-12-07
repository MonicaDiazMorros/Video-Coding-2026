"""Add Seminar2 to the import path for pytest from the repository root."""

import sys
from pathlib import Path

SEMINAR2_DIR = Path(__file__).resolve().parents[1]
if str(SEMINAR2_DIR) not in sys.path:
    sys.path.insert(0, str(SEMINAR2_DIR))
