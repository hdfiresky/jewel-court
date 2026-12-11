"""Where the game data and the extracted workspace live.

Everything else in the toolkit takes these as arguments; the defaults only exist so
the CLI is usable without configuration. Override with env vars:

    SKYRIM_DATA        the game's Data folder
    SKYRIM_CACHE       where archive indexes are cached
    SKYRIM_WORKSPACE   default workspace (assets/, out/) for the CLI
"""
import os
from pathlib import Path

DEFAULT_DATA = Path(r"C:\Games\The Elder Scrolls - Skyrim - Special Edition\Data")


def data_dir() -> Path:
    return Path(os.environ.get("SKYRIM_DATA", DEFAULT_DATA)).expanduser()


def cache_dir() -> Path:
    p = Path(os.environ.get("SKYRIM_CACHE", Path.home() / ".cache" / "skyrim_toolkit"))
    p.mkdir(parents=True, exist_ok=True)
    return p


class Workspace:
    """One folder holding the files we copy out of the game plus our outputs.

    assets/  mirrors the game's Data folder (meshes/, textures/, anim/), so Blender's
             texture lookup is a single root path and imports need no rewriting
    out/     blends, frames, mp4, glb
    """

    def __init__(self, root, assets_dir=None, out_dir="out"):
        self.root = Path(root).expanduser().resolve()
        self.assets = Path(assets_dir).expanduser().resolve() if assets_dir else self.root / "assets"
        self.out = self.root / Path(out_dir)
        self.assets.mkdir(parents=True, exist_ok=True)
        self.out.mkdir(parents=True, exist_ok=True)

    def asset(self, rel) -> Path:
        return self.assets / str(rel).replace("\\", "/")

    def output(self, rel) -> Path:
        return self.out / str(rel).replace("\\", "/")

    def __repr__(self):
        return f"Workspace(root={self.root}, assets={self.assets}, out={self.out})"


def workspace_from_spec(spec_path, config) -> Workspace:
    """Resolve a spec's workspace block, relative to the spec file."""
    here = Path(spec_path).resolve().parent
    section = config.get("workspace", {})
    root = section.get("root", ".")
    assets = section.get("assets")
    out = section.get("out", "out")

    def r(p):
        p = Path(p).expanduser()
        return p if p.is_absolute() else (here / p)

    return Workspace(r(root), assets_dir=r(assets) if assets else None, out_dir=out)
