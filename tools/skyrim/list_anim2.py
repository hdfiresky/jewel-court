import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from skyrim_toolkit.bsa import ArchiveSet
archives = ArchiveSet(verbose=False)
names = [n for n in archives.names(suffix=".hkx")
         if "actors\\character\\animations" in n.lower() and "_1stperson" not in n.lower()]
print("total", len(names))
want = re.compile(sys.argv[1] if len(sys.argv) > 1 else r".")
for n in sorted(names):
    if want.search(n):
        print(n)
