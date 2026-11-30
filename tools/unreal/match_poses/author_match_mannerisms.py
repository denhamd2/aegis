"""Bake original short match gestures and two winner poses on the Aegis rig."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from author_match_poses import stances
from author_cody_pose_repairs import ease_forearm_roll

def motion_library(clips):
    library = stances(clips)
    roman = library["Idle_Roman_Measure"][0][1]
    cody = dict(library["Idle_Cody_Circling"][0][1], clav_carry=True)
    return {
        "Roman_Match_Glove_Reset": (roman, 17, [
            (4, dict(head=(-7, -11, 0), hand_r=(.24, .25, 1.07))),
            (9, dict(head=(-12, -8, 1), spine=(-8, 8, -2), hand_r=(.16, .29, 1.14),
                     hand_l=(.13, .31, 1.11), fist_r=.75, fist_l=.48,
                     elbow_l=(-.86, -.32, -.40))),
            (13, dict(head=(2, 1, 0), hand_r=(.29, .19, .99), fist_r=.42)),
        ]),
        "Roman_Match_Beckon": (roman, 27, [
            (5, dict(pelvis=(.026,.018,.808), spine=(-15, -4, 2), head=(-6, 2, 0),
                     hand_r=(.35,.20,1.01), hand_l=(-.30,.40,1.13))),
            (12, dict(pelvis=(.015,.06,.784), spine=(-20, 6, 0), head=(-10, 8, -1),
                      hand_r=(.32,.29,1.00), hand_l=(-.26,.57,1.20),
                      elbow_l=(-.73,.05,-.43), fist_l=.08)),
            (17, dict(pelvis=(.01,.04,.792), spine=(-17, 10, 2), head=(-7, 12, 2),
                      hand_l=(-.27,.42,1.25), fist_l=.43)),
            (23, dict(head=(-2, 6, 0), hand_l=(-.27,.32,1.13), fist_l=.18)),
        ]),
        "Roman_Match_Count_Glance": (roman, 22, [
            (6, dict(pelvis=(.045,-.024,.819), spine=(-7,-18,3), head=(1,-32,2),
                     hand_r=(.43,.18,1.16), fist_r=.08)),
            (12, dict(pelvis=(.038,-.018,.827), spine=(-6,-21,4), head=(2,-43,-1),
                      hand_r=(.48,.20,1.22), elbow_r=(.82,-.28,-.28), fist_r=.05)),
            (17, dict(spine=(-8,-3,0), head=(0,-15,0), hand_r=(.36,.10,1.07))),
        ]),
        "Roman_Match_Fist_Set": (roman, 13, [
            (4, dict(spine=(-8,-18,2),
                     hand_r=(.33,-.12,1.22), head=(-3,4,0), fist_r=.90)),
            (8, dict(spine=(-10,-9,-2),
                     hand_r=(.28,.14,1.34), elbow_r=(.70,-.46,-.24), fist_r=.96)),
            (10, dict(head=(2, 1, 0), hand_r=(.31,.20,1.20), fist_r=.78)),
        ]),
        "Cody_Match_Breath_Nod": (cody, 17, [
            (4, dict(pelvis=(-.028,.022,.801), spine=(-15,7,-2), head=(-13,5,1),
                     hand_r=(.24,.17,1.02))),
            (8, dict(pelvis=(-.033,.002,.822), spine=(-6,7,-1), head=(9,0,1),
                     hand_l=(-.29,.24,1.13), fist_l=.16)),
            (12, dict(head=(2,5,0), spine=(-13,8,0), hand_r=(.26,.14,1.03))),
        ]),
        "Cody_Match_Crowd_Rally": (cody, 29, [
            (6, dict(pelvis=(-.036,-.008,.825), spine=(-3,19,-2), head=(5,25,0),
                     hand_r=(.43,.19,1.16), fist_r=.12)),
            (14, dict(pelvis=(-.04,-.02,.856), spine=(5,25,-4), head=(12,35,-2),
                      hand_r=(.48,.35,1.53), elbow_r=(.57,-.27,-.78), fist_r=.10)),
            (21, dict(spine=(2,14,-1), head=(6,23,0), hand_r=(.47,.24,1.37), fist_r=.36)),
        ]),
        "Cody_Match_Count_Reset": (cody, 21, [
            (6, dict(pelvis=(-.047,.035,.76), spine=(-19,4,0), head=(-14,13,1),
                     hand_r=(.32,.25,.85), hand_l=(-.31,.27,.91),
                     elbow_r=(.42,-.45,-.77), elbow_l=(-.42,-.45,-.77))),
            (11, dict(pelvis=(-.034,.026,.788), spine=(-13,2,1), head=(-4,8,-1),
                      hand_r=(.30,.25,.94), hand_l=(-.30,.26,.96))),
            (16, dict(head=(6,3,0), spine=(-8,7,0))),
        ]),
        "Cody_Match_Dusty_Glance": (cody, 20, [
            (5, dict(pelvis=(-.034,.012,.826), spine=(-4,13,-1), head=(8,3,0),
                     hand_r=(.28,.28,1.25), elbow_r=(.51,-.30,-.80), fist_r=.35)),
            (10, dict(pelvis=(-.026,.001,.844), spine=(4,8,-3), head=(22,6,-1),
                      hand_r=(.25,.31,1.36), elbow_r=(.55,-.28,-.77), fist_r=.54)),
            (15, dict(head=(8,3,0), hand_r=(.28,.26,1.19), fist_r=.33)),
        ]),
        "Roman_Victory_Fist": (roman, 66, [
            (12, dict(pelvis=(.035,-.035,.835), spine=(-11,-7,-2), head=(-11,3,0),
                      hand_r=(.16,.23,1.29), fist_r=.92)),
            (26, dict(pelvis=(.03,-.01,.881), spine=(7,-4,-2), head=(5,-12,1),
                      hand_r=(.43,.20,1.98), elbow_r=(.79,-.20,-.23), fist_r=.91,
                      hand_l=(-.29,.06,1.01))),
            (44, dict(pelvis=(.024,-.005,.872), spine=(4,-5,-1), head=(8,16,0),
                      hand_r=(.44,.19,1.94), fist_r=.88, hand_l=(-.29,.10,1.02))),
            (58, dict(head=(1,6,0), hand_r=(.39,.10,1.42), fist_r=.72)),
        ]),
        "Cody_Victory_Rally": (cody, 66, [
            (10, dict(pelvis=(-.035,.037,.782), spine=(-19,5,-3), head=(-12,3,0),
                      hand_l=(-.30,.20,.87), hand_r=(.21,.23,1.22), fist_r=.31)),
            (27, dict(pelvis=(-.032,.002,.86), spine=(5,14,-3), head=(10,15,-2),
                      hand_r=(.44,.27,1.81), elbow_r=(.57,-.22,-.77), fist_r=.87,
                      hand_l=(-.39,.15,1.12))),
            (46, dict(pelvis=(-.034,-.006,.851), spine=(3,19,-4), head=(8,31,0),
                      hand_r=(.44,.28,1.79), elbow_r=(.55,-.25,-.77), fist_r=.85, hand_l=(-.41,.15,1.13))),
            (58, dict(spine=(-3,12,0), head=(6,16,0), hand_r=(.41,.19,1.53), fist_r=.42)),
        ]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--authoring-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    sys.path.insert(0, str(args.authoring_dir.resolve()))
    import wrestling_clips as clips

    pose = clips.pose
    motions = motion_library(clips)
    arm = clips.load_rig()
    clips.clear_actions()
    poser = clips.RigPoser(arm)
    for name, (base, end, keys) in motions.items():
        frames = [(0, base), *((frame, pose(base, **changes)) for frame, changes in keys), (end, base)]
        action = clips.author(poser, arm, name, frames, exact_timing=True)
        if name == "Cody_Match_Crowd_Rally":
            ease_forearm_roll(clips, arm, action, end)
        action.use_fake_user = True
    clips.drop_mesh()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    clips.export(str(args.output.resolve()))
    args.output.with_suffix(".json").write_text(json.dumps({
        "fps": 60, "clips": {name: end*2 for name, (_, end, _) in motions.items()}
    }, indent=2) + "\n")


if __name__ == "__main__":
    main()
