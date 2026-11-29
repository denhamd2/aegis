"""Check the new prop markers and the ladder-top and drag tracks in Blender."""
import argparse
import json
import math
from pathlib import Path
import struct
import sys

import bpy

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("ladder", type=Path)
parser.add_argument("baseline_ladder", type=Path)
parser.add_argument("sequences", type=Path)
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])


def glb_json(path):
    with path.open("rb") as glb:
        header = glb.read(20)
        assert header[:4] == b"glTF" and header[16:20] == b"JSON"
        return json.loads(glb.read(struct.unpack_from("<I", header, 12)[0]))


def markers(doc):
    return {n["name"]: (n["translation"], n.get("rotation"))
            for n in doc["nodes"] if n.get("extras", {}).get("marker")}


def mesh_triangles(doc):
    return {mesh["name"]: sum(doc["accessors"][p["indices"]]["count"] // 3
                               for p in mesh["primitives"]) for mesh in doc["meshes"]}


ladder_doc = glb_json(args.ladder)
new = markers(ladder_doc)
old_doc = glb_json(args.baseline_ladder)
old = markers(old_doc)
assert all(name in new and new[name] == point for name, point in old.items())
old_triangles = mesh_triangles(old_doc)
new_triangles = mesh_triangles(ladder_doc)
assert new_triangles["Ladder_Open_steps"] == 2 * old_triangles["Ladder_Open_steps"]
assert all(new_triangles[n] == count for n, count in old_triangles.items()
           if n.startswith(("Ladder_Closed", "Ladder_Laid_Out")))
open_prefix = "Ladder_Open__"
last_height = 0
for index in range(1, 10):
    front = new[f"{open_prefix}rung_{index}"][0]
    back = new[f"{open_prefix}back_rung_{index}"][0]
    assert front[0] == back[0] == 0 and front[1] == back[1] > last_height
    assert front[2] == -back[2] < 0
    last_height = back[1]
for side, sign, prefix in (("front", -1, ""), ("back", 1, "back_")):
    assert sign * new[open_prefix + "mount_" + side][0][2] > 0.9
    assert new[open_prefix + "top_" + side][0] == new[f"{open_prefix}{prefix}rung_9"][0]
print("Ladder keeps legacy markers and closed/laid-out geometry counts, adds nine mirrored back treads.")

cues = json.loads(args.sequences.with_suffix(".json").read_text())
pose = cues["top_pose"]
drag = cues["hand_drag"]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 60
bpy.ops.import_scene.gltf(filepath=str(args.sequences))
attacker = next(obj for obj in scene.objects if obj.type == "ARMATURE")
defender = attacker.copy()
defender.animation_data_clear()
scene.collection.objects.link(defender)
defender.location.y = -drag["defender_setup_forward_cm"] / 100
defender.rotation_mode = "XYZ"
defender.rotation_euler.z = math.radians(drag["defender_relative_yaw_degrees"])


def action(name):
    return next(a for a in bpy.data.actions if a.name in (name, name + "_Armature"))


def world_bone(arm, name):
    return arm.matrix_world @ arm.pose.bones[name].head


attacker.animation_data.action = action(pose["clip"])
scene.frame_set(0)
hold_bones = pose["fixed_feet"] + [pose["bracing_hand"]]
base = {bone: world_bone(attacker, bone).copy() for bone in hold_bones}
travel = 0.0
for tick in range(pose["duration_ticks"] + 1):
    scene.frame_set(tick)
    travel = max(travel, max((world_bone(attacker, bone) - base[bone]).length for bone in hold_bones))
assert travel < 0.02, travel
print(f"Ladder pose duration {pose['duration_ticks']} ticks, foot and brace goals move at most {travel*100:.2f} cm.")

attacker.animation_data.action = action(drag["attacker_clip"])
defender.animation_data_create().action = action(drag["defender_clip"])
grip_error = []
for tick in range(drag["grip_tick"], drag["release_tick"] + 1):
    scene.frame_set(tick)
    a = world_bone(attacker, drag["attacker_contact_bone"])
    d = world_bone(defender, drag["defender_contact_bone"])
    grip_error.append((a - d).length)
    if tick in (drag["grip_tick"], drag["pull_begin_tick"], drag["release_tick"]):
        print("wrist", tick, tuple(round(x, 3) for x in a), tuple(round(x, 3) for x in d))
print(f"Drag source wrist gap before retarget IK {min(grip_error)*100:.2f}–{max(grip_error)*100:.2f} cm.")
assert max(grip_error) < 0.03, max(grip_error)
