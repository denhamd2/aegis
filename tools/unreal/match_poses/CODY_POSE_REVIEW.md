# Cody Rhodes pose review for Unreal 5.9

The review covers 30 authored actions Cody can use. It includes the
entrance poses and the gestures embedded in his walks, the corner and
moonsault setup, the faceoff, neutral idles, in-match mannerisms, and
the winner's rally. The standard and backup versions of WHOA are separate
entries. The review also inspects the full moonsault to catch a deformation
that starts in the rope setup and persists into the flip.

An independent animation reviewer scored anatomy, skin and coat
silhouette, readability, continuity, and hands and weight. Each category
was worth two points. The scores measure original Aegis motion.

## Reference coverage

The supplied Fight Forever Cody section shows neutral movement before the
Cody Cutter at roughly 6:15 and before the next sequence at 6:19.5–6:20.
Those frames provide context for the hand height, torso and weight in
the neutral stance. The same chapter primarily contains attacks and
holds. The Figure Four sequence provides no comparison for the kickout
reset or victory pose. [Supplied compilation](https://drive.google.com/file/d/1SYI-phi8Ci-WmbtxqtFEswarYHfhKGqc/view)

The default Fight Forever entrance is listed at 2:35–2:46 in the
entrances compilation. A separate upload identifies the entrance and
victory for Cody. Playback of those clips was unavailable in this
environment, so their poses have no frame-verified Fight Forever score.
The Aegis entrance derives from the real broadcast kneel and WHOA,
which the original project notes identify by capture and timestamp.
The four original contextual gestures have no verified counterpart in the
supplied compilation. [Fight Forever entrances](https://www.youtube.com/watch?v=r49afdKOMUY&t=155s) ·
[Cody entrance and victory comparison](https://www.youtube.com/watch?v=jg4c0omau8k) ·
[Entrance reference notes](../../../gauntlet/refs/entrances.md)

## Four review rounds

The baseline and second round covered the full set. The third round
resampled six targeted changes. The final round sampled nine. A dash
means the reviewer carried the previous result. The selected version
keeps the best reviewed motion for each action.

| Action | Baseline | Round 2 | Round 3 | Round 4 | Selected |
|---|---:|---:|---:|---:|---|
| Kneel | 7.5 | 7.8 | — | — | 7.8, round 2 |
| Walk Crowd | 8.1 | — | — | — | 8.1, baseline |
| Walk Crowd Fist | 6.4 | 6.4 | 6.8 | 6.8 | 6.8, round 4 |
| Walk Crowd Point | 6.6 | 6.6 | 6.1 | 6.7 | 6.7, round 4 |
| Walk Crowd Shout L | 7.2 | — | — | — | 7.2, baseline |
| Walk Crowd Shout R | 7.0 | — | — | — | 7.0, baseline |
| Walk Slow Look | 7.9 | — | — | — | 7.9, baseline |
| Cody Stand | 8.6 | — | — | — | 8.6, baseline |
| WHOA Arms | 6.8 | 7.0 | 6.7 | 6.7 | 7.0, round 2 |
| WHOA Low | 7.4 | 7.7 | — | — | 7.7, round 2 |
| WHOA Crouch | 7.2 | 7.3 | — | — | 7.3, round 2 |
| Fists Down | 6.4 | 6.3 | 6.4 | 6.9 | 6.9, round 4 |
| Fists Up | 6.2 | 6.7 | — | — | 6.7, round 2 |
| Air Punch | 5.7 | 6.4 | 6.5 | 6.9 | 6.9, round 4 |
| Point Crowd | 6.5 | 7.1 | — | — | 7.1, round 2 |
| Corner Climb | 6.2 | 6.2 | — | — | 6.2, baseline |
| Corner Pose | 7.3 | 7.9 | — | — | 7.9, round 2 |
| Corner Down | 7.0 | 7.0 | — | — | 7.0, baseline |
| Coat Off | 6.5 | 6.5 | — | — | 6.5, baseline |
| Prop Hand Out R | 6.5 | 6.5 | — | — | 6.5, baseline |
| Face Off | 8.6 | — | — | — | 8.6, baseline |
| Top Rope Step | 6.4 | 6.4 | — | 6.3 | 6.4, baseline |
| Moonsault | 5.6 | 5.5 | 5.1 | 6.4 | 6.4, round 4 |
| Idle Cody Circling | 8.2 | — | — | — | 8.2, baseline |
| Idle Ready | 8.4 | — | — | — | 8.4, baseline |
| Cody Match Breath Nod | 7.8 | 7.8 | — | — | 7.8, baseline |
| Cody Match Crowd Rally | 6.4 | 6.5 | — | 6.7 | 6.7, round 4 |
| Cody Match Count Reset | 7.0 | 7.4 | — | — | 7.4, round 2 |
| Cody Match Dusty Glance | 6.8 | 7.2 | — | — | 7.2, round 2 |
| Cody Victory Rally | 6.5 | 6.7 | — | 6.5 | 6.7, round 2 |

Air Punch's peak 99.5th-percentile skin-edge stretch dropped from
4.58× to 2.66× relative to bind. The largest local arm rotation step
in the moonsault dropped from 13.6° to 10.4° per 60 Hz sample.
The inversion still strains the shoulder and torso. The new rope-step
candidate increased skin stretch, so the original rope-step stays in use.
The coat can still separate at its waist and epaulets. Those visible coat
seams are outside the skin-edge measurements.

## Source packs

`cody_pose_repairs_60fps.glb` supplies 12 Cody-specific action
replacements. `match_mannerisms_60fps.glb` carries four revised Cody
gestures and celebrations within the existing match pack. All other
actions use their existing motion. The export verification matched all
16 revised actions to the scored samples and preserved the previous
durations. The import rehearsal kept 323 shared action indices and all
10 match-pack indices. The unchanged Roman motions and Cody's breath
nod retain their animation key data.

Selected Blender frames show the midway pose, peak sampled skin stretch,
and largest local joint step. [Entrance walks](cody_pose_review_frames/cody_poses_01.jpg) ·
[Walks and high WHOA](cody_pose_review_frames/cody_poses_02.jpg) ·
[WHOAs, fists and air punch](cody_pose_review_frames/cody_poses_03.jpg) ·
[Point, corner and coat](cody_pose_review_frames/cody_poses_04.jpg) ·
[Handover, faceoff and rope work](cody_pose_review_frames/cody_poses_05.jpg) ·
[Stance, mannerisms and victory](cody_pose_review_frames/cody_poses_06.jpg)

To rebake, run `author_cody_pose_repairs.py` and
`author_match_mannerisms.py` in Blender with the patched shared
`game/tools/blender` authoring tree. See the arguments in each script.
Run `review_cody_poses.py` with the old shared animation GLB, Cody mesh,
and entrance coat. Pass the new packs as `--revision` inputs to reproduce
the selected-pose review.

## Additional review round

The fifth round sampled all 30 poses on Cody's skin. It tested small rotations
around the long axes of the upper arm and forearm. The bake compensates the
child bones, preserving the elbow and wrist paths and hand orientation.
The reviewer retained 14 fits. Twelve improved by 0.1 point and two held
their scores with lower measured skin strain.

| Action | Round 5 candidate | Selected after round 5 |
|---|---:|---:|
| Kneel | 7.9 | 7.9, round 5 |
| Walk Crowd | 8.1 | 8.1, previous |
| Walk Crowd Fist | 6.8 | 6.8, round 5 |
| Walk Crowd Point | 6.8 | 6.8, round 5 |
| Walk Crowd Shout L | 7.3 | 7.3, round 5 |
| Walk Crowd Shout R | 7.1 | 7.1, round 5 |
| Walk Slow Look | 8.0 | 8.0, round 5 |
| Cody Stand | 8.6 | 8.6, previous |
| WHOA Arms | 7.1 | 7.1, round 5 |
| WHOA Low | 7.8 | 7.8, round 5 |
| WHOA Crouch | 7.3 | 7.3, previous |
| Fists Down | 7.0 | 7.0, round 5 |
| Fists Up | 6.7 | 6.7, previous |
| Air Punch | 6.9 | 6.9, previous |
| Point Crowd | 7.2 | 7.2, round 5 |
| Corner Climb | 6.2 | 6.2, previous |
| Corner Pose | 7.9 | 7.9, previous |
| Corner Down | 7.1 | 7.1, round 5 |
| Coat Off | 6.5 | 6.5, round 5 |
| Prop Hand Out R | 6.4 | 6.5, previous |
| Face Off | 8.6 | 8.6, previous |
| Top Rope Step | 6.5 | 6.5, round 5 |
| Moonsault | 6.3 | 6.4, previous |
| Idle Cody Circling | 8.2 | 8.2, previous |
| Idle Ready | 8.3 | 8.4, previous |
| Cody Match Breath Nod | 7.8 | 7.8, previous |
| Cody Match Crowd Rally | 6.8 | 6.8, round 5 |
| Cody Match Count Reset | 7.4 | 7.4, previous |
| Cody Match Dusty Glance | 7.2 | 7.2, previous |
| Cody Victory Rally | 6.7 | 6.7, previous |

The fit reduced the peak sampled stretch for the high WHOA from 2.83×
to 2.69× and for Corner Down from 2.58× to 2.40×. The new moonsault added
a sharper arm step during inversion, so the earlier version stays in
use. The updated rope step preserves the authored hand path. Actual
grip alignment with the ring hardware still needs a native check.

All 14 selected clips were reimported and rendered in Blender. Their
peak skin-stretch measurements matched the scored candidates within
0.001×. Across every baked tick, the elbow and wrist joint centers moved
by less than 0.001 mm from the prior versions. Clip durations and
non-arm animation channels were preserved.

The lapel strips now carry the skin weights of their nearest jacket
fold anchors. This produced a subtle visual change during the high
WHOA. The waist seam and epaulet overlap remain visible. The lapel
fit changed only joint indices and weights on 216 vertices, and it
earned no animation score increase. [Same-frame coat comparison](cody_pose_review_frames/coat_lapel_fit.jpg)

For the extra round, apply `cody_axial_pose_fit_60fps.glb` last to
overlap the 14 revised entries in Cody's source library. Preserve
the existing animation indices. The input JSON stores the accepted
rotations at their sampled ticks. To reproduce the GLB, run
`bake_cody_rolls.py` with that JSON and the shared animation GLB,
entrance pack, idle pack, mannerisms pack, and prior
`cody_pose_repairs_60fps.glb` in that order as `--source` inputs.
The coat binding can be rebuilt from the prior entrance coat with
`fit_coat_lapels.py`.

## Reimport and native verification

1. Reimport the revised actions into Cody's animation set using the live
   Unreal source library and its current animation indices. Several
   action names, including the corner and moonsault clips, also exist in
   the shared motion library. Scope the overrides to Cody in the native
   roster profile. Apply the axial fit after the earlier Cody packs.
2. Check the current Unreal IK Retargeter pose against Cody's arm bind
   rotations. Cody's skin and coat share bind rotations that differ from
   the mannequin's. The Blender preview preserved the receiving rig's
   upper-body bind offsets and aligned its bone roll.
   Compare dressed and bare mesh playback in Unreal. Retarget skin and
   coat to the same evaluated skeleton.
3. Preserve the stage opening at tick 22 and coat handoff at tick 96.
   Check the opening and closing crossfades, the left forearm in the
   kneel, both wrists on the turnbuckle, the upper arm as he releases into
   the moonsault, and the winner's arm as it comes down. Confirm both
   sides and match role orders where applicable.
4. The Blender review uses the repository Cody asset and its entrance
   coat. The Mac project's current retarget setup and runtime footage
   still need native verification.
