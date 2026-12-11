"""Find meshes on disk or in archives, and say whether they are skin-able.

This is the "which asset can I actually use" half of the toolkit: a NIF is only
useful if it is skinned (an armature can animate it), and it only renders correctly
if every texture it names can be resolved (loose file or extractable from a BSA).
"""
from pathlib import Path

from .bsa import texture_refs_in

SKIN_MARKERS = ("BSSkin::Instance", "NiSkinInstance", "BSSkin::BoneData")
SKIP_DIRS = ("\\lod", "dyndolod", "terrain", "_pgpatcher", "shadertest")


def is_skinned(path) -> bool:
    try:
        head = Path(path).read_bytes()
    except OSError:
        return False
    return any(marker.encode() in head for marker in SKIN_MARKERS)


def scan_loose_meshes(root, skinned_only=True):
    """Every usable .nif under a loose meshes folder (LOD/terrain excluded)."""
    root = Path(root)
    for path in sorted(root.rglob("*.nif")):
        low = str(path).lower()
        if any(bad in low for bad in SKIP_DIRS):
            continue
        if path.name.endswith("_0.nif"):          # LOD variants
            continue
        if skinned_only and not is_skinned(path):
            continue
        yield path


def scan_archive_meshes(archives, match=None):
    """Virtual mesh paths inside the game's archives."""
    rx = None
    if match:
        import re
        rx = re.compile(match, re.I)
    for name in archives.names(match=match, suffix=".nif"):
        if rx and not rx.search(name):
            continue
        if name.lower().endswith("_0.nif"):
            continue
        yield name


def catalog(workspace_assets, archives=None, match=None, limit=None):
    """Loose first, then archive-only names, as (name, where, path_or_None)."""
    rows = []
    root = Path(workspace_assets) / "meshes"
    if root.exists():
        for path in scan_loose_meshes(root):
            rel = "meshes\\" + str(path.relative_to(root)).replace("/", "\\")
            rows.append((rel, "loose", path))
    if archives:
        loose = {r[0].lower() for r in rows}
        for name in scan_archive_meshes(archives, match):
            if name.lower() not in loose:
                rows.append((name, "archive", None))
    rows.sort(key=lambda r: r[0].lower())
    return rows[:limit] if limit else rows
