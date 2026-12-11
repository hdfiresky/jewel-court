import re, sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from skyrim_toolkit.bsa import ArchiveSet
archives = ArchiveSet(max_bytes=1500 * 1024 * 1024, verbose=False)
names = [n for n in archives.names(suffix=".hkx") if "actors\\character" in n.lower()]
root = "meshes\\actors\\character\\animations\\"
sub = Counter()
for n in names:
    low = n.lower()
    if low.startswith(root):
        rest = low[len(root):]
        parts = rest.split("\\")
        if len(parts) > 1:
            sub[parts[0]] += 1
for k, v in sorted(sub.items()):
    print(f"{v:5d}  {k}")
print("--- death/kill/taunt/cheer/victory")
for n in sorted(names):
    low = n.lower()
    if re.search(r"(death|dying|kill|dead|taunt|cheer|victory|celebr|applaud)", low):
        print(n)
