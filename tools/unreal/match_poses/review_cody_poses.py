"""Render and sample the authored Cody presentation actions on his game mesh."""
import argparse
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Quaternion, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "aerial"))
sys.path.insert(0, str(HERE))
from review_pose import apply_pose
from cody_roll_fit import CodyRollFitter, JOINTS, apply_rolls, interpolate_rolls, smooth_roll_samples

ENTRANCE = ("Kneel", "Walk_Crowd", "Walk_Crowd_Fist", "Walk_Crowd_Point",
            "Walk_Crowd_Shout_L", "Walk_Crowd_Shout_R", "Walk_Slow_Look")
LEGACY = ("Cody_Stand", "Whoa_Arms", "Whoa_Low", "Whoa_Crouch",
          "Fists_Down", "Fists_Up", "Air_Punch", "Point_Crowd",
          "Corner_Climb", "Corner_Pose", "Corner_Down", "Coat_Off",
          "Prop_Hand_Out_R", "Face_Off", "Top_Rope_Step", "Moonsault")
STANCE = ("Idle_Cody_Circling", "Idle_Ready")
MATCH = ("Cody_Match_Breath_Nod", "Cody_Match_Crowd_Rally", "Cody_Match_Count_Reset",
         "Cody_Match_Dusty_Glance", "Cody_Victory_Rally")
COAT_ACTIONS = set(ENTRANCE + LEGACY[:12])
ARM_BONES = tuple(f"{name}_{side}" for side in ("r", "l")
                  for name in ("clavicle", "upperarm", "lowerarm", "hand"))
TORSO_BONES = ("spine_01", "spine_02", "spine_03", "neck_01")
ANGLE_NAMES = ARM_BONES + TORSO_BONES
UPPER_BODY = set(ANGLE_NAMES + ("Head",))
LEFT_VIEW = {"Kneel", "Walk_Crowd_Point", "Walk_Crowd_Shout_L", "Top_Rope_Step"}


def import_rig(path, color):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    added = set(bpy.data.objects) - before
    rig = next(obj for obj in added if obj.type == "ARMATURE")
    meshes = [obj for obj in added if obj.type == "MESH"]
    for mesh in meshes:
        mesh.color = (*color, 1.0)
        # Imported GLB skinning uses linear blending, as in Unreal by default.
        for modifier in mesh.modifiers:
            if modifier.type == "ARMATURE":
                modifier.use_deform_preserve_volume = False
    return rig, meshes


def positions(mesh, graph):
    evaluated = mesh.evaluated_get(graph)
    data = evaluated.to_mesh()
    vertices = np.empty(len(data.vertices) * 3, dtype=np.float32)
    data.vertices.foreach_get("co", vertices)
    evaluated.to_mesh_clear()
    return vertices.reshape(-1, 3)


def edge_samples(mesh, measured_bones=ANGLE_NAMES):
    groups = [group.name for group in mesh.vertex_groups]
    weights = np.array([any(item.weight >= 0.35 and groups[item.group] in measured_bones
                            for item in vertex.groups) for vertex in mesh.data.vertices])
    edges = np.asarray([tuple(edge.vertices) for edge in mesh.data.edges], dtype=int).reshape(-1, 2)
    edges = edges[weights[edges].any(axis=1)]
    matrix = np.empty(len(mesh.data.vertices) * 3, dtype=np.float32)
    mesh.data.vertices.foreach_get("co", matrix)
    rest = matrix.reshape(-1, 3)
    lengths = np.linalg.norm(rest[edges[:, 0]] - rest[edges[:, 1]], axis=1)
    keep = lengths > 0.002
    return edges[keep], lengths[keep]


def retarget_pose(models):
    """Transfer direction and twist while retaining Cody's arm bind offsets."""
    for _, (source, bones) in models.items():
        solved = {}
        for bone in bones:
            donor = source.pose.bones[bone.name]
            rest = bone.bone.matrix_local
            pose = donor.matrix.copy()
            parent = bone.parent
            if parent and (bone.name in UPPER_BODY or any(
                    label in bone.name for label in ("thumb_", "index_", "middle_", "ring_", "pinky_"))):
                donor_rest = donor.bone.matrix_local.to_quaternion()
                target_rest = rest.to_quaternion()
                upright = Vector((0, 1, 0))
                align = (target_rest @ upright).rotation_difference(donor_rest @ upright)
                roll = donor_rest.inverted() @ align @ target_rest
                pose = (donor.matrix.to_quaternion() @ roll).to_matrix().to_4x4()
                # Apply the receiver's bind-length offset under its posed
                # parent, rather than importing the mannequin's joint position.
                relative = parent.bone.matrix_local.inverted() @ rest
                pose.translation = solved[parent.name] @ relative.translation
            parent_args = ({"parent_matrix": solved[parent.name],
                            "parent_matrix_local": parent.bone.matrix_local} if parent else {})
            bone.matrix_basis = bone.bone.convert_local_to_pose(
                pose, rest, invert=True, **parent_args)
            solved[bone.name] = pose
    bpy.context.view_layer.update()


def review(args, profile=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = 60
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = 340
    scene.render.resolution_y = 360
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 82
    scene.display.render_aa = "8"
    scene.display.shading.color_type = "OBJECT"
    scene.display.shading.show_cavity = True
    scene.view_settings.view_transform = "Standard"
    camera = bpy.data.objects.new("Pose review", bpy.data.cameras.new("Pose review"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 2.46
    transfer = apply_pose if args.absolute else retarget_pose

    if profile is None:
        profile = {
            "packs": ((args.legacy, LEGACY),
                      (HERE.parent / "entrance" / "entrance_animations_60fps.glb", ENTRANCE),
                      (HERE / "match_poses_60fps.glb", STANCE),
                      (HERE / "match_mannerisms_60fps.glb", MATCH)),
            "actions": ENTRANCE + LEGACY + STANCE + MATCH,
            "coat_actions": COAT_ACTIONS,
            "left_views": LEFT_VIEW,
        }
    actions = profile["actions"]
    default_scale = profile.get("camera_scale", 2.46)
    transfer = profile.get("transfer", transfer)
    native_names = profile.get("bone_map", {})
    measured_bones = tuple(native_names.get(name, name) for name in ANGLE_NAMES)
    with_args = (*profile["packs"], *((path, actions) for path in args.revision))
    sources = {}
    revised_names = set()
    for path, allowed in with_args:
        before = set(bpy.data.actions)
        source, meshes = import_rig(path, (0.4, 0.4, 0.4))
        for mesh in meshes:
            mesh.hide_render = True
        for action in set(bpy.data.actions) - before:
            # Multiple packs can contain the same action; Blender appends .001.
            name = action.name.split(".")[0].removesuffix("_Armature")
            if name in allowed:
                sources[name] = source, action
                if path in args.revision:
                    revised_names.add(name)

    actor, skin = import_rig(args.actor, (0.64, 0.44, 0.32))
    coat, jacket = import_rig(args.coat, (0.18, 0.35, 0.62)) if args.coat else (None, [])
    partner_path = profile.get("partner")
    partner, partner_meshes = import_rig(partner_path, (0.24, 0.42, 0.64)) if partner_path else (None, [])
    hidden = profile.get("hidden_meshes", ())
    for mesh in skin:
        mesh.hide_render = mesh.data.name.split(".")[0] in hidden
    if native_names:
        actor_mesh, edges, lengths = max(
            ((mesh, *edge_samples(mesh, measured_bones)) for mesh in skin if not mesh.hide_render),
            key=lambda item: len(item[1]))
        actor = actor_mesh.find_armature()
        actor_rigs = tuple(dict.fromkeys(mesh.find_armature() for mesh in skin if mesh.find_armature()))
    else:
        actor_mesh = max(skin, key=lambda obj: len(obj.data.vertices))
        edges, lengths = edge_samples(actor_mesh)
        actor_rigs = (actor,)
    if not len(edges):
        raise ValueError("The selected skin has no weighted upper-body edges")
    fitter = CodyRollFitter(actor, actor_mesh, edges, lengths) if args.fit_rolls else None
    rolls = {}
    graph = bpy.context.evaluated_depsgraph_get()
    report = {}
    for name in actions:
        if (args.move and name not in args.move) or (args.changed_only and name not in revised_names):
            continue
        source, action = sources[name]
        end = round(action.frame_range[1])
        start = round(action.frame_range[0])
        source.animation_data_create().action = action
        active = (*actor_rigs, coat) if coat and name in profile["coat_actions"] else actor_rigs
        bindings = {rig: source for rig in active}
        pair = profile.get("pair")
        paired = pair is not None and name == pair["attacker"]
        if paired:
            _, counterpose = sources[pair["defender"]]
            counter_source = source.copy()
            scene.collection.objects.link(counter_source)
            counter_source.animation_data_clear()
            counter_source.animation_data_create().action = counterpose
            partner.location = (-pair["defender_right_cm"]/100, -pair["defender_forward_cm"]/100, 0)
            partner.rotation_mode = "XYZ"
            partner.rotation_euler.z = math.radians(pair["defender_relative_yaw_degrees"])
            bindings[partner] = counter_source
        target_names = set(native_names.values())
        models = {rig: (donor, [bone for parent in rig.pose.bones if parent.parent is None
                               for bone in (parent, *parent.children_recursive)
                               if (bone.name in target_names and rig in actor_rigs)
                               or donor.pose.bones.get(bone.name)]) for rig, donor in bindings.items()}
        for rig in bindings:
            rig.animation_data_clear()
        for mesh in partner_meshes:
            mesh.hide_render = not paired
        samples = [[start, 0, 0, 0, 0]]
        if fitter:
            for tick in range(start + 8, end - 4, 8):
                scene.frame_set(tick)
                transfer(models)
                angles = fitter.fit(positions(actor_mesh, graph), samples[-1][1:])
                samples.append([tick, *angles])
        samples.append([end, 0, 0, 0, 0])
        if fitter:
            samples = smooth_roll_samples(samples)
            rolls[name] = samples

        def pose_model(tick):
            transfer(models)
            if fitter:
                angles = interpolate_rolls(samples, tick)
                for rig in active:
                    apply_rolls(rig, angles)
                bpy.context.view_layer.update()

        old_pose = {}
        largest_step = (0.0, start, "")
        most_stretched = (0.0, start)
        for tick in range(start, end + 1):
            scene.frame_set(tick)
            axial = dict(zip(JOINTS, interpolate_rolls(samples, tick), strict=True)) if fitter else {}
            for joint in ANGLE_NAMES:
                bone = source.pose.bones[joint]
                current = bone.matrix_basis.to_quaternion().normalized()
                if axial:
                    this_roll = axial.get(joint, 0.0)
                    parent_roll = axial.get(bone.parent.name, 0.0) if bone.parent else 0.0
                    current = Quaternion((0, 1, 0), math.radians(-parent_roll)) @ current @ Quaternion(
                        (0, 1, 0), math.radians(this_roll))
                if joint in old_pose:
                    delta = min(1.0, abs(current.dot(old_pose[joint])))
                    largest_step = max(largest_step, (math.degrees(2 * math.acos(delta)), tick, joint))
                old_pose[joint] = current
            if tick % 4 == 0 or tick in (start, end):
                pose_model(tick)
                vertices = positions(actor_mesh, graph)
                stretch = np.linalg.norm(vertices[edges[:, 0]] - vertices[edges[:, 1]], axis=1) / lengths
                most_stretched = max(most_stretched, (float(np.percentile(stretch, 99.5)), tick))
        report[name] = {"ticks": [start, end], "upper_body_step_deg": largest_step,
                        "upper_body_edge_stretch_p995": most_stretched}
        print(name, report[name], flush=True)
        if not args.render:
            continue
        render_ticks = sorted({start, end, *(round(start + (end-start)*weight) for weight in (.24, .49, .75)),
                          largest_step[1], most_stretched[1]})
        render_ticks = sorted({*render_ticks, *profile.get("sample_ticks", {}).get(name, ())})
        for tick in render_ticks:
            scene.frame_set(tick)
            pose_model(tick)
            # The worn jacket transfers to a prop at tick 96; the prop is
            # outside the scope of the skinning review.
            for mesh in jacket:
                mesh.hide_render = coat not in active or (name == "Coat_Off" and tick >= 96)
            pelvis = actor.matrix_world @ actor.pose.bones[native_names.get("pelvis", "pelvis")].head
            chest = actor.matrix_world @ actor.pose.bones[native_names.get("spine_03", "spine_03")].head
            target = Vector((pelvis.x, pelvis.y, max(0.70, chest.z - .48) + profile.get("camera_raise", 0)))
            if paired:
                other = partner.matrix_world @ partner.pose.bones["pelvis"].head
                target.x = (target.x + other.x) / 2
                target.y = (target.y + other.y) / 2
            side = -1 if name in profile["left_views"] else 1
            camera.data.ortho_scale = default_scale
            for view, offset in (("threequarter", (side*2.0,-4.0,.32)), ("profile", (side*4.0,-.16,.19))):
                camera.location = target + Vector(offset)
                camera.rotation_euler = (-Vector(offset)).to_track_quat("-Z", "Y").to_euler()
                scene.render.filepath = str(args.output / f"{name}-{tick:03}-{view}.jpg")
                bpy.ops.render.render(write_still=True)
        hand_tick = profile.get("hand_views", {}).get(name)
        if hand_tick is not None:
            scene.frame_set(hand_tick)
            pose_model(hand_tick)
            wrist = actor.matrix_world @ actor.pose.bones[native_names["hand_r"]].head
            offset = Vector((.8, -2, .15))
            camera.data.ortho_scale = .52
            camera.location = wrist + Vector((0, 0, .10)) + offset
            camera.rotation_euler = (-offset).to_track_quat("-Z", "Y").to_euler()
            scene.render.filepath = str(args.output / f"{name}-{hand_tick:03}-hand.jpg")
            bpy.ops.render.render(write_still=True)
    (args.output / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    if args.fit_rolls:
        args.fit_rolls.write_text(json.dumps(rolls, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy", type=Path, required=True)
    parser.add_argument("--cody", dest="actor", type=Path, required=True)
    parser.add_argument("--coat", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--revision", type=Path, action="append", default=[])
    parser.add_argument("--move", action="append")
    parser.add_argument("--changed-only", action="store_true", help="Sample only actions from the supplied revision packs")
    parser.add_argument("--fit-rolls", type=Path, help="Save a Cody-specific axial fit and render the fitted poses")
    parser.add_argument("--absolute", action="store_true", help="Reproduce the previous direct bone transfer")
    parser.add_argument("--render", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    args.output.mkdir(parents=True, exist_ok=True)
    review(args)
