import sys
from pathlib import Path

# Automatically ensure FraudLens root and backend directories are in sys.path
_current_file = Path(__file__).resolve()
_ml_dir = _current_file.parent
_root_dir = _ml_dir.parent
_backend_dir = _root_dir / "backend"

for d in [str(_backend_dir), str(_root_dir)]:
    if d not in sys.path:
        sys.path.insert(0, d)
