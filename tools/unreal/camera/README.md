# Aegis hard camera for Unreal 5.9

The existing match director owns the active view. `AegisHardCam.h` adds the framing and shot eligibility calculation. `AegisHardCamUnreal.h` maps it into world coordinates and Unreal's camera view. Both headers are ready for integration. The portable tests exercise the framing code. The Unreal adapter still needs to compile in the Mac project.

## Connect it to the existing director

- Build the local frame from the arena's mat center and the supplied inward direction on the hard-camera side. Use the current gameplay camera's effective aspect ratio for both fitting and applying the view.
- Feed the guarded bounds of both fighters into `Frame`. Add the relevant prop or referee hand when the shot needs it. Add known takeoff, contact and landing points as soon as the climb or dive state makes them available. Use the existing match state to distinguish ring, apron or floor, and elevated coverage.
- Pass the last valid master shot and measured presentation delta time. Before accepting the result, check camera clearance and visibility against ropes, posts, the cell and arena geometry. Pass clear candidates to `RouteVisibility` and choose the existing same-side alternate if needed. If neither candidate clears, let the director widen or use its existing fallback. Apply `FMinimalViewInfo` only to the chosen master view.
- Ask `MayInsert` once per eligible committed spot or visible referee-count beat. Use current count state and actual prompt timing. Keep the master running underneath inserts so it can pick up play on return. Retain the existing settings for cuts, shake and in-match replay.

## Validate before packaging

Run the portable tests from this directory.

```sh
c++ -std=c++17 -Wall -Wextra -Wshadow -Werror -pedantic AegisHardCamTest.cpp -o /tmp/aegis-hardcam
/tmp/aegis-hardcam
```

The tests cover the 17° vertical ring lens, lateral damping, framing at three aspect ratios, ring and floor transitions, roof climbs, split-height action, cooldown and cancel conditions, and the visibility return delay. The latest portable run also passed UndefinedBehaviorSanitizer.

On the Mac, compile against the existing director and capture the seeded match and gimmick scenarios in PIE, then verify the packaged game. Check occlusion, wrestler screen direction, camera transitions and prompt legibility in motion. The wider-angle fallback still needs tuning against actual arena clearance. The next optics and lighting pass depends on the native arena captures.

## Handoff for the next agent

The live project is the Mac checkout at `~/Documents/Unreal Projects/MyProject2`. This branch stages source for that port in the shared Aegis repository. The native Unreal integration and build are still pending. Start from the Mac checkout's current commit and inspect its camera director. The [Aegis Unreal editor guide](https://github.com/denhamd2/aegis/blob/main/.claude/skills/unreal-editor/SKILL.md) documents both editor bridges and the capture workflow.

1. Discover Unreal's enabled MCP toolsets with `Tools/MCP/ue.py call list_toolsets '{}'`, then inspect the relevant schemas. Confirm Blender's bridge with `Tools/MCP/bl.py cmd get_scene_info '{}'` for the entrance asset review. Capture the current default camera through ring play, a ringside exit and the cell climb before changing the director.
2. Check the entrance batch's deployment status. If it is still pending, finish it using the separately staged `aegis-unreal-5.9-entrance.zip`. The bundle contains 12 clips, Cody's coat, fog and WHOA cues and the corrected animation merger. The shared-source merge preserved 365 existing slots. Use the GLB actually last imported on the Mac as the index authority. Check Cody's elbow and coat, Roman's boots and raised finger, and the Dynamite and WHOA timing in the packaged game.
3. Wire the hard-camera code into the existing director. Check the three aspect ratios, post and cage occlusion, player prompts, a decisive pin, a countered finisher, a roof fall and the return to the master at normal speed. Run the existing determinism gate. For ordinary singles, target at least 90% hard-camera time and review any run over two discretionary cuts per minute.
4. Keep commits and delivery on Unreal 5.9. Launch the packaged Apple Silicon build and record its commit and checksum. Measure packaged frame times on M1/16 GB. Entrance and victory optics and arena lighting are the following batch.
