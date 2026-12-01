# Kenny Omega likeness update for Unreal 5.9

Use [kenny_body_unreal.glb](kenny_body_unreal.glb) and [kenny_groom_unreal.glb](kenny_groom_unreal.glb) together. The [Blender comparison](likeness_review.jpg) shows the original R8 asset and this revision under the same cameras and lighting.

The face pass reshapes the lids around the irises (dark brown at 07:48; blue-grey since the afternoon pass, below), adds volume at the cheekbone, softens the transition from brow to nose bridge, rounds the nose tip, and fills the chin. Kenny's uploaded diffuse is registered to his fitted face triangles for the eyebrows, lip colour and stubble. The eye aperture uses the established eye and eyelid surfaces. The torso pass builds out the outer delts, softens the lower pec projection and trap-to-neck transition, and makes a small adjustment to the abdomen. The groom pulls the forelock closer to his temple, tucks the crest roots back, and breaks up the locks with finer strand highlights over darker roots.

Use the [original character sheet](https://github.com/denhamd2/aegis/blob/76d5b550843b09487bb2f0a65013664729c79b5e/gauntlet/refs/characters/kenny_omega_sheet.png) and the [confirmed front, quarter and profile views](https://github.com/denhamd2/aegis/blob/76d5b550843b09487bb2f0a65013664729c79b5e/gauntlet/refs/characters/kenny_3view.jpg) for the turnaround. The latest owner portrait in chat guided the more open eyelids, fuller cheek planes, rounded tip and lip shape. The [uploaded face diffuse](https://github.com/denhamd2/aegis/blob/76d5b550843b09487bb2f0a65013664729c79b5e/tools/assets/sources/kenny_face_owner.png), packed torso maps and the [top](https://github.com/denhamd2/aegis/blob/76d5b550843b09487bb2f0a65013664729c79b5e/gauntlet/refs/characters/kenny_hair_top.png) and [back groom views](https://github.com/denhamd2/aegis/blob/76d5b550843b09487bb2f0a65013664729c79b5e/gauntlet/refs/characters/kenny_hair_back.png) support the material and hair decisions.

## Skin, beard, eyes, proportions and hair pass (1 Dec, afternoon)

The owner judged the 07:48 build too pale against his new studio portrait ([kenny_portrait_2026_12_01.jpg](../../../../gauntlet/refs/characters/kenny_portrait_2026_12_01.jpg)). The [skin comparison](likeness_review_skin.jpg) shows the 07:48 build and this pass next to that portrait, under the same cameras and lighting.

- **Why it read pale.** The albedo was close to the portrait in hue, but Godot never shows it bare: `KennyModel` multiplies it by `KENNY_SKIN_TINT` (0.73/0.65/0.59) at runtime. These GLBs carry no tint, and Unreal reads the textures as colour, so Kenny arrived as the bare, lighter atlas. Under a filmic tonemap that renders pink-white.
- **The grade.** `SKIN_GRADE` (linear 1.20/0.67/0.52) is baked into the torso and arm atlases. `fit_skin` then matches the head to them at the neck as before. Its gain floor drops from 0.75 to 0.45 so the face can follow. The grade was fitted with [review_kenny.py](review_kenny.py): Cycles and AgX under `kenny_character.review`'s three lights, with exposure set so an 18% grey sphere at the face renders as middle grey (-2.47 EV). The rendered face mean went from G/R 0.78, B/R 0.69 to **0.68, 0.60**. The cheeks are 0.64/0.53 against the portrait's 0.65/0.53 lit cheek. Red is held at +20%: matching the portrait's brightness as well would push the albedo past real skin, and part of that brightness is sweat sheen, not colour. Under 4% of torso texels clip, all highlights.
- **Forehead.** `register_portrait` fades out at 1.757 m, so the band up to the hairline (1.799 m) kept the older, paler projection. `even_forehead` carries the mid-face chroma up into it, plus half the level difference.
- **Hairline.** The cap's sawtooth edge sat on bare skin. An 18 mm root fade with fine, irregular strands now runs below the cap's edge, over a dark root bed above it, so the gaps between its tips read as hair.
- **Beard.** The stubble rendered ash-grey. It had a pale patch under the lower lip and cool dark sides. Its light hairs measured B/R 0.65 against the portrait's 0.53, and the chin was nearly as light as the cheek (0.76 of its level against the portrait's 0.62). The albedo was already red-brown underneath: the grey came from the skin's sheen and the tonemap over a light beard. `warm_beard` maps each beard texel's brightness against its surroundings, which is the hair pattern, onto the portrait's palette (`BEARD_PALETTE_SRGB`: dark brown, ginger, gold), three-quarters of the way (`BEARD_STRENGTH`), with feathered edges. `BEARD_FIT` is the compensation for sheen and tonemap, fitted with `review_kenny.py`. The rendered beard is now G/R 0.595, B/R 0.498 against the portrait's 0.60/0.50, and its light hairs 0.63/0.55 against 0.64/0.54. The remaining ash in close-up is Blender's uniform skin specular over the stubble. In Unreal that comes from the native skin material, so check the beard there with its roughness.
- **Eyes, brows and nose.** These are measured, not eyeballed. [face_metrics.py](face_metrics.py) (MediaPipe Face Mesh) finds the portrait's pose by matching renders over a yaw and pitch grid: 2° yaw, 15° from above. `review_kenny.py --orbit=2:15` renders that view. Ratios are over the iris-centre distance (IPD), for the subject's right and left; the raw numbers are in [face_metrics_2026_12_01.json](face_metrics_2026_12_01.json).

  | | Portrait | 07:48 | Now |
  | --- | --- | --- | --- |
  | Brow above upper lid (IPD) | 0.163 / 0.133 | 0.209 / 0.183 | 0.164 / 0.143 |
  | Lower lid under iris centre (iris radii) | 0.97 / 0.95 | 0.83 / 0.75 | 0.87 / 0.84 |
  | Eye aperture / width | 0.354 / 0.340 | 0.323 / 0.302 | 0.339 / 0.325 |
  | Outer-corner tilt (deg) | -8.3 / -7.3 | -5.7 / -6.4 | -7.1 / -5.8 |
  | Alar width (IPD) | 0.581 | 0.606 | 0.594 |
  | Nose length, bridge, inner canthi | 0.823, 0.178, 0.523 | within 0.013 | within 0.015 |

  - **Geometry.** `LIDS_PORTRAIT` lowers each lower lid 1.9 mm at its centre and drops the outer corner 0.6 mm. `glide_on_eyes` holds every moved lid vertex's distance from a sphere fitted to its eyeball (r 14.3 mm), so the lid slides over the eye rather than lifting off it, and it asserts that no vertex ends up inside the eyeball. A new `SCULPT` row draws each nostril wing in by 1.6 mm. The lower lid moves less on the frame than in the mesh: its visible edge is the wet rim, which stays on the eye.
  - **Texture** (`portrait_eyes`). The brows and the skin either side of them are re-sampled 4 mm lower, with the lid crease compressed and the forehead stretched. They are warmed to the portrait's sandy colour (`BROW_GRADE`). A soft crease shadow now sits about 4 mm over the lashes (`CREASE_GRADE`); his hooded look came from it. A brown crescent runs from the lower lid's bulge into the trough (`UNDER_EYE_GRADE`), where ours was a red rim. Measured under the left eye, it is G/R 0.64 at 0.76 of the cheek, against the portrait's 0.64 at 0.72. The right eye stays redder (0.56): there the review rig's key light leaves the trough in shadow, and the tonemap keeps shadows saturated.
  - **Irises: blue-grey,** at the owner's call ("Yep" to matching the portrait). The portrait's backdrop is a neutral grey shot at B/R 0.91. Corrected by it, his inner iris is near neutral with a cool cast and darkens to a grey limbal ring. `blue_grey_irises` recolours the iris band of the shared eye map: each texel takes `IRIS_CHROMA` at `IRIS_LEVEL` times its old luminance, so the fibres, crypts and pupil stay, and `LIMBAL_DARKEN` darkens the rim. The iris median goes from sRGB (73, 45, 28) to (58, 60, 63). The sclera, veins and pupil are untouched. The build stops if the map's centre is no longer the brown iris it expects.
  - **Not matched, and why.** The portrait's wet catchlights, dark lash line and sweat sheen come from material and lighting, which are Unreal's native skin and eye materials. And a 3D head cannot match one photo exactly: it holds one expression, he narrows his eyes slightly for the camera, and one view cannot fix depth.
- **Proportions.** Measured against the three-view front (eye level) and the portrait at its pose: our cheekbones and temples were 3-5% too wide, and the mouth 6-13% too wide. Now:
  - A `SCULPT` row narrows the sides of the face. On the mesh, the half-width at the eyes goes from 74.7 to 72.0 mm (-3.6%), and at the temples from 72.1 to 70.1 mm.
  - `MOUTH_NARROW` brings each mouth corner in 1.7 mm, with the mouth interior, so the closed lips still cover it. The eyes are asserted unchanged.
  - Chin and jaw length are not changed: the two references disagree on their direction, because those measures are sensitive to head pitch.
  - Head size: nothing in these head-and-shoulders photos sets a scale.
  - **Height: billed 6'0" (1.829 m),** the owner's choice on 1 Dec. AEW, Cagematch and IMDb all list 6'0". Fan estimates of about 5'10" are unverified, and Roman and Cody also use billed heights. The GLB stands 1.837 m (boot sole to crown, without the hair). Godot scales it at runtime to 1.829 (`Roster.stature_scale()`, 0.99565). Unreal must apply the same uniform scale to the visual skeletal mesh component, not bake it into the asset; see [MAC_HANDOFF.md](MAC_HANDOFF.md), step 2.
  - MediaPipe's face model regresses toward an average face and barely registers millimetre changes, so widths are checked on the mesh.
- **Hair: the portrait is the reference** (the owner), with the three-view and back photos for the back. `portrait_groom` re-routes the existing 101 guides without changing their step or side counts, so the triangles are unchanged:
  - Ten front guides become a fringe of curls over the forehead.
  - The rest of the front sweeps over to his left, held 9-12 mm off the scalp (`groom.on_scalp`). The first route arced above the skull and stood up as a horn; the owner circled it.
  - The forelock becomes his heavy right lock to the brow's tail.
  - His right temple falls over the ear to the jaw; his left ear stays clear.
  - The crown and temples lift 10 mm off the skull for volume, and the side falls widen up to 14%.
  - `curled_sampler` wraps the groom's sampler so every lock winds into a loose curl (`CURL`, by region). `LOCK_RADIUS` thickens the locks so they close into a mass.
  - Colour is the portrait's: dark roots (`HAIR_ROOT`) into platinum-gold, golden or dark-blond lengths (`HAIR_TIPS`, by guide tone), a darker underlayer, and the cap a shadowed dark blond (`CAP_SRGB`).
  - The re-routed locks take the build's positional head/neck/spine weights, the rule R8's were made by. Copying R8's weights by index would no longer fit their positions.
  - **Sized to the portrait** (the owner: "ensure the hair isn't too big"). [hair_size.py](hair_size.py) reads the head-and-hair outline against the backdrop in the portrait and in a render at its pose, levelled on the eye line in IPD units ([hair_size_2026_12_01.txt](hair_size_2026_12_01.txt)).
    - The first groom stood 2.55 IPD above the eyes against his 2.30, and ran 0.35-0.6 IPD too wide from brow to eye.
    - Now it is 2.33 tall and within about 0.1 IPD of his width from forehead to jaw.
    - The crown and front locks are held 5-7 mm off the scalp, the side masses are drawn in at the brow and filled out below the eyes, and the crown locks are thinner.
    - The fringe and the right lock are held 5-8 mm off the forehead, where they had stood out like a visor in three-quarter view (circled by the owner).
    - The cap is lighter over the crown (`CAP_CROWN_SRGB`), where it read as a skullcap.
  - **Still short of the portrait:** the locks are thick swept tubes, so the wet, fine, separated curls read as rope up close. A gap at the crown shows the cap when seen from above, and the dark cap still shows behind the ear in profile. An exact match needs a strand or hair-card groom (Blender curves exported to an Unreal Groom asset), which is a new asset rather than a refinement of this one.
- **Unchanged.** The bind, UVs, body weights, eye geometry, gear and triangles (111,731).
- **Determinism.** Two rebuilds differ in one TANGENT value of the head primitive, by 1e-4: Blender's threaded tangent pass. The 07:48 file differs from a rebuild in the same accessor, so this predates the pass. Everything else, every texture included, is byte-identical.

## Mac pickup

The full, current Mac steps are in [MAC_HANDOFF.md](MAC_HANDOFF.md); this list is the original 07:48 version, kept for reference.

1. Compare both GLBs with Kenny's live Unreal skeletal mesh and groom. Import into a staging folder through Interchange, then reimport on Kenny's existing compatible Skeleton. The body and groom use the same 67-joint bind as R8. Carry existing material overrides, LODs, animation routes, physics bodies, facial expressions and sockets across the test. The mesh contains the sculpt. Check any existing runtime face sculpt or upper-body bulk before combining the layers.
2. Use the GLB's new eye map (`Kenny_Eye_BlueGrey`) on `xmaterial_7d08cd4d239faf3`, in place of the old brown iris texture. Use the revised albedo for `xmaterial_c3d4d9e78b44a79` and the four graded torso and arm atlases, then compare the neck, chest and hands under a single exposure. Read the skin textures as colour. **Leave the skin material's tint at white.** The grade is in the textures, so Godot's `KENNY_SKIN_TINT` on top would double it. Use the existing native roughness, pore detail and scatter controls for close-ups.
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

The command saves an editable `Kenny_Unreal.blend`, both skinned imports and a build audit ([likeness_audit.json](likeness_audit.json)) to the chosen directory. To review a build, or to refit `SKIN_GRADE`, render it with `review_kenny.py -- --blend <out>/Kenny_Unreal.blend --out <dir>`. The `--skin-multiply r,g,b` option previews a grade without baking it. The face probes are written to `review_probes.json`. `--orbit=yaw:pitch,...` adds head views at any angle. `face_metrics.py <photo> <render>` compares proportions; it needs `mediapipe==0.10.14` in its own environment, because MediaPipe pulls numpy 2, which Blender 4.3's bpy cannot load. It uses Kenny's own packed source and owner diffuse. All 67 bind transforms and inverse bind matrices, the body indices, UVs and weight streams, and the original eye map were checked against R8 (the iris has since been recoloured blue-grey). The groom and body total 111,731 triangles. Blender verified the export and the neutral and posed fit. Exact portrait likeness, live Unreal material and animation behaviour, and M1 performance still need native review.
