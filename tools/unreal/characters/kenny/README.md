# Kenny Omega likeness update for Unreal 5.9

Use [kenny_body_unreal.glb](kenny_body_unreal.glb) and [kenny_groom_unreal.glb](kenny_groom_unreal.glb) together. The [Blender comparison](likeness_review.jpg) shows the original R8 asset and this revision under the same cameras and lighting.

The face pass reshapes the lids around the original irises, adds volume at the cheekbone, softens the transition from brow to nose bridge, rounds the nose tip, and fills the chin. Kenny's uploaded diffuse is registered to his fitted face triangles for the eyebrows, lip colour and stubble. The eye aperture uses the established eye and eyelid surfaces. The torso pass builds out the outer delts, softens the lower pec projection and trap-to-neck transition, and makes a small adjustment to the abdomen. The groom pulls the forelock closer to his temple, tucks the crest roots back, and breaks up the locks with finer strand highlights over darker roots.

Use the [original character sheet](https://github.com/denhamd2/aegis/blob/76d5b550843b09487bb2f0a65013664729c79b5e/gauntlet/refs/characters/kenny_omega_sheet.png) and the [confirmed front, quarter and profile views](https://github.com/denhamd2/aegis/blob/76d5b550843b09487bb2f0a65013664729c79b5e/gauntlet/refs/characters/kenny_3view.jpg) for the turnaround. The latest owner portrait in chat guided the more open eyelids, fuller cheek planes, rounded tip and lip shape. The [uploaded face diffuse](https://github.com/denhamd2/aegis/blob/76d5b550843b09487bb2f0a65013664729c79b5e/tools/assets/sources/kenny_face_owner.png), packed torso maps and the [top](https://github.com/denhamd2/aegis/blob/76d5b550843b09487bb2f0a65013664729c79b5e/gauntlet/refs/characters/kenny_hair_top.png) and [back groom views](https://github.com/denhamd2/aegis/blob/76d5b550843b09487bb2f0a65013664729c79b5e/gauntlet/refs/characters/kenny_hair_back.png) support the material and hair decisions.

## Skin pass (1 Dec, afternoon)

The owner judged the 07:48 build too pale against his new studio portrait ([kenny_portrait_2026_12_01.jpg](../../../../gauntlet/refs/characters/kenny_portrait_2026_12_01.jpg)). The [skin comparison](likeness_review_skin.jpg) shows the 07:48 build and this pass next to that portrait, under the same cameras and lighting.

- **Why it read pale.** The albedo was close to the portrait in hue, but Godot never shows it bare: `KennyModel` multiplies it by `KENNY_SKIN_TINT` (0.73/0.65/0.59) at runtime. These GLBs carry no tint, and Unreal reads the textures as colour, so Kenny arrived as the bare, lighter atlas. Under a filmic tonemap that renders pink-white.
- **The grade.** `SKIN_GRADE` (linear 1.20/0.67/0.52) is baked into the torso and arm atlases. `fit_skin` then matches the head to them at the neck as before. Its gain floor drops from 0.75 to 0.45 so the face can follow. The grade was fitted with [review_kenny.py](review_kenny.py): Cycles and AgX under `kenny_character.review`'s three lights, with exposure set so an 18% grey sphere at the face renders as middle grey (-2.47 EV). The rendered face mean went from G/R 0.78, B/R 0.69 to **0.68, 0.60**. The cheeks are 0.64/0.53 against the portrait's 0.65/0.53 lit cheek. Red is held at +20%: matching the portrait's brightness as well would push the albedo past real skin, and part of that brightness is sweat sheen, not colour. Under 4% of torso texels clip, all highlights.
- **Forehead.** `register_portrait` fades out at 1.757 m, so the band up to the hairline (1.799 m) kept the older, paler projection. `even_forehead` carries the mid-face chroma up into it, plus half the level difference.
- **Hairline.** The cap's sawtooth edge sat on bare skin. An 18 mm root fade with fine, irregular strands now runs below the cap's edge, over a dark root bed above it, so the gaps between its tips read as hair.
- **Unchanged.** Geometry, the bind, UVs, weights, eyes, gear and the groom. `kenny_groom_unreal.glb` is byte-identical to 07:48. Triangles are still 111,731.
- **Determinism.** Two rebuilds differ in one TANGENT value of the head primitive, by 1e-4: Blender's threaded tangent pass. The 07:48 file differs from a rebuild in the same accessor, so this predates the pass. Everything else, every texture included, is byte-identical.

## Mac pickup

1. Compare both GLBs with Kenny's live Unreal skeletal mesh and groom. Import into a staging folder through Interchange, then reimport on Kenny's existing compatible Skeleton. The body and groom use the same 67-joint bind as R8. Carry existing material overrides, LODs, animation routes, physics bodies, facial expressions and sockets across the test. The mesh contains the sculpt. Check any existing runtime face sculpt or upper-body bulk before combining the layers.
2. Keep the existing iris texture on `xmaterial_7d08cd4d239faf3`. It is grey, not brown, and renders grey-blue, like the 1 Dec portrait; Godot only warms it slightly (`KENNY_EYE_TONE`). Use the revised albedo for `xmaterial_c3d4d9e78b44a79` and the four graded torso and arm atlases, then compare the neck, chest and hands under a single exposure. Read the skin textures as colour. **Leave the skin material's tint at white.** The grade is in the textures, so Godot's `KENNY_SKIN_TINT` on top would double it. Use the existing native roughness, pore detail and scatter controls for close-ups.
3. Keep the four bound hair parts `CurlCap`, `CurlSlick`, `CurlRinglets` and `CurlUndercoat`. The GLB materials include the fibre atlas and the groom's linear vertex colours. In the native groom materials, multiply the fibre atlas by vertex RGB. The bundle vertices retain root-to-tip alpha for sway. Use opaque shading for these meshes and check alpha arrives as data in the UE vertex buffer.
4. Capture neutral front, both quarters, profile, back and a hard-camera view at the live arena exposure. Check open-eye frames and catchlights, mouth deformation, shoulder and collar silhouettes during the entrance and V-Trigger, and nape and ear clearance during head turns and bumps. Check hair movement and stability at match-camera distance on the target Mac.

## Rebuild

Run [refine_kenny.py](refine_kenny.py) with Blender's Python, NumPy and Pillow. Use the packed [R8 Kenny.blend](https://github.com/denhamd2/aegis/blob/76d5b550843b09487bb2f0a65013664729c79b5e/tools/blender/characters/Kenny.blend) and its sibling scripts from the same commit, with `AEGIS_SOURCE` pointing to that source checkout.

```sh
blender -b --factory-startup --python-exit-code 1 \
  --python tools/unreal/characters/kenny/refine_kenny.py -- \
  --source "$AEGIS_SOURCE/tools/blender/characters/Kenny.blend" \
  --portrait "$AEGIS_SOURCE/tools/assets/sources/kenny_face_owner.png" \
  --out /tmp/kenny-unreal-likeness
```

The command saves an editable `Kenny_Unreal.blend`, both skinned imports and a build audit ([likeness_audit.json](likeness_audit.json)) to the chosen directory. To review a build, or to refit `SKIN_GRADE`, render it with `review_kenny.py -- --blend <out>/Kenny_Unreal.blend --out <dir>`. The `--skin-multiply r,g,b` option previews a grade without baking it. The face probes are written to `review_probes.json`. It uses Kenny's own packed source and owner diffuse. All 67 bind transforms and inverse bind matrices, the body indices, UVs and weight streams, and the original iris were checked against R8. The groom and body total 111,731 triangles. Blender verified the export and the neutral and posed fit. Exact portrait likeness, live Unreal material and animation behaviour, and M1 performance still need native review.
