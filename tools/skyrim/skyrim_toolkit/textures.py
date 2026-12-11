"""Make a mesh's textures available where Blender will look for them.

PyNifly resolves `textures\\...` against its "sky_texture_path_1" preference. The
toolkit points that preference at the workspace `assets` folder, so this module's job
is only to guarantee each referenced DDS exists there - copying loose files, pulling
BSA-only ones out of the archives, and reporting what could not be resolved.

A quirk worth knowing: some mod NIFs store texture paths with a trailing slash
(`//textures/gray.dds/`). Blender's path handling raises on that, and an unpatched
PyNifly silently drops the material. `normalize_ref` strips the slashes; the importer
side of the toolkit warns when a material ended up without an image.
"""
from pathlib import Path
import shutil

from .bsa import texture_refs_in


def normalize_ref(ref: str) -> str:
    ref = str(ref).replace("/", "\\")
    ref = ref.replace("//", "\\")
    return ref.strip("\\")


class TextureResolver:
    def __init__(self, archives, assets_root, verbose=True):
        self.archives = archives
        self.assets = Path(assets_root)
        self.verbose = verbose
        self._cache = {}

    def exists(self, ref) -> bool:
        ref = normalize_ref(ref)
        if ref.lower() in self._cache:
            return self._cache[ref.lower()] is not None
        for base in (self.assets, self.archives.data):
            if (base / ref).exists():
                self._cache[ref.lower()] = base / ref
                return True
        return False

    def ensure(self, ref):
        """Return a copy of the texture *inside* `assets`, extracting if it is archived.

        `ArchiveSet.resolve` is happy to hand back a loose file in the game directory,
        which would leave the workspace depending on the install. A self-contained folder
        is the point, so anything outside `assets` is copied in and the copy returned.
        """
        ref = normalize_ref(ref)
        key = ref.lower()
        if key in self._cache:
            return self._cache[key]
        target = self.assets / ref
        if target.exists():
            self._cache[key] = target
            return target
        path = self.archives.resolve(ref, self.assets)
        if path is None:
            self._cache[key] = None
            return None
        path = Path(path)
        if path.resolve() != target.resolve():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
            if self.verbose:
                print("  textures: copied", ref)
            path = target
        self._cache[key] = path
        return path

    def ensure_many(self, refs):
        found, missing = [], []
        for ref in refs:
            p = self.ensure(ref)
            (found if p else missing).append(p or normalize_ref(ref))
        return found, missing

    def ensure_for_nif(self, nif_path, extra_refs=()):
        """Every texture named inside a NIF, plus any the caller knows about."""
        refs = list(dict.fromkeys(list(extra_refs) + texture_refs_in(nif_path)))
        found, missing = self.ensure_many(refs)
        if missing and self.verbose:
            print(f"  textures: {len(found)} ok, {len(missing)} unresolved "
                  f"e.g. {Path(missing[0]).name}")
        return found, missing

    def override(self, ref, source):
        """Point a texture reference at a file of your choosing (any texture, any mesh)."""
        target = self.assets / normalize_ref(ref)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(Path(source).read_bytes())
        self._cache.pop(normalize_ref(ref).lower(), None)
        return target
