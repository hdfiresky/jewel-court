"""Read the game's .bsa archives without extracting them wholesale.

Skyrim SE archives (v105) keep folders and file names in separate index blocks, so a
name is not enough to locate data - the toolkit uses `bethesda_structs` to parse the
index, which also yields each entry's bytes (usually an LZ4 frame).

Indexes are cached per archive under SKYRIM_CACHE, keyed by size and mtime. Archives
bigger than `max_bytes` are not indexed (a 2 GB texture pack would have to be read
into memory); for those, `read()` falls back to an mmap scan for the name, which is
how the prior one-off extractor worked.
"""
import json
import lz4.frame
import mmap
import os
import re
from pathlib import Path

from .config import cache_dir, data_dir

LZ4_MAGIC = b"\x04\x22\x4d\x18"
BSA_MAGIC = b"BSA\x00"


def norm(name: str) -> str:
    """Archive names are case-insensitive and use backslashes in-game."""
    return str(name).replace("/", "\\").strip("\\").lower()


class ArchiveSet:
    """All .bsa files in a Data folder, addressed by virtual path."""

    def __init__(self, data=None, cache=None, max_bytes=512 * 1024 * 1024, verbose=True):
        self.data = Path(data or data_dir())
        self.cache = Path(cache or cache_dir())
        self.cache.mkdir(parents=True, exist_ok=True)
        self.max_bytes = max_bytes
        self.verbose = verbose
        self._index = None
        self._large = set()
        self._unindexed = set()
        self._handles = {}

    # ------------------------------------------------------------------ files
    @property
    def archives(self):
        return sorted(p for p in self.data.glob("*.bsa") if p.is_file())

    def _log(self, msg):
        if self.verbose:
            print(msg)

    # ------------------------------------------------------------------ index
    def _names_cache(self, path: Path) -> Path:
        stat = path.stat()
        return self.cache / f"{path.stem}.{stat.st_size}.{int(stat.st_mtime)}.names.json"

    def _archive_names(self, path: Path):
        cache = self._names_cache(path)
        if cache.exists():
            try:
                return json.loads(cache.read_text(encoding="utf-8"))
            except Exception:
                cache.unlink(missing_ok=True)
        if path.stat().st_size > self.max_bytes:
            self._large.add(path.name)
            self._unindexed.add(path.name)
            return []
        try:
            from bethesda_structs.archive.bsa import BSAArchive
            arc = BSAArchive(path.read_bytes())
            names = [str(f.filepath).replace("/", "\\") for f in arc.iter_files()]
        except Exception as exc:                      # corrupt or unsupported archive
            self._log(f"  ! {path.name}: {exc}")
            self._unindexed.add(path.name)
            return []
        cache.write_text(json.dumps(names), encoding="utf-8")
        return names

    @property
    def index(self):
        if self._index is None:
            table = {}
            for path in self.archives:
                for name in self._archive_names(path):
                    table.setdefault(norm(name), (path, name))
            self._index = table
            self._log(f"indexed {len(table)} files from {len(self.archives)} archives"
                      + (f" ({len(self._large)} too large to index)" if self._large else ""))
        return self._index

    def refresh(self):
        self._index = None
        return self.index

    # ------------------------------------------------------------------ query
    def names(self, match=None, suffix=None):
        """Virtual paths, optionally filtered by a regex or an extension."""
        rx = re.compile(match, re.I) if isinstance(match, str) else match
        out = []
        for key, (_, name) in self.index.items():
            if suffix and not key.endswith(norm(suffix)):
                continue
            if rx and not rx.search(name):
                continue
            out.append(name)
        return sorted(out)

    def lookup(self, name):
        return self.index.get(norm(name))

    def has(self, name):
        return norm(name) in self.index

    # ------------------------------------------------------------------ bytes
    @staticmethod
    def _decompress(blob):
        if blob[:4] == LZ4_MAGIC:
            return lz4.frame.decompress(blob)
        return blob

    def _read_indexed(self, archive: Path, want: str):
        from bethesda_structs.archive.bsa import BSAArchive
        arc = self._handles.get(archive)
        if arc is None:
            arc = BSAArchive(archive.read_bytes())
            self._handles[archive] = arc
        for entry in arc.iter_files():
            if norm(str(entry.filepath)) == want:
                return self._decompress(entry.data)
        return None

    def _scan_archive(self, archive: Path, name: str):
        """Find '<length><name><u32 size><data>' in a file, without loading it.

        The data section keeps the name inline, so this works on archives that are too
        large to index. The search is case-insensitive - archives store names in their
        original case, and a dossier written as `BanditF.dds` is stored as
        `banditf.dds` often enough that an exact byte search quietly misses files.
        mmap keeps memory flat.
        """
        want = norm(name)
        leaf = want.rsplit("\\", 1)[-1].encode("ascii", "ignore")
        pattern = re.compile(re.escape(leaf), re.I)
        with open(archive, "rb") as fh:
            try:
                mm = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)
            except ValueError:
                return None
            try:
                for match in pattern.finditer(mm):
                    pos = match.start()
                    before = mm[max(0, pos - 1):pos]
                    if before not in (bytes([len(leaf)]), b"\\", b"/"):
                        continue          # the tail of a longer name
                    p = match.end()
                    size = int.from_bytes(mm[p:p + 4], "little")
                    body = mm[p + 4:p + 4 + size]
                    if body[:4] == LZ4_MAGIC or body[:4] == b"DDS " or body[:4] == b"\x57\xe0\xe0\x57":
                        try:
                            data = self._decompress(body)
                        except Exception:
                            data = None
                        if data is not None and len(data) == size:
                            return data
            finally:
                mm.close()
        return None

    def read(self, name):
        want = norm(name)
        hit = self.lookup(want)
        if hit:
            archive, _ = hit
            data = self._read_indexed(archive, want)
            if data is not None:
                return data
        for archive in self.archives:                 # large/unindexed archives only
            if archive.name not in self._unindexed:
                continue
            data = self._scan_archive(archive, want)
            if data is not None:
                return data
        return None

    def extract(self, name, dest_root, overwrite=False):
        """Write one file under dest_root, keeping its virtual path; returns the path or None."""
        want = norm(name)
        hit = self.lookup(want)
        rel = (hit[1] if hit else str(name)).replace("/", "\\")
        target = Path(dest_root) / rel
        if target.exists() and not overwrite:
            return target
        data = self.read(rel)
        if data is None:
            return None
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return target

    def resolve(self, name, assets_root, overwrite=False):
        """Loose copy in the workspace, else a loose file in Data, else extract a copy."""
        rel = str(name).replace("/", "\\").strip("\\")
        for base in (Path(assets_root), self.data):
            p = base / rel
            if p.exists():
                return p
        return self.extract(rel, assets_root, overwrite=overwrite)

    # ------------------------------------------------------------------ extras
    def textures_for(self, nif_path, assets_root, refs):
        """Make every texture a NIF refers to available on disk."""
        found, missing = [], []
        for ref in refs:
            p = self.resolve(ref, assets_root)
            (found if p else missing).append(p or ref)
        return found, missing


RE_TEXTURE = re.compile(r"textures[\\/][\x20-\x7e]{3,140}?\.(?:dds|tga)", re.I)


def texture_refs_in(path):
    """Texture paths embedded in a NIF (or any file) - enough to drive extraction."""
    try:
        raw = Path(path).read_bytes().decode("latin-1")
    except OSError:
        return []
    seen, out = set(), []
    for m in RE_TEXTURE.finditer(raw):
        ref = m.group(0).replace("/", "\\")
        if ref.lower() not in seen:
            seen.add(ref.lower())
            out.append(ref)
    return out
