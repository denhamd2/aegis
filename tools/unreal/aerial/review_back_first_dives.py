import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

p = argparse.ArgumentParser()
p.add_argument("asset", type=Path)
p.add_argument("output", type=Path)
p.add_argument("--model-dir", type=Path, required=True)
p.add_argument("--render", action="store_true")
p.add_argument("--launch-support-cm", type=float, help="Review a higher launch support, such as the ladder's top tread")
p.add_argument("--move", help="Review only the specified move slug")
args = p.parse_args(sys.argv[sys.argv.index("--")+1:])
data = json.loads(args.asset.with_suffix(".json").read_text())
moves = [m for m in data["moves"] if not args.move or m["move"] == args.move]
if not moves:
    p.error("No matching move in the manifest")
candidate_models = args.model_dir
args.output.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 60

def import_glb(path):
    prev = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    return set(bpy.data.objects) - prev

source_a = next(obj for obj in import_glb(args.asset) if obj.type == "ARMATURE")
source_d = source_a.copy()
source_d.data = source_a.data
source_d.animation_data_clear()
scene.collection.objects.link(source_d)
def wrestler(filename, color):
    imported = import_glb(candidate_models / filename)
    rig = next(obj for obj in imported if obj.type == "ARMATURE")
    mesh = next(obj for obj in imported if obj.type == "MESH" and obj.parent == rig)
    mesh.color = (*color, 1)
    return rig, mesh

arm_a, mesh_a = wrestler("kenny_omega.glb", (0.24, 0.43, 0.65))
arm_d, mesh_d = wrestler("cody_rhodes.glb", (0.63, 0.42, 0.25))
dirs = {}
for rig, source in ((arm_a, source_a), (arm_d, source_d)):
    matched = [bone for parent in rig.pose.bones if parent.parent is None
               for bone in [parent, *parent.children_recursive] if source.pose.bones.get(bone.name)]
    dirs[rig] = (source, matched)
clip = lambda name: next(a for a in bpy.data.actions if a.name in (name, name + "_Armature"))

def apply_pose():
    for rig, (source, bones) in dirs.items():
        target = {bone.name: source.pose.bones[bone.name].matrix.copy() for bone in bones}
        for bone in bones:
            inherited = {}
            if bone.parent:
                inherited["parent_matrix"] = target.get(bone.parent.name, bone.parent.matrix)
                inherited["parent_matrix_local"] = bone.parent.bone.matrix_local
            bone.matrix_basis = bone.bone.convert_local_to_pose(
                target[bone.name], bone.bone.matrix_local, invert=True, **inherited)
    bpy.context.view_layer.update()

def surface(mesh, graph):
    evaluated = mesh.evaluated_get(graph)
    obj = evaluated.to_mesh()
    vertices = [evaluated.matrix_world @ v.co for v in obj.vertices]
    obj.calc_loop_triangles()
    faces = [tuple(t.vertices) for t in obj.loop_triangles]
    evaluated.to_mesh_clear()
    return vertices, BVHTree.FromPolygons(vertices, faces, all_triangles=True), faces


def primary_bones(mesh):
    names = [group.name for group in mesh.vertex_groups]
    return [names[max(v.groups, key=lambda g: g.weight).group] if v.groups else ""
            for v in mesh.data.vertices]


def triangle_bones(triangle, bones):
    return {bones[v] for v in triangle}

cam = bpy.data.objects.new("Review", bpy.data.cameras.new("Review"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.type = "ORTHO"
cam.data.ortho_scale = 4.65
scene.render.engine = "BLENDER_WORKBENCH"
scene.render.resolution_x = 500
scene.render.resolution_y = 380
scene.render.resolution_percentage = 100
scene.render.image_settings.color_mode = "RGB"
scene.display.render_aa = "8"
scene.display.shading.color_type = "OBJECT"
scene.display.shading.light = "STUDIO"
scene.display.shading.show_cavity = True
scene.view_settings.view_transform = "Standard"
bpy.ops.mesh.primitive_plane_add(size=12, location=(0,0,-.006))
bpy.context.object.color = (.22,.22,.22,1)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0,.05,.60))
platform = bpy.context.object
platform.color = (.17,.18,.22,1)

graph = bpy.context.evaluated_depsgraph_get()
report = {}
errors = []
torso = {"pelvis", "spine_01", "spine_02", "spine_03"}
for m in moves:
    launch, hit, end = (m[key] for key in ("launch_tick","contact_tick","end_tick"))
    direction = m["travel_relative_to_attacker_forward"]
    total = direction * m["attacker_root_approach_cm"] / 100.0
    support = (args.launch_support_cm if args.launch_support_cm is not None else m["takeoff_support_cm"]) / 100
    height_delta = support - m["takeoff_support_cm"] / 100
    platform.scale = (.51, .43, support)
    platform.location.z = support / 2
    source_a.animation_data.action = clip(m["attacker_clip"])
    source_d.animation_data_create().action = clip(m["defender_clip"])
    arm_d.location = (-m.get("defender_root_right_cm", 0)/100,
                      -direction*m["defender_root_forward_cm"]/100, 0)
    arm_d.rotation_mode = "XYZ"
    arm_d.rotation_euler.z = math.radians(m["defender_yaw_degrees_from_attacker"])
    findings = []
    angles = []
    group_contacts = {}
    primary_a = primary_bones(mesh_a) if m.get("contact_groups") else []
    primary_d = primary_bones(mesh_d) if primary_a else []
    render_ticks = ((8, launch+5, (launch+hit)//2, hit, hit+10, end) if primary_a else
                    (8, launch, launch+10, launch+22, hit-8, hit, hit+9, hit+26))
    for tick in range(end+1):
        scene.frame_set(tick)
        path = min(1, max(0, (tick-launch)/(hit-launch)))
        recovery = min(1,max(0,(tick-m["attacker_recovery_start_tick"]) /
                              (m["attacker_recovery_end_tick"]-m["attacker_recovery_start_tick"])))
        recovery = recovery*recovery*(3-2*recovery)
        along = direction * m.get("attacker_recovery_along_travel_cm", 0) / 100 * recovery
        lift = height_delta * (1-path*path*(3-2*path))
        arm_a.location = (-m["attacker_root_recovery_right_cm"]/100*recovery, -total*path-along, lift)
        sample = tick <= launch or tick % 4 == 0 or hit-6 <= tick <= end
        if sample or (args.render and tick in render_ticks):
            apply_pose()
        pelvis = source_a.pose.bones["pelvis"]
        stem = (pelvis.matrix @ pelvis.bone.matrix_local.inverted()).to_3x3() @ Vector((0,0,1))
        angles.append(math.atan2(stem.y, stem.z))
        if sample:
            verts, tree, faces = surface(mesh_a, graph)
            defender_verts, receiver, defender_faces = surface(mesh_d, graph)
            overlap = tree.overlap(receiver)
            findings.append((tick, round(min(v.z for v in verts),3), len({i for i,j in overlap}),
                             round(min(v.z for v in defender_verts),3)))
            if primary_a and overlap:
                roles = set()
                for i, j in overlap:
                    if triangle_bones(defender_faces[j], primary_d) & torso:
                        roles.update(triangle_bones(faces[i], primary_a))
                group_contacts[tick] = sorted(roles)
        if tick in render_ticks and args.render:
            if primary_a:
                pelvis_pos = arm_a.matrix_world @ arm_a.pose.bones["pelvis"].head
                receiver_pos = arm_d.matrix_world @ arm_d.pose.bones["pelvis"].head
                look = pelvis_pos.lerp(receiver_pos, 0.48)
                look.z = (1.48 + lift * 0.52 if tick < hit-8 else 0.75)
                cam.data.ortho_scale = 5.9 if height_delta > 0 else 4.9
                views = (("side", Vector((6, -0.40, 1.25))), ("match", Vector((5.8, 3.5, 1.0))))
            else:
                look = Vector((-.20, -1.40*direction-total*path*.46, (1.70 if tick < hit-10 else .87) + lift*.5))
                views = (("", Vector((6, -0.4*direction-total*path, 2.6 + lift*.5)) - look),)
            for name, offset in views:
                cam.location = look + offset
                cam.rotation_euler = (-offset).to_track_quat("-Z", "Y").to_euler()
                suffix = f"-{name}" if name else ""
                scene.render.filepath = str(args.output / f'{m["move"]}-{tick:03}{suffix}.png')
                bpy.ops.render.render(write_still=True)
    steps = [math.degrees(math.remainder(b-a, 2*math.pi)) for a,b in zip(angles[launch:hit],angles[launch+1:hit+1])]
    angle = sum(steps)
    contacts = [tick for tick, _, count, _ in findings if count]
    post = [d for tick, d, _, _ in findings if tick >= hit]
    defender_min = min(d for _, _, _, d in findings)
    takeoff_min = min(d for tick, d, _, _ in findings if tick <= launch)
    if abs(angle - m["pitch_degrees"]) >= 0.2:
        errors.append((m["move"], "rotation", angle))
    if not primary_a and any(step * m["pitch_degrees"] <= 0 for step in steps):
        errors.append((m["move"], "rotation direction"))
    if not contacts or contacts[0] != hit or contacts[-1] > hit + 5:
        errors.append((m["move"], "contact timing", contacts))
    if primary_a:
        expected = set(m["contact_groups"])
        if not expected <= set(group_contacts.get(hit, [])):
            errors.append((m["move"], "authored contact regions", group_contacts))
        if not -0.035 <= takeoff_min - support <= 0.04:
            errors.append((m["move"], "initial support clearance", takeoff_min - support))
    if min(post) < -0.01 or defender_min < -0.01:
        errors.append((m["move"], "mat clearance", min(post), defender_min))
    print("contact samples", [(t,z,n) for t,z,n,_ in findings if n], flush=True)
    print(m["move"], "rotation", round(angle, 1), "max degrees/tick", round(max(map(abs, steps)), 2),
          "post-contact minimum (cm)", round(100*min(post), 1), flush=True)
    report[m["move"]] = {"rotation_degrees": angle, "launch_support_cm": support * 100,
                         "contact_bones_on_defender_torso": group_contacts,
                         "sample_tick_clearance_intersections_defender_clearance": findings}
(args.output/"report.json").write_text(json.dumps(report,indent=2)+"\n")
assert not errors, errors
