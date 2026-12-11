import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from skyrim_toolkit.bsa import ArchiveSet
archives = ArchiveSet(verbose=False)
want = re.compile(sys.argv[1], re.I)
names = [n for n in archives.names(suffix=".nif") if want.search(n)]
for n in sorted(names):
    print(n)
print(len(names), "nifs")
