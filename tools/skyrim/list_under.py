import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from skyrim_toolkit.bsa import ArchiveSet
archives = ArchiveSet(max_bytes=1500 * 1024 * 1024, verbose=False)
names = archives.names(suffix=".nif")
prefixes = [p.lower() for p in sys.argv[1:]]
for n in sorted(names):
    low = n.lower()
    if any(low.startswith(p) for p in prefixes):
        print(n)
