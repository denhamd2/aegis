# Aegis Unreal 5.9 handover

This branch collects the Unreal-only source, assets and validation from the shared Aegis workspace. The live project and editor MCPs run on the Mac at `~/Documents/Unreal Projects/MyProject2`. The shared branch has portable source and Blender evidence. The game integration, editor compile, Mac packaging and target performance checks are pending.

## Pick up the shared branch

Fetch `codex/unreal-staged-assets` from `denhamd2/aegis` in the Mac's shared Aegis clone. Use `tools/unreal/` on that branch as the source for the Mac port. The Unreal project has its own Git history.

```sh
git -C ~/code/aegis fetch --no-tags origin codex/unreal-staged-assets
git -C ~/code/aegis show FETCH_HEAD:tools/unreal/UNREAL_HANDOFF.md
```

Record the fetched shared commit alongside the native Unreal commit in the integration notes. The table below names the original staging commits so the offline evidence remains traceable.

## What is on this branch

| Work | Commit | Evidence and native work |
|---|---|---|
| Entrance motion, coat and cues | `93bf5c6` | Twelve 60 fps clips and the revised coat are staged with authoring patches. Import and retarget the kneel, walks and Roman's apron finger pose. Wire the Dynamite opener, fog and one set of WHOA rockets. Check coat clipping through Cody's kneel and Roman's boots outside the ropes. [Entrance assets](entrance/README.md) |
| Hard camera | `dc84bca` | Standalone framing tests pass for ringside, split-height roof and floor action, occlusion routing and insert eligibility. Bind the live director, scene geometry and player settings. Test continuous coverage, actual contacts, prompts and return to the master. [Hard-camera handoff](camera/README.md) |
| Entrance, match insert and victory optics and arena lighting | `92c0143` | C++ optics and cue tests passed, including the once-per-shot focus pull, handheld limits, settings off, tier separation and cue reset. Native work includes authored shot placements and tracking routes, lens and fixture bindings, arena calibration, and actual M1 cost. [Presentation handoff](presentation/README.md) |
| Diving Shooting Star and 450 Splash | `fe6d319` | Four 60 fps roles. Offline animation checks cover signed rotation, contact timing and sampled mat clearance. Retarget and integrate the pair in the existing top-rope state. Compare with the exact reference segments, then deploy both moves together before the next pair. [Aerial handoff](aerial/README.md) |
| Swanton Bomb and Coffin Drop 1 | `3d33ac1` | Four staged roles. Both meet the defender on tick 72 from top-rope and ladder height in Blender. Integrate after the prior pair, calibrate the live trajectory and verify on both wrestler slots. [Back-first dives](aerial/BACK_FIRST_DIVES.md) |
| Diving Headbutt 1, Diving Foot Stomp 1 and aerial roster assignments | This branch | Four staged roles. Blender confirmed the headbutt contact at both top-rope and ladder height and both boots hitting the torso on the stomp's contact frame. Bind the headbutt to Bryan Danielson and the top-rope stomp to Riho when available. Across all six staged moves, the roster data includes a Shooting Star alternate for Ricochet and a 450 alternate for Kenny. [Integration and review frames](aerial/HEADBUTT_AND_STOMP.md) · [Roster assignments](aerial/aerial_roster_assignments.json) |
| Six-move aerial review | This branch | Revisions to all three pairs after independent comparison with the supplied Fight Forever footage. The owner reports most moves are already integrated. Check the existing native binds and reimport matching roles in place with their revised launch and recovery cues. [Scores, reference times and upgrade notes](aerial/AERIAL_REVIEW.md) |
| Cody pose deformation review | This branch | Five independent review rounds covered 30 Cody actions. Apply the 14-action axial fit after the earlier Cody packs, and reimport the entrance coat's lapel binding. Check the existing Cody-specific retarget pose, coat and turnbuckle contacts in the live arena. [Scores and Cody-only import order](match_poses/CODY_POSE_REVIEW.md) |
| Two-sided ladder and table coverage | `4e30226` | Revised Blender prop with nine treads on each side, side and upper occupancy, top pose, hand drag, full paired aerial selection and confirmed table-break inserts. Bind the prop markers, IK and current match states. [Set-piece handoff](set_pieces/README.md) |
| Roman's guillotine and neutral wrestling stances | `751a887` | Two guillotine roles and four planted idle loops. Bind the neutral and roster profiles, and keep the guard for active defense. Retarget the hold on Roman, align both actors at the supplied offsets and verify cancellation and Down. [Match poses](match_poses/README.md) |
| Roman and Cody's gestures, winner poses and move routes | This branch | Eight contextual gestures and two winner clips. The audit covers 33 Roman and 32 Cody move IDs and repairs three distinct exporter mappings. Native AI routing and the Crossbody, top-rope Moonsault and Figure Four sequence handlers need verification. [Mannerisms and move coverage](match_poses/MATCH_MANNERISMS.md) |
| Roman pose review | This branch | Seven improvement rounds covered 28 Roman animations. Import the 18 selected replacements using Roman's existing action names, then check apron entry, prop contact and both roles of the guillotine on the live meshes. [Roman scores and import order](match_poses/ROMAN_POSE_REVIEW.md) |
| Cody and Roman power throw review | This branch | Six rounds covered the 12 power routes and nine adjacent throws. Import the ten selected source clips with the matching defender root and timing data. Validate the Tiger Driver and Carry Bomb support, release and contact on the live rigs, plus both slot orders and reversal handling. [Power throw review and pickup](match_poses/POWER_MOVE_REVIEW.md) |
| Aubrey Edwards referee port | This branch | Refined face and uniform fit against the original character sheet. Import the 70-joint skeletal mesh and 14 takes on Aubrey's own skeleton. Bind the referee actor and fit the slap hand to the canvas at clip tick 24. [Aubrey asset, comparison and Mac steps](referee/README.md) |
| Kenny Omega likeness | This branch | Revised facial anatomy and owner portrait registration, blue-grey irises (from the owner's 1 Dec portrait), refined torso and skinned curls. Skin and beard pass: the albedo is warmed to the owner's 1 Dec portrait (`SKIN_GRADE`), the forehead evened, roots laid under the hairline, the ash-grey stubble mapped to the portrait's ginger-brown, and eyes, brows and nose fitted to the portrait at its pose (lower lids, outer corners, brows 4 mm lower with a lid crease, under-eye shadow, narrower nostrils), a narrower face and mouth, and the groom re-routed to the portrait's curly hairstyle with blond lengths over dark roots. The hair takes positional weights. Import both GLBs on the R8 bind, keep the skin tint at white, stand him at his billed 1.829 m (0.99565 on the visual mesh component), and verify native materials and poses. **Start at [characters/kenny/MAC_HANDOFF.md](characters/kenny/MAC_HANDOFF.md)**: Part 1 is the model, and Part 2 is his Fight Forever moveset (`AegisStory::MovesetOf` plus the move-sync bundle) (import, materials, captures, checks); details in [README](characters/kenny/README.md) |
| Move-sync audit and referee regression cases | `3c16b24` | The serializers keep all five counter windows and omit the counter destinations, grip rules and landing orientation fields. Verify and close the gaps in the live tables and consumers. The ten referee and rope-run cases are ready to run in both slot orders. [Audit and cases](MATCH_PARITY_CASES.md) |

The combined animation merge rehearsal retained the 365 original indices and appended nine roles. Use the live Mac project's last imported GLB as the authority for reimport indices and check each replacement before reimporting.

## Cody pose pickup

1. Check the existing Cody animation bindings in the live Unreal project. For
   any of the revised clips already imported, replace the source action at
   its current index. Use the current native import GLB as the index reference.
2. Apply the updated `match_poses/match_mannerisms_60fps.glb`, then
   `match_poses/cody_pose_repairs_60fps.glb`, then
   `match_poses/cody_axial_pose_fit_60fps.glb`. Scope both Cody packs to Cody
   where clip names are shared. Reimport `entrance/cody_coat.glb` on the same
   evaluated skeleton as Cody's skin.
3. Capture the kneel, high WHOA, rope step into moonsault, and victory return
   on the live mesh. Check elbow direction, wrists on the turnbuckle, coat
   edges, and blends to neutral. Check the WHOA opening at tick 22 and the coat
   handoff at tick 96. Record the source and native commits before packaging.
   The scorecard records the remaining shoulder strain and coat gaps.
   [Cody scorecard and retarget notes](match_poses/CODY_POSE_REVIEW.md)

## Spotlight beams and match checks

The [show beam handoff](presentation/README.md#show-beams) now covers the music clock, stage and overhead fixture cue levels, the ramp follow light, pose lighting, the cell backgrounds and the hard-camera shaft fade. Import the supplied shaft mesh, bind the existing arena director's events and compare the show wide, entrance close, hard cam and cell roof on the same exposure. The scene and material binds need a native Unreal compile and visual review.

The owner played the separate Unreal Mac build and saw wrestlers stay in the ring in Lights Out. Reproduce on that build before changing the rules. The shared GitHub `mac-latest` archive is the Godot release. It cannot establish Unreal behaviour. Record the actual Unreal build commit and test these paths through input, then allow AI to attempt the same interactions.

| Case | Expected result and trace |
|---|---|
| Lights Out exit and return | After the bell, walk into the middle of each rope side, step out onto the apron and land on the floor. Re-enter with both wrestler slots. Trace the menu's resolved rules, input, rope-cross request and state, capsule sweep, floor height and inside/outside flag. |
| Lights Out retrieval and contact | Use a loose apron prop and retrieve a chair from under the apron. Confirm the prompt, reservation and reachable pickup point. Land a hit on the floor, then carry the prop back in and land one on the canvas. Trace confirmed contact and damage separately from the swing. |
| Hell in a Cell | Repeat those cases with the cell lowered and the door locked. Ringside remains reachable inside the cell. The cell door gates only the route beyond the wall. Verify weapon placements and navigation routes fit between the apron and cell wall. |
| Blood | Confirm a qualifying weapon hit emits from the confirmed contact, then watch the victim turn, move and lie down. Compare skin, floor, canvas and roof at the hard-camera distance and in a close view. Fresh streaks should read as wet and then lose gloss. Floor transfer must resolve the contacted surface and height. Test misses, blocked hits, cancellation and the existing OFF and intensity settings. |

If a path fails, fix the first failing stage in the native system and replay the full sequence. For the blood pass, prefer the existing hit events, skin material instance and surface FX. Reuse stable skin UVs for progressive streaks, keep droplet bursts bounded, and place pooled stamps or decals at the actual collision surface. Profile the combined case in the shipped Apple Silicon configuration with the crowd and cell visible.

## Resume on the Mac

1. Open the live Unreal project and check its current commit and working tree. Inspect the existing entrance and match directors, animation source imports, and native data consumers. Use the [Unreal editor guide](../../.claude/skills/unreal-editor/SKILL.md). List the enabled Unreal toolsets and inspect each relevant tool's schema. Confirm Blender's live bridge when modifying authored motion.
2. Capture a native baseline for the broadcast opening, entrances, match, ringside, cell, and victory. Finish and privately package the entrance batch first. Verify audible Dynamite playback and the WHOA cue, plus skips and both slot orders.
3. Bind and release hard-camera coverage. Test the master through ordinary exchanges, apron, floor, ladder, table, cell climb, roof fall, and return. Expect at least 90% hard-camera time in ordinary singles. Check the one or two editorial moments that matter as well as the cut count. Preserve the existing in-match replay settings.
4. Bind, tune and release the shot optics and lighting. Use native captures at the real shot distances. Check the front crowd and upper-tier separation, rope and contact shadows, stage haze and white gear, pyro exposure, cell roof, and immediate winner coverage. Use the existing Unreal viewport capture and GPU tools.
5. Integrate the aerial pairs, ladder and table states, guillotine, stances and mannerisms alongside the corresponding native data and roles. Keep each aerial delivery to two completed moves. Resolve the [aerial roster assignments](aerial/aerial_roster_assignments.json) against the live roster IDs and each wrestler's moveset. Verify legal AI selections on the eligible routes and keep entries ready for later roster additions. Use the regression cases to verify the count boundaries, rope breaks, interrupted rope runs, committed counters and both physical slots. Capture character-specific landings, the paired hand drag and both winner poses on the live models.
6. Use focused commits in the live Unreal project. Cook and launch an Apple Silicon Shipping build for each approved batch. Record the build commit and checksum and verify the delivered package before proceeding. Measure the 16.67 ms frame budget on M1/16 GB with demanding crowd, pyro, cell and prop scenes.

Sources for the camera and lighting direction are the [2K26 match analysis](../../gauntlet/refs/match_engine_2k26.md), [entrance footage notes](../../gauntlet/refs/entrances.md) and [lighting measurements](../../gauntlet/refs/lighting_2k26.md). Native Unreal 5.9 is the delivery target.
