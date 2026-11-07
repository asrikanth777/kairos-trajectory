import sys
from pathlib import Path

# src/ layout without an installed package: make `import kairos` work under pytest.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
