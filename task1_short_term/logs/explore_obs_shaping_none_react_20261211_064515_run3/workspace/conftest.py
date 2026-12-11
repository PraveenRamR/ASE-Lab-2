"""Test configuration.

Note: pytest must be started from the repository root, otherwise src/ is not on the path.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
