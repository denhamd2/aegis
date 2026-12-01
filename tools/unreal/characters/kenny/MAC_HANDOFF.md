# Kenny Omega, 1 Dec likeness pass: handover for the Mac (Unreal 5.9)

For the Mac agent with the Unreal editor. Read the `unreal-editor` skill first:
it covers the `ue.py`, `shot.py` and `build.sh` bridges this uses.

## Where it is

- **Branch:** merged to `main` on `denhamd2/aegis` (also on
  `ccr-85ebb17b-lsph4c`). Pull `main`.
- **Base:** the branch is built on Codex's `codex/unreal-staged-assets`, so it
  also carries that branch's staged Unreal work (Aubrey Edwards referee, Cody
  and Roman pose and throw fixes, the aerials, the set pieces, show beams).
  Their handovers are in `tools/unreal/UNREAL_HANDOFF.md`.
- **This handover** covers only Kenny's two GLBs. Codex's 07:48 Kenny build
  was never imported, so import these instead; they supersede it.

| File | sha256 |
| --- | --- |
| `tools/unreal/characters/kenny/kenny_body_unreal.glb` | `f653222c1ccd79f724e0f62120578eebd8466a4860025ac50d6ed24b8f638efb` |
| `tools/unreal/characters/kenny/kenny_groom_unreal.glb` | `1c4b6a1606400fd0489fd5739e55a1a4065d0c65051ffe78c6f1c72072063111` |

Check the hashes after the pull. Both rebuild byte-identically from
`refine_kenny.py` (see [README.md](README.md), Rebuild).

## What changed, and why

The owner's target is his 1 Dec studio portrait,
`gauntlet/refs/characters/kenny_portrait_2026_12_01.jpg`. The three-view and
back photos in the same folder supply the angles it cannot show. Everything
was measured against these references, not judged by eye; the method and
numbers are in [README.md](README.md).

- **Skin.** The albedo is warmed to the portrait (`SKIN_GRADE`); before, it
  rendered pink-white. The forehead is evened, and roots are laid under the
  hairline.
- **Beard.** Ash-grey before; now the portrait's ginger-brown, dark brown to
  gold.
- **Eyes and nose.**
  - The lower lids sit lower, sliding over the eyeball, and the outer corners
    droop slightly more.
  - The brows sit 4 mm lower and are warmer, with a lid crease.
  - A brown under-eye shadow replaces a red rim, and the nostrils are
    narrower.
  - **Irises: blue-grey,** now the owner's choice. The old brown iris texture
    is retired.
- **Proportions.** The face is narrower at the cheekbones and temples (-3.6%
  at the eyes), and the mouth is about 7% narrower.
- **Height: his billed 6'0" (1.829 m),** confirmed by the owner on 1 Dec.
  AEW, Cagematch and IMDb all list 6'0". Fan sites estimate about 5'10", but
  nothing official confirms that, and Roman and Cody use their billed
  heights too. The GLB is not rescaled: it stands **1.837 m**, from boot sole
  to crown, without the hair. The height is applied at runtime (step 2).
- **Hair: re-routed to the portrait.**
  - A curly fringe falls over the forehead, with the heavy lock to his right
    brow.
  - The front sweeps left along the scalp, and his right side falls over the
    ear to the jaw.
  - Blond lengths over dark roots.
  - Sized to the portrait's outline: top 2.33 against 2.30 IPD above the
    eyes, and widths within about 0.1 IPD from forehead to jaw
    (`hair_size_2026_12_01.txt`).
  - The owner circled two faults during the pass, a horn on the crown and a
    visor-like fringe. Both are fixed: those locks now hug the scalp.
- **Unchanged.** The 67-joint bind and the body's UVs and weights.
  Triangles are still 111,731 (Body 74,213; CurlCap 1,402; CurlSlick
  17,576; CurlRinglets 16,428; CurlUndercoat 2,112). **The hair's vertex
  layout and weights are new.** The locks take positional head/neck_01/spine_03
  weights, so anything keyed to R8 hair vertex indices will not carry over.

## Do this in Unreal

1. **Import to staging.** Import both GLBs through Interchange into a staging
   folder (e.g. `/Game/AegisTest/Characters/Kenny/Staging_20261201/`), then
   reimport onto Kenny's existing Skeleton. Keep his material overrides, LODs,
   physics asset, sockets and animation routing. If his skeletal mesh had a
   runtime face sculpt or upper-body bulk, switch it off: the shape is baked
   into the mesh now.
2. **Height.** Do as Godot does (`WrestlerController.physique_height` and
   `Roster.Entry.stature_scale()`). Scale Kenny's **visual skeletal mesh
   component** uniformly by **0.99565** (1.829 / 1.837), with the hair
   components that follow it. Do not scale the actor root or the capsule.
   Do not bake the scale into the asset: that would change the skeleton's
   reference pose and break the shared animations.
   - **Check:** in the bind pose, the Body mesh's top (bounds max Z above the
     boot soles) reads **182.9 cm ± 0.5**, not 183.7.
   - If the port does not apply roster heights yet, use the same rule for
     the other two: Cody 1.880 / 1.837 = **1.02341**, Roman 1.905 / 1.866 =
     **1.02090** (Roman's model height is calibrated by eye height; see
     `game/core/ui/roster.gd`). Then Roman stands an inch over Cody and
     Cody two inches over Kenny, as billed.
3. **Skin materials.**
   - Use the GLB albedo for the head (`xmaterial_c3d4d9e78b44a79`) and the
     four torso and arm skin materials.
   - **Set any skin tint to white.** The warmth is baked in, so Godot's
     `KENNY_SKIN_TINT` (0.73/0.65/0.59) on top would double it.
   - Keep the native roughness, pore detail and subsurface controls.
4. **Eyes.** On `xmaterial_7d08cd4d239faf3`, use the GLB's eye map
   (`Kenny_Eye_BlueGrey`) in place of the brown iris texture.
5. **Hair** (the meshes `CurlCap`, `CurlSlick`, `CurlRinglets`,
   `CurlUndercoat`).
   - The colour lives in the vertex colours: multiply the fibre atlas by the
     vertex RGB.
   - Vertex alpha runs root to tip, for the sway: check it arrives as data.
   - Opaque shading. A lower roughness than the skin reads closer to the
     portrait's wet look.
6. **Capture with `shot.py`, at the live arena exposure:**
   - neutral front, both three-quarters, profile and back
   - the portrait's own view, 2° yaw and 15° above at eye height. In Blender
     this is `review_kenny.py --orbit=2:15`; aim the editor camera the same
     way.
   - the hard camera and a broadcast camera
7. **Check in motion.**
   - Entrance, V-Trigger, the One-Winged Angel, head turns and bumps.
   - The fringe and the right lock must not cut into the forehead, eyes or
     brow under head motion.
   - The side falls must clear the shoulders and collar: they now reach
     jaw height on his right.
   - Mouth corners while talking or selling; lids against the eyeball in
     close-ups.
8. **Performance.** Two wrestlers at 60 fps on the M1 target. The triangle
   count is unchanged, but check the hair's overdraw with
   `PerfToolset.GpuProfilerToolset`.
9. **Determinism gate.** Run the 600-tick baseline from the
   `unreal-editor` skill. These are art assets and should not move it; if
   the hash changes, find out why before accepting.

## Report back

Send the captures from step 6, side by side with the portrait, and say what
you changed in the materials. Report the crown height you measured in
step 2, then say whether steps 7-9 pass. The
`likeness_review_skin.jpg` sheet in this folder is the Blender baseline to
compare against.

## Known gaps (do not try to fix these in the materials)

- **The hair is swept tubes.** Shape, size and colour match the portrait,
  but up close the wet, fine, separated curls read as rope. The dark cap
  also shows at the crown from above and behind the ear in profile. An
  exact match needs a strand or hair-card groom (Blender curves exported to
  an Unreal Groom asset): a new asset, pending the owner's go-ahead.
- **Catchlights, lash line and sweat sheen** are material and lighting
  work, and belong in Unreal.
- **The Godot game is unchanged:** its Kenny keeps his own maps and brown
  eyes. This pass is the Unreal asset only.

---

# Part 2: Kenny's Fight Forever moveset (1 Dec)

The owner: "Research AEW Fight Forever for Kenny's moveset and wrestling style.
Ensure ours matches as closely to that as possible, based on the animations
and moves we already have in the game." The research, the Fight
Forever-to-ours table and the gaps are in
[`gauntlet/refs/kenny_moveset.md`](../../../../gauntlet/refs/kenny_moveset.md).
Godot is changed and tested; this part brings the port into line. Nothing new
was animated, so there are no new clips to import.

## What changed in Godot

- **Signatures** are now Fight Forever's set: V-Trigger 1, the
  Powerbomb/V-Trigger Combo, Snap Dragon Suplex 2 and Snap Dragon Suplex 3.
  The two snap dragons were ordinary grapple and power draws before.
- **The snap dragons hit as signatures:** 16/12/4 (head/torso/legs, total 32,
  the V-Trigger's), up from the library's 10/8/2. The AI reaches for a
  signature only when the weakest one in the draw would put the man down
  (`WrestlerAI._opponent_is_ripe`), so at 20 they held all his signatures
  back.
- **The match story places his V-Triggers** (`MovePlaybook`): V-Trigger 1 in
  the middle of the match, twice; the Powerbomb/V-Trigger Combo in the
  middle, once. The snap dragons were already in the middle, twice and once.
  Without this, the snap dragons crowded his knees out of the signature draw
  until late.
- **The Mexican Destroyer is gone** from his power draw. It is Penta's move in
  Fight Forever, not Kenny's.
- **New:** a V-Trigger into the corner (`running_corner_knee`), chops at a man
  in the corner (`strike_chop`), and a diving crossbody off the top onto a man
  just up (`dive_crossbody`).

## Do this in Unreal

1. **Refresh the move data.** This commit touches `game/resources/moves/`, so
   the **Unreal move sync** workflow publishes `aegis-moves-<commit>` for it.
   Import that bundle with `import_move_sync.py`, as
   [`tools/unreal/MOVE_SYNC.md`](../../MOVE_SYNC.md) describes. Check the
   `snap_dragon_suplex_2` and `snap_dragon_suplex_3` rows in
   `DT_AegisMoves` now read 16/12/4.
2. **Set Kenny's moveset** in `AegisStory::MovesetOf`. The port has five
   tiers, and the row names are the move file stems:

   ```cpp
   FMoveset Kenny;
   Kenny.Strike = { "strike_chop", "strike_jab", "strike_hook", "strike_kick_heavy",
       "strike_cross", "strike_front_kick_body", "strike_turning_back_kick_body",
       "strike_clinch_knee_body", "strike_side_kick_knockdown", "strike_arm_hook_takedown" };
   Kenny.Grapple = { "grapple_vertical_suplex", "power_bodyslam" };
   Kenny.Power = { "power_powerslam", "tiger_driver_98" };
   Kenny.Signature = { "v_trigger_1", "powerbomb_v_trigger_combo",
       "snap_dragon_suplex_2", "snap_dragon_suplex_3" };
   Kenny.Finisher = { "one_winged_angel" };
   // Keep his existing TauntClip and TauntTicks.
   ```

   - If he already has an entry, replace its move lists with these.
     `mexican_destroyer` must not appear anywhere in his set.
   - If he has no entry yet, add one, the same way Ricochet's is described
     in `gauntlet/refs/ricochet_moveset.md`.
   - Rebuild with `build.sh`: there is no Live Coding in the Mac build.
3. **Tiers the port does not have yet.** Record these for when the running,
   rebound, corner, dive and top-rope set-ups are ported; they are Godot's
   values today:
   - **Running:** `running_v_trigger_3` (guaranteed), `running_v_trigger_1`,
     `running_attack_clothesline`, `strike_running_flying_knee`,
     `running_grapple_inverted_drop`, `running_cyclone_kick`,
     `running_spinning_back_elbow`
   - **Rebound:** `v_trigger_1`, `rebound_slam`, `rebound_hurricanrana`
   - **Corner:** `running_corner_knee`. **Corner strike:** `strike_chop`
   - **Dive:** `dive_tope_suicida`, `dive_springboard_moonsault`
   - **Top rope:** `diving_frog_splash`. **Top rope standing:**
     `dive_crossbody`
   - **Do not put V-Trigger 1 in his Finisher tier**, even though Fight
     Forever calls it a special. In Godot, a finisher-tier move counts as
     one everywhere, including off the ropes, where nothing gates it. That
     lets an early Irish whip end in a "finisher" pin. Check whether the
     port has the same hole before considering it.
4. **The match story.** If the port has a `MovePlaybook` equivalent (each
   move's place in the match and a per-match cap), give
   `ff_v_trigger_1` the middle with 2 uses, `ff_powerbomb_v_trigger_combo`
   the middle with 1, `ff_snap_dragon_suplex_2` the middle with 2 and
   `ff_snap_dragon_suplex_3` the middle with 1. Godot's values are in
   `game/core/match/move_playbook.gd`, `OVERRIDES`. If the port has no
   equivalent, note that its AI will draw all four signatures evenly from
   the start.
5. **Play it.** Run a Kenny vs Cody AI match in PIE. Watch for V-Triggers
   and both snap dragons as signatures, the One Winged Angel finish, and no
   Mexican Destroyer. Capture a snap dragon and the powerbomb combo with
   `shot.py`.
6. **Determinism gate.** If the 600-tick baseline match involves Kenny, its
   hash will change: his draws and the snap dragons' damage changed. Re-record
   it, noting this commit as the cause. If it does not involve Kenny and the
   hash still moves, stop and find out why.

## Report back

Say whether the snap dragon rows read 16/12/4 and paste Kenny's final
`FMoveset`. Say whether the port has the match-story placement from step 4.
Godot's measured baseline for comparison is the flow-probe table in
`gauntlet/refs/kenny_moveset.md`, Checks. Then report the PIE match: which signatures landed, how it ended,
and the determinism result.
