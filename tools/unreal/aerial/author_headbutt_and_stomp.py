"""Bake the headbutt and double stomp as original paired Aegis dives."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from author_aerial_pair import plant_launch
from author_back_first_dives import ease, sell_back_first

ANKLE_AT_LAUNCH = 1.537


def takeoff(clips, launch, stomp):
    ready = clips.pose(clips.CODY_STAND, pelvis=(0.0, -0.02, 2.12),
        hips=(-9, 0, 0), spine=(-12, 0, 0), head=(-11, 0, 0),
        hand_r=(0.32, 0.16, 2.13), hand_l=(-0.34, 0.13, 2.16),
        foot_r=(0.17, -0.01, ANKLE_AT_LAUNCH), foot_l=(-0.17, 0.025, ANKLE_AT_LAUNCH),
        ankle_r=(0, 0, 0), ankle_l=(0, 0, 0), clav_follow=False)
    return plant_launch(clips, [
        (0, ready),
        (launch-6, clips.pose(ready, pelvis=(0.0, -0.11, 1.96), hips=(-21, 0, 0),
                       hand_r=(0.34, -0.27, 2.06), hand_l=(-0.33, -0.29, 2.08))),
        (launch - 3, clips.pose(ready, pelvis=(0.0, 0.04, 2.01), hips=(-17, 0, 0),
                                hand_r=(0.42, 0.16, 2.27), hand_l=(-0.42, 0.17, 2.26))),
        (launch, clips.pose(ready, pelvis=(0.0, 0.055, 2.19),
                            hips=(0, 0, 0), spine=(-3, 0, 0),
                            hand_r=(0.37 if stomp else 0.56, 0.11, 2.68 if stomp else 2.43),
                            hand_l=(-0.38 if stomp else -0.55, 0.13, 2.65 if stomp else 2.46))),
    ])


def headbutt(clips, launch, hit, end):
    keys = takeoff(clips, launch, False)
    land_z = 0.663
    for frame in range(launch + 1, hit + 1):
        t = (frame - launch) / (hit - launch)
        across = ease(t / 0.76)
        pitch = -99 * (0.20 * t + 0.80 * across)
        tuck = 0.23 * ease(t / 0.32) * (1.0 - ease((t - 0.44) / 0.56))
        open_arms = 0.15 * (1.0 - ease(t / 0.31))
        guard = ease(t / 0.33) * (1.0 - ease((t - 0.60) / 0.40))
        height = 2.19 * (1 - t) + land_z * t + 3.15 * t * (1 - t)
        body = clips._body((pitch, 0, 0), (0.0, 0.055 * (1 - t), height),
            hand_r=(0.40 + open_arms + 0.18 * across - 0.10 * guard, 0.16, 0.49 - 0.10 * across - 0.12 * guard),
            hand_l=(-0.40 - open_arms - 0.18 * across + 0.10 * guard, 0.14, 0.51 - 0.10 * across - 0.11 * guard),
            foot_r=(0.17, 0.08 + tuck, -0.80 + tuck),
            foot_l=(-0.17, 0.07 + tuck, -0.80 + tuck),
            elbow_r=(0.77, -0.31, -0.42), elbow_l=(-0.77, -0.31, -0.42),
            knee_r=(0.16, 0.94, 0.12), knee_l=(-0.18, 0.93, 0.11),
            free_feet=True, clav_follow=False, fist_r=0.18, fist_l=0.18)
        keys.append((frame, clips.pose(body, spine=(-9 * across, 0, 0), head=(8 * across, 0, 0))))

    brace = clips.pose(clips.PRONE_SELL, pelvis=(0.02, 0.02, 0.61),
        hips=(-76, 0, 19), spine=(-3, 0, 0), head=(15, -3, 0),
        hand_r=(0.49, 0.39, 0.30), hand_l=(-0.50, 0.33, 0.31),
        foot_r=(0.19, -0.74, 0.31), foot_l=(-0.18, -0.76, 0.32),
        ankle_r=(-49, 0, 0), ankle_l=(-49, 0, 0),
        knee_r=(0.19, 0.35, -0.65), knee_l=(-0.19, 0.35, -0.65),
        free_feet=True, clav_follow=False)
    return keys + [
        (hit+2, clips.pose(brace, pelvis=(0.0, 0.0, 0.77), hips=(-88, 0, 13),
                            hand_r=(0.54, 0.34, 0.30), hand_l=(-0.57, 0.39, 0.42))),
        (hit+6, brace),
        (hit+12, clips.pose(brace, pelvis=(0.04, 0.04, 0.53), hips=(-55, -3, 19),
                            hand_r=(0.25, 0.51, 0.67), hand_l=(-0.36, 0.36, 0.28),
                            foot_r=(0.22, -0.45, 0.36), foot_l=(-0.20, -0.54, 0.37),
                            ankle_r=(-18, 0, 0), ankle_l=(-26, 0, 0))),
        (hit+15, clips.pose(clips.CROUCH, pelvis=(0.02, 0.055, 0.60), hips=(-34, -5, 12),
                            hand_r=(0.24, 0.45, 0.83), hand_l=(-0.35, 0.34, 0.53),
                            foot_r=(0.25, -0.28, 0.28), foot_l=(-0.20, -0.13, 0.28),
                            ankle_r=(0, 0, 0), ankle_l=(0, 0, 0))),
        (hit+18, clips.pose(clips.CROUCH, pelvis=(0.0, 0.07, 0.64), hips=(-25, -7, 7),
                            hand_r=(0.24, 0.40, 0.93), hand_l=(-0.34, 0.24, 0.68),
                            foot_r=(0.25, -0.16, 0.213), foot_l=(-0.20, 0.09, 0.216))),
        (end, clips.pose(clips.P(), pelvis=(0, 0.02, 0.82), head=(-6, -7, 0),
                         foot_r=(0.25, -0.16, 0.213), foot_l=(-0.20, 0.09, 0.216))),
    ]


def stomp(clips, launch, hit, end):
    keys = takeoff(clips, launch, True)
    foot_at_hit = 0.445
    for frame in range(launch + 1, hit + 1):
        t = (frame - launch) / (hit - launch)
        tuck = ease(t / 0.46) * (1 - ease((t - 0.51) / 0.49))
        soles = ANKLE_AT_LAUNCH * (1 - t) + foot_at_hit * t + 2.7 * t * (1 - t)
        keys.append((frame, clips.pose(clips.P(), pelvis=(0, 0.09 - 0.08*t, soles + 0.64 - 0.28*tuck),
            hips=(-8 - 18 * tuck, 0, 0), spine=(-5 - 24 * tuck, 0, 0),
            head=(-7 - 15*tuck, 0, 0),
            hand_r=(0.44 + 0.09*tuck, 0.12 + 0.25*tuck, soles + 0.93 - 0.28*t),
            hand_l=(-0.45 - 0.09*tuck, 0.14 + 0.25*tuck, soles + 0.94 - 0.28*t),
            foot_r=(0.145, 0.08 + 0.18*tuck, soles),
            foot_l=(-0.145, 0.08 + 0.15*tuck, soles),
            knee_r=(0.26, 0.94, 0.1), knee_l=(-0.24, 0.94, 0.1),
            ankle_r=(0, 0, 0), ankle_l=(0, 0, 0), clav_follow=False, fist_l=0.16, fist_r=0.16)))
    last = keys[-1][1]
    return keys + [
        (hit+2, clips.pose(last, pelvis=(0.01, 0.015, 1.035), hips=(-19, 0, 1), spine=(-21, 0, 1),
                            hand_r=(0.48, 0.24, 1.17), hand_l=(-0.48, 0.25, 1.18),
                            foot_r=(0.16, 0.07, 0.56), foot_l=(-0.16, 0.09, 0.57))),
        (hit+6, clips.pose(last, pelvis=(0.04, 0.03, 1.04), hips=(-22, -7, 5), spine=(-19, 3, 1),
                            hand_r=(0.52, 0.19, 1.19), hand_l=(-0.48, 0.23, 1.24),
                            foot_r=(0.26, 0.11, 0.52), foot_l=(-0.13, 0.13, 0.62))),
        (hit+11, clips.pose(last, pelvis=(0.02, 0.07, 0.75), hips=(-21, -8, 4), spine=(-23, 4, 0),
                             hand_r=(0.40, 0.32, 0.83), hand_l=(-0.39, 0.25, 0.88),
                             foot_r=(0.24, 0.17, 0.213), foot_l=(-0.15, -0.02, 0.33))),
        (hit+15, clips.pose(last, pelvis=(-0.01, 0.05, 0.71), hips=(-19, -6, 0),
                             hand_r=(0.32, 0.25, 0.87), hand_l=(-0.31, 0.27, 0.91),
                             foot_r=(0.24, 0.17, 0.213), foot_l=(-0.21, -0.13, 0.215))),
        (end, clips.pose(clips.P(), pelvis=(0, 0.03, 0.85), head=(-5, 0, 0),
                         foot_r=(0.24, 0.17, 0.213), foot_l=(-0.21, -0.13, 0.215))),
    ]


def defender(clips, hit, end, stomp_move):
    keys = sell_back_first(clips, hit, end)
    if stomp_move:
        # Sharp torso compression with the arms out of the boots' landing
        # lane. The knees react after the torso and settle into Down.
        frame, base = keys[3]
        keys[3] = (frame, clips.pose(base, head=(-22, 4, 0), spine=(-12, -3, 0),
                          foot_r=(-0.22, -0.60, 0.40), foot_l=(0.22, -0.64, 0.38)))
    return keys


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--authoring-dir", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
    sys.path.insert(0, str(args.authoring_dir.resolve()))
    import wrestling_clips as clips

    arm = clips.load_rig()
    clips.clear_actions()
    poser = clips.RigPoser(arm)
    moves = []
    for name, authored_id, attack, hit, end, travel, target, side_exit, along_exit, turn, regions, ladder in (
        ("Diving_Headbutt_1", "diving_headbutt_1", headbutt, 35, 59, 165, 236, 121, -30,
         -99, ["Head"], True),
        ("Diving_Foot_Stomp_1", "diving_foot_stomp_1", stomp, 33, 54, 137, 145, 44, 94,
         -8, ["foot_l", "foot_r"], False),
    ):
        launch = 16 if ladder else 14
        for role, keys in (("Attacker", attack(clips, launch, hit, end)),
                           ("Defender", defender(clips, hit, end, attack is stomp))):
            clips.author(poser, arm, f"{name}_{role}", keys, exact_timing=True).use_fake_user = True
        moves.append({
            "move": authored_id.replace("_", "-"), "move_id": f"ff_{authored_id}",
            "move_definition_id": authored_id,
            "attacker_clip": name + "_Attacker", "defender_clip": name + "_Defender",
            "launch_tick": 2 * launch, "contact_tick": 2 * hit, "end_tick": 2 * end,
            "reversal_window": [2 * hit - 10, 2 * hit - 2],
            "attacker_root_approach_cm": travel, "travel_relative_to_attacker_forward": 1,
            "attacker_root_recovery_right_cm": side_exit, "attacker_recovery_along_travel_cm": along_exit,
            "attacker_recovery_start_tick": 2 * hit,
            "attacker_recovery_end_tick": 2 * (hit + (7 if ladder else 11)),
            "defender_root_forward_cm": target, "defender_yaw_degrees_from_attacker": 90,
            "defender_root_right_cm": 24 if attack is stomp else 0,
            "contact_groups": regions, "pitch_degrees": turn, "takeoff_support_cm": 137.5,
            "ladder_review": ladder,
        })
    clips.drop_mesh()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    clips.export(str(args.output.resolve()))
    args.output.with_suffix(".json").write_text(json.dumps({"fps": 60, "moves": moves}, indent=2) + "\n")


if __name__ == "__main__":
    main()
