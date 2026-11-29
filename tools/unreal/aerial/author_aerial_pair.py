"""Bake original Aegis top-rope role clips and export 60 Hz cue data."""
import argparse
import json
from pathlib import Path
import sys

import bpy


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def flight(clips, t, turn, arc):
    tuck_in, tuck_out, fold = (0.12, 0.72, 0.86) if turn > 0 else (0.05, 0.79, 1.0)
    tuck = fold * smooth((t-tuck_in)/0.22) * (1.0-smooth((t-tuck_out)/(1.0-tuck_out)))
    pull = smooth(t/0.20) * (1.0-smooth((t-0.26)/0.25))
    open_out = smooth((t-0.74)/0.26)
    angle = turn * (0.36*t + 0.64*smooth(t))
    height = 2.105*(1.0-t) + 0.44*t + 4.0*arc*t*(1.0-t)
    return clips._body(
        (angle, 0, 0), (0.0, 0.06*(1.0-t), height),
        hand_r=(0.32-0.13*tuck+0.13*open_out, 0.20+0.17*tuck, 0.43+0.18*pull-0.44*tuck),
        hand_l=(-0.32+0.13*tuck-0.12*open_out, 0.22+0.16*tuck, 0.43+0.17*pull-0.43*tuck),
        foot_r=(0.18, 0.01+0.36*tuck, -0.80+0.36*tuck),
        foot_l=(-0.18, 0.01+0.34*tuck, -0.80+0.34*tuck),
        elbow_r=(0.58, -0.28, -0.65), elbow_l=(-0.58, -0.28, -0.65),
        knee_r=(0.18, 0.95, 0.15), knee_l=(-0.18, 0.95, 0.15),
        free_feet=True, clav_follow=False, spine=(-13*tuck, 0, 0),
        head=(4-16*tuck+10*open_out, 0, 0), fist_r=0.24, fist_l=0.24,
    )


def attack(clips, turn, launch, hit, end, arc):
    ready = clips.pose(clips.CODY_STAND, pelvis=(0.0, -0.05, 1.99), hips=(-7, 0, 0), spine=(-7, 0, 0),
        head=(-13, 0, 0), hand_r=(0.34, 0.18, 2.16), hand_l=(-0.34, 0.18, 2.16),
        foot_r=(0.19, 0.0, 1.375), foot_l=(-0.19, 0.0, 1.375),
        ankle_r=(0, 0, 0), ankle_l=(0, 0, 0), fist_r=0.25, fist_l=0.25, clav_follow=False)
    land = clips.pose(clips.PRONE_SELL, pelvis=(0.02, 0.0, 0.44), hips=(-90, 0, 0), spine=(-2, 0, 0),
        head=(14, -4, 0), hand_r=(0.52, 0.28, 0.22), hand_l=(-0.51, 0.31, 0.22),
        foot_r=(0.20, -0.78, 0.29), foot_l=(-0.17, -0.80, 0.29),
        ankle_r=(-72, 0, 0), ankle_l=(-72, 0, 0), fist_r=0.18, fist_l=0.18,
        knee_r=(0.16, 0.35, -0.65), knee_l=(-0.16, 0.35, -0.65), free_feet=True, clav_follow=False)
    return [
        (0, ready),
        (5, clips.pose(ready, pelvis=(0.0, -0.15, 1.77), hips=(-19, 0, 0), spine=(-16, 0, 0),
                       hand_r=(0.31, -0.35, 1.88), hand_l=(-0.31, -0.34, 1.87))),
        (launch-2, clips.pose(ready, pelvis=(0.0, 0.03, 1.94), head=(-6, 0, 0),
                              hand_r=(0.29, 0.33, 2.25), hand_l=(-0.29, 0.33, 2.25))),
        (launch, clips.pose(ready, pelvis=(0.0, 0.06, 2.105), hips=(0, 0, 0), spine=(0, 0, 0),
                            hand_r=(0.29, 0.20, 2.57), hand_l=(-0.29, 0.20, 2.57))),
        *((f, flight(clips, (f-launch)/(hit-launch), turn, arc)) for f in range(launch+1, hit)),
        (hit, land),
        (hit+2, clips.pose(land, pelvis=(0.035, 0.01, 0.52), hips=(-88, 0, 8),
                           hand_r=(0.52, 0.29, 0.22), hand_l=(-0.52, 0.30, 0.23),
                           foot_r=(0.23, -0.71, 0.31), foot_l=(-0.14, -0.73, 0.35))),
        (hit+6, clips.pose(land, pelvis=(0.08, 0.01, 0.57), hips=(-61, 0, 23),
                           hand_r=(0.45, 0.34, 0.26), hand_l=(-0.32, 0.41, 0.37),
                           foot_r=(0.26, -0.57, 0.285), foot_l=(-0.11, -0.52, 0.33),
                           knee_r=(0.25, 0.58, 0.82), knee_l=(-0.22, 0.70, 0.80),
                           ankle_r=(-26, 0, 0), ankle_l=(-18, 0, 0))),
        (hit+12, clips.pose(land, pelvis=(0.025, 0.06, 0.65), hips=(-31, 0, 13), spine=(-23, 0, 0),
                            hand_r=(0.38, 0.42, 0.22), hand_l=(-0.29, 0.40, 0.42),
                            foot_r=(0.25, 0.03, 0.252), foot_l=(-0.16, -0.31, 0.295),
                            knee_r=(0.22, 0.91, 0.22), knee_l=(-0.23, 0.94, 0.18),
                            ankle_r=(0, 0, 0), ankle_l=(16, 0, 0))),
        (end-3, clips.pose(clips.CROUCH, pelvis=(0.0, 0.04, 0.72), hips=(-20, 0, 0),
                            hand_r=(0.32, 0.30, 0.76), hand_l=(-0.32, 0.26, 0.75),
                            foot_r=(0.25, 0.03, 0.206), foot_l=(-0.16, -0.17, 0.223),
                            ankle_r=(0, 0, 0), ankle_l=(0, 0, 0))),
        (end, clips.P(head=(-7, -12, 0), hand_r=(0.30, 0.26, 0.96), hand_l=(-0.29, 0.25, 0.98),
                      foot_r=(0.23, 0.03, 0.206), foot_l=(-0.17, -0.17, 0.223),
                      ankle_r=(0, 0, 0), ankle_l=(0, 0, 0))),
    ]


def sell(clips, hit, end):
    # Brace through the torso and rebound briefly. Keep the limbs out of
    # the attacker's lateral exit while the defender settles back to Down.
    return [
        (0, clips.S()),
        (hit-4, clips.S(head=(-11, 0, 0), hand_l=(0.35, 0.08, 0.12))),
        (hit, clips.S(pelvis=(0, 0, 0.18), hand_r=(-0.38, 0.11, 0.12),
                      hand_l=(0.39, 0.13, 0.12))),
        (hit+3, clips.S(pelvis=(0, 0, 0.19), head=(-17, -3, 0),
                        foot_r=(-0.20, -0.68, 0.22), foot_l=(0.21, -0.70, 0.21))),
        (hit+9, clips.S(head=(-13, -2, 0), foot_r=(-0.19, -0.72, 0.15))),
        (end, clips.S()),
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--authoring-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--move", choices=("shooting-star", "450-splash"))
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    sys.path.insert(0, str(args.authoring_dir.resolve()))
    import wrestling_clips as clips

    arm = clips.load_rig()
    clips.clear_actions()
    poser = clips.RigPoser(arm)
    cues = []
    for move, move_id, name, turn, launch, hit, end, arc, travel in (
        ("shooting-star", "ff_diving_shooting_star", "Diving_Shooting_Star", 270.0, 11, 36, 57, 0.96, 252),
        ("450-splash", "ff_splash_450_1", "Splash_450_1", -450.0, 10, 37, 58, 1.02, 264),
    ):
        if args.move and args.move != move:
            continue
        clips.author(poser, arm, name+"_Attacker", attack(clips, turn, launch, hit, end, arc),
                     exact_timing=True).use_fake_user = True
        clips.author(poser, arm, name+"_Defender", sell(clips, hit, end)).use_fake_user = True
        cues.append({
            "move": move, "move_id": move_id,
            "attacker_clip": name+"_Attacker", "defender_clip": name+"_Defender",
            "launch_tick": 2*launch, "contact_tick": 2*hit, "end_tick": 2*end,
            "attacker_root_approach_cm": travel, "attacker_root_recovery_right_cm": 100,
            "attacker_recovery_start_tick": 2*hit, "attacker_recovery_end_tick": 2*(hit+12),
            "defender_root_forward_cm": travel+42, "defender_yaw_degrees_from_attacker": 90,
            "pitch_degrees": turn,
        })
    clips.drop_mesh()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    clips.export(str(args.output.resolve()))
    args.output.with_suffix(".json").write_text(json.dumps({"fps": clips.EXPORT_FPS, "moves": cues}, indent=2)+"\n")


if __name__ == "__main__":
    main()
