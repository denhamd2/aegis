# Unreal move sync and match regression checks

## Move-sync audit

Run the audit on the exact bundle selected for the Unreal import. It verifies the bundle's hashes and joins and executes the real serializers with in-memory Unreal calls.

```sh
python3 tools/unreal/audit_move_sync.py /path/to/unpacked-move-bundle --output /tmp/aegis-move-audit.json
```

The run here used a complete retained bundle with source commit `e50966c9ca088cc4d03e48d73ca72ad192756041` and `source_dirty=true`. Its animation payload matched the manifest SHA-256. It emitted 228 move rows and 76 trajectory rows. The bundle contained 73 paired rule sets. These counts describe that bundle. The report also lists unmapped catalogue entries so the developer can check them against the active roster.

| Data | What the audit found |
|---|---|
| Committed counter windows | All five reached `DT_AegisMoves`. Vertical suplex is 6–14, Cross Rhodes 10–18, arm-hook takedown 20–26 and both Spear rows 16–22. The bounds are inclusive and use the paired clock after walk-in. |
| Counter destinations | The bundle names the waistlock, wristlock and headlock equivalents, and those rows and trajectories exist. The move row serializer drops every `paired_counter_id`, so a consumer of these rows alone cannot look up the authored switch. |
| Cross Rhodes | The bundle keeps neck and wrist contact at 9–18, grip release at 19, left-wrist assist and the head-away flag. The move and trajectory rows omit those values. Kenny's private pelvis and Down fit lives in the character source. [Kenny model](../../game/core/match/kenny_model.gd) |
| Running inverted drop | The bundle keeps forearm contact at 98, grip end at 111, separation height release at 110–118 and camera impact at 118. The two row serializers omit those values. Roman and Cody have their own fitted defender and Down motion in the character source. [Roman landing fit](../../game/core/match/roman_landing_fit.gd) · [Cody model](../../game/core/match/cody_model.gd) |
| Asset receipt | The editor import checks the source clip names and saved table rows. Check the compiled row structs, the live consumer and the retargeted assets on the Mac before marking parity complete. [Move-sync workflow](MOVE_SYNC.md) |

First inspect the existing Unreal rows and gameplay consumers. Put the missing counter destinations, grip metadata and head-away flag into the existing runtime data path. Reapply character-specific fits to the native retargeted poses and verify their Down and cover handoffs. Use the actual Mac import source and perform the counter window, grip and cancellation cases below before shipping.

## Deterministic referee and rope-run cases

Run each case with seed 1 for Cody in slot A and Roman in slot B, then swap them. Keep the setup and timed inputs identical relative to the role. Set up rare cases directly, then enter the cover, submission or rope-run through its normal gameplay path. Count age from the active cover or locked hold. Use the authored paired clock for a move, and the relative physics tick for an interruption. Read back the referee and wrestler state after its 60 Hz update.

| Case | Trigger | Expected observation |
|---|---|---|
| Kickout at the second slap | Prime a winning input edge at cover tick 167. | The cover ends on 167. Only the first slap landed, and no near-fall or pinfall fires. |
| Kickout after the second slap | Prime the same input edge at tick 168. | Slaps at 92 and 167. The cover clears before one near-fall event. There is no third slap. |
| Non-finisher cover | Put the defender in a legal cover off a non-finisher and withhold input. | Automatic kickout at 219 after two slaps. One near-fall and no winner. |
| Finisher cover on three | Use a win-eligible finisher and prime a kickout edge at 227. | Slaps at 92, 167 and 227. The third contact is visible. Exactly one pinfall winner and no near-fall. |
| Pin rope break | Start an eligible legal cover beside a reachable rope. | Reach starts at 36. Confirm the same rope and release the pin at 60 before emitting one break. No slap or near-fall. |
| Pin rope escape during reach | Start that reach and move the defender out of range before tick 60. | The reach fades at contact time, the cover continues and no rope break fires. Repeat with an early kickout and verify it clears the reach. |
| Submission rope break | Lock an eligible hold beside a reachable rope. | Reach begins on locked tick 60. At 84 release the hold before emitting the sole submission rope-break event. |
| Rope-break exceptions | Repeat a reachable cover after a finisher and in No Holds Barred. | The expected reach is suppressed under both rules. Resolve the cover using the applicable count and finish rules. |
| Rope-run interruption | Start an Irish whip, let the runner enter absorb, then interrupt it with a hit during the rope contact. Repeat during the bounded return. | The rope collision exception and absorb state clear on that physics tick. Restore legal ring containment, including mat height and vertical velocity. The next rope crossing is blocked. Finish the smoke match with an earned finisher and cover. |
| Rope-run control | Replay the same whip without the interruption and put a valid target on the rebound path. | The runner clears the absorb, completes the rebound and can execute one running attack. |

Capture exact event ticks and wrestler states, plus a short referee or hard-camera clip for the second slap boundary, third contact and rope-break release. Compare two same-seed runs of each slot order using the native determinism probe. For the paired imports also exercise both counter window edges, immediately outside the window and an interruption while the rig owns both actors. [Grapple and referee parity](GRAPPLE_LIFETIME.md) · [Pin schedule tests](../../game/tests/test_pin_count_schedule.gd) · [Ring containment tests](../../game/tests/test_ring_containment.gd)
