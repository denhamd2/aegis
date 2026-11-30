# Diving Headbutt 1 and Diving Foot Stomp 1

This Unreal 5.9 pack contains four original Aegis roles on the shared rig.
The headbutt pitches forward into a forehead-to-torso hit and braces out of
the landing. The stomp rises briefly, draws up the knees, makes a deliberate
two-boot torso contact and steps off into a planted recovery. The defenders
respond distinctly and settle back into Down.

| Move | Takeoff | Contact | End | Launch options |
|---|---:|---:|---:|---|
| Diving Headbutt 1 | 32 | 70 | 118 | Top rope, ladder after a native clearance check |
| Diving Foot Stomp 1 | 28 | 66 | 108 | Top rope |

The move identities come from the Fight Forever catalogue. AEW's own match
records describe Bryan Danielson landing the diving headbutt and Riho
attempting a diving double stomp that her opponent evades. These inform
the distinct silhouettes and the possibility of a miss. The independent
review compares both moves with the supplied game footage.
[Catalogue](../../../gauntlet/refs/ff_review/aerial_moves.md) · [Danielson match](https://www.allelitewrestling.com/post/aew-revolution-2023-results)
· [Riho match](https://www.allelitewrestling.com/post/aew-dynamite-big-business-results)
· [Review evidence](AERIAL_REVIEW.md)

## Roster assignments

[aerial_roster_assignments.json](aerial_roster_assignments.json) covers the
six newly staged dives. Use the existing roster identity and move aliases.
Activate eligible entries when that wrestler is present and the corresponding
native move has both roles and a legal route.

| Wrestler | Move and role |
|---|---|
| PAC and Sammy Guevara | Diving Shooting Star as a top-rope signature. |
| Ricochet | Diving Shooting Star as a top-rope alternate. |
| Nick Jackson | 450 Splash as his special. |
| Kenny Omega | 450 Splash as an Aegis top-rope alternate suited to his aerial style. Keep his Frog Splash and springboards in their current slots. |
| Jeff Hardy | Swanton Bomb as his special. |
| Darby Allin | Coffin Drop as his special. |
| Bryan Danielson | Diving Headbutt as his signature. |
| Riho | Diving Foot Stomp as her signature. |

Retain Cody's top-rope moonsault, standing-target crossbody and springboards,
and Roman's existing repertoire. Use the six dives in compatible created
movesets when their paired assets are loaded. A staged roster entry can
follow a wrestler added later. Kenny's alternate is an Aegis design choice.
[Existing roster](../../../game/core/ui/roster.gd) · [Kenny's top-rope offence](https://www.allelitewrestling.com/post/aew-collision-results-for-october-28-2023)

## Integrate and verify in Unreal

1. Reuse the native top-rope paired path. Import both roles for each move
   with the existing animation indices preserved. The cue file separates
   move definition ID from the animation pair ID. Use the source hit and
   reversal ticks rather than the earlier catalogue resource timings.
2. Use the takeoff line, facing and root displacements relative to the
   attacker's local forward and right. Reserve the contact and recovery
   lane together. Use the defender torso and the attacker's authored hit
   part for the confirmed impact. Apply damage once. On a miss, interruption
   or counter, clear both role leases and follow the native recovery path.
3. Enable the headbutt from a ladder once the live paired animation and
   retargeted contact meet the ladder constraints. Apply its additional
   height to the attacker only and blend it out by contact. Keep the
   stomp in the dedicated top-rope move slot. [Ladder integration](../set_pieces/README.md#ladder-aerials)
4. Verify the configured slot and AI choice, both sides, both participant
   orders, near-rope clearance, a moving or rising defender and the
   cooldown before the next dive. Keep the new moves in one Mac delivery
   batch after the earlier aerial pairs have been integrated.

## Rebuild and offline checks

```sh
blender -b --python-exit-code 1 --python author_headbutt_and_stomp.py -- \
  --authoring-dir "$AEGIS_AUTHORING_DIR" --output headbutt_and_stomp_60fps.glb

blender -b --python-exit-code 1 --python review_back_first_dives.py -- \
  headbutt_and_stomp_60fps.glb /tmp/aegis-contact-review \
  --model-dir "$AEGIS_SHARED_CHECKOUT/game/assets/characters" --render

blender -b --python-exit-code 1 --python review_back_first_dives.py -- \
  headbutt_and_stomp_60fps.glb /tmp/aegis-headbutt-ladder \
  --model-dir "$AEGIS_SHARED_CHECKOUT/game/assets/characters" \
  --launch-support-cm 264.18 --move diving-headbutt-1

python3 verify_aerial_roster.py
```

Blender's mesh check found first contact on tick 70 for the headbutt and tick
66 for the stomp. The head reached the torso on tick 70 at both launch heights
(137.5 and 264.18 cm), and both boots reached the torso on tick 66. The body
overlap cleared after tick 73 for the headbutt and after tick 67 for the stomp.
All sampled recovery frames cleared the mat. The import merge retained 323
animation indices in the rehearsal library and appended the four new roles.

The test uses Kenny's mesh as attacker and Cody's as defender on a simplified
launch block and mat. Before takeoff, sole clearance ranged from 0.1 to 1.9 cm
for the headbutt and from −0.2 to 0.7 cm for the stomp. Check the real
turnbuckle surface and foot placement in Unreal. The assigned wrestlers'
retargeted meshes, native traversal, match AI and Mac packaging remain to
be verified.
[Headbutt frames](diving_headbutt_review.jpg) · [Stomp frames](diving_foot_stomp_review.jpg)
