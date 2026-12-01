# Cody and Roman power throw review for Unreal 5.9

The scored set covers eleven wrestler-specific entries in the roster's power pools, Cody's Bodyslam grapple, and nine heavy throws from the grapple, rebound, running and corner routes. The two roster models alternate attacking and receiving. The judge evaluated each route for choreography, timing, smoothness, weight and contact, and cadence through recovery.

The comparison uses project-authored moves and retained frames from the supplied Fight Forever footage. Roman's comparisons use the same move performed by an AEW wrestler when the archive has it. The reference catalog records exact variant names for Tiger Driver ’98, the two distinct powerbombs, Spinebuster 5, Chokeslam 1, Fireman Carry Bomb 2, Brainbuster 1, Buckle Bomb and Oklahoma Stampede. The Samoan Drop and Bodyslam have different named variants as analogues. No specific Powerslam, Alabama Slam or Vertical Suplex scene from the supplied Fight Forever compilation was verified here. [Owner's compilation](https://drive.google.com/file/d/1SYI-phi8Ci-WmbtxqtFEswarYHfhKGqc/view) · [Repository reference catalogue](../../../gauntlet/refs/aew_ff_animation_review.md)

The Blender preview combines the shared paired animation names with the authored 60 Hz root trajectories and Roman's retarget mapping. An early preview mirrored the lateral root axis. The retained captures and grades use the corrected axis. They show both performers on a virtual mat. Native grip assist, turnbuckle collision, reversal routing and animation blends remain live Unreal checks.

## Independent review scores

The judge scored the 12 power routes from **5.25 to 5.94/10 on average** through six improvement rounds. Eleven power routes improved. The Sit-Out Powerbomb 2 trial exaggerated the defender's leg kick, so the baseline was selected. The nine adjacent throws have baseline grades and native follow-up notes. These are animation craft grades from sampled poses and motion measurements. Direct access to the full Fight Forever compilation was unavailable. The judge directly compared the retained Tiger Driver ’98, Running Inverted Drop and Rebound Slam frames. The other matches used the catalogue and Aegis renders.

| Wrestler | Move | Route | Baseline | Selected | Version |
|---|---|---|---:|---:|---|
| Roman | Samoan Drop | Power review | 5.8 | **6.1** | Round 1 |
| Roman | Bodyslam | Power review | 4.9 | **5.9** | Round 4 |
| Roman | Powerslam | Power review | 5.5 | **6.3** | Round 3 |
| Roman | Powerbomb 1 | Power review | 5.0 | **5.5** | Round 2 |
| Roman | Spinebuster 5 | Power review | 6.7 | **6.9** | Round 1 |
| Roman | Fireman's Carry Bomb 2 | Power review | 4.6 | **6.0** | Round 6 |
| Roman | Chokeslam 1 | Power review | 4.9 | **5.5** | Round 3 |
| Cody | Bodyslam | Power review | 4.8 | **5.8** | Round 4 |
| Cody | Powerslam | Power review | 5.4 | **6.2** | Round 3 |
| Cody | Alabama Slam | Power review | 5.3 | **5.4** | Round 3 |
| Cody | Tiger Driver ’98 | Power review | 4.5 | **6.1** | Round 6 |
| Cody | Sit-Out Powerbomb 2 | Power review | 5.6 | **5.6** | Baseline |
| Roman | Vertical Suplex | Adjacent throw | 5.2 | **5.2** | Baseline |
| Cody | Vertical Suplex | Adjacent throw | 5.0 | **5.0** | Baseline |
| Roman | Running Inverted Drop | Adjacent throw | 6.7 | **6.7** | Baseline |
| Cody | Running Inverted Drop | Adjacent throw | 6.5 | **6.5** | Baseline |
| Roman | Rebound Slam | Adjacent throw | 6.5 | **6.5** | Baseline |
| Cody | Rebound Slam | Adjacent throw | 6.4 | **6.4** | Baseline |
| Roman | Buckle Bomb | Adjacent throw | 5.7 | **5.7** | Baseline |
| Roman | Oklahoma Stampede | Adjacent throw | 5.3 | **5.3** | Baseline |
| Cody | Brainbuster 1 | Adjacent throw | 5.1 | **5.1** | Baseline |

- **Bodyslam.** The selected timing moves the event from tick 26 to tick 56 and keeps the 72-tick end. The wrist support and defender's return to the mat were reviewed in both wrestler orders. The sampled lowest-body percentile at the end decreased from 23.5 cm to −1.5 cm with Cody receiving and from 30.5 cm to 5.5 cm with Roman receiving.
- **Powerslam.** The largest local rotation step fell from 93.6° to 39.7° in both orders. The selected root trajectory reduces the late hover. The body samples still leave up to roughly 5 cm of clearance at the end in one order.
- **Tiger Driver ’98.** The score went from 5.1 to 5.3 and then 6.1. The shorter inverted hold and the coordinated wrist and receiver-root paths make the upper-arm support clearer through tick 82. The early inversion near tick 46 and the fast final drop still need native contact review. The visible landing marker remains tick 92.
- **Fireman's Carry Bomb 2.** The score went from 4.9 to 5.7 and then 6.0. The renewed turnover brings the defender toward a back-first bump at tick 86, with a clearer supporting arm in the quarter view. The defender's wrist has a 50.5° local step at tick 73. The lowest mesh percentile reaches 1.2 cm below the preview mat at tick 86. Check both on the live rigs.
- **Roman's other throws.** The Samoan Drop and Spinebuster preserve their basic shape with clearer hand motion. The Powerbomb's sampled defender penetration at impact changed from −18.1 cm to 0.9 cm above the mat. Chokeslam moves the event from tick 68 to 74.

The final export reproduced the selected measurements for all 21 routes, preserved the ten clip durations, and retained all 323 original animation indices in an offline merge.

The first six sheets record the results through round four. The matched side and quarter captures show the selected two-move revision. [Round-six comparison](power_move_review_frames/paired_contacts_round6.jpg)

The full set covers the load, impact vicinity and recovery for every route. [Review sheet 1](power_move_review_frames/power_review_01.jpg) · [Review sheet 2](power_move_review_frames/power_review_02.jpg) · [Review sheet 3](power_move_review_frames/power_review_03.jpg) · [Review sheet 4](power_move_review_frames/power_review_04.jpg) · [Review sheet 5](power_move_review_frames/power_review_05.jpg) · [Review sheet 6](power_move_review_frames/power_review_06.jpg)

## Native pickup

- Start from the last imported Unreal GLB and keep its animation indices. Merge the six general replacements, then the Tiger Driver pair and the Carry Bomb pair. Reimport the matching AnimSequences and retarget both roles on the live roster models. Shared moves need validation in both slots and across any other wrestler who receives the same clip. [General replacements](power_move_repairs_60fps.glb) · [Tiger Driver pair](tiger_driver_98_60fps.glb) · [Carry Bomb pair](fireman_carry_bomb_2_60fps.glb) · [Index-preserving merge](../merge_clips_glb.py)
- Apply the [placement and timing data](power_move_placement_60fps.json) by pair ID after checking each live source against `expected_original_timing`. Copy `revised_timing` for the three affected MoveDefs. Interpolate both offset tracks linearly at 60 Hz. The height rows use `[tick, metres]` and the planar rows use `[tick, pair X metres, pair Z metres]`. Add them to the defender’s matching trajectory rows. Clamp the resulting root height to the mat and preserve authored yaw. Carry the corrected end position into the Down state. Apply the Tiger Driver and Carry Bomb clips and root data together.
- Capture the Tiger Driver at ticks 46, 60, 74, 82, 86 and 92, and the Carry Bomb at 56, 64, 70, 73, 80 and 86. Check upper-arm support, release, mat impact and reversal in the applicable native routes. Start with the existing grip-assist settings. Earlier enabling of `PairedContacts` displaced these two throws from the fitted paths. [Earlier grip audit](../../../gauntlet/refs/ff_audit_2026_11_08.md)
- Compare the live MoveDef, paired montage, root trajectory and camera impact event on a single 60 Hz timeline. Bodyslam's authored descent reaches the mat around tick 56. The existing data cues damage at tick 26 during the lift. Apply the staged timing and root placement together and verify the reversal window, actual contact, camera shake, and defender Down handoff.
- Distinguish catch and impact. Running Inverted Drop uses the startup tick for the catch and the authored camera marker at tick 118. Rebound Slam uses tick 18 for its catch-to-impact montage. Buckle Bomb needs a native turnbuckle and the existing rope and corner constraints to establish pad contact.
- Run the clips at normal speed and pin the selected frame when investigating skin contact. Check planted feet, clearance on contact, abrupt arm changes and final pose blends. Confirm controls and counters in actual play before staging a native Mac build.

## Reproduce the review

From this directory, export or obtain the existing move-sync JSON bundle for the same source version. Run the Blender authoring and review scripts with the source model paths from the matching Aegis checkout.

```sh
blender -b -t 2 --python-exit-code 1 --python review_power_moves.py -- \
  --game "$AEGIS_GAME" --source "$AEGIS_GAME/assets/animations/wrestling_clips.glb" \
  --bundle "$MOVE_SYNC_BUNDLE" --output "$RESULTS" --render \
  --revision power_move_repairs_60fps.glb --revision tiger_driver_98_60fps.glb \
  --revision fireman_carry_bomb_2_60fps.glb --placements power_move_placement_60fps.json
```

To rebuild, run `author_power_move_repairs.py` in Blender with `--authoring-dir` and `--output`. Repeat `--clip` for the names in each pack. The general pack contains Bodyslam, Powerslam, Samoan Drop, Alabama Slam, Chokeslam 1 and Spinebuster 5 attacker clips. The other two packs contain the corresponding `_Attacker` and `_Defender` clips. The source lists their exact names.
