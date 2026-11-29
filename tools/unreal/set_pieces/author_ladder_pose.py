"""Author the bounded ladder-top pose and hand-drag setup on the shared rig."""
import argparse
import json
from pathlib import Path
import sys

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--authoring-dir", required=True, type=Path)
parser.add_argument("--output", required=True, type=Path)
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
sys.path.insert(0, str(args.authoring_dir.resolve()))
import wrestling_clips as clips

arm = clips.load_rig()
clips.clear_actions()
poser = clips.RigPoser(arm)

# The root is at top tread height, 18 cm outward from its center.
# The bracing hand stays by the cap and both boot goals stay on the tread.
brace = clips.pose(clips.CODY_STAND, pelvis=(0.0, 0.025, 0.54),
                   hips=(-18, 0, 0), spine=(-40, 0, 0), head=(17, 0, 0),
                   foot_r=(0.14, 0.18, 0.108), foot_l=(-0.14, 0.18, 0.108),
                   hand_r=(0.16, 0.26, 0.463), hand_l=(-0.16, 0.26, 0.463),
                   elbow_r=(0.74, -0.16, -0.36), elbow_l=(-0.76, -0.15, -0.33),
                   knee_r=(0.23, 1.0, 0.0), knee_l=(-0.20, 1.0, 0.0),
                   fist_r=0.30, fist_l=0.34, clav_follow=False)
keys = [
    (0, brace),
    (5, clips.pose(brace, pelvis=(-0.022, 0.028, 0.54), spine=(-41, -4, -5),
                   head=(17, 4, 1), hand_r=(0.36, 0.18, 0.80))),
    (12, clips.pose(brace, pelvis=(-0.025, 0.005, 0.556), hips=(-14, -2, 2),
                    spine=(-35, 13, -9), head=(22, 19, 1),
                    hand_r=(0.50, 0.08, 1.46), fist_r=0.72)),
    (19, clips.pose(brace, pelvis=(-0.023, 0.010, 0.551), hips=(-15, -2, 2),
                    spine=(-34, 10, -8), head=(18, 15, 0),
                    hand_r=(0.49, 0.015, 1.42), fist_r=0.68)),
    (25, clips.pose(brace, pelvis=(-0.014, 0.025, 0.55), spine=(-38, 4, -3),
                    head=(15, 4, 0), hand_r=(0.34, 0.19, 0.91))),
    (30, brace),
]
clips.author(poser, arm, "Ladder_Top_Pose", keys, exact_timing=True).use_fake_user = True
# The victim faces back toward the standing wrestler. Keep the pulling arm's
# target stable before releasing it from the victim's wrist. The live paired
# rig corrects this contact for each character and retimes the backward steps
# to the actual swept drag path.
grip = clips.pose(clips.CROUCH, pelvis=(0.0, 0.15, 0.57), hips=(-21, 0, 0),
                  spine=(-30, 7, 0), head=(-11, 0, 0),
                  hand_r=(0.13, 0.54, 0.455), hand_l=(-0.34, 0.18, 0.52),
                  foot_r=(0.18, 0.19, 0.104), foot_l=(-0.19, -0.15, 0.104),
                  elbow_r=(0.53, -0.35, -0.38), fist_r=0.62, clav_follow=False)
pull = clips.pose(grip, pelvis=(0.0, 0.10, 0.545), hips=(-18, 4, -4),
                  spine=(-41, 6, 0), head=(-11, 0, 0),
                  hand_r=(0.13, 0.54, 0.455), hand_l=(-0.42, -0.04, 0.66))
attacker = [
    (0, clips.pose(clips.CODY_STAND, foot_r=grip["foot_r"], foot_l=grip["foot_l"], clav_follow=False)),
    (9, grip),
    (12, pull),
    (17, clips.pose(pull, foot_r=(0.18, -0.32, 0.18), foot_l=(-0.19, 0.12, 0.104))),
    (23, clips.pose(pull, pelvis=(0.025, 0.07, 0.56), foot_r=(0.18, -0.22, 0.104),
                    foot_l=(-0.19, 0.29, 0.104))),
    (28, clips.pose(pull, foot_r=(0.18, 0.03, 0.104), foot_l=(-0.19, -0.27, 0.19))),
    (34, clips.pose(pull, foot_r=(0.18, 0.16, 0.104), foot_l=(-0.19, -0.17, 0.104))),
    (36, clips.pose(grip, pelvis=(0.0, 0.123, 0.555), hips=(-19.5, 2, -2),
                    spine=(-35, 6.5, 0), hand_r=(0.154, 0.531, 0.473))),
    (38, clips.pose(grip, hand_r=(0.13, 0.54, 0.455), fist_r=0.35)),
    (44, clips.CODY_STAND),
]
down = clips.S()
held = clips.S(hand_r=(-0.135, 0.538, 0.493), elbow_r=(-0.66, 0.24, 0.36),
               head=(-16, -6, 0), fist_r=0.2)
defender = [
    (0, down),
    (9, held),
    (12, clips.pose(held, hips=(-81, 0, 174), spine=(-9, -7, 2),
                    foot_r=(-0.20, -0.79, 0.10), foot_l=(0.14, -0.85, 0.10))),
    (22, clips.pose(held, hips=(-84, 0, 177), foot_r=(-0.13, -0.83, 0.10))),
    (34, clips.pose(held, hips=(-82, 0, 176), spine=(-8, -5, 0),
                    foot_l=(0.18, -0.81, 0.10))),
    (38, held),
    (44, down),
]
for role, frames in (("Attacker", attacker), ("Defender", defender)):
    clips.author(poser, arm, "Ladder_Hand_Drag_" + role, frames, exact_timing=True).use_fake_user = True
clips.drop_mesh()
args.output.parent.mkdir(parents=True, exist_ok=True)
clips.export(str(args.output.resolve()))
args.output.with_suffix(".json").write_text(json.dumps({
    "fps": 60,
    "top_pose": {"clip": "Ladder_Top_Pose", "duration_ticks": 60, "root_outward_cm": 18,
                 "fixed_feet": ["foot_l", "foot_r"], "bracing_hand": "hand_l"},
    "hand_drag": {"attacker_clip": "Ladder_Hand_Drag_Attacker", "defender_clip": "Ladder_Hand_Drag_Defender",
                  "attacker_contact_bone": "hand_r", "defender_contact_bone": "hand_r",
                  "defender_relative_yaw_degrees": 180, "defender_setup_forward_cm": 107,
                  "grip_tick": 18, "pull_begin_tick": 24, "pull_end_tick": 68,
                  "release_tick": 76, "end_tick": 88},
}, indent=2) + "\n")
