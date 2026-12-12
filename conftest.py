import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT / "project"
for path in (ROOT, PROJECT):
    text = str(path)
    if text not in sys.path:
        sys.path.insert(0, text)
