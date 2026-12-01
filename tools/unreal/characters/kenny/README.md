# Kenny Omega likeness update for Unreal 5.9

Use [kenny_body_unreal.glb](kenny_body_unreal.glb) and [kenny_groom_unreal.glb](kenny_groom_unreal.glb) together. The [Blender comparison](likeness_review.jpg) shows the original R8 asset and this revision under the same cameras and lighting.

The face pass reshapes the lids around the original **dark-brown irises**, adds volume at the cheekbone, softens the transition from brow to nose bridge, rounds the nose tip, and fills the chin. Kenny's uploaded diffuse is registered to his fitted face triangles for the eyebrows, lip colour and stubble. The eye aperture uses the established eye and eyelid surfaces. The torso pass builds out the outer delts, softens the lower pec projection and trap-to-neck transition, and makes a small adjustment to the abdomen. The groom pulls the forelock closer to his temple, tucks the crest roots back, and breaks up the locks with finer strand highlights over darker roots.

Use the [original character sheet](https://github.com/denhamd2/aegis/blob/76d5b550843b09487bb2f0a65013664729c79b5e/gauntlet/refs/characters/kenny_omega_sheet.png) and the [confirmed front, quarter and profile views](https://github.com/denhamd2/aegis/blob/76d5b550843b09487bb2f0a65013664729c79b5e/gauntlet/refs/characters/kenny_3view.jpg) for the turnaround. The latest owner portrait in chat guided the more open eyelids, fuller cheek planes, rounded tip and lip shape. The [uploaded face diffuse](https://github.com/denhamd2/aegis/blob/76d5b550843b09487bb2f0a65013664729c79b5e/tools/assets/sources/kenny_face_owner.png), packed torso maps and the [top](https://github.com/denhamd2/aegis/blob/76d5b550843b09487bb2f0a65013664729c79b5e/gauntlet/refs/characters/kenny_hair_top.png) and [back groom views](https://github.com/denhamd2/aegis/blob/76d5b550843b09487bb2f0a65013664729c79b5e/gauntlet/refs/characters/kenny_hair_back.png) support the material and hair decisions.

## Mac pickup

1. Compare both GLBs with Kenny's live Unreal skeletal mesh and groom. Import into a staging folder through Interchange, then reimport on Kenny's existing compatible Skeleton. The body and groom use the same 67-joint bind as R8. Carry existing material overrides, LODs, animation routes, physics bodies, facial expressions and sockets across the test. The mesh contains the sculpt. Check any existing runtime face sculpt or upper-body bulk before combining the layers.
2. Keep the existing brown iris texture on `xmaterial_7d08cd4d239faf3`. Use the revised albedo for `xmaterial_c3d4d9e78b44a79`, then compare the neck, chest and hands under a single exposure. Read the skin textures as colour. Use the existing native roughness, pore detail and scatter controls for close-ups.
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

The command saves an editable `Kenny_Unreal.blend`, both skinned imports and a build audit to the chosen directory. It uses Kenny's own packed source and owner diffuse. All 67 bind transforms and inverse bind matrices, the body indices, UVs and weight streams, and the original brown iris were checked against R8. The groom and body total 111,731 triangles. Blender verified the export and the neutral and posed fit. Exact portrait likeness, live Unreal material and animation behaviour, and M1 performance still need native review.
