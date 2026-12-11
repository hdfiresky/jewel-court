import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from skyrim_toolkit.bsa import ArchiveSet
archives = ArchiveSet(max_bytes=1500 * 1024 * 1024, verbose=False)
prefix = sys.argv[1].lower()
suffix = sys.argv[2] if len(sys.argv) > 2 else ".hkx"
for n in sorted(archives.names(suffix=suffix)):
    if n.lower().startswith(prefix):
        print(n)
