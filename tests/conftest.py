"""pytest conftest — repo kökü [tool.pytest.ini_options] pythonpath ve sys.path ile import edilebilir."""
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
