import argparse
from collections import Counter
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from review_pose import apply_pose, primary_bones

p = argparse.ArgumentParser()
p.add_argument("asset", type=Path)
p.add_argument("output", type=Path)
p.add_argument("--model-dir", type=Path, required=True)
p.add_argument("--render", action="store_true")
args = p.parse_args(sys.argv[sys.argv.index("--")+1:])
data = json.loads(args.asset.with_suffix(".json").read_text())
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

def surface(mesh, graph):
    evaluated = mesh.evaluated_get(graph)
    obj = evaluated.to_mesh()
    vertices = [evaluated.matrix_world @ v.co for v in obj.vertices]
    obj.calc_loop_triangles()
    faces = [tuple(t.vertices) for t in obj.loop_triangles]
    evaluated.to_mesh_clear()
    return vertices, BVHTree.FromPolygons(vertices, faces, all_triangles=True), faces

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
attacker_bones = primary_bones(mesh_a)
for m in data["moves"]:
    launch, hit, end = (m[key] for key in ("launch_tick","contact_tick","end_tick"))
    total = m["attacker_root_approach_cm"] / 100.0
    support = m.get("takeoff_support_cm", 137.5) / 100
    platform.scale = (.51, .43, support)
    platform.location.z = support / 2
    source_a.animation_data.action = clip(m["attacker_clip"])
    source_d.animation_data_create().action = clip(m["defender_clip"])
    arm_d.location = (-m.get("defender_root_right_cm", 0)/100, -m["defender_root_forward_cm"]/100, 0)
    arm_d.rotation_mode = "XYZ"
    arm_d.rotation_euler.z = math.radians(m["defender_yaw_degrees_from_attacker"])
    findings = []
    angles = []
    bone_contacts = {}
    render_ticks = (8, launch, launch+10, launch+22, hit-8, hit, hit+5, hit+12, end)
    for tick in range(end+1):
        scene.frame_set(tick)
        path = min(1, max(0, (tick-launch)/(hit-launch)))
        recovery = min(1,max(0,(tick-m["attacker_recovery_start_tick"]) /
                              (m["attacker_recovery_end_tick"]-m["attacker_recovery_start_tick"])))
        recovery = recovery*recovery*(3-2*recovery)
        along = m.get("attacker_recovery_along_travel_cm", 0) / 100 * recovery
        arm_a.location = (-m["attacker_root_recovery_right_cm"]/100*recovery, -total*path-along, 0)
        sample = tick <= launch or tick % 4 == 0 or hit-6 <= tick <= end
        if sample or (args.render and tick in render_ticks):
            apply_pose(dirs)
        pelvis = source_a.pose.bones["pelvis"]
        stem = (pelvis.matrix @ pelvis.bone.matrix_local.inverted()).to_3x3() @ Vector((0,0,1))
        angles.append(math.atan2(stem.y, stem.z))
        if sample:
            verts, tree, attacker_faces = surface(mesh_a, graph)
            defender, receiver, _ = surface(mesh_d, graph)
            overlap = {i for i, _ in tree.overlap(receiver)}
            findings.append((tick, round(min(v.z for v in verts), 3),
                             len(overlap), round(min(v.z for v in defender), 3)))
            if overlap:
                touched = {v for i in overlap for v in attacker_faces[i]}
                bone_contacts[tick] = Counter(attacker_bones[v] for v in touched)
        if tick in render_ticks and args.render:
            cam.location = (6, -1.15-total*path, 2.6)
            look = Vector((-.20, -1.50-total*path*.46, 1.70 if tick < hit-10 else .87))
            cam.rotation_euler = (look-cam.location).to_track_quat("-Z","Y").to_euler()
            scene.render.filepath = str(args.output / f'{m["move"]}-{tick:03}.png')
            bpy.ops.render.render(write_still=True)
    steps = [math.degrees(math.remainder(b-a, 2*math.pi)) for a,b in zip(angles[launch:hit],angles[launch+1:hit+1])]
    angle = sum(steps)
    if abs(angle - m["pitch_degrees"]) >= 0.2 or any(step * m["pitch_degrees"] <= 0 for step in steps):
        errors.append((m["move"], "rotation", angle))
    contacts = [tick for tick, _, n, _ in findings if n]
    if contacts != [hit]:
        errors.append((m["move"], "single chest contact followed by a clear exit", contacts))
    if not {"spine_01", "spine_02", "spine_03"}.intersection(bone_contacts.get(hit, {})):
        errors.append((m["move"], "first chest contact", bone_contacts.get(hit, {})))
    post = [d for tick, d, _, _ in findings if tick >= hit]
    defender_min = min(d for _, _, _, d in findings)
    launch_clearances = [d - support for tick, d, _, _ in findings if tick <= launch]
    if not -0.035 <= min(launch_clearances) or max(launch_clearances) > 0.045:
        errors.append((m["move"], "launch support clearance", launch_clearances))
    if min(post) < -0.01 or defender_min < -0.01:
        errors.append((m["move"], "mat clearance", min(post), defender_min))
    print(m["move"], "rotation", round(angle, 1), "max degrees/tick", round(max(map(abs, steps)), 2),
          "post-contact minimum (cm)", round(100*min(post), 1), flush=True)
    report[m["move"]] = {"rotation_degrees": angle,
                         "launch_support_clearance_cm": [100 * min(launch_clearances), 100 * max(launch_clearances)],
                         "attacker_contact_bones": bone_contacts,
                         "sample_tick_clearance_intersections_defender_clearance": findings}
(args.output/"report.json").write_text(json.dumps(report,indent=2)+"\n")
assert not errors, errors
