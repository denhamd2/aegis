"""Author two original Aegis back-first top-rope dives at 60 Hz."""
import argparse
import json
from pathlib import Path
import sys

from math import sin, pi

sys.path.insert(0, str(Path(__file__).resolve().parent))
from author_aerial_pair import TOP_ROPE_ANKLE_HEIGHT, TOP_ROPE_LAUNCH_LIFT, ground_supine, plant_launch


def ease(value):
    t = min(1.0, max(0.0, value))
    return t * t * (3.0 - 2.0 * t)


def dive(clips, kind, launch, hit, end):
    coffin = kind == "coffin-drop"
    ready = clips.pose(clips.CODY_STAND,
        pelvis=(0.0, -0.01, 1.98), hips=(-5, 0, 0), spine=(-6, 0, 0),
        head=(-4, 0, 0), hand_r=(0.34, 0.06, 2.06), hand_l=(-0.34, 0.06, 2.06),
        foot_r=(0.19, 0.0, TOP_ROPE_ANKLE_HEIGHT), foot_l=(-0.19, 0.0, TOP_ROPE_ANKLE_HEIGHT),
        ankle_r=(0, 0, 0), ankle_l=(0, 0, 0), clav_follow=False)
    keys = [(0, ready)]
    if coffin:
        keys[0] = (0, clips.pose(ready, head=(-6, 11, 0), hand_r=(0.32, 0.05, 1.88),
                                hand_l=(-0.30, 0.05, 1.90)))
        keys.extend([
            (6, clips.pose(ready, pelvis=(0.0, 0.0, 2.02), hips=(0, 0, 0),
                           hand_r=(0.49, 0.04, 2.10), hand_l=(-0.51, 0.02, 2.12))),
            (launch-4, clips.pose(ready, pelvis=(0.0, 0.0, 1.86), hips=(4, 0, 0), spine=(6, 0, 0),
                                  hand_r=(0.42, 0.12, 2.14), hand_l=(-0.45, 0.10, 2.08))),
            (launch, clips.pose(ready, pelvis=(0.0, 0.0, 2.10), hips=(0, 0, 0),
                               hand_r=(0.43, 0.12, 2.38), hand_l=(-0.48, 0.12, 2.34))),
        ])
    else:
        keys.extend([
            (launch-6, clips.pose(ready, pelvis=(0.0, -0.15, 1.80), hips=(-19, 0, 0), spine=(-16, 0, 0),
                           hand_r=(0.35, -0.33, 1.84), hand_l=(-0.35, -0.33, 1.84))),
            (launch-3, clips.pose(ready, pelvis=(0.0, 0.02, 1.96), hips=(-12, 0, 0),
                                  hand_r=(0.44, 0.25, 2.30), hand_l=(-0.44, 0.25, 2.30))),
            (launch, clips.pose(ready, pelvis=(0.0, 0.0, 2.10), hips=(0, 0, 0),
                               hand_r=(0.54, 0.20, 2.52), hand_l=(-0.52, 0.20, 2.48))),
        ])
    keys = plant_launch(clips, keys, TOP_ROPE_LAUNCH_LIFT)
    landing_height = 0.456 if coffin else 0.453
    for frame in range(launch+1, hit):
        t = (frame-launch) / (hit-launch)
        if coffin:
            # A mostly straight backward fall. The arms pull in toward the
            # torso as the body tips and then brace out at contact.
            pitch = 90.0 * ease(t)
            tuck = 0.05 * sin(pi * t)
            reach = 0.40 - 0.23 * ease(t / 0.5) + 0.13 * ease((t-0.68)/0.32)
            arc = 0.58
        else:
            # Travel first, then accelerate the forward rotation. The hips
            # and legs open again before the back meets the defender.
            pitch = -270.0 * (0.12*t + 0.88*ease((t-0.12)/0.88))
            tuck = 0.72 * ease((t-0.26)/0.31) * (1-ease((t-0.79)/0.21))
            reach = 0.35 - 0.14 * tuck + 0.19 * (1-ease(t / 0.25))
            arc = 0.91
        height = 2.10*(1-t) + landing_height*t + 4*arc*t*(1-t)
        height += TOP_ROPE_LAUNCH_LIFT * (1.0 - ease(t / 0.52))
        keys.append((frame, clips._body(
            (pitch, 0.0, 0.0), (0.0, 0.0, height),
            hand_r=(reach, 0.21+0.12*tuck, 0.27+0.1*(1-t)),
            hand_l=(-reach, 0.23+0.12*tuck, 0.29+0.1*(1-t)),
            foot_r=(0.14, 0.06+0.27*tuck, -0.81+0.29*tuck),
            foot_l=(-0.15, 0.07+0.24*tuck, -0.80+0.28*tuck),
            elbow_r=(0.75, -0.15, -0.58), elbow_l=(-0.73, -0.15, -0.58),
            knee_r=(0.20, 0.94, 0.10), knee_l=(-0.20, 0.94, 0.10),
            free_feet=True, clav_follow=False, spine=(-14*tuck, 0.0, 0.0),
            head=(-7-12*tuck, 0.0, 0.0), fist_r=0.30, fist_l=0.27)))

    impact = clips._body((90.0, 0.0, 0.0), (0.0, 0.0, landing_height),
        hand_r=(0.40, 0.18, 0.28), hand_l=(-0.39, 0.18, 0.30),
        foot_r=(0.19, 0.16, -0.77), foot_l=(-0.20, 0.15, -0.75),
        elbow_r=(0.75, -0.18, -0.48), elbow_l=(-0.75, -0.18, -0.48),
        knee_r=(0.22, 0.94, 0.10), knee_l=(-0.22, 0.94, 0.10),
        free_feet=True, clav_follow=False, head=(-11, 0, 0), fist_r=0.22, fist_l=0.22)
    return keys + [
        (hit, impact),
        (hit+2, clips._body((88, 0, 12), (0.03, 0.0, 0.60),
                            hand_r=(0.46, 0.18, 0.32), hand_l=(-0.44, 0.19, 0.33),
                            foot_r=(0.19, 0.16, -0.73), foot_l=(-0.20, 0.15, -0.71),
                            elbow_r=(0.75, -0.18, -0.45), elbow_l=(-0.74, -0.17, -0.45),
                            knee_r=(0.23, 0.94, 0.10), knee_l=(-0.21, 0.94, 0.10),
                            free_feet=True, clav_follow=False, head=(-10, 0, 0))),
        (hit+7, clips._body((71, -8, 59), (0.08, 0.02, 0.69),
                            hand_r=(0.46, 0.19, 0.30), hand_l=(-0.31, 0.28, 0.29),
                            foot_r=(0.21, 0.20, -0.57), foot_l=(-0.16, 0.22, -0.62),
                            elbow_r=(0.76, -0.16, -0.36), elbow_l=(-0.67, -0.16, -0.36),
                            knee_r=(0.30, 0.91, 0.13), knee_l=(-0.20, 0.91, 0.13),
                            free_feet=True, head=(-7, 0, 0))),
        (hit+13, clips.pose(clips.GATHER, pelvis=(0.0, 0.0, 0.48), hips=(21, -4, 13),
                            hand_r=(0.37, 0.05, 0.29), hand_l=(-0.33, 0.22, 0.48),
                            foot_r=(0.25, 0.27, 0.23), foot_l=(-0.18, 0.30, 0.24),
                            ankle_r=(0, 0, 0), ankle_l=(0, 0, 0))),
        (end, clips.pose(clips.CROUCH, pelvis=(0.0, 0.02, 0.68), hips=(-19, 0, 0),
                         hand_r=(0.30, 0.19, 0.78), hand_l=(-0.28, 0.24, 0.80),
                         foot_r=(0.24, 0.27, 0.213), foot_l=(-0.17, 0.08, 0.22),
                         ankle_r=(0, 0, 0), ankle_l=(0, 0, 0))),
    ]


def sell_back_first(clips, hit, end):
    """Keep the defender's arms low while the attacker rolls off his ribs."""
    keys = [
        (0, clips.S()),
        (hit - 4, clips.S(head=(-12, 2, 0), hand_l=(0.34, 0.09, 0.12))),
        (hit, clips.S(pelvis=(0.0, 0.0, 0.18), head=(-8, 0, 0),
                      hand_r=(-0.41, 0.11, 0.11), hand_l=(0.39, 0.12, 0.11))),
        (hit + 3, clips.S(pelvis=(0.0, 0.0, 0.155), spine=(-10, 0, 0), head=(-20, 3, 0),
                          hand_r=(-0.48, 0.02, 0.10), hand_l=(0.47, 0.05, 0.10),
                          foot_r=(-0.23, -0.65, 0.21), foot_l=(0.22, -0.66, 0.19))),
        (hit + 9, clips.S(head=(-16, -4, 0), hand_r=(-0.45, 0.08, 0.13),
                          hand_l=(0.44, 0.09, 0.14), foot_r=(-0.18, -0.77, 0.13))),
        (end, clips.S()),
    ]
    return ground_supine(keys)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--authoring-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--move", choices=("swanton-bomb", "coffin-drop"))
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    sys.path.insert(0, str(args.authoring_dir.resolve()))
    import wrestling_clips as clips

    arm = clips.load_rig()
    clips.clear_actions()
    poser = clips.RigPoser(arm)
    cues = []
    for kind, move_id, name, launch, hit, end, distance, defender, turn, direction in (
        ("swanton-bomb", "ff_swanton_bomb", "Swanton_Bomb", 13, 36, 58, 247, 219, -270, 1),
        ("coffin-drop", "ff_coffin_drop_1", "Coffin_Drop_1", 17, 36, 59, 200, 234, 90, -1),
    ):
        if args.move and args.move != kind:
            continue
        clips.author(poser, arm, name+"_Attacker", dive(clips, kind, launch, hit, end),
                     exact_timing=True).use_fake_user = True
        clips.author(poser, arm, name+"_Defender", sell_back_first(clips, hit, end),
                     exact_timing=True).use_fake_user = True
        cues.append({
            "move": kind, "move_id": move_id, "attacker_clip": name+"_Attacker", "defender_clip": name+"_Defender",
            "launch_tick": 2*launch, "contact_tick": 2*hit, "end_tick": 2*end,
            "attacker_root_approach_cm": distance, "travel_relative_to_attacker_forward": direction,
            "attacker_root_recovery_right_cm": 126 if kind == "coffin-drop" else 102,
            "attacker_recovery_start_tick": 2*hit,
            "attacker_recovery_end_tick": 2*(hit+11), "attacker_recovery_along_travel_cm": 38,
            "defender_root_forward_cm": defender, "defender_yaw_degrees_from_attacker": 90,
            "pitch_degrees": turn, "takeoff_support_cm": 137.5, "required_opponent_state": "grounded",
        })
    clips.drop_mesh()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    clips.export(str(args.output.resolve()))
    args.output.with_suffix(".json").write_text(json.dumps({"fps": 60, "moves": cues}, indent=2)+"\n")


if __name__ == "__main__":
    main()
