"""Bake Roman-specific revisions to the Aegis presentation animation library."""
import argparse
import math
from pathlib import Path
import sys

from mathutils import Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from author_cody_pose_repairs import ease_forearm_roll
from author_match_mannerisms import motion_library
from author_match_poses import guillotine, stances


SALUTES = ("Finger_Hold", "Finger_Raise", "Roman_Apron_Finger_Hold")
LIBRARY = SALUTES + ("Head_Bow", "Title_Raise", "Ula_Fala_Off", "Spear_Setup", "Rope_Step_Through_Apron",
                    "Prop_Hand_Out_R")
MANNERISMS = ("Roman_Match_Glove_Reset", "Roman_Match_Beckon", "Roman_Match_Count_Glance",
              "Roman_Match_Fist_Set", "Roman_Victory_Fist")
ROLL_REPAIRS = set(SALUTES + MANNERISMS + LIBRARY[4:])
QUIET_POSES = ("Roman_Stand", "Hands_Hips")
POSES = LIBRARY + MANNERISMS + QUIET_POSES + ("Walk_Staredown", "Guillotine_Attacker")


def weight_shift(clips, name, keys):
    if name == "Roman_Stand":
        start = keys[0][1]
        return [(0, start),
                (18, clips.pose(start, pelvis=(.009, -.005, .904), spine=(4.8, -.45, -.6))),
                (33, clips.pose(start, pelvis=(.013, -.002, .905), spine=(5.2, -.1, -.7))),
                (48, clips.pose(start, pelvis=(.004, .001, .899), spine=(3.7, .25, -.25))),
                keys[-1]]
    shifts = {40: .008, 70: .012, 100: -.004}
    result = []
    for frame, pose in keys:
        if frame in shifts:
            shift = shifts[frame]
            x, y, z = pose["pelvis"]
            pitch, yaw, roll = pose["spine"]
            pose = clips.pose(pose, pelvis=(x+shift, y, z), spine=(pitch, yaw, roll-55*shift))
        result.append((frame, pose))
    return result


def ease_staredown(keys):
    end = keys[-1][0]
    revised = [keys[0]]
    for frame, pose in keys[1:-1]:
        phase = math.tau * frame / end
        ease = math.sin(math.pi * frame / end)**2
        lag = math.sin(phase*2) * ease
        pitch, yaw, roll = pose["spine"]
        head_pitch, head_yaw, head_roll = pose["head"]
        right, left = pose["hand_r"], pose["hand_l"]
        revised.append((frame, dict(pose, spine=(pitch+.8*ease, yaw-.9*lag, roll),
                                   head=(head_pitch-.7*ease, head_yaw+.65*lag, head_roll),
                                   hand_r=(right[0], right[1]+.016*lag, right[2]),
                                   hand_l=(left[0], left[1]-.011*lag, left[2]))))
    return [*revised, keys[-1]]


def ease_rope_release(clips, keys):
    # This clip carries a key per authored frame, with the final grip at frame 35.
    start, contact = keys[35]
    end, rest = keys[-1]
    revised = keys[:36]
    for frame, pose in keys[36:-1]:
        fraction = (frame-start)/(end-start)
        eased = fraction**2 * (3-2*fraction)
        x, y, z = clips._lerp_value(contact["hand_l"], rest["hand_l"], eased)
        lateral_arc = .085 * math.sin(math.pi*fraction)**2
        revised.append((frame, dict(pose, hand_l=(x-lateral_arc, y, z-.04*lateral_arc/.085))))
    return [*revised, keys[-1]]


def guillotine_clasp(keys):
    revised = []
    for frame, pose in keys:
        if 11 <= frame <= 31:
            weight = .55 + .45 * math.sin(math.pi*(frame-11)/20)**2
            x, y, z = pose["hand_l"]
            pitch, yaw, roll = pose["spine"]
            pose = dict(pose, hand_l=(x-.033*weight, y-.046*weight, z-.041*weight),
                        elbow_l=(-.74, -.12, -.63), elbow_r=(.87, .15, -.41),
                        spine=(pitch+4*weight, yaw+3*weight, roll))
        revised.append((frame, pose))
    return revised


def steady_rotations(matrices, radius):
    """Filter twist on a moving bone axis while retaining its keyed direction."""
    up = Vector((0, 1, 0))
    reference = matrices[0].to_quaternion()
    last_axis = reference @ up
    references, twists = [], []
    for matrix in matrices:
        original = matrix.to_quaternion()
        axis = original @ up
        reference = last_axis.rotation_difference(axis) @ reference
        _, twist = (reference.inverted() @ original).to_swing_twist("Y")
        if twists:
            twist = twists[-1] + math.remainder(twist - twists[-1], math.tau)
        references.append(reference)
        twists.append(twist)
        last_axis = axis
    result = []
    for frame, (matrix, reference) in enumerate(zip(matrices, references, strict=True)):
        width = min(frame, len(matrices)-1-frame, radius)
        offsets = range(-width, width+1)
        weights = [width+1-abs(offset) for offset in offsets]
        average = sum(twists[frame+offset]*weight for offset, weight in zip(offsets, weights, strict=True)) / sum(weights)
        rotation = (reference @ Quaternion(up, average)).to_matrix().to_4x4()
        rotation.translation = matrix.translation
        result.append(rotation)
    return result


def steady_wrists(matrices, radius):
    """Blend wrist orientation around a short window, leaving position untouched."""
    poses = [matrix.to_quaternion() for matrix in matrices]
    result = []
    for frame, matrix in enumerate(matrices):
        width = min(frame, len(matrices)-1-frame, radius)
        rotation = poses[frame-width]
        weight_sum = 1
        for offset in range(1-width, width+1):
            weight = width+1-abs(offset)
            weight_sum += weight
            rotation = rotation.slerp(poses[frame+offset], weight / weight_sum)
        filtered = rotation.to_matrix().to_4x4()
        filtered.translation = matrix.translation
        result.append(filtered)
    return result


def ease_rope_wrist_local(wrists, forearms):
    """Ease the crook of the wrist without moving the point of support."""
    local = [(forearm.to_quaternion().inverted() @ wrist.to_quaternion()).to_matrix().to_4x4()
             for wrist, forearm in zip(wrists, forearms, strict=True)]
    filtered = steady_wrists(local, 7)
    result = []
    for frame, (wrist, forearm) in enumerate(zip(wrists, forearms, strict=True)):
        amount = max(0.0, min(1, (frame-4)/6, (35-frame)/6))
        amount = amount**2 * (3-2*amount)
        rotation = local[frame].to_quaternion().slerp(filtered[frame].to_quaternion(), amount)
        matrix = (forearm.to_quaternion() @ rotation).to_matrix().to_4x4()
        matrix.translation = wrist.translation
        result.append(matrix)
    return result


def stabilize_arm_roll(clips, arm, action, end):
    """Distribute forearm/upper arm twist without altering the wrist or foot path."""
    scene = clips.bpy.context.scene
    limbs = [[arm.pose.bones[f"{joint}_{side}"] for joint in ("upperarm", "lowerarm", "hand")]
             for side in ("r", "l")]
    samples = {bone.name: [] for chain in limbs for bone in (chain[0].parent, *chain)}
    for frame in range(end+1):
        scene.frame_set(frame)
        for name, matrices in samples.items():
            matrices.append(arm.pose.bones[name].matrix.copy())
    radius = 7 if action.name in ("Rope_Step_Through_Apron", "Guillotine_Attacker") else 4
    curves = clips.action_curves(action)
    for upper, lower, hand in limbs:
        matrices = samples.copy()
        for bone in (upper, lower):
            matrices[bone.name] = steady_rotations(samples[bone.name], radius)
        if action.name in {"Rope_Step_Through_Apron", "Roman_Match_Fist_Set", "Title_Raise"}:
            matrices[hand.name] = steady_wrists(samples[hand.name], 5)
        if action.name == "Rope_Step_Through_Apron" and hand.name == "hand_l":
            matrices[hand.name] = ease_rope_wrist_local(samples[hand.name], matrices[lower.name])
        for bone in (upper, lower, hand):
            rotations = []
            for current, parent in zip(matrices[bone.name], matrices[bone.parent.name], strict=True):
                quaternion = bone.bone.convert_local_to_pose(
                    current, bone.bone.matrix_local, invert=True, parent_matrix=parent,
                    parent_matrix_local=bone.parent.bone.matrix_local).to_quaternion()
                if rotations and quaternion.dot(rotations[-1]) < 0:
                    quaternion.negate()
                rotations.append(quaternion)
            path = bone.path_from_id("rotation_quaternion")
            for component in range(4):
                curve = curves.find(path, index=component)
                curve.keyframe_points.clear()
                curve.keyframe_points.add(len(rotations))
                for frame, key in enumerate(curve.keyframe_points):
                    key.co = frame, rotations[frame][component]
                    key.interpolation = "LINEAR"
                curve.update()


def salute(frame, pose):
    if not pose.get("point_r"):
        return pose
    x, y, z = pose["hand_r"]
    if frame < 14:
        return dict(pose, hand_r=(x + .035, y + .025, z), elbow_r=(.68, -.22, -.56), clav_carry=True)
    return dict(pose, hand_r=(.28, .085, z - .025), elbow_r=(.66, -.18, -.54), clav_carry=True)


def adjust_library_pose(name, frame, pose):
    if name in SALUTES:
        return salute(frame, pose)
    if name == "Head_Bow" and frame in (18, 66):
        spine = (-12, 0, 0) if frame == 18 else (-13, 0, 0)
        return dict(pose, spine=spine, head=(-33, 0, 0))
    if name == "Title_Raise" and 10 <= frame <= 54:
        x, y, z = pose["hand_l"]
        if frame == 54:
            return dict(pose, hand_l=(-.32, .18, 1.43), elbow_l=(-.66, -.22, -.46), clav_carry=True)
        return dict(pose, hand_l=(x - .04, y + .035, z - .017),
                    elbow_l=(-.65, -.19, -.53), clav_carry=True)
    if name == "Ula_Fala_Off" and 10 <= frame <= 32:
        if frame == 20:
            return dict(pose, hand_r=(.20, .12, 1.86), hand_l=(-.19, .13, 1.86),
                        elbow_r=(.72, -.20, -.60), elbow_l=(-.72, -.20, -.60), clav_carry=True)
        return dict(pose, elbow_r=(.68, -.25, -.67), elbow_l=(-.66, -.26, -.68), clav_carry=True)
    if name == "Spear_Setup" and frame in (38, 48):
        return dict(pose, elbow_r=(.56, -.48, -.60), elbow_l=(-.56, -.48, -.60), clav_carry=True)
    if name == "Rope_Step_Through_Apron":
        return dict(pose, elbow_r=(.96, -.12, -.12), elbow_l=(-.97, -.12, -.12), clav_carry=True)
    if name == "Prop_Hand_Out_R" and 14 <= frame <= 40:
        pitch, yaw, roll = pose["spine"]
        return dict(pose, elbow_r=(.62, -.26, -.72), spine=(pitch-3, yaw-4, roll), clav_carry=True)
    return pose


def mannerism_changes(name, frame, changes):
    revision = dict(changes)
    if name == "Roman_Match_Glove_Reset" and frame == 9:
        revision.update(hand_r=(.15, .30, 1.14), hand_l=(.09, .33, 1.11),
                        elbow_r=(.64, -.39, -.63), elbow_l=(-.69, -.29, -.59))
    elif name == "Roman_Match_Beckon" and frame in (12, 17):
        revision.update(elbow_l=(-.58, -.13, -.79), fist_l=.02 if frame == 12 else .64)
        if frame == 12:
            revision["hand_l"] = (-.25, .51, 1.25)
    elif name == "Roman_Match_Count_Glance" and frame == 12:
        revision.update(hand_r=(.43, .23, 1.20), head=(0, -37, 0), elbow_r=(.62, -.37, -.63))
    elif name == "Roman_Match_Fist_Set":
        if frame == 8:
            revision.update(hand_r=(.30, .20, 1.29), elbow_r=(.60, -.35, -.67))
        elif frame == 4:
            revision.update(hand_r=(.33, .05, 1.15), elbow_r=(.59, -.38, -.67), spine=(-8, -13, 2))
        elif frame == 10:
            revision.update(hand_r=(.31, .16, 1.14), elbow_r=(.53, -.39, -.71))
    elif name == "Roman_Victory_Fist" and frame in (26, 44):
        revision.update(hand_r=(.37, .15, 1.95 if frame == 26 else 1.91), elbow_r=(.69, -.19, -.57))
    return revision


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--authoring-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--move", choices=POSES, action="append")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    sys.path.insert(0, str(args.authoring_dir.resolve()))
    import wrestling_clips as clips

    library = motion_library(clips)
    arm = clips.load_rig()
    clips.clear_actions()
    poser = clips.RigPoser(arm)
    for name in args.move or POSES:
        if name == "Guillotine_Attacker":
            guillotine(clips, poser, arm, stances(clips), finish_attacker=stabilize_arm_roll,
                       adjust_attacker=guillotine_clasp)
            clips.bpy.data.actions.remove(clips.bpy.data.actions["Guillotine_Defender"])
            continue
        if name in MANNERISMS:
            base, end, changes = library[name]
            keys = [(0, base), *((frame, clips.pose(base, **mannerism_changes(name, frame, spec)))
                                 for frame, spec in changes), (end, base)]
        else:
            keys = [(frame, adjust_library_pose(name, frame, pose)) for frame, pose in clips.CLIPS[name]]
        if name in QUIET_POSES:
            keys = weight_shift(clips, name, keys)
        if name == "Walk_Staredown":
            keys = ease_staredown(keys)
        if name == "Rope_Step_Through_Apron":
            keys = ease_rope_release(clips, keys)
        action = clips.author(poser, arm, name, keys, exact_timing=True)
        if name in ("Roman_Match_Beckon", "Roman_Victory_Fist"):
            ease_forearm_roll(clips, arm, action, keys[-1][0])
        elif name in ROLL_REPAIRS:
            stabilize_arm_roll(clips, arm, action, keys[-1][0])
        action.use_fake_user = True
    clips.drop_mesh()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    clips.export(str(args.output.resolve()))


if __name__ == "__main__":
    main()
