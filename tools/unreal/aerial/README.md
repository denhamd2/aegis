# Aegis Unreal 5.9 aerial pair

The top-rope source pack provides original attack and defender motion for Diving Shooting Star and 450 Splash 1. Each motion uses the existing Aegis source rig and starts on the top rope facing into the ring. The supplied move JSON records contact and role durations at 60 Hz.

The [aerial roster assignments](aerial_roster_assignments.json) cover this pair,
the [Swanton and Coffin Drop](BACK_FIRST_DIVES.md), and the
[Headbutt and Foot Stomp](HEADBUTT_AND_STOMP.md). Apply them to native movesets
as each pair is imported and the matching wrestlers are available.
[Independent review and upgrade notes](AERIAL_REVIEW.md)

| Move | Takeoff | Contact | End | Turn |
|---|---:|---:|---:|---|
| Diving Shooting Star | 28 | 72 | 114 | 270° backward into the chest-down landing |
| 450 Splash 1 | 30 | 74 | 116 | 450° forward into the chest-down landing |

## Rebuild and review

Run with Blender's Python and the same rig sources used by the port. Point `AEGIS_AUTHORING_DIR` at the directory containing `wrestling_clips.py`, `rig_pose.py` and the project's authored fixture data.

```sh
blender -b --python-exit-code 1 --python author_aerial_pair.py -- \
  --authoring-dir "$AEGIS_AUTHORING_DIR" --output aerial_pair_60fps.glb

blender -b --python-exit-code 1 --python review_aerial_pair.py -- \
  aerial_pair_60fps.glb /tmp/aegis-aerial-review \
  --model-dir "$AEGIS_SHARED_CHECKOUT/game/assets/characters" --render
```

The review poses the project Kenny and Cody meshes on a simplified support
and mat. It samples the turn, launch clearance, confirmed hit frame and
mat clearance. The independent review uses the supplied compilation.
[Review evidence](AERIAL_REVIEW.md)

## Unreal integration

1. Use the existing source GLB and reimport path. Replace matching names in place and append new names after the existing indices. Retarget the four role clips to the live Unreal meshes before assigning either move to the roster.
2. Reuse the native top-rope state. Keep the actor roots at mat height. The attack clip carries elevation in the hips. Hold the authored top-rope stance through the takeoff tick. The staging preview moves the attacker inward from takeoff to contact, then eases the actor diagonally away from the defender. Read both defender placement offsets, both recovery offsets and the updated launch tick from the cue data. Test with actual rail and turnbuckle geometry, actor scale and clearance.
3. Apply damage once at the confirmed contact tick. On a counter, interruption or invalid landing, follow the native aerial exit and clear both roles. Return the defender to Down and confirm the normal cover and recovery handoff. Check both wrestler slot orders and a landing beside the ropes. Link the confirmed impact to the hard-camera insert and shake settings where appropriate.
4. Validate UE playback and both roles in the native build before deploying this pair. Target Unreal Engine 5.9 and Apple Silicon macOS.

## Offline evidence

Blender measured 270° of backward rotation and 450° of forward rotation.
Each chest reached the defender on its authored hit tick and cleared on the
next sample. The defender's deepest sampled mat penetration was 0.8 cm.
At the recovery handoff the attacker boots were 6.6 cm above the test mat.
Fit the live recovery stance to the canvas with the existing Unreal IK.
The reimport rehearsal replaced all four roles at their previous indices.
