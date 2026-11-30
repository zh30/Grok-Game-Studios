# Run by Blender, not by the test. Creates one fixed base mesh and exports it.
# The vertex count is read back from the file Blender just wrote.

import json
import sys
from pathlib import Path

import bpy


BASE_SIZE = 2.0


def file_vertex_count(path):
    data = Path(path).read_bytes()
    if data[:4] != b"glTF":
        raise RuntimeError("Blender did not write a glb")
    offset = 12
    json_length = int.from_bytes(data[offset : offset + 4], "little")
    chunk_type = data[offset + 4 : offset + 8]
    if chunk_type != b"JSON":
        raise RuntimeError("glb is missing its JSON chunk")
    document = json.loads(data[offset + 8 : offset + 8 + json_length])
    total = 0
    for mesh in document.get("meshes", []):
        for primitive in mesh.get("primitives", []):
            index = primitive.get("attributes", {}).get("POSITION")
            if index is None:
                continue
            total += int(document["accessors"][index]["count"])
    return total


def main():
    out = Path(sys.argv[sys.argv.index("--") + 1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.mesh.primitive_cube_add(size=BASE_SIZE, location=(0.0, 0.0, 0.0))
    mesh_object = bpy.context.active_object
    mesh_object.name = "BaseMesh"
    if len(mesh_object.data.vertices) <= 0:
        raise RuntimeError("base mesh has no vertices")
    bpy.ops.export_scene.gltf(filepath=str(out), export_format="GLB")
    count = file_vertex_count(out)
    if count <= 0:
        raise RuntimeError("exported base mesh has no vertices")
    print(f"blender_executable={bpy.app.binary_path}")
    print(f"vertex_count={count}")


if __name__ == "__main__":
    main()
