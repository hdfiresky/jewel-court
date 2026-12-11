"""skyrim_toolkit - take any Skyrim body, texture and animation into Blender.

Host-side modules (`bsa`, `assets`, `textures`, `config`, `cli`) run in normal Python.
Blender-side modules (`rig`, `anim`, `scene`, `pipeline`) import `bpy`, so import them
only from a script running inside Blender.

    from skyrim_toolkit.bsa import ArchiveSet
    archives = ArchiveSet()
    print(archives.names(match="idlewave", suffix=".hkx"))
"""
__version__ = "0.1.0"

__all__ = ["__version__"]
