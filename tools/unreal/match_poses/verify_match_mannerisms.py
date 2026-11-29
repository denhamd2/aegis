"""Verify the exported gestures' names, duration, visible movement and planted feet."""
import argparse
import json
from pathlib import Path
import re
import struct
import sys

import bpy

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("asset", type=Path)
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
expected = json.loads(args.asset.with_suffix(".json").read_text())["clips"]
header = Path(__file__).with_name("AegisMatchMannerisms.h").read_text()
policy = {name: int(ticks) for name, ticks in re.findall(r'"((?:Roman|Cody)_[^"]+)",\s+(\d+),', header)}
assert expected == policy
with args.asset.open("rb") as asset:
    header = asset.read(20)
    assert header[0:4] == b"glTF" and header[16:20] == b"JSON"
    data = json.loads(asset.read(struct.unpack_from("<I", header, 12)[0]))
assert len(data["animations"]) == len(expected)
for track in data["animations"]:
    end_sec = max(data["accessors"][sampler["input"]]["max"][0] for sampler in track["samplers"])
    assert abs(end_sec * 60 - expected[track["name"]]) < 0.01, (end_sec, track["name"])

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 60
bpy.ops.import_scene.gltf(filepath=str(args.asset))
arm = next(obj for obj in scene.objects if obj.type == "ARMATURE")
checking = ("foot_l", "foot_r", "hand_l", "hand_r", "Head")
for name, ticks in expected.items():
    arm.animation_data.action = next(a for a in bpy.data.actions if a.name in (name, name + "_Armature"))
    scene.frame_set(0)
    first = {bone: arm.pose.bones[bone].head.copy() for bone in checking}
    drift = dict.fromkeys(checking, 0.0)
    for frame in range(ticks + 1):
        scene.frame_set(frame)
        for bone in checking:
            drift[bone] = max(drift[bone], (arm.pose.bones[bone].head - first[bone]).length)
    foot_drift = max(drift["foot_l"], drift["foot_r"])
    gesture = max(drift["Head"], drift["hand_l"], drift["hand_r"])
    assert foot_drift < 0.015, (name, foot_drift)
    assert gesture > 0.05, (name, gesture)
    assert all((arm.pose.bones[bone].head - first[bone]).length < 0.002 for bone in checking), name
    print(name, ticks, f"ticks, foot drift {foot_drift*100:.2f} cm, gesture {gesture*100:.1f} cm")
