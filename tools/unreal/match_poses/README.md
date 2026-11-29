# Aegis match poses for Unreal 5.9

The shared source for `Idle_Ready` used `GUARD`, with fists held near the chin. This pack replaces that animation at its existing name and adds Roman’s upright measure, Cody’s lead-hand stance and Kenny’s wider crouch. The four idles are planted 150-tick loops. Use the roster-specific idle in neutral gameplay and fall back to `Idle_Ready` for other wrestlers. Let the existing block, parry and strike logic raise the arms during the appropriate beats. Verify any procedural guard overlay also drops out in neutral and after both action recovery and interruptions.

The two guillotine clips use the existing names `Guillotine_Attacker` and `Guillotine_Defender`. They animate a standing catch, a supported two-body lowering through the hold, and a release that lets the defender drop and roll onto their back. The pack retains a 124-tick animation length. Use the pair placement and grip timing in the supplied JSON when integrating and blending this version. Audit existing trajectory and grip assist for this move because a legacy pull or different placement can break the authored alignment.

## Validate in Unreal

- Check both wrestler slots and each defender in the playable roster. Inspect Roman's retargeted forearm, wrist clasp, and defender head alignment in a side view, then review at normal speed on the hard camera.
- Verify hit and reversal windows in the native move definition, release during interruption, and the transition into Down.
- Capture no-input neutral after the bell and after walking, blocking, striking, grappling and getting up. Test the roster fallback too.
- Keep the shared Unreal source GLB's existing index order. Replace the two grip clips and `Idle_Ready` in their existing slots. Append the three wrestler-specific idles.

## Reproduce

```sh
blender -b --python-exit-code 1 --python author_match_poses.py -- \
  --authoring-dir "$AEGIS_AUTHORING_DIR" --output match_poses_60fps.glb
```

The offline review used Blender 4.3.2. All four idle loops returned to their starting ankle positions and had less than 0.02 mm of measured ankle drift on the source rig. The mannequin guillotine check measured forearm alignment over ticks 22–62. The rendered pair used the source mannequin for Roman and Cody's project mesh for the defender. The native Roman rig and final animation blends still need review in Unreal.

## References

The repository's Fight Forever compilation index lacks Roman's exact move. The 2K26 roster lists it as a standing-front move. WWE documents Roman's performance against Daniel Bryan. These references guide the presentation of the original Aegis motion.

- [WWE 2K26 Roman Reigns moveset](https://www.thesmackdownhotel.com/roster/wwe2k26/roman-reigns)
- [WWE 2K26 video showcase](https://www.youtube.com/watch?v=h-RGb7EBrPE)
- [WWE SmackDown results](https://www.wwe.com/shows/smackdown/2021-04-30)
