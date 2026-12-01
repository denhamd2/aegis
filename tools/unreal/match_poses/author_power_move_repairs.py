"""Bake original Aegis power throws with a more continuous load and recovery."""
import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from author_roman_pose_repairs import stabilize_arm_roll


REPAIRS = (
    "Bodyslam_Attacker", "Powerslam_Attacker", "Samoan_Drop_Attacker", "Alabama_Slam_Attacker",
    "FF_Chokeslam_1_Attacker", "FF_Spinebuster_5_Attacker",
    "FF_Tiger_Driver_98_Attacker", "FF_Tiger_Driver_98_Defender",
    "FF_Fireman_Carry_Bomb_2_Attacker", "FF_Fireman_Carry_Bomb_2_Defender",
)
ROLL = {"Powerslam_Attacker", "Samoan_Drop_Attacker", "FF_Chokeslam_1_Attacker",
        "FF_Fireman_Carry_Bomb_2_Defender"}


def lower_pelvis(pose, amount):
    x, y, z = pose["pelvis"]
    return x, y, z-amount


def lower_body_targets(pose, amount, backward=0):
    adjusted = dict(pose)
    for key in ("pelvis", "hand_r", "hand_l", "foot_r", "foot_l"):
        x, y, z = pose[key]
        adjusted[key] = (x, y-backward, z-amount)
    return adjusted


def revise_power_pose(name, frame, pose):
    if name == "Bodyslam_Attacker" and frame in (19, 24):
        return dict(pose, hand_r=(.30, .32, 1.06), hand_l=(-.34, .31, 1.035),
                    elbow_r=(.60, -.33, -.72), elbow_l=(-.60, -.33, -.72), clav_carry=True)
    if name == "Powerslam_Attacker" and frame == 43:
        return dict(pose, hand_r=(.34, .18, .80), hand_l=(-.33, .18, .79),
                    elbow_r=(.65, -.31, -.72), elbow_l=(-.65, -.31, -.72))
    if name == "Samoan_Drop_Attacker" and frame == 36:
        return dict(pose, hand_r=(.32, -.17, .92), hand_l=(-.32, -.17, .93),
                    elbow_r=(.78, -.30, -.28), elbow_l=(-.78, -.30, -.28))
    if name == "FF_Chokeslam_1_Attacker" and frame in (47, 50, 52):
        return dict(pose, elbow_r=(.66, -.30, -.64), elbow_l=(-.66, -.30, -.64))
    if name == "FF_Tiger_Driver_98_Attacker":
        if frame in (26, 30, 40):
            return dict(pose, pelvis=lower_pelvis(pose, .055), spine=(-2, -2, 0), head=(-3, 0, 0),
                        hand_r=(.22, .24, 1.09), hand_l=(-.21, .24, 1.09),
                        elbow_r=(.67, -.24, -.51), elbow_l=(-.67, -.24, -.51), clav_carry=True)
        if frame in (43, 46):
            return dict(pose, elbow_r=(.61, -.24, -.68), elbow_l=(-.61, -.24, -.68), clav_carry=True)
    if name == "FF_Tiger_Driver_98_Defender":
        lift = {22: .075, 26: .18, 30: .425, 37: .398, 41: .19}
        if frame in lift:
            backward = .055 if 26 <= frame <= 37 else 0
            return lower_body_targets(pose, lift[frame], backward)
        settle = {44: .054, 46: .154, 48: .089, 51: .04}
        if frame in settle:
            return lower_body_targets(pose, settle[frame])
    if name == "FF_Spinebuster_5_Attacker" and frame in (22, 26):
        right, left = pose["hand_r"], pose["hand_l"]
        return dict(pose, hand_r=(right[0], right[1]+.045, right[2]),
                    hand_l=(left[0], left[1]+.045, left[2]),
                    elbow_r=(.73, -.18, -.56), elbow_l=(-.73, -.18, -.56), clav_carry=True)
    if name == "Alabama_Slam_Attacker" and frame in (14, 30, 35):
        _, _, height = pose["hand_r"]
        return dict(pose, hand_r=(.19, .035, height-.025), hand_l=(-.19, .045, height-.027),
                    elbow_r=(.64, -.22, -.61), elbow_l=(-.64, -.22, -.61), clav_carry=True)
    return pose


def keyed_pose(clips, keys, frame):
    exact = dict(keys).get(frame)
    if exact is not None:
        return exact
    before = max((key for key in keys if key[0] < frame), key=lambda key: key[0])
    after = min((key for key in keys if key[0] > frame), key=lambda key: key[0])
    fraction = (frame-before[0])/(after[0]-before[0])
    return {key: clips._lerp_value(value, after[1].get(key, value), fraction)
            for key, value in before[1].items()}


def refine_contact(clips, name, keys):
    if name == "FF_Tiger_Driver_98_Defender":
        frames = {30: 31, 37: 35, 41: 40}
        return [(frames.get(frame, frame),
                 lower_body_targets(pose, {26: .035, 30: .025, 37: .075, 41: .09}.get(frame, 0)))
                for frame, pose in keys]
    if name == "FF_Tiger_Driver_98_Attacker":
        targets = {
            26: ((.26,.36,1.22),(-.15,.36,1.22)),
            30: ((.30,.46,1.37),(-.135,.46,1.36)),
            34: ((.27,.41,1.34),(-.16,.41,1.33)),
            37: ((.19,.40,1.25),(-.17,.40,1.24)),
            40: ((.165,.54,1.14),(-.15,.54,1.13)),
            43: ((.175,.59,.94),(-.18,.59,.95)),
            46: ((.275,.45,.40),(-.27,.45,.40)),
        }
        revised = dict(keys)
        for frame, (right, left) in targets.items():
            revised[frame] = dict(keyed_pose(clips, keys, frame), hand_r=right, hand_l=left,
                                  elbow_r=(.68,-.30,-.55), elbow_l=(-.68,-.30,-.55), clav_carry=True)
        return sorted(revised.items())
    if name == "FF_Fireman_Carry_Bomb_2_Defender":
        # Give the falling body a continuous rotation into the back bump.
        turnover = {
            35: ((-47, -38, -164), (-.04, -.22, 1.25)),
            38: ((-56, -19, -174), (-.025, -.25, .79)),
            40: ((-72, -8, 180), (0, -.22, .45)),
            43: ((-86, 0, 180), (0, -.10, .22)),
            46: ((-88, 0, 180), (0, -.01, .217)),
        }
        limbs = dict(clips._SAM_LIMBS, spine=(-6, 0, 0), head=(-11, 0, 0),
                     hand_r=(.42, .07, .08), hand_l=(-.42, .07, .08))
        return [(frame, clips._body(*turnover[frame], **(limbs if frame < 43 else
                  dict(limbs, **clips._LANDED_FLAT))) if frame in turnover else pose) for frame, pose in keys]
    if name == "FF_Fireman_Carry_Bomb_2_Attacker":
        targets = {28: ((.30,.21,1.51),(-.13,.19,1.47)),
                   32: ((.34,.19,1.49),(-.15,.29,1.53)),
                   35: ((.19,.28,1.28),(-.14,.36,1.43)),
                   38: ((.16,.34,.92),(-.20,.50,1.04)),
                   40: ((.22,.47,.59),(-.23,.56,.61))}
        revised = dict(keys)
        revised.pop(36)
        for frame,(right,left) in targets.items():
            revised[frame] = dict(keyed_pose(clips, keys, frame), hand_r=right, hand_l=left,
                                  elbow_r=(.65,-.25,-.63), elbow_l=(-.67,-.23,-.62), clav_carry=True)
        return sorted(revised.items())
    return keys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--authoring-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--clip", action="append", choices=REPAIRS)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    sys.path.insert(0, str(args.authoring_dir.resolve()))
    import wrestling_clips as clips

    arm = clips.load_rig()
    clips.clear_actions()
    poser = clips.RigPoser(arm)
    for name in args.clip or REPAIRS:
        keys = [(frame, revise_power_pose(name, frame, pose)) for frame, pose in clips.CLIPS[name]]
        keys = refine_contact(clips, name, keys)
        action = clips.author(poser, arm, name, keys, exact_timing=True)
        if name in ROLL:
            stabilize_arm_roll(clips, arm, action, keys[-1][0])
        action.use_fake_user = True
    clips.drop_mesh()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    clips.export(str(args.output.resolve()))


if __name__ == "__main__":
    main()
