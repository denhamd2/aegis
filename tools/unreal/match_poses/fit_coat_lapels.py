"""Give each lapel fold its jacket-edge weights without changing coat geometry."""
import argparse
from collections import defaultdict
import math
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from merge_clips_glb import read_glb, write_glb


def fit(source, output):
    document, data = read_glb(source)
    binary = bytearray(data)

    def attribute(primitive, name, format):
        accessor = document["accessors"][primitive["attributes"][name]]
        view = document["bufferViews"][accessor["bufferView"]]
        if "byteStride" in view or "sparse" in accessor or view.get("buffer", 0):
            raise ValueError(f"Expected contiguous coat attributes for {name}")
        width = struct.calcsize(format)
        start = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
        end = start + width * accessor["count"]
        return start, list(struct.iter_unpack(format, binary[start:end]))

    parts = {node["name"]: document["meshes"][node["mesh"]]["primitives"]
             for node in document["nodes"] if "mesh" in node}
    torso = parts["CoatBody"][0]
    _, body_positions = attribute(torso, "POSITION", "<3f")
    _, body_joints = attribute(torso, "JOINTS_0", "<4B")
    _, body_weights = attribute(torso, "WEIGHTS_0", "<4f")
    updated = 0
    max_distance = 0.0
    for lapel in parts["CoatLapel"]:
        _, lapel_positions = attribute(lapel, "POSITION", "<3f")
        _, uvs = attribute(lapel, "TEXCOORD_0", "<2f")
        joint_offset, lapel_joints = attribute(lapel, "JOINTS_0", "<4B")
        weight_offset, lapel_weights = attribute(lapel, "WEIGHTS_0", "<4f")
        anchors = defaultdict(list)
        for index, ((u, v), point) in enumerate(zip(uvs, lapel_positions, strict=True)):
            if u <= .01:
                anchors[(point[0] < 0, round(v, 6))].append(index)
        mapped = {}
        for index, ((_, v), point) in enumerate(zip(uvs, lapel_positions, strict=True)):
            inner = min(anchors[(point[0] < 0, round(v, 6))],
                        key=lambda i: math.dist(lapel_positions[i], point))
            if inner not in mapped:
                fold = lapel_positions[inner]
                body = min(range(len(body_positions)), key=lambda i: math.dist(body_positions[i], fold))
                distance = math.dist(body_positions[body], fold)
                if distance > .03:
                    raise ValueError(f"Coat fold {inner} is {distance:.3f} m from the jacket in bind pose")
                max_distance = max(max_distance, distance)
                mapped[inner] = body
            body = mapped[inner]
            if lapel_joints[index] == body_joints[body] and lapel_weights[index] == body_weights[body]:
                continue
            struct.pack_into("<4B", binary, joint_offset + 4*index, *body_joints[body])
            struct.pack_into("<4f", binary, weight_offset + 16*index, *body_weights[body])
            updated += 1
    write_glb(output, document, bytes(binary))
    print(f"{updated} lapel skin weights rebound, maximum bind anchor distance {max_distance*100:.2f} cm")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    fit(args.source, args.output)
