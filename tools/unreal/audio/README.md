# Aegis Unreal 5.9 audio batch 1

This package stages the standard-singles sound bank for the Mac. It contains 60 mono or stereo 48 kHz WAVs, a source and cue manifest, an editor importer, and a matched offline listening comparison. The live Unreal editor, native event connections, and packaged Mac build still need validation.

- [Sound direction and full audit](AUDIT.md) and [185-file legacy inventory](audio_inventory.csv).
- [Cue map, initial gains, sources and checksums](singles/bank.json).
- [Control playback](singles_control.ogg) and [candidate playback](singles_candidate.ogg). Both use the same timed contacts and stereo crowd bed. The candidate adds separate upper-bowl ambience, ring Foley, anticipation, and the knee treatment. These are authored demonstrations at equal playback loudness. Capture the existing live Unreal match separately for the production comparison.

## Import on the Mac

1. Open the Unreal project and record its current native commit. Read the repo's [Unreal editor guide](../../../.claude/skills/unreal-editor/SKILL.md), list its toolsets through the configured bridge, and inspect the existing sound event, graph, and submix owners.
2. Run `python3 tools/unreal/audio/import_singles.py` from the shared repo to validate PCM, checksums and cue resolution. In the editor, execute this through the existing `ue.py py` path. Substitute the absolute shared checkout path.

   ```python
   import runpy
   runpy.run_path(
       "/absolute/aegis/tools/unreal/audio/import_singles.py",
       run_name="__main__",
       init_globals={"AEGIS_SINGLES_APPLY": True},
   )
   ```

3. Confirm Unreal imports 60 SoundWaves into `/Game/Aegis/Audio/Staging/Singles/Waves`. The importer creates staging SoundClass, SoundSubmix, and SoundConcurrency assets for the five lanes and applies those to the waves. A rerun refreshes assets at the same staging paths. Confirm both stereo bed waves have full-file looping. Compare the cue names and groups against the importer's JSON report. Reassign or connect the approved staging lanes within the existing native mix when promoting.
4. Playback validation starts in the staging folder with a bell, a canvas landing, and the two crowd beds. If the editor factory or an editor property differs from the available public Python API, inspect the native API and keep the staging paths and reproducible input hashes while adapting the importer. [Epic asset import sample](https://github.com/EpicGames/PythonSamples/blob/main/scripts/ImportExport/Asset_Import_task.py)

## Bind the standard-singles cues

- Use two stereo bed players that live with the match, across camera cuts. Start both once, set the upper bowl 3 dB below its staged file level, and vary their balance with the existing match intensity. Apply the same loop and submix settings to any MetaSound source that wraps a bed. The upper bowl uses a separate publication preview of a CC0 stereo recording. Listen for bleed and repeating voices at live mix level. Replace with the lossless original before final mastering if available.
- Route one fixed seed presentation variant per matched event. Use a last-pick guard for repeated cues within the same family. Play foot plants and grip from authored notifies, with the live surface deciding which step family to use. Map mat and apron steps to their prepared banks. Use the existing native floor and steel takes if present, with silence for missing surface bindings until material-specific takes are approved.
- Attach rope load to the rope entering its loaded state and release to the committed return. The staged rope sounds are provisional composites of cloth flex and pitched deck resonance. Use a recorded tension and recoil take if these read as cloth at ringside.
- Put strike, bump and distinct knee sounds on the authoritative confirmed contact. Share one presentation identity across authored and collision reports for the same landing. Resolve each physical contact separately in a paired move, including the second hit of the Powerbomb/V-Trigger sequence. Misses and cancelled moves produce only the eligible movement Foley. Keep the existing registered crowd and commentary/PA owners, connecting the event variants in the manifest.
- Trigger count slaps and bell from the existing match clock. On a kickout, release anticipation and play the near-fall reaction once. On pinfall, let the final slap, bell and finish response coexist. Clear match-owned bed, anticipation, and pending cue state on restart and teardown. Apply modest speech ducking to crowd, with protected concurrency for officials and the principal contact.

## Verify and release

- Capture fixed-seed Kenny–Cody singles in both slot orders before and after the integration. Record hard cam and one ringside shot. Also exercise authored setups for whip, chop, Snap Dragon, V-Trigger, a near fall, and the finish. Record the tick, cue family, surface, position, and contact identity. Verify one chief impact per confirmed contact, third count and finish bell both audible, continuous beds through a camera cut, and a clean restart. Run the existing native determinism probe.
- Capture the master and the key submixes. Compare at equal loudness on headphones and Mac speakers, then fold to mono. Use −1 dBTP as the initial capture ceiling. Inspect the loudest overlap for clipping, excessive gain reduction and stolen voices. Record timing, active voices, and stream memory on the M1/16 GB target.
- Commit the native integration, build the private Unreal Mac package, and verify its recorded native and shared commit IDs. Then begin Lights Out with retrieval, miss, body hit, floor drop and collapse in the same scene. The full audit has the later prop and show coverage.

## Rebuild the portable bank

Use the Aegis audio library at the source revision in `singles/bank.json` and the four external files below. The manifest pins the exact inputs and identifies the original sources and processing per wave. Compare the regenerated checksums against the committed manifest.

| Local input | Publisher file |
|---|---|
| `steps.wav` | [BigSoundBank BWF 1515](https://bigsoundbank.com/UPLOAD/bwf-en/1515.wav) |
| `canvas.wav` | [BigSoundBank BWF 0576](https://bigsoundbank.com/UPLOAD/bwf-en/0576.wav) |
| `cloth.wav` | [BigSoundBank BWF 1104](https://bigsoundbank.com/UPLOAD/bwf-en/1104.wav) |
| `crowd.mp3` | [Freesound stereo preview 386762](https://cdn.freesound.org/previews/386/386762_5768130-hq.mp3) |

```sh
python3 tools/unreal/audio/build_singles.py \
  --legacy /path/to/source/game/assets/audio \
  --sources /path/to/downloads \
  --output /tmp/aegis-singles-rebuild --audition
python3 tools/unreal/audio/import_singles.py --bank /tmp/aegis-singles-rebuild
```

The builder uses NumPy and FFmpeg. The importer runs its offline validation using Python's standard library. The committed listens are Opus encodes of the optional offline comparison WAVs.
