import re, sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from skyrim_toolkit.bsa import ArchiveSet
archives = ArchiveSet(verbose=False)
names = archives.names(suffix=".nif")
groups = defaultdict(list)
for n in names:
    low = n.lower()
    if low.startswith("meshes\\armor\\") or low.startswith("meshes\\clothes\\"):
        parts = low.split("\\")
        groups["\\".join(parts[:3])].append(n)
for key in sorted(groups):
    print(key, len(groups[key]))
