# Unreal 5.9 ladder and table set pieces

The ladder export adds nine rear treads to the original Blender A-frame.
The closed and laid-out models retain the original marker transforms and
triangle counts. The open export retains the front markers and adds
`back_rung_1`–`back_rung_9`, `mount_front`, `mount_back`, `top_front` and
`top_back`. The existing `top` marker still identifies the cap. At authored
scale the mounts are 96.6 cm from the centre and the highest tread is
264.18 cm above the base.

## Climb and occupancy

- Read the markers into the existing climb/IK system after conversion to
  centimetres. In the policy's ladder-local coordinates the front is negative
  depth, the rear positive depth. Use the actor transform for world alignment
  and the mount's inward direction for body yaw. Rear climbers face the
  opposite way. Bind tread markers as foot targets and sample the matching
  rails and treads for hands. Align the climb and descent clips to those holds.
- Check reach and sweep before reserving the approached side. Maintain one
  `LadderOccupancy` per open prop. A wrestler can hold one route lease, both
  sides can be used through rung five, and only one wrestler enters the upper
  section. Acquire that section before moving toward rung six. Clear it when
  the boot lands on rung five during descent. Drive reachable interpolation
  with `FootTarget` and the same side for the whole climb. Keep native capsule
  sweeps in the loop when changing progress.
- Release the lease on dismount, dive, hit-induced fall, state exit or
  interruption. Reset both routes when the prop tips, folds or is destroyed.
  Pass the issued lease back through delayed callbacks. An older callback
  cannot release the next wrestler's reservation.
- Play `Ladder_Top_Pose` for at most 60 simulation ticks after the top tread
  is attained. The upper lease covers this pose. Anchor the boots on the
  side's ninth tread and line the left hand up with the cap. The source root
  sits 18 cm out from that tread. End the pose on input, a fall, a hit or
  state exit. Let AI defer voluntary interruption during the pose while the
  ordinary damage and cancellation paths stay available.

## Ladder aerials

Use the player's selected aerial, or the AI's ordered roster moves, through
the existing paired aerial state. Mark a move eligible only when both roles,
a launch, a timed contact and a recovery exist and fit the ladder path.
The new Swanton and Coffin Drop clips are examples. Elbow drop, leg drop,
flying headbutt and other available dives can use the same route once their
paired clips and contact windows are authored and reach tested. Remove the
generic feet-first hit from this ladder attack path.

1. On the ground, assess the downed fighter's full lying bounds against the
   ladder footprint in ladder-local space. Check on the actual active floor
   or mat. If the target is under the frame, sweep a few lateral and depth
   lanes for the hand drag, future mount, and the whole landing and recovery.
   `PlanDive` chooses the closest legal lane that supports an available move.
   Descent, prize collection and ordinary climbing retain their own controls.
2. Commit the drag from a reachable hand, before taking the climb lease.
   Use the supplied paired hand-drag tracks and the existing paired-role
   lifetimes. Use the wrist sockets from the manifest to keep the grip as
   both roots move backward together. Match the two backward steps to the
   swept ground distance and plant the support feet in the native IK. Use the
   documented setup yaw only when it fits the target's Down pose. If the
   target gets up, the puller is hit, or the ladder shifts and blocks the
   lane, release both roles and re-evaluate. Keep the target Down during
   successful repositioning.
3. Re-check the target at launch. If the target moved under the frame, the
   wrestler descends and replans. If nobody can safely land a full move,
   leave the climb in a legal idle or descent, with no damage. Otherwise
   launch the paired attack from that side, with the move's correct facing,
   and blend the extra height to zero using `ExtraFlightHeight`. Calibrate
   flight time by the actual takeoff height and push-off. Remap both role
   clocks to the same confirmed impact frame. Do not add ladder height to
   the defender or snap the attacker's feet to the opponent. Apply the
   authored body-part contact, Down and recovery once.

## Camera

`FrameInsert` uses the protected points in the master hard camera's basis.
Use the wrestler bounds and top rung for the ladder shot. Include both
wrestlers and the table top and edges for a break. Preserve the last intact
table bounds for the impact tick if its actor is destroyed at contact.
Authorize the table shot only on the committed break event. Authorize the
ladder shot only after the bounded pose starts. Respect cuts settings, the
active input window, clearance and the recently-used insert policy. Consume
each event once. Keep a readable insert for about 0.95 seconds, or return
sooner if the subject becomes obscured. An unframed or occluded event stays
on the master. Resume the tracked master after the insert. Use the existing
confirmed impact shake event and settings.

## Rebuild and verify

Apply `two_sided_ladder.patch` to `tools/blender/weapons/set_pieces.py` in
an authoring copy. The patch affects the ladder authoring only. Export to a
scratch folder and import Open, Closed and Laid Out as separate states with
their marker transforms. The original ladder remains the baseline for the
validation command.

```sh
blender -b --python-exit-code 1 --python bake_ladder.py -- \
  --weapon-authoring-dir "$AEGIS_SHARED_CHECKOUT/tools/blender/weapons" \
  --builder "$PATCHED_BUILDER" --output-dir /tmp/aegis-ladder

blender -b --python-exit-code 1 --python author_ladder_pose.py -- \
  --authoring-dir "$AEGIS_AUTHORING_DIR" --output ladder_sequences_60fps.glb

blender -b --python-exit-code 1 --python verify_set_piece_assets.py -- \
  ladder_two_sided.glb "$AEGIS_SHARED_CHECKOUT/game/assets/weapons/ladder.glb" \
  ladder_sequences_60fps.glb

c++ -std=c++17 -Wall -Wextra -Wshadow -Werror -pedantic AegisSetPieceCoverageTest.cpp -o /tmp/aegis-set-pieces
/tmp/aegis-set-pieces
```

In Blender 4.3.2, the stance's boots and bracing wrist moved at most
0.43 cm over 60 ticks on the shared rig. The paired drag's source wrist
gap measured 0.36–2.11 cm before native contact IK. The C++ checks cover
both climb orders, stale lease cleanup, bounded poses, safe drag lanes,
full-aerial selection, missed and confirmed breaks, occlusion and cut settings.

On the live build, check climbs on both sides with both player slots, a
same-side contention, simultaneous ascent, a top interruption and knockover.
Test a clear target, a target directly under the frame, an apron-blocked
drag lane and a target that moves under the ladder after ascent. For the
table, run a confirmed break and a blocked or interrupted attempt from both
camera sides with the cuts setting on and off. Compare the hard-camera
return and verify the Apple Silicon frame budget.
