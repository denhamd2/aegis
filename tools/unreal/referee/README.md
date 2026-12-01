# Aubrey Edwards for Unreal 5.9

Import [aubrey_edwards_unreal_60fps.glb](aubrey_edwards_unreal_60fps.glb). The file contains Aubrey's fitted skeletal mesh, embedded textures, and 14 takes on her own rig. The [Blender comparison](aubrey_fit_review.jpg) shows the original mesh above the revision at matching settings. The last column uses `Ref_Stand` at tick 36 for both.

The fit uses the owner's [Aubrey reference sheet](https://github.com/denhamd2/aegis/blob/76d5b550843b09487bb2f0a65013664729c79b5e/gauntlet/refs/characters/aubrey_edwards_sheet.png) for the front, profile and full-body views. The revision tapers the jaw, shortens and softens the chin, refines the brow line and cheek planes, softens the nose tip and reduces lip projection. It also brings in the shirt across the chest and shoulders, adjusts the waist, and straightens the hip and thigh silhouette. The belt, patch, pocket and collar follow the uniform fit. The original source textures and skinning are carried through.

## Mac integration

1. In the live project, inspect the referee actor, AnimBP, match event bindings and content folder. Import the GLB with Interchange as a skeletal mesh with animations at 60 fps. Use a dedicated Aubrey Skeleton for a new import. If she already has a native skeleton, compare the reference pose, hierarchy and previous source take order before reimporting. Check all 15 skinned pieces and the five `ponytail_*` joints under the 70-joint rig. The mesh was authored at 174.4 cm to the crown. Apply the source scale `170 / 174.4` once if the native presentation uses her 170 cm height.
2. Keep the existing referee actor and authoritative match events. Bind locomotion and presentation to the takes below. Keep locomotion actor-driven and use 123 cm/s walk, 360 cm/s jog and 83 cm/s shuffle as initial playback calibration. Confirm planted shoes and clean stand, watch and directional blends in the live ring. Check that the referee stays clear of the wrestler pair and keeps the hard-camera side open.
3. Use the existing cover placement and ground-contact controls to pose her against the live canvas and pin location. In the standalone import, the right wrist is 20.1 cm above the model origin's ground plane at `Ref_Slap` tick 24. Fit a bounded chest lean and arm contact solve to put the right palm on the actual canvas, support the left hand and preserve the knee plants. Ramp in the corrections as she drops and as she comes into contact, then blend out through follow-through or a cancellation. A wrist IK target alone may be outside the arm's reach.
4. Start `Ref_Slap` at cover ticks 68, 143 and 203 for contacts at 92, 167 and 227. If she reaches her spot during windup, start at elapsed windup time. On cancellation, transition to `Ref_Count_Up` and clear contact targets. Keep the third slap's contact and follow-through on pinfall. Feed audio and HUD from the existing match clock. Compare the pin, kickout, near-fall and rope-break boundaries in both slot orders using the [match cases](../MATCH_PARITY_CASES.md#deterministic-referee-and-rope-run-cases).
5. If the native winner sequence raises a hand, bind Aubrey's right hand to the winner's left wrist at tick 20 of `Ref_Raise_Hand` and tune their spacing per wrestler. For an existing prop handover, use Aubrey's right-hand socket and verify both sides of each transfer. Her existing fire response uses the shared `Weapon_Pickup` and aim motion, with the extinguisher attached at 0.5 seconds and foam enabled only during the spray. Wire those separate prop and gameplay assets if the native match uses that sequence.
6. Confirm the masked materials survived import. The hair cutoff is 0.35 with two-sided rendering and 0.70 roughness. Brows use 0.12 and lashes use 0.30. Preserve their vertex or texture alpha in the native materials. Calibrate hair anisotropy and specular, skin detail and scatter, and cloth sheen under the native arena exposure. Add a bounded ponytail simulation with head, neck and upper-back collision after pose evaluation. Compare face and body in a close shot and from hard cam. Check the collar during crouch and arm raise and the ponytail during jogging and turns.

| Takes | Ticks at 60 Hz | Binding |
|---|---:|---|
| `Ref_Stand`, `Ref_Watch` | 180 each | Idle and watch loops |
| `Ref_Walk`, `Ref_Jog` | 56, 40 | Forward locomotion loops |
| `Ref_Shuffle_L`, `Ref_Shuffle_R` | 48 each | Directional sidestep loops |
| `Ref_Count_Down`, `Ref_Slap`, `Ref_Count_Up` | 28, 40, 32 | Enter count, individual slap, rise |
| `Ref_Call_Bell`, `Ref_Raise_Hand` | 72, 120 | Bell signal and winner presentation |
| `Ref_Reach`, `Ref_Hand_Over`, `Ref_Place` | 112, 116, 120 | Optional prop transfer at ticks 48, 56, 60 respectively |

Unreal import, AnimBP wiring, gameplay contacts and native Mac packaging remain to be verified in the live project. Bring a hard-camera clip, a face close-up and the source and native commit IDs to the integration review.

## Rebuild and validation

Use the [Godot source revision](https://github.com/denhamd2/aegis/tree/76d5b550843b09487bb2f0a65013664729c79b5e/game/assets) as the input. Run from the Unreal staging worktree, with `AEGIS_SOURCE` pointing to the Godot source worktree.

```sh
blender -b --python-exit-code 1 --python tools/unreal/referee/build_aubrey_port.py -- \
  --model "$AEGIS_SOURCE/game/assets/characters/aubrey_aaa.glb" \
  --clips "$AEGIS_SOURCE/game/assets/animations/wrestling_clips.glb"
```

The builder updates the fitted surfaces and their normals in the source GLB. The rebuild confirmed that topology, UVs, textures, bind transforms and weights were preserved, and that the output is byte-identical across repeats. Each take keeps the 65 common joints' exact rotation keys and the pelvis translation rebased onto Aubrey's rest height and depth. All 924 channels were checked against the source. Blender 4.3.2 loaded the full pack and rendered the front, three-quarter, profile, stand, watch, slap, jog and hand raise samples.

| Input or output | SHA-256 |
|---|---|
| Source `aubrey_aaa.glb` | `c78ede1b69b1a52adf8d3fb359f0db9c9c39fe41289b29e80559e4437a03a8f3` |
| Source `wrestling_clips.glb` | `6c821c61dfa9d01e3ff1e67202b951a5ef2eb30f03435da230b4979b1e22899d` |
| Output GLB | `c4e3c6de767eb8a431c0e809de0f182c30ca5be2351b8fb4a138eabae37bf394` |
