"""Smoke-test the notebook's plain Python cells from the repository root."""

import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
scope = {}
for cell in json.loads((root / "analysis.ipynb").read_text())["cells"]:
    if cell["cell_type"] == "code":
        exec(compile("".join(cell["source"]), "analysis.ipynb", "exec"), scope)
