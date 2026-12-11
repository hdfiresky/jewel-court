import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from skyrim_toolkit.bsa import ArchiveSet
from skyrim_toolkit.config import data_dir

t = time.time()
archives = ArchiveSet(max_bytes=1500 * 1024 * 1024, verbose=False)
print("indexing...", flush=True)
names = archives.names(suffix=".nif")
print("indexed", len(archives.index), "entries in", round(time.time() - t, 1), "s")
print("large/unindexed:", sorted(archives._unindexed))
armor = [n for n in names if n.lower().startswith(("meshes\\armor\\", "meshes\\clothes\\"))]
print("armor+clothes nifs:", len(armor))
import re
for pat in (r"armor\\orcish\\", r"armor\\elven\\", r"armor\\stormcloaks\\",
            r"armor\\imperial\\", r"clothes\\thalmor", r"weapons\\(imperial|orcish|elven|steel|iron)\\"):
    rows = [n for n in names if re.search(pat, n, re.I)]
    print("==", pat, len(rows))
    for n in rows:
        print("  ", n)
