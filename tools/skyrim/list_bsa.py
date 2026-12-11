import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from skyrim_toolkit.config import data_dir
for p in sorted(Path(data_dir()).glob("*.bsa")):
    print(f"{p.stat().st_size/1e6:8.1f} MB  {p.name}")
