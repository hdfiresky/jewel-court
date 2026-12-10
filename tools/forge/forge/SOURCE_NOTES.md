# Implementation references

All twelve repositories were reachable. The links identify the inspected files. Short hashes are Git blob IDs, not repository revisions. Licence notes describe the inspected upstream code and do not grant redistribution rights. Forge uses original implementations and the supplied V6 source. No third-party code, binary, model or artwork from these repositories is bundled. Integration with the upstream applications was not tested.

| Repository and source | Licence observed | Decision |
|---|---|---|
| [H0wZy/captureforge](https://github.com/H0wZy/captureforge/blob/main/captureforge/face/bake.py) · 05b72a252 | GPL-3.0-or-later | Evaluated coordinates and relative keys. Use independent direct key edits on Blender 4.3.2, below the add-on’s stated minimum. |
| [VGCLUB/facefit-mpfb](https://github.com/VGCLUB/facefit-mpfb/blob/master/facefit/session.py) · e63a8aaa1 | GPL-3.0 | Fit and compare normalized reference landmarks. No MPFB, detector, bridge or server needed for marked points. |
| [Callum-OP/Character-Editor](https://github.com/Callum-OP/Character-Editor/blob/main/backend/rigger/face_shapekeys.py) · 2fd89c3c6 | No root licence found. Treat as all rights reserved | Study of local anchor falloffs only. Generic masks and callbacks replace character-specific definitions. |
| [riel-gab/hairmesh](https://github.com/riel-gab/hairmesh/blob/main/hairmesh/core/curves.py) · be0055a42 | GPL-3.0-or-later, separate assets | Curve continuity and quad strips. Reuse V6 Catmull–Rom with transported profiles instead of installing a Blender 5.1 extension. |
| [GixoXYZ/BlenderGBHTool](https://github.com/GixoXYZ/BlenderGBHTool/blob/main/properties.py) · 43b65f971 | GPL-2.0-or-later | Guide parameters, card controls and bone assignment. Use plain Python and serialized guides without UI or libraries. |
| [ysk424/tokoya](https://github.com/ysk424/tokoya/blob/main/_initial_groom.py) · 7912d8a78 | MIT | Tangent flow and nearby surface checks. Native scalp projection and secondary keys avoid GPU simulation dependencies. |
| [MeshInspector/MeshLib](https://github.com/MeshInspector/MeshLib/blob/master/source/MRMesh/MRMeshCollide.cpp) · 9dbdc7f7a | Custom restricted licence, non-commercial terms | Tree traversal and triangle filtering as design context. No SDK, predicates or source included. |
| [rpopovici/mesh-utils](https://github.com/rpopovici/mesh-utils/blob/master/mesh_select_overlapping.py) · 945206501 | GPL-3.0 | Separate local adjacency from candidate intersections. Native BVH, interval tests and coplanar fallback. |
| [libigl/libigl](https://github.com/libigl/libigl/blob/main/include/igl/point_mesh_squared_distance.cpp) · 1e9dd99f1 | MPL-2.0 for this file, other parts GPL | Keep nearest surface point, triangle and distance together. No C++ build. |
| [pyvista/pyvista](https://github.com/pyvista/pyvista/blob/main/pyvista/plotting/mapper.py) · 0f2c5a2ff | MIT | Separate scalar mapping and color ranges. Fixed normalized heat ramp without VTK. |
| [nmwsharp/polyscope-py](https://github.com/nmwsharp/polyscope-py/blob/master/src/polyscope/surface_mesh.py) · 9d6c9fb61 | MIT | Attach quantities to vertex and face indices. Sidecar files can be read headlessly without OpenGL. |
| [DLR-RM/BlenderProc](https://github.com/DLR-RM/BlenderProc/blob/main/blenderproc/python/renderer/RendererUtility.py) · 84e9fd6a7 | GPL-3.0 | Separate sample, denoise and pass controls. Reuse one Cycles scene without an external runner. |

Additional checks included HairMesh topology, Character Editor wrapping, the FaceFit end-to-end script and [MeshLib licence](https://github.com/MeshInspector/MeshLib/blob/master/LICENSE). Keep the V6 reference notes separately for the earlier work.
