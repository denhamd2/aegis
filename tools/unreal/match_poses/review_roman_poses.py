"""Review Roman's entrance, presentation and match poses on the shipping skin."""
import argparse
import json
from pathlib import Path
import re
import sys

import bpy
from mathutils import Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from review_cody_poses import retarget_pose, review

SHARED = (
    "Roman_Stand", "Head_Bow", "Finger_Hold", "Finger_Raise", "Hands_Hips",
    "Ula_Fala_Off", "Title_Unbuckle", "Title_Raise", "Prop_Hand_Out_R", "Climb_Steps", "Apron_Step",
    "Rope_Step_Through_Apron", "Face_Off", "Spear_Setup", "Walk_Staredown", "Win_Celebrate", "Win_Arm_Raised",
)
ENTRANCE = ("Roman_Ramp_Walk", "Roman_Apron_Finger_Hold", "Walk_Slow_Look")
MATCH = ("Roman_Match_Glove_Reset", "Roman_Match_Beckon", "Roman_Match_Count_Glance",
         "Roman_Match_Fist_Set", "Roman_Victory_Fist")
STANCES = ("Idle_Roman_Measure", "Idle_Ready")
HOLD = ("Guillotine_Attacker", "Guillotine_Defender")
POSES = ENTRANCE + SHARED + STANCES + MATCH + HOLD[:1]


def local_transform(bone, bind=False):
    matrix = bone.bone.matrix_local if bind else bone.matrix
    if bone.parent is None:
        return matrix
    parent = bone.parent.bone.matrix_local if bind else bone.parent.matrix
    return parent.inverted() @ matrix


class RomanPoseTransfer:
    """Apply Roman's existing rest-space alignment and deformation helpers for review."""

    def __init__(self, mapping, helpers):
        self.mapping = mapping
        self.reverse = {target: source for source, target in mapping.items()}
        self.helpers = helpers
        self.cache = {}

    def prepare(self, rig, donor, targets):
        alignments = {}

        def align(source_bone, target_bone):
            if source_bone.name not in alignments:
                result = Quaternion()
                for child in source_bone.children:
                    target_child = rig.pose.bones.get(self.mapping.get(child.name, ""))
                    if target_child is not None:
                        source_axis = child.bone.head_local - source_bone.bone.head_local
                        target_axis = target_child.bone.head_local - target_bone.bone.head_local
                        if min(source_axis.length, target_axis.length) > 0.0001:
                            result = target_axis.rotation_difference(source_axis)
                        break
                else:
                    if source_bone.parent:
                        parent = rig.pose.bones.get(self.mapping.get(source_bone.parent.name, ""))
                        if parent is not None:
                            result = align(source_bone.parent, parent)
                alignments[source_bone.name] = result
            return alignments[source_bone.name]

        transfers = []
        for target in targets:
            source = donor.pose.bones.get(self.reverse.get(target.name, ""))
            if source is None:
                continue
            source_bind, target_bind = local_transform(source, True), local_transform(target, True)
            source_parent = source.parent.bone.matrix_local.to_quaternion() if source.parent else Quaternion()
            target_parent = target.parent.bone.matrix_local.to_quaternion() if target.parent else Quaternion()
            mapped_parent = (rig.pose.bones.get(self.mapping.get(source.parent.name, ""))
                             if source.parent else None)
            aligned_parent = align(source.parent, mapped_parent) @ target_parent if mapped_parent else target_parent
            aligned_bind = aligned_parent.inverted() @ align(source, target) @ target_parent @ target_bind.to_quaternion()
            scale = target_bind.translation.length / source_bind.translation.length if source_bind.translation.length > 0.0001 else 1.0
            transfers.append((source, target, source_bind, target_bind, source_parent,
                              target_parent, aligned_parent, aligned_bind, scale))
        helpers = [(rig.pose.bones[helper], driver, share, twist)
                   for helper, driver, share, twist in self.helpers if helper in rig.pose.bones]
        return transfers, helpers

    def __call__(self, models):
        partners = {}
        for rig, (donor, targets) in models.items():
            if "J_Hips" not in rig.pose.bones:
                partners[rig] = donor, targets
                continue
            key = rig, donor
            if key not in self.cache:
                self.cache[key] = self.prepare(rig, donor, targets)
            transfers, helpers = self.cache[key]
            drivers = {}
            for source, target, source_bind, target_bind, source_parent, target_parent, aligned_parent, aligned_bind, scale in transfers:
                animated = local_transform(source)
                delta = animated.to_quaternion() @ source_bind.to_quaternion().inverted()
                world = source_parent @ delta @ source_parent.inverted()
                rotation = (aligned_parent.inverted() @ world @ aligned_parent @ aligned_bind).normalized()
                offset = source_parent @ (animated.translation - source_bind.translation)
                location = target_bind.translation + (target_parent.inverted() @ offset) * scale
                target.matrix_basis = target_bind.inverted() @ Matrix.LocRotScale(location, rotation, Vector((1, 1, 1)))
                drivers[target.name] = rotation, target_bind
            for helper, driver, weight, twist in helpers:
                if driver not in drivers:
                    continue
                rotation, bind = drivers[driver]
                delta = rotation @ bind.to_quaternion().inverted()
                if twist and bind.translation.length > 0.0001:
                    axis = bind.translation.normalized()
                    along = axis * Vector((delta.x, delta.y, delta.z)).dot(axis)
                    delta = Quaternion((delta.w, *along)).normalized()
                rest = local_transform(helper, True).to_quaternion()
                helper.rotation_mode = "QUATERNION"
                helper.rotation_quaternion = rest.inverted() @ Quaternion().slerp(delta, weight) @ rest
        if partners:
            retarget_pose(partners)
        else:
            bpy.context.view_layer.update()


def load_roman_transfer(profile_path):
    source = profile_path.read_text()
    mapping = dict(re.findall(r'"([^"]+)":\s*"([^"]+)"', source.split("const BONE_MAP :=", 1)[1].split("}", 1)[0]))
    helper_block = source.split("const HELPER_BONES :=", 1)[1].split("\n]", 1)[0]
    helpers = [(helper, driver, float(share), twist == "true") for helper, driver, share, twist in
               re.findall(r'\["([^"]+)", "([^"]+)", ([0-9.]+), (true|false)\]', helper_block)]
    return RomanPoseTransfer(mapping, helpers)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy", type=Path, required=True)
    parser.add_argument("--roman", dest="actor", type=Path, required=True)
    parser.add_argument("--defender", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--revision", type=Path, action="append", default=[])
    parser.add_argument("--move", action="append", choices=POSES)
    parser.add_argument("--changed-only", action="store_true")
    parser.add_argument("--render", action="store_true")
    parser.add_argument("--rig-profile", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    args.absolute = False
    args.coat = args.fit_rolls = None
    args.output.mkdir(parents=True, exist_ok=True)
    pair = json.loads((HERE / "match_poses_60fps.json").read_text())["grapple_guillotine"]
    rig_profile = args.rig_profile or args.actor.parents[2] / "core/match/roman_model.gd"
    transfer = load_roman_transfer(rig_profile)
    profile = {
        "packs": ((args.legacy, SHARED),
                  (HERE.parent / "entrance" / "entrance_animations_60fps.glb", ENTRANCE),
                  (HERE / "match_poses_60fps.glb", STANCES + HOLD),
                  (HERE / "match_mannerisms_60fps.glb", MATCH)),
        "actions": POSES,
        "coat_actions": (),
        "left_views": {"Ula_Fala_Off", "Title_Raise", "Roman_Match_Beckon", "Guillotine_Attacker"},
        "pair": pair,
        "partner": args.defender,
        "bone_map": transfer.mapping,
        "transfer": transfer,
        "camera_scale": 2.68,
        "camera_raise": .14,
        "sample_ticks": {"Guillotine_Attacker": (22, 42, 62), "Finger_Hold": (28,),
                         "Finger_Raise": (28,), "Roman_Apron_Finger_Hold": (28,)},
        "hand_views": {"Roman_Apron_Finger_Hold": 40, "Finger_Hold": 40, "Finger_Raise": 60},
        "hidden_meshes": {"M_Tops", "M_Hair_Entrance", "S_Hair_Entrance", "M_R_A_Acce", "M_Head_Caruncle"},
    }
    review(args, profile)


if __name__ == "__main__":
    main()
