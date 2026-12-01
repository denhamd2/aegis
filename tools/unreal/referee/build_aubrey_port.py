"""Fit the authored Aubrey mesh and transfer the Godot referee clips at 60 fps.

Run with Blender's Python (NumPy) and the original Aegis game assets.
See README.md for the source revision, rebuild command and Unreal import.
"""

import argparse
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from merge_clips_glb import read_glb, write_glb

# Stable Interchange take order. New takes append after this list.
CLIP_TICKS = {
    "Ref_Stand": 180, "Ref_Walk": 56, "Ref_Jog": 40,
    "Ref_Shuffle_L": 48, "Ref_Shuffle_R": 48, "Ref_Watch": 180,
    "Ref_Count_Down": 28, "Ref_Slap": 40, "Ref_Count_Up": 32,
    "Ref_Call_Bell": 72, "Ref_Raise_Hand": 120,
    "Ref_Reach": 112, "Ref_Hand_Over": 116, "Ref_Place": 120,
}

FITTED_SURFACES = {
    "Aubrey_Body", "Aubrey_Brows", "Aubrey_Lashes", "Aubrey_Shirt",
    "Aubrey_Collar", "Aubrey_Pocket", "Aubrey_Patch", "Aubrey_Belt",
    "Aubrey_Trousers",
}


def float_accessor(doc, binary, index):
    accessor = doc["accessors"][index]
    view = doc["bufferViews"][accessor["bufferView"]]
    width = {"SCALAR": 1, "VEC3": 3, "VEC4": 4}[accessor["type"]]
    if "sparse" in accessor or accessor["componentType"] != 5126 or view["buffer"] != 0:
        raise ValueError(f"Expected a dense float accessor at index {index}")
    return np.ndarray(
        (accessor["count"], width), dtype="<f4", buffer=binary,
        offset=view.get("byteOffset", 0) + accessor.get("byteOffset", 0),
        strides=(view.get("byteStride", width * 4), 4),
    )


def smooth(low, high, values):
    t = np.clip((values - low) / (high - low), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def window(start, full, fade, end, values):
    return smooth(start, full, values) * (1.0 - smooth(fade, end, values))


def fitted_positions(points):
    # Aubrey's GLB mesh is authored in metres, with Y up and +Z forward.
    # One continuous field keeps adjacent pieces of the uniform registered.
    x, height, depth = points.T
    lateral = np.abs(x)
    side = np.sign(x)
    out = points.copy()

    torso = 1.0 - smooth(0.18, 0.31, lateral)
    waist = window(0.95, 1.04, 1.15, 1.28, height) * torso
    hip = window(0.68, 0.83, 0.93, 1.06, height)
    thigh = window(0.35, 0.58, 0.70, 0.86, height)
    out[:, 0] += 0.0040 * side * waist * smooth(0.035, 0.12, lateral)
    out[:, 0] -= 0.0070 * side * hip * smooth(0.04, 0.17, lateral)
    out[:, 0] -= 0.0030 * side * thigh * smooth(0.075, 0.16, lateral)
    bust = window(1.17, 1.27, 1.35, 1.47, height) * torso
    out[:, 2] -= 0.0070 * bust * smooth(0.045, 0.125, depth)
    out[:, 2] += 0.0040 * hip * smooth(0.055, 0.15, -depth)
    shoulder = window(0.12, 0.19, 0.248, 0.36, lateral)
    out[:, 1] -= 0.0045 * shoulder * window(1.37, 1.44, 1.49, 1.54, height)

    # Retain the orbit and lip seam. Move the brow skin and cards together.
    cheek = (
        window(0.018, 0.044, 0.058, 0.089, lateral)
        * window(1.544, 1.580, 1.605, 1.626, height)
        * smooth(0.023, 0.102, depth)
    )
    jaw = window(1.499, 1.536, 1.558, 1.593, height) * smooth(0.018, 0.078, depth)
    out[:, 0] += side * (0.0007 * cheek - 0.0050 * jaw * smooth(0.016, 0.064, lateral))
    out[:, 1] += 0.0018 * cheek
    out[:, 2] += 0.0012 * cheek
    chin = window(1.499, 1.524, 1.542, 1.559, height) * (1 - smooth(0.010, 0.051, lateral))
    out[:, 2] -= 0.0055 * chin * smooth(0.068, 0.108, depth)
    out[:, 1] += 0.0035 * chin * smooth(0.045, 0.095, depth)
    lips = window(1.547, 1.558, 1.569, 1.583, height) * smooth(0.092, 0.119, depth)
    out[:, 2] -= 0.0040 * lips
    out[:, 0] -= 0.0020 * side * lips * smooth(0.010, 0.033, lateral)
    bridge = window(1.580, 1.610, 1.626, 1.655, height) * (1 - smooth(0.006, 0.031, lateral))
    out[:, 2] += 0.0020 * bridge * smooth(0.082, 0.120, depth)
    tip = window(1.570, 1.584, 1.598, 1.618, height) * smooth(0.104, 0.136, depth)
    out[:, 2] -= 0.0050 * tip
    out[:, 0] -= 0.0018 * side * tip * smooth(0.006, 0.024, lateral)
    out[:, 1] -= 0.0012 * tip
    brow = window(1.634, 1.641, 1.649, 1.665, height) * smooth(0.055, 0.085, depth)
    out[:, 1] += brow * (0.0026 * window(0.006, 0.017, 0.031, 0.050, lateral)
                          - 0.0014 * window(0.035, 0.045, 0.052, 0.063, lateral))
    return out


def fit_mesh(doc, binary):
    visited = set()
    for node in doc["nodes"]:
        if node["name"] not in FITTED_SURFACES:
            continue
        if node.keys() & {"matrix", "scale", "rotation", "translation"}:
            raise ValueError(f'{node["name"]} is outside the rig coordinate space')
        for primitive in doc["meshes"][node["mesh"]]["primitives"]:
            attributes = primitive["attributes"]
            indices = (attributes["POSITION"], attributes["NORMAL"])
            if visited.intersection(indices) or "TANGENT" in attributes:
                raise ValueError("Unexpected shared geometry or a tangent stream to update")
            visited.update(indices)
            positions, normals = (float_accessor(doc, binary, i) for i in indices)
            source = positions.astype(np.float64)
            fitted = fitted_positions(source)
            # The inverse transpose of the local deformation keeps split normals
            # and smooth shading without welding UV seams or changing topology.
            h = 0.00005
            jacobian = np.stack([
                (fitted_positions(source + axis) - fitted_positions(source - axis)) / (2 * h)
                for axis in np.eye(3) * h
            ], axis=2)
            covectors = np.swapaxes(jacobian, 1, 2)
            normal_fit = np.linalg.solve(covectors, normals.astype(np.float64)[..., None])[..., 0]
            normal_fit /= np.linalg.norm(normal_fit, axis=1, keepdims=True)
            if not np.isfinite(normal_fit).all() or np.linalg.det(jacobian).min() <= 0:
                raise ValueError("Invalid normal or folded surface in Aubrey fit")
            moved = (fitted != source).any(axis=1)
            positions[moved], normals[moved] = fitted[moved], normal_fit[moved]
            accessor = doc["accessors"][indices[0]]
            accessor["min"], accessor["max"] = positions.min(axis=0).tolist(), positions.max(axis=0).tolist()
            print(f'{node["name"]}: {moved.sum()} fitted vertices, '
                  f'{1000 * np.linalg.norm(fitted - source, axis=1).max():.2f} mm peak')


def rig_names(doc):
    names = {node["name"]: i for i, node in enumerate(doc["nodes"])}
    if len(names) != len(doc["nodes"]):
        raise ValueError("Ambiguous names in referee rig")
    return names


def transfer_clips(base, out, donor, donor_bin):
    receiver = rig_names(base)
    source = rig_names(donor)
    base_bones = {base["nodes"][i]["name"] for i in base["skins"][0]["joints"]}
    donor_bones = {donor["nodes"][i]["name"] for i in donor["skins"][0]["joints"]}
    if base_bones - donor_bones != {f"ponytail_{i}" for i in range(1, 6)} or donor_bones - base_bones:
        raise ValueError("Aubrey's 65 common joints and five hair joints are required")
    for doc, nodes in ((base, receiver), (donor, source)):
        if nodes["pelvis"] not in doc["nodes"][nodes["root"]]["children"]:
            raise ValueError("The pelvis must be parented to root")
    base_root, donor_root = base["nodes"][receiver["root"]], donor["nodes"][source["root"]]
    if any(base_root.get(k) != donor_root.get(k) for k in ("matrix", "rotation", "scale", "translation")):
        raise ValueError("Receiver and donor root coordinate frames differ")
    delta = (np.array(base["nodes"][receiver["pelvis"]]["translation"])
             - np.array(donor["nodes"][source["pelvis"]]["translation"]))
    accessor_map = {}

    def copy_accessor(index, rebase=False):
        key = (index, rebase)
        if key not in accessor_map:
            values = float_accessor(donor, donor_bin, index)
            if rebase:
                values = np.asarray(values + delta, dtype="<f4")
            acc = dict(donor["accessors"][index])
            acc.pop("byteOffset", None)
            if rebase:
                acc.update(min=values.min(axis=0).tolist(), max=values.max(axis=0).tolist())
            out.extend(b"\0" * (-len(out) % 4))
            acc["bufferView"] = len(base["bufferViews"])
            base["bufferViews"].append({"buffer": 0, "byteOffset": len(out), "byteLength": values.nbytes})
            out.extend(values.tobytes())
            accessor_map[key] = len(base["accessors"])
            base["accessors"].append(acc)
        return accessor_map[key]

    by_name = {clip["name"]: clip for clip in donor["animations"]}
    base["animations"] = []
    for name, ticks in CLIP_TICKS.items():
        channels, samplers = [], []
        targets = set()
        last_key = 0.0
        clip = by_name[name]
        for channel in clip["channels"]:
            target = channel["target"]
            joint = donor["nodes"][target["node"]]["name"]
            path = target["path"]
            rebase = joint == "pelvis" and path == "translation"
            if path != "rotation" and not rebase:
                continue
            sampler = clip["samplers"][channel["sampler"]]
            times = float_accessor(donor, donor_bin, sampler["input"]).ravel()
            if not np.allclose(times * 60, np.rint(times * 60), atol=1e-4, rtol=0):
                raise ValueError(f"{name} has a key off its 60 fps clock")
            last_key = max(last_key, times[-1])
            targets.add((joint, path))
            channels.append({"sampler": len(samplers), "target": {"node": receiver[joint], "path": path}})
            samplers.append(dict(sampler, input=copy_accessor(sampler["input"]),
                                 output=copy_accessor(sampler["output"], rebase)))
        expected = {(joint, "rotation") for joint in donor_bones} | {("pelvis", "translation")}
        if targets != expected or len(channels) != len(expected) or not np.isclose(last_key * 60, ticks):
            raise ValueError(f"Unexpected track set or duration for {name}")
        base["animations"].append({"name": name, "samplers": samplers, "channels": channels})
        print(f"{name}: {ticks} ticks, {len(channels)} tracks")


def build(model, clips, output, baseline=False):
    doc, original = read_glb(model)
    donor, donor_bin = read_glb(clips)
    if "animations" in doc or len(doc["buffers"]) != 1 or len(donor["buffers"]) != 1:
        raise ValueError("Expected the unanimated Aubrey body and the separate referee animation source")
    out = bytearray(original)
    if not baseline:
        fit_mesh(doc, out)
    materials = {material["name"]: material for material in doc["materials"]}
    # Match the authored in-game cutouts for reliable depth and silhouettes.
    for name, cutoff in {"M_AubreyHair": 0.35, "M_AubreyBrows": 0.12, "M_AubreyLashes": 0.30}.items():
        materials[name].update(alphaMode="MASK", alphaCutoff=cutoff)
    materials["M_AubreyHair"]["doubleSided"] = True
    materials["M_AubreyHair"]["pbrMetallicRoughness"]["roughnessFactor"] = 0.70
    transfer_clips(doc, out, donor, donor_bin)
    doc["buffers"][0]["byteLength"] = len(out)
    write_glb(output, doc, out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--clips", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=HERE / "aubrey_edwards_unreal_60fps.glb")
    parser.add_argument("--baseline", action="store_true", help="Keep the original mesh for a matched review")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
    build(args.model, args.clips, args.out, args.baseline)


if __name__ == "__main__":
    main()
