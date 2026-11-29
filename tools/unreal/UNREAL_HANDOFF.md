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
| Roman's guillotine and neutral wrestling stances | `751a887` | Two guillotine roles and four planted idle loops. Bind the neutral and roster profiles, and keep the guard for active defense. Retarget the hold on Roman, align both actors at the supplied offsets and verify cancellation and Down. [Match poses](match_poses/README.md) |
| Move-sync audit and referee regression cases | `3c16b24` | The serializers keep all five counter windows and omit the counter destinations, grip rules and landing orientation fields. Verify and close the gaps in the live tables and consumers. The ten referee and rope-run cases are ready to run in both slot orders. [Audit and cases](MATCH_PARITY_CASES.md) |

The combined animation merge rehearsal retained the 365 original indices and appended nine roles. Use the live Mac project's last imported GLB as the authority for reimport indices and check each replacement before reimporting.

## Resume on the Mac

1. Open the live Unreal project and check its current commit and working tree. Inspect the existing entrance and match directors, animation source imports, and native data consumers. Use the [Unreal editor guide](../../.claude/skills/unreal-editor/SKILL.md). List the enabled Unreal toolsets and inspect each relevant tool's schema. Confirm Blender's live bridge when modifying authored motion.
2. Capture a native baseline for the broadcast opening, entrances, match, ringside, cell, and victory. Finish and privately package the entrance batch first. Verify audible Dynamite playback and the WHOA cue, plus skips and both slot orders.
3. Bind and release hard-camera coverage. Test the master through ordinary exchanges, apron, floor, ladder, table, cell climb, roof fall, and return. Expect at least 90% hard-camera time in ordinary singles. Check the one or two editorial moments that matter as well as the cut count. Preserve the existing in-match replay settings.
4. Bind, tune and release the shot optics and lighting. Use native captures at the real shot distances. Check the front crowd and upper-tier separation, rope and contact shadows, stage haze and white gear, pyro exposure, cell roof, and immediate winner coverage. Use the existing Unreal viewport capture and GPU tools.
5. Integrate the aerial pair, guillotine and stances alongside the corresponding native data and roles. Use the regression cases to verify the count boundaries, rope breaks, interrupted rope runs, committed counters and both physical slots. Review character-specific landings on the live models.
6. Use focused commits in the live Unreal project. Cook and launch an Apple Silicon Shipping build for each approved batch. Record the build commit and checksum and verify the delivered package before proceeding. Measure the 16.67 ms frame budget on M1/16 GB with demanding crowd, pyro, cell and prop scenes.

Sources for the camera and lighting direction are the [2K26 match analysis](../../gauntlet/refs/match_engine_2k26.md), [entrance footage notes](../../gauntlet/refs/entrances.md) and [lighting measurements](../../gauntlet/refs/lighting_2k26.md). Native Unreal 5.9 is the delivery target.
