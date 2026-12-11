"""List third-person humanoid animation names available in this install."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skyrim_toolkit.bsa import ArchiveSet

KEEP = re.compile(
    r"animations\\(idle|mt_idle|walkforward|runforward|sprintforward|"
    r"1hm_attack|1hm_attackpower|2hm_attack|2hm_attackpower|bow_|"
    r"mag_|magic_|cast|death|taunt|victory|cheer|idle_)", re.I)

archives = ArchiveSet(verbose=False)
names = archives.names(suffix=".hkx")
rows = [n for n in names
        if "actors\\character\\animations" in n.lower()
        and "_1stperson" not in n.lower()
        and KEEP.search(n)]
for n in sorted(rows):
    print(n)
print(len(rows), "files")
