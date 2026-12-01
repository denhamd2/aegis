"""Sample Cody and Roman's paired throws on the project meshes in Blender."""
import argparse
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from review_cody_poses import ANGLE_NAMES, import_rig, positions
from review_roman_poses import load_roman_transfer


POWER = {
    "roman": ("power_samoan_drop", "power_bodyslam", "power_powerslam", "ff_powerbomb_1",
              "ff_spinebuster_5", "ff_fireman_carry_bomb_2", "ff_chokeslam_1"),
    "cody": ("power_bodyslam", "power_powerslam", "power_alabama_slam", "ff_tiger_driver_98",
             "ff_sit_out_powerbomb_2"),
}
SHARED_THROWS = ("grapple_vertical_suplex", "running_grapple_inverted_drop", "rebound_slam")
OTHER_THROWS = {"roman": ("ff_buckle_bomb", "ff_oklahoma_stampede"), "cody": ("ff_brainbuster_1",)}
ROMAN_HIDDEN = {"M_Tops", "M_Hair_Entrance", "S_Hair_Entrance", "M_R_A_Acce", "M_Head_Caruncle"}
ROUTE_MOVES = {actor: moves + SHARED_THROWS + OTHER_THROWS[actor] for actor, moves in POWER.items()}
CONTACT_BONES = ("Head", "spine_03", "pelvis", "hand_l", "hand_r", "lowerarm_l", "lowerarm_r",
                 "upperarm_l", "upperarm_r", "thigh_l", "thigh_r")


def action_table(paths):
    result = {}
    for path in paths:
        before = set(bpy.data.actions)
        rig, skin = import_rig(path, (.3, .3, .3))
        for mesh in skin:
            mesh.hide_render = True
        for action in set(bpy.data.actions)-before:
            result[action.name.split(".")[0].removesuffix("_Armature")] = rig, action
    return result


def bind(rigs, donor, names):
    return {rig: (donor, [bone for root in rig.pose.bones if root.parent is None
                         for bone in (root, *root.children_recursive)
                         if bone.name in names or bone.name in donor.pose.bones]) for rig in rigs}


def placement(rigs, row):
    x, y, z, yaw = row
    for rig in rigs:
        rig.location = (x, z, y)
        rig.rotation_mode = "XYZ"
        rig.rotation_euler = (0, 0, math.radians(-yaw))


def read(path):
    return json.loads(path.read_text())


def review(args):
    snapshot = read(args.bundle/"move_defs.json")
    definitions = snapshot["move_defs"]
    rules = snapshot["paired_rules"]
    trajectories = read(args.bundle/"paired_trajectories.json")["trajectories"]
    clips = read(args.bundle/"move_clips.json")
    placement_updates = read(args.placements) if args.placements else {}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = 60
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x, scene.render.resolution_y = 360, 270
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 71
    scene.display.render_aa = "8"
    scene.display.shading.color_type = "OBJECT"
    scene.display.shading.show_cavity = True
    scene.view_settings.view_transform = "Standard"
    camera = bpy.data.objects.new("Paired review", bpy.data.cameras.new("Paired review"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.type = "ORTHO"
    bpy.ops.mesh.primitive_plane_add(size=24, location=(0, 0, -.006))
    bpy.context.object.color = (.19, .20, .22, 1)

    source = action_table([args.source, *args.revision])
    roman_transfer = load_roman_transfer(args.game/"core/match/roman_model.gd")
    actor_rigs, bodies = {}, {}
    for name, file, color in (("roman", "roman_reigns.glb", (.59, .42, .32)),
                              ("cody", "cody_rhodes.glb", (.26, .43, .64))):
        _, meshes = import_rig(args.game/"assets/characters"/file, color)
        if name == "roman":
            for mesh in meshes:
                mesh.hide_render = mesh.data.name.split(".")[0] in ROMAN_HIDDEN
        visible = [mesh for mesh in meshes if not mesh.hide_render and mesh.find_armature()]
        actor_rigs[name] = tuple(dict.fromkeys(mesh.find_armature() for mesh in visible))
        bodies[name] = max(visible, key=lambda mesh: len(mesh.data.vertices))
        for rig in actor_rigs[name]:
            rig.animation_data_clear()

    args.output.mkdir(parents=True, exist_ok=True)
    report_path = args.output/"report.json"
    report = {}
    graph = bpy.context.evaluated_depsgraph_get()
    for attacker, move_ids in ROUTE_MOVES.items():
        defender = "roman" if attacker == "cody" else "cody"
        for move_id in move_ids:
            route = f"{attacker}-{move_id}"
            if args.move and route not in args.move:
                continue
            data = clips[move_id]
            trajectory = trajectories[move_id]
            definition = next(row for row in definitions.values() if row["animation_pair_id"] == move_id)
            placement_update = placement_updates.get(move_id, {})
            start = placement_update.get("impact_tick", definition["startup_frames"])
            end = trajectory["ticks"]
            impact = rules.get(move_id, {}).get("camera_impact_at_tick", start)
            floor_keys = placement_update.get("defender_root_height_offsets_m", [])
            floor_offsets = (np.interp(np.arange(end+1), *zip(*floor_keys)) if floor_keys else np.zeros(end+1))
            planar_keys = placement_update.get("defender_root_planar_offsets_m", [])
            if planar_keys:
                times, x_values, z_values = zip(*planar_keys)
                planar_offsets = np.column_stack((np.interp(np.arange(end+1), times, x_values),
                                                  np.interp(np.arange(end+1), times, z_values)))
            else:
                planar_offsets = np.zeros((end+1, 2))
            slots = {}
            for actor, role in ((attacker, "attacker"), (defender, "defender")):
                donor, action = source[data[role]]
                current = donor.copy()
                scene.collection.objects.link(current)
                current.animation_data_clear()
                current.animation_data_create().action = action
                slots[actor] = current
            native = set(roman_transfer.mapping.values())
            rigs = {rig: binding for actor, donor in slots.items()
                    for rig, binding in bind(actor_rigs[actor], donor, native if actor == "roman" else ()).items()}
            last_angles = {}
            max_step = (0., 0, "", "")
            for tick in range(end+1):
                scene.frame_set(tick)
                for actor, donor in slots.items():
                    for key in (*ANGLE_NAMES, "pelvis", "thigh_l", "thigh_r", "calf_l", "calf_r"):
                        current = donor.pose.bones[key].matrix_basis.to_quaternion().normalized()
                        old = last_angles.get((actor, key))
                        if old is not None:
                            delta = min(1.0, abs(current.dot(old)))
                            max_step = max(max_step, (math.degrees(2*math.acos(delta)), tick, actor, key))
                        last_angles[actor, key] = current
            ticks = sorted({0, max(0, start//2), max(0, start-7), min(start, end), min(start+8, end),
                            end, max_step[1], min(impact, end), *(tick for tick in args.sample if 0 <= tick <= end)})
            if move_id == "power_bodyslam":
                ticks = sorted({*ticks, 48, 56, 64})
            if move_id == "running_grapple_inverted_drop":
                ticks = sorted({*ticks, 110, 118, 124})
            if move_id == "ff_tiger_driver_98":
                ticks = sorted({*ticks, 60, 74, 82})
            if move_id == "ff_fireman_carry_bomb_2":
                ticks = sorted({*ticks, 56, 70, 80, 90})
            measure = {"configured_contact_tick": start, "camera_impact_tick": impact,
                       "end_tick": end, "max_joint_step": max_step,
                       "clips": [data["attacker"], data["defender"]], "samples": {}}
            for tick in ticks:
                scene.frame_set(tick)
                placement(actor_rigs[attacker], trajectory["attacker"][tick])
                defender_row = list(trajectory["defender"][tick])
                defender_row[0] += planar_offsets[tick, 0]
                defender_row[2] += planar_offsets[tick, 1]
                if floor_keys:
                    defender_row[1] = max(0, defender_row[1]+floor_offsets[tick])
                placement(actor_rigs[defender], defender_row)
                roman_transfer(rigs)
                mesh_heights = {actor: (float(np.percentile(z, 1)), float(np.percentile(z, 99)))
                                for actor, mesh in bodies.items()
                                for z in [(positions(mesh, graph) @ np.asarray(mesh.matrix_world)[2,:3])
                                          + mesh.matrix_world.translation.z]}
                measure["samples"][tick] = mesh_heights
                if args.inspect_joints:
                    joints = measure.setdefault("joints", {})
                    joints[tick] = {}
                    for actor, mesh in bodies.items():
                        host = mesh.find_armature()
                        mapping = roman_transfer.mapping if actor == "roman" else {}
                        joints[tick][actor] = {
                            key: [round(coord, 4) for coord in host.matrix_world @
                                  host.pose.bones[mapping.get(key, key)].head]
                            for key in CONTACT_BONES
                        }
                if not args.render:
                    continue
                location_a = Vector(trajectory["attacker"][tick][:3])
                location_d = Vector(defender_row[:3])
                center = (location_a+location_d)*.5
                center = Vector((center.x, center.z, 1.04))
                camera.data.ortho_scale = max(3.35, (location_a-location_d).length+2.05)
                for view, offset in (("side", (.10, -5.2, 1.3)), ("quarter", (3.8, -4.1, 1.35))):
                    ray = Vector(offset)
                    camera.location = center+ray
                    camera.rotation_euler = (-ray).to_track_quat("-Z", "Y").to_euler()
                    scene.render.filepath = str(args.output/f"{route}-{tick:03}-{view}.jpg")
                    bpy.ops.render.render(write_still=True)
            report[route] = measure
            report_path.write_text(json.dumps(report, indent=2)+"\n")
            print(route, max_step, flush=True)
            for donor in slots.values():
                bpy.data.objects.remove(donor, do_unlink=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", type=Path, required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--revision", action="append", type=Path, default=[])
    parser.add_argument("--placements", type=Path)
    parser.add_argument("--sample", action="append", type=int, default=[])
    parser.add_argument("--inspect-joints", action="store_true", help="Record the model's world-space joint landmarks")
    parser.add_argument("--move", action="append", help="Filter by the wrestler and paired move ID",
                        choices=[f"{actor}-{move}" for actor, moves in ROUTE_MOVES.items() for move in moves])
    parser.add_argument("--render", action="store_true")
    review(parser.parse_args(sys.argv[sys.argv.index("--")+1:]))
