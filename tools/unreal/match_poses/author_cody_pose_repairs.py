"""Bake localized Cody pose repairs at the original 60 Hz action timings."""
import argparse
import math
from pathlib import Path
import sys

import bpy
from mathutils import Quaternion

# The donor authoring tree contains the shared target-space action recipes.
AUTHORED_REPAIRS = (
    "Kneel", "Whoa_Arms", "Whoa_Low", "Whoa_Crouch", "Fists_Up", "Fists_Down",
    "Air_Punch", "Point_Crowd", "Walk_Crowd_Point", "Walk_Crowd_Fist",
    "Corner_Pose", "Moonsault",
)


def soften_reach(spec, side, *, outward=1.0, height=1.95, forward=0.12):
    key = f"hand_{side}"
    x, y, z = spec[key]
    direction = 1 if side == "r" else -1
    spec[key] = (direction * min(abs(x), outward), max(y, forward), min(z, height))


def repaired_keys(clips, name, frames):
    if name == "Walk_Crowd_Fist":
        gesture = "fist"
        gestures = dict(clips.CROWD_GESTURES)
        window, yaw, side, _, _, curl, point = gestures[gesture]
        gestures[gesture] = (window, yaw, side, (.35, .20, 1.82), (.57, -.21, -.79), curl, point)
        return clips._crowd_walk(gesture, gestures=gestures)

    result = []
    for frame, original in frames:
        pose = dict(original, clav_carry=True)
        if name == "Kneel" and 22 <= frame <= 118:
            x, y, z = pose["hand_l"]
            pose["hand_l"] = (x-.055, y+.008, z+.028)
            pose["elbow_l"] = (-.56, -.43, -.70)
            pose["elbow_r"] = (.43, -.53, -.66)
        elif name in ("Whoa_Arms", "Whoa_Low", "Whoa_Crouch"):
            for side, direction in (("r", 1), ("l", -1)):
                key = f"hand_{side}"
                if abs(pose[key][0]) > .45:
                    soften_reach(pose, side, outward=.73, height=1.70, forward=.13)
                    pose[f"elbow_{side}"] = (direction*.52, -.20, -.76)
        elif name in ("Air_Punch", "Fists_Up", "Fists_Down"):
            for side, direction in (("r", 1), ("l", -1)):
                key = f"hand_{side}"
                if pose[key][2] > 1.65:
                    soften_reach(pose, side, outward=.53, height=1.88, forward=.20)
                    pose[f"elbow_{side}"] = (direction*.66, -.12, -.62)
                elif frame not in (0, frames[-1][0]):
                    pose[f"elbow_{side}"] = (direction*.53, -.30, -.74)
        elif name == "Point_Crowd":
            x, y, z = pose["hand_r"]
            reach = min(1, max(0, (x-.34)/.20))
            if reach:
                pose["hand_r"] = (x-.065*reach, y+.035*reach, min(z, 1.75))
                key = "elbow_r"
                pole = pose.get(key, (.16, -.38, -.91))
                pose[key] = tuple(a+(b-a)*reach for a,b in zip(pole, (.50, -.27, -.81)))
        elif name == "Corner_Pose":
            for side, direction in (("r", 1), ("l", -1)):
                pose[f"elbow_{side}"] = (direction*.53, -.42, -.74)
        elif name == "Moonsault" and frame < 25:
            if frame <= 5:
                pose["elbow_r"] = (.53, -.42, -.74)
                pose["elbow_l"] = (-.53, -.42, -.74)
            if frame == 5:
                for side in ("r", "l"):
                    soften_reach(pose, side, outward=.42, height=2.73, forward=.03)
            elif frame in (11, 16, 21):
                lift = .62 if frame == 11 else .59 if frame == 16 else .57
                width = .49
                arms = clips._body(pose["hips"], pose["pelvis"],
                    hand_r=(width, .38, lift), hand_l=(-width, .36, lift),
                    elbow_r=(.65, -.28, -.70), elbow_l=(-.65, -.28, -.70))
                pose.update(arms)
        result.append((frame, pose))
    if name in ("Fists_Down", "Air_Punch"):
        return add_arm_breakdown(clips, name, result)
    return result


def add_arm_breakdown(clips, name, keys):
    frame, x, forward, height = {
        "Fists_Down": (8, .32, .26, 1.12),
        "Air_Punch": (4, .28, .19, 1.26),
    }[name]
    before = max(key for key, _ in keys if key < frame)
    after = min(key for key, _ in keys if key > frame)
    left, right = (spec for key, spec in keys if key in (before, after))
    fraction = (frame - before)/(after - before)
    between = {key: clips._lerp_value(value, right.get(key, value), fraction)
               for key, value in left.items()}
    between["hand_r"] = (x, forward, height)
    if name != "Air_Punch":
        between["hand_l"] = (-x, forward, height)
    return sorted([*keys, (frame, between)])


def ease_forearm_roll(clips, arm, action, end):
    """Damp axial flicks in the forearm while keeping the authored wrist path."""
    scene = bpy.context.scene
    arms = [(arm.pose.bones[f"lowerarm_{side}"], arm.pose.bones[f"hand_{side}"]) for side in ("r", "l")]
    samples = []
    for frame in range(end + 1):
        scene.frame_set(frame)
        samples.append([
            (lower.parent.matrix.copy(), lower.matrix.copy(), hand.matrix.copy())
            for lower, hand in arms
        ])

    rotations = {}
    for side, (lower, hand) in enumerate(arms):
        rotations[lower.name] = []
        rotations[hand.name] = []
        for frame, sides in enumerate(samples):
            upper_pose, forearm_pose, hand_pose = sides[side]
            original = forearm_pose.to_quaternion()
            previous = samples[max(0, frame - 2)][side][1].to_quaternion()
            following = samples[min(end, frame + 2)][side][1].to_quaternion()
            blend = previous.slerp(following, .5)
            _, twist = (original.inverted() @ blend).to_swing_twist("Y")
            limit = math.radians(24)
            correction = max(-limit, min(limit, twist)) if 0 < frame < end else 0.0
            updated = (original @ Quaternion((0, 1, 0), correction)).to_matrix().to_4x4()
            updated.translation = forearm_pose.translation
            for bone, pose, parent_pose in ((lower, updated, upper_pose), (hand, hand_pose, updated)):
                q = bone.bone.convert_local_to_pose(
                    pose, bone.bone.matrix_local, invert=True, parent_matrix=parent_pose,
                    parent_matrix_local=bone.parent.bone.matrix_local).to_quaternion()
                track = rotations[bone.name]
                if track and q.dot(track[-1]) < 0:
                    q.negate()
                track.append(q)

    curves = clips.action_curves(action)
    for name, track in rotations.items():
        path = arm.pose.bones[name].path_from_id("rotation_quaternion")
        for component in range(4):
            curve = curves.find(path, index=component)
            curve.keyframe_points.clear()
            curve.keyframe_points.add(len(track))
            for frame, key in enumerate(curve.keyframe_points):
                key.co = frame, track[frame][component]
                key.interpolation = "LINEAR"
            curve.update()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--authoring-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    sys.path.insert(0, str(args.authoring_dir.resolve()))
    import wrestling_clips as clips

    arm = clips.load_rig()
    clips.clear_actions()
    poser = clips.RigPoser(arm)
    for name in AUTHORED_REPAIRS:
        keys = repaired_keys(clips, name, clips.CLIPS[name])
        action = clips.author(poser, arm, name, keys, exact_timing=True)
        if name in ("Fists_Down", "Air_Punch", "Walk_Crowd_Point", "Moonsault"):
            ease_forearm_roll(clips, arm, action, keys[-1][0])
        action.use_fake_user = True
    clips.drop_mesh()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    clips.export(str(args.output.resolve()))


if __name__ == "__main__":
    main()
