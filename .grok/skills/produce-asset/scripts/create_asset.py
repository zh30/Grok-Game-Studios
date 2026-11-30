#!/usr/bin/env python3
"""Ship the game-creation asset entry.

A 3D mesh request starts Blender and writes a base mesh (.glb). A still, a
sprite sheet, a video reference, UI, or audio does not start Blender. If the
Blender binary cannot be executed, this process says so and writes no mesh.
"""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

DEFAULT_BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
BLENDER_SCRIPT = Path(__file__).with_name("blender_base_mesh.py")
BLENDER_TIMEOUT_SECONDS = 120

# Normalized forms of the classify row "A 3D mesh or `.glb`".
BASE_MESH_REQUESTS = frozenset(
    {
        "a 3d mesh or .glb",
        "mesh",
        "glb",
        ".glb",
        "3d素素材",
        "base-mesh",
        "base mesh",
    }
)


def normalize_request(request):
    return " ".join(request.strip().lower().replace("`", "").split())


def is_base_mesh_request(request):
    """True only when this asset step is creating a 3D素素材."""
    key = normalize_request(request)
    if key in BASE_MESH_REQUESTS:
        return True
    return key.startswith("a 3d mesh")


def blender_executable():
    return os.environ.get("CCGS_BLENDER", DEFAULT_BLENDER)


def file_vertex_count(path):
    data = Path(path).read_bytes()
    if len(data) < 20 or data[:4] != b"glTF":
        raise RuntimeError("not a glb")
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


def printed_vertex_count(blender_output):
    count = None
    for line in blender_output.splitlines():
        if line.startswith("vertex_count="):
            count = int(line.split("=", 1)[1])
    if count is None:
        raise RuntimeError("Blender reported no vertex count")
    return count


def discard_mesh(path):
    if path.is_file():
        path.unlink()


def create_base_mesh(out_path, blender):
    """Start Blender and write the base mesh. Return the file's vertex count.

    Raises RuntimeError('Blender did not run') when the binary cannot be
    executed. Raises RuntimeError('Blender failed') when a start produces
    no usable mesh. Either way, out_path is not left behind as a stand-in.
    """
    binary = Path(blender)
    discard_mesh(out_path)
    if not binary.is_file() or not os.access(binary, os.X_OK):
        raise RuntimeError("Blender did not run")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    command = [
        str(binary),
        "--background",
        "--factory-startup",
        "--python-exit-code",
        "1",
        "--python",
        str(BLENDER_SCRIPT),
        "--",
        str(out_path),
    ]
    try:
        process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
    except OSError:
        discard_mesh(out_path)
        raise RuntimeError("Blender did not run")
    print(f"started: {binary}", flush=True)
    try:
        output, _unused = process.communicate(timeout=BLENDER_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        process.kill()
        process.communicate()
        discard_mesh(out_path)
        raise RuntimeError("Blender failed")
    sys.stdout.write(output or "")
    if output and not output.endswith("\n"):
        sys.stdout.write("\n")
    if process.returncode != 0:
        discard_mesh(out_path)
        raise RuntimeError("Blender failed")
    try:
        reported = printed_vertex_count(output or "")
        counted = file_vertex_count(out_path)
    except (OSError, RuntimeError, ValueError, KeyError, json.JSONDecodeError):
        discard_mesh(out_path)
        raise RuntimeError("Blender failed")
    if reported <= 0 or counted <= 0 or reported != counted:
        discard_mesh(out_path)
        raise RuntimeError("Blender failed")
    print(f"vertex_count={counted}")
    print(f"mesh={out_path}")
    return counted


def main(argv):
    parser = argparse.ArgumentParser(description="Create one game asset request.")
    parser.add_argument("--request", required=True, help="Classify-row text for this asset.")
    parser.add_argument("--out", help="Destination .glb. Required for a 3D mesh.")
    args = parser.parse_args(argv)
    if not is_base_mesh_request(args.request):
        print(f"request={args.request}")
        print("base_mesh=no")
        print("blender_started=no")
        return 0
    if not args.out:
        print("a 3D mesh request needs --out", file=sys.stderr)
        return 1
    out_path = Path(args.out)
    if out_path.suffix.lower() != ".glb":
        print("the 3D素素材 path must end in .glb", file=sys.stderr)
        return 1
    try:
        create_base_mesh(out_path, blender_executable())
    except RuntimeError as error:
        message = str(error)
        print(message)
        print("blender_started=no" if message == "Blender did not run" else "blender_started=yes")
        print("base_mesh=no")
        return 2 if message == "Blender did not run" else 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
