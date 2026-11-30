# Aegis entrance assets for Unreal Engine 5.9

This bundle contains Blender source patches, a 60 fps animation library, Cody's coat, and proposed entrance cue data. Integration, Play in Editor, packaging and deployment require the native Unreal project.

## Reimport the animations

Identify the actual source GLB used by the Unreal Interchange Scene Import asset first. The command below initializes a separate output from that file and retains its animation indices. Set `AEGIS_IMPORTED_RIG` to the exact last imported GLB and `AEGIS_VALIDATED_RIG` to a separate output path.

```sh
python3 ../merge_clips_glb.py \
  --base "$AEGIS_IMPORTED_RIG" --order-from "$AEGIS_IMPORTED_RIG" \
  --clips entrance_animations_60fps.glb --out "$AEGIS_VALIDATED_RIG"
```

The merge test reconstructed a source library from the available checkout and preserved all 365 existing slots. It compared each updated animation's key data and bone names and verified that ten clips were replaced and two appended. The Mac source library determines which clips are replacements there. The coat GLB has the rebuilt skirt and the lapel strips now carry their jacket-edge skin weights. Waist and shoulder-plate gaps are still visible in some offline poses. [Cody pose and coat review](../match_poses/CODY_POSE_REVIEW.md)

Check the retargeted poses on the live Cody and Roman meshes. The apron transform comes from the Unreal ring geometry. Use the existing Unreal director to map the supplied cue data to audio, Niagara and camera events. Verify the audible WHOA and the arms-open frame in a recording. The cue coordinates are starting positions relative to the modeled setup and need mapping to the live arena.

## Asset provenance

The animation and coat patches use the shared Blender authoring tree as source. The package contains no audio or prerecorded reference footage. All previews are offline project-asset checks. Native playback and deployment are pending.
