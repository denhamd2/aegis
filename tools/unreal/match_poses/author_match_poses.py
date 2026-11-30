"""Bake natural match idles and a paired guillotine for the Aegis source rig."""
import argparse
import json
import sys
from pathlib import Path

RIGHT_OFFSET = 0.13
FORWARD_OFFSET = 0.92
HOLD_FIRST = 11
HOLD_LAST = 31
END = 62


def idle(clips, pelvis, hips, spine, head, hands, feet, shift):
    base = clips.pose(clips.READY, pelvis=pelvis, hips=hips, spine=spine, head=head,
        hand_r=hands[0], hand_l=hands[1], foot_r=feet[0], foot_l=feet[1],
        fist_r=0.26, fist_l=0.29, clav_carry=True,
        ankle_r=(0, -5, 0), ankle_l=(0, 4, 0))
    return [
        (0, base),
        (18, clips.pose(base, pelvis=(pelvis[0]+shift, pelvis[1]+0.014, pelvis[2]-0.010),
                        spine=(spine[0]-2, spine[1]+1, spine[2]+2))),
        (38, clips.pose(base, pelvis=(pelvis[0], pelvis[1]+0.006, pelvis[2]+0.010),
                        head=(head[0]+1.0, head[1]-2, head[2]))),
        (57, clips.pose(base, pelvis=(pelvis[0]-0.7*shift, pelvis[1]-0.010, pelvis[2]-0.006),
                        spine=(spine[0]+1, spine[1]-1, spine[2]-2))),
        (75, base),
    ]


def stances(clips):
    return {
        "Idle_Ready": idle(clips, (0.00, 0.02, 0.840), (-6, -9, 0), (-8, 7, 0), (4, 2, 0),
                           ((0.29, 0.12, 0.97), (-0.26, 0.28, 1.10)),
                           ((0.22, -0.20, 0.104), (-0.20, 0.19, 0.104)), 0.021),
        "Idle_Roman_Measure": idle(clips, (0.02, -0.02, 0.843), (-4, -8, 0), (-6, 7, 0), (3, 1, 0),
                                    ((0.33, 0.07, 0.96), (-0.27, 0.24, 1.10)),
                                    ((0.25, -0.16, 0.104), (-0.24, 0.14, 0.104)), 0.019),
        "Idle_Cody_Circling": idle(clips, (-0.02, 0.018, 0.812), (-6, -12, 0), (-9, 9, 0), (5, 2, 0),
                                    ((0.28, 0.12, 1.03), (-0.26, 0.31, 1.16)),
                                    ((0.21, -0.18, 0.104), (-0.20, 0.14, 0.104)), 0.022),
        "Idle_Kenny_Ready": idle(clips, (0.02, 0.04, 0.820), (-8, 8, 0), (-10, -6, 0), (7, -2, 0),
                                  ((0.28, 0.28, 1.13), (-0.31, 0.10, 0.96)),
                                  ((0.24, 0.15, 0.104), (-0.22, -0.23, 0.104)), 0.028),
    }


def defender(clips, ready):
    bent = clips.pose(clips.VICTIM_BENT, pelvis=(0.0, 0.02, 0.79), hips=(-44, -3, 1),
        spine=(-18, 6, -3), head=(8, -7, 0),
        hand_r=(0.25, 0.26, 1.07), hand_l=(-0.18, 0.46, 0.99),
        foot_r=(0.22, -0.22, 0.104), foot_l=(-0.20, 0.14, 0.104),
        ankle_r=(0, -6, 0), ankle_l=(0, 3, 0), fist_r=0.28, fist_l=0.55)
    knee = clips.pose(bent, pelvis=(0.0, 0.00, 0.46), hips=(-26, -4, -4),
        spine=(-18, 0, 6), head=(3, 4, 0), hand_r=(0.29, 0.41, 0.22),
        hand_l=(-0.29, 0.39, 0.28), foot_r=(0.20, -0.39, 0.18),
        foot_l=(-0.22, 0.23, 0.104), ankle_r=(-32, 0, 0))
    return [
        (0, ready),
        (5, clips.pose(ready, pelvis=(0.0, 0.04, 0.82), hips=(-15, 0, 0),
                       hand_r=(0.27, 0.35, 1.17), hand_l=(-0.20, 0.36, 1.21))),
        (HOLD_FIRST, bent),
        (18, clips.pose(bent, pelvis=(0.007, 0.025, 0.772), spine=(-21, 2, -2),
                        hand_r=(0.20, 0.37, 1.01), hand_l=(-0.12, 0.48, 0.95))),
        (25, clips.pose(bent, pelvis=(-0.005, 0.027, 0.72), spine=(-23, 4, -4),
                        hand_r=(0.27, 0.35, 0.91), hand_l=(-0.14, 0.47, 0.89))),
        (HOLD_LAST, clips.pose(bent, pelvis=(0.0, 0.02, 0.62), hips=(-43, -2, 4), spine=(-19, 2, -3),
                               foot_r=(0.22, -0.30, 0.14), ankle_r=(-18, 0, 0),
                               hand_r=(0.28, 0.38, 0.77), hand_l=(-0.14, 0.46, 0.78))),
        (37, knee),
        (43, clips._body((26, 14, 58), (0.05, -0.06, 0.34),
                         hand_r=(0.37, 0.22, 0.18), hand_l=(-0.28, 0.17, 0.28),
                         foot_r=(0.18, 0.23, -0.62), foot_l=(-0.20, 0.32, -0.49),
                         elbow_r=(0.66, -0.2, -0.55), elbow_l=(-0.65, -0.15, -0.55),
                         knee_r=(0.22, 0.91, 0.21), knee_l=(-0.20, 0.85, 0.22),
                         free_feet=True, spine=(-6, 0, 0), fist_r=0.22, fist_l=0.21)),
        (51, clips.pose(clips.SUPINE_KNEES_UP, pelvis=(0.0, 0.0, 0.22), head=(-8, 8, 0))),
        (END, clips.S()),
    ]


def hold(clips, pelvis, body, neck):
    right, front, z = neck
    return clips.pose(body, pelvis=pelvis,
        hand_r=(right-0.09, front-0.040, z-0.023),
        hand_l=(right-0.123, front-0.016, z-0.033),
        elbow_r=(0.80, 0.21, -0.36), elbow_l=(-0.70, 0.12, -0.55),
        fist_r=0.51, fist_l=0.81, clav_carry=True)


def guillotine(clips, poser, arm, neutral, finish_attacker=None, adjust_attacker=None):
    receive = defender(clips, neutral["Idle_Ready"][0][1])
    clips.author(poser, arm, "Guillotine_Defender", receive, exact_timing=True).use_fake_user = True
    scene = clips.bpy.context.scene
    anchors = []
    for frame in range(HOLD_FIRST, HOLD_LAST+1):
        scene.frame_set(frame)
        throat = arm.pose.bones["neck_01"].head.lerp(arm.pose.bones["Head"].head, 0.27)
        anchors.append((RIGHT_OFFSET+throat.x, FORWARD_OFFSET+throat.y, throat.z))

    ready = neutral["Idle_Roman_Measure"][0][1]
    feet = dict(foot_r=(0.25, -0.25, 0.104), foot_l=(-0.23, 0.14, 0.104))
    base = clips.pose(ready, hips=(-9, -16, 0), spine=(-12, 9, 3),
                      head=(2, 0, 0), **feet)
    attack = [
        (0, ready),
        (5, clips.pose(base, pelvis=(-0.02, 0.06, 0.84), spine=(-14, 11, 4),
                       hand_r=(0.24, 0.49, 1.35), hand_l=(-0.24, 0.36, 1.16))),
        (8, clips.pose(base, pelvis=(-0.015, 0.09, 0.81), spine=(-16, 10, 5),
                       hand_r=(0.21, 0.48, 1.15), hand_l=(-0.13, 0.37, 1.04))),
    ]
    for frame, anchor in enumerate(anchors, HOLD_FIRST):
        progress = (frame-HOLD_FIRST)/(HOLD_LAST-HOLD_FIRST)
        taper = progress*progress
        body = clips.pose(base, hips=(-9+15*taper, -16+4*progress, -1),
                          spine=(-12+7*taper, 9, 3), head=(2+7*taper, -1, 0))
        attack.append((frame, hold(clips, (-0.03, 0.06-0.04*taper, 0.81-0.21*taper), body, anchor)))
    attack.extend([
        (35, clips.pose(base, pelvis=(-0.037, 0.0, 0.635), hips=(-9, -12, -3),
                        hand_r=(0.35, 0.33, 0.89), hand_l=(-0.35, 0.22, 0.91))),
        (43, clips.pose(base, pelvis=(-0.01, -0.026, 0.76), spine=(-6, 3, 0),
                        hand_r=(0.35, 0.18, 0.98), hand_l=(-0.28, 0.18, 0.99))),
        (53, clips.pose(ready, pelvis=(0.02, -0.02, 0.84))),
        (END, ready),
    ])
    if adjust_attacker:
        attack = adjust_attacker(attack)
    action = clips.author(poser, arm, "Guillotine_Attacker", attack, exact_timing=True)
    if finish_attacker:
        finish_attacker(clips, arm, action, END)
    action.use_fake_user = True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--authoring-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    sys.path.insert(0, str(args.authoring_dir.resolve()))
    import wrestling_clips as clips

    arm = clips.load_rig()
    clips.clear_actions()
    poser = clips.RigPoser(arm)
    ready = stances(clips)
    clips.GAIT_LOOPS.update(ready)
    for name, keys in ready.items():
        solved_frames = clips._world_clip(75, (0, 0), keys)
        clips.author(poser, arm, name, solved_frames, exact_timing=True).use_fake_user = True
    guillotine(clips, poser, arm, ready)
    clips.drop_mesh()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    clips.export(str(args.output.resolve()))
    args.output.with_suffix(".json").write_text(json.dumps({
        "fps": 60,
        "idle_by_wrestler": {"default": "Idle_Ready", "roman": "Idle_Roman_Measure",
                             "cody": "Idle_Cody_Circling", "kenny": "Idle_Kenny_Ready"},
        "grapple_guillotine": {"attacker": "Guillotine_Attacker", "defender": "Guillotine_Defender",
            "defender_right_cm": RIGHT_OFFSET*100, "defender_forward_cm": FORWARD_OFFSET*100,
            "defender_relative_yaw_degrees": 180, "hold_ticks": [2*HOLD_FIRST, 2*HOLD_LAST],
            "release_after_tick": 2*HOLD_LAST, "end_tick": 2*END},
    }, indent=2)+"\n")


if __name__ == "__main__":
    main()
