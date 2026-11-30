#!/usr/bin/env python3
"""Drive the shipped asset entry: a 3D素素材 starts Blender; a still does not.

The vertex count is parsed from the .glb Blender wrote. It is not a constant
in this file.
"""

import json
import os
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ENTRY = ROOT / ".grok" / "skills" / "produce-asset" / "scripts" / "create_asset.py"
REAL_BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"

STILL = "A still: character, prop, icon, tile, background"
OTHER_NON_MESH = (
    "A set or palette swap",
    "Frames, a cycle, or a sprite sheet",
    "An animatic, motion test, VFX preview, or loop",
    "UI that must show exact text, numbers, or a fixed layout",
    "Audio",
)


def file_vertex_count(path):
    data = Path(path).read_bytes()
    if len(data) < 20 or data[:4] != b"glTF":
        raise AssertionError(f"{path} is not a glb")
    offset = 12
    json_length = int.from_bytes(data[offset : offset + 4], "little")
    if data[offset + 4 : offset + 8] != b"JSON":
        raise AssertionError("glb is missing its JSON chunk")
    document = json.loads(data[offset + 8 : offset + 8 + json_length])
    total = 0
    found = False
    for mesh in document.get("meshes", []):
        for primitive in mesh.get("primitives", []):
            index = primitive.get("attributes", {}).get("POSITION")
            if index is None:
                continue
            found = True
            total += int(document["accessors"][index]["count"])
    if not found:
        return 0
    return total


def last_vertex_count(text):
    count = None
    for line in text.splitlines():
        if line.startswith("vertex_count="):
            count = int(line.split("=", 1)[1])
    if count is None:
        raise AssertionError("entry reported no vertex_count")
    return count


def run_entry(request, out, env, check=True):
    command = [sys.executable, str(ENTRY), "--request", request]
    if out is not None:
        command.extend(["--out", str(out)])
    completed = subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        env=env,
        cwd=str(ROOT),
    )
    if check and completed.returncode != 0:
        sys.stdout.write(completed.stdout)
        raise AssertionError(f"entry exited {completed.returncode} for {request!r}")
    return completed


def assert_blender_not_started(completed, marker, label):
    if marker.exists():
        raise AssertionError(f"{label} started Blender")
    if completed.returncode != 0:
        raise AssertionError(f"{label} exited {completed.returncode}")
    if "blender_started=no" not in completed.stdout:
        raise AssertionError(f"{label} did not report blender_started=no")
    if "started:" in completed.stdout or "Blender quit" in completed.stdout:
        raise AssertionError(f"{label} launched Blender")
    if REAL_BLENDER in completed.stdout:
        raise AssertionError(f"{label} named the Blender binary")


def main():
    if not ENTRY.is_file():
        raise SystemExit(f"missing shipped entry: {ENTRY}")
    env = os.environ.copy()
    env.pop("CCGS_BLENDER", None)
    with tempfile.TemporaryDirectory(prefix="blender-asset-") as temporary:
        root = Path(temporary)
        mesh = root / "base.glb"
        mesh_run = run_entry("A 3D mesh or .glb", mesh, env)
        sys.stdout.write(mesh_run.stdout)
        if f"started: {REAL_BLENDER}" not in mesh_run.stdout:
            raise AssertionError("3D entry did not start the Blender binary")
        if f"blender_executable={REAL_BLENDER}" not in mesh_run.stdout:
            raise AssertionError("Blender did not report its own executable")
        reported = last_vertex_count(mesh_run.stdout)
        counted = file_vertex_count(mesh)
        if counted <= 0 or reported <= 0 or counted != reported:
            raise AssertionError(
                f"vertex count mismatch reported={reported} file={counted}"
            )
        print(f"PASS 3d_vertex_count={counted}")

        marker = root / "sentinel-started"
        sentinel = root / "sentinel-blender.sh"
        sentinel.write_text(
            "#!/bin/sh\nprintf '%s\\n' started > \"$CCGS_SENTINEL_MARKER\"\nexit 0\n",
            encoding="utf-8",
        )
        sentinel.chmod(sentinel.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        sentinel_env = env.copy()
        sentinel_env["CCGS_BLENDER"] = str(sentinel)
        sentinel_env["CCGS_SENTINEL_MARKER"] = str(marker)
        still_out = root / "still.glb"
        still_run = run_entry(STILL, still_out, sentinel_env)
        assert_blender_not_started(still_run, marker, "2d still")
        if still_out.exists():
            raise AssertionError("2d still wrote a mesh")
        print("PASS 2d_still_did_not_start_blender")

        for request in OTHER_NON_MESH:
            other_out = root / "other.glb"
            if other_out.exists():
                other_out.unlink()
            other_run = run_entry(request, other_out, sentinel_env)
            assert_blender_not_started(other_run, marker, request)
            if other_out.exists():
                raise AssertionError(f"{request} wrote a mesh")
        print("PASS other_rows_did_not_start_blender")

        missing_env = env.copy()
        missing_env["CCGS_BLENDER"] = str(root / "missing-blender")
        missing_out = root / "missing.glb"
        missing_run = run_entry("A 3D mesh or .glb", missing_out, missing_env, check=False)
        sys.stdout.write(missing_run.stdout)
        if missing_run.returncode == 0:
            raise AssertionError("missing Blender exited 0")
        if "Blender did not run" not in missing_run.stdout:
            raise AssertionError("missing Blender was not reported")
        if missing_out.exists():
            raise AssertionError("missing Blender still presented a mesh")
        if "started:" in missing_run.stdout:
            raise AssertionError("missing Blender was started")
        print("PASS missing_blender_did_not_run")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except AssertionError as error:
        print(f"FAIL {error}")
        sys.exit(1)
