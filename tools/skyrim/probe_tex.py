import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from skyrim_toolkit.bsa import ArchiveSet
archives = ArchiveSet(max_bytes=2300 * 1024 * 1024, verbose=False)
for name in ("textures\\weapons\\imperial\\ImperialSword.dds",
             "textures\\armor\\stormcloaks\\StormcloaksCuirass.dds",
             "textures\\weapons\\steel\\SteelWarhammer.dds"):
    print(name, "->", archives.lookup(name))
    data = archives.read(name)
    print("   bytes", len(data) if data else None)
missing = json.loads((Path(__file__).parent / "extract_missing.json").read_text())
print("missing", len(missing))
