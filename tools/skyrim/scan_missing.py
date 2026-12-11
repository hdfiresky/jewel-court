"""Second-chance extraction for textures inside BSAs the indexer cannot parse.

Textures0-8 use a layout `bethesda_structs` rejects, so they stay out of the name
index. A regex over 1 GB is far too slow; lowercasing 8 MB chunks and calling
`bytes.find` per leaf name is C speed and finds every name in seconds.

    python tools/skyrim/scan_missing.py
"""
import json
import mmap
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from skyrim_toolkit.bsa import ArchiveSet, LZ4_MAGIC, norm

ASSETS = HERE / "assets"
CHUNK = 8 * 1024 * 1024


def scan(archives, wanted):
    remaining = {}
    for w in wanted:
        leaf = norm(w).rsplit("\\", 1)[-1]
        remaining.setdefault(leaf, w)
    found = {}
    for archive in archives.archives:
        if archive.name not in archives._unindexed or not remaining:
            continue
        print("scan", archive.name, len(remaining), "names", flush=True)
        with open(archive, "rb") as fh, mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ) as mm:
            total = len(mm)
            start = 0
            while start < total and remaining:
                blob = bytes(mm[start:start + CHUNK + 260]).lower()
                for leaf in list(remaining):
                    needle = leaf.encode("ascii", "ignore")
                    pos = blob.find(needle)
                    while pos >= 0:
                        absolute = start + pos
                        before = blob[pos - 1:pos] if pos else b""
                        if before not in (bytes([len(leaf)]), b"\\", b"/", b"\x00"):
                            pos = blob.find(needle, pos + 1)
                            continue
                        p = absolute + len(leaf)
                        size = int.from_bytes(mm[p:p + 4], "little")
                        body = mm[p + 4:p + 4 + size]
                        data = None
                        if body[:4] == LZ4_MAGIC:
                            try:
                                data = archives._decompress(body)
                            except Exception:
                                data = None
                        elif body[:4] == b"DDS ":
                            data = body
                        if data:
                            rel = remaining.pop(leaf)
                            target = ASSETS / rel
                            target.parent.mkdir(parents=True, exist_ok=True)
                            target.write_bytes(data)
                            found[leaf] = rel
                            print("  ", rel, len(data) // 1024, "KB", flush=True)
                            break
                        pos = blob.find(needle, pos + 1)
                start += CHUNK
    return remaining


def wanted():
    """Every diffuse texture referenced by the current cast specs that is not on disk.

    Only albedo maps are needed: the builder keeps the Base Color image and drops the
    normal/specular maps at miniature scale.
    """
    from skyrim_toolkit.bsa import texture_refs_in
    refs = set()
    for spec_path in sorted((HERE / "cast").glob("*.json")):
        spec = json.loads(spec_path.read_text())
        for part in spec.get("parts", []) + spec.get("weapons", []):
            nif = ASSETS / part["nif"]
            if nif.exists():
                refs.update(texture_refs_in(nif))
    skip = ("_n.dds", "_m.dds", "_e.dds", "_s.dds", "_msn.dds", "_sk.dds")
    return sorted(r for r in refs
                  if not (ASSETS / r).exists() and not r.lower().endswith(skip))


def main():
    missing = wanted()
    print("wanted", len(missing))
    archives = ArchiveSet(max_bytes=2300 * 1024 * 1024, verbose=False)
    archives.index
    left = scan(archives, missing)
    print("still missing", len(left))
    for leaf, rel in sorted(left.items())[:80]:
        print("  ", rel)


if __name__ == "__main__":
    main()
