"""Batch-extract the cast's NIFs, HKX and textures, one archive pass each.

    python tools/skyrim/extract_set.py

`ArchiveSet.read()` re-opens the whole archive per file, which makes a 60-NIF
manifest take minutes on the 1.1 GB Meshes0. Here each archive is parsed once and
every wanted file is pulled in that pass.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "skyrim"))

from skyrim_toolkit.bsa import ArchiveSet, norm, texture_refs_in
from prepare_cast import NIFS, ANIMS

ASSETS = HERE / "assets"
CACHE = HERE / "extract_cache.json"


def batch(archives, wanted):
    """Extract every wanted virtual path; return the ones not found anywhere."""
    wanted = {norm(w): w for w in wanted}
    found = {}
    by_archive = {}
    for key in wanted:
        hit = archives.lookup(key)
        if hit:
            by_archive.setdefault(hit[0], set()).add(key)
    from bethesda_structs.archive.bsa import BSAArchive
    for archive in sorted(by_archive):
        keys = by_archive[archive]
        print("open", archive.name, round(archive.stat().st_size / 1e9, 2), "GB",
              len(keys), "wanted", flush=True)
        arc = BSAArchive(archive.read_bytes())
        for entry in arc.iter_files():
            key = norm(str(entry.filepath))
            if key not in keys or key in found:
                continue
            data = archives._decompress(entry.data)
            if data is None:
                continue
            rel = str(entry.filepath).replace("/", "\\")
            target = ASSETS / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            found[key] = target
            print("  ", rel, round(len(data) / 1024), "KB", flush=True)
    return [wanted[k] for k in wanted if k not in found]


def main():
    archives = ArchiveSet(max_bytes=2300 * 1024 * 1024, verbose=False)
    print("indexing", flush=True)
    archives.index
    print("index", len(archives.index), flush=True)
    missing = batch(archives, NIFS + ANIMS)
    print("first pass missing", len(missing), missing[:5], flush=True)

    refs = set()
    for rel in NIFS:
        path = ASSETS / rel
        if path.exists():
            refs.update(texture_refs_in(path))
    todo = []
    for ref in refs:
        if not (ASSETS / ref).exists() and not (Path(archives.data) / ref).exists():
            todo.append(ref)
    print("textures to extract", len(todo), flush=True)
    missing = batch(archives, todo)
    print("MISSING", len(missing))
    for rel in missing[:60]:
        print("  ", rel)
    (HERE / "extract_missing.json").write_text(json.dumps(missing, indent=2))


if __name__ == "__main__":
    main()
