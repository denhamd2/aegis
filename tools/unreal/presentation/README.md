# Broadcast optics and lighting for Unreal 5.9

The optics code takes the existing director's selected shot and gives it a lens, a focus distance and optional operator movement. The lighting code blends existing arena fixtures and materials between presentation cues. Neither alters match simulation.

Pass a stable shot ID from the director and an explicit camera-cut flag on discontinuities, skip and restart. Supply distances along the camera's forward axis. For action and count inserts, identify the nearest and farthest subjects that must stay sharp. For a reveal, supply an authored foreground focus distance on the first frame. The 0.35-second pull runs once. Tracking a moving subject continues without restarting it.

| When | Coverage and optics |
|---|---|
| Arena open and transition wide | Establish the arena and preserve depth. Hold the same wide through entrance handovers or an entire pyro volley where appropriate. |
| Entrance walk | Let the existing route drive a long front or side track with a slightly below-waist lens. Use the tracking profile for a steady walk and the handheld profile at an authored barricade or stair beat. |
| Entrance reveal and pose | Use a foreground pull only where an authored foreground element motivates it. Hold a stable close shot for the signature pose and let the crowd fall softly out of focus. |
| Introductions and faceoff | Keep both faces and the ropes readable where required. Settle back to the hard camera by the bell. |
| Live play and traversal | Keep depth of field and operator drift off. Use the hard-camera framing and visibility rules for the master, cell and ringside coverage. |
| Action or referee insert | Frame both wrestlers and the contact or count. Start with the subject in focus. Verify the aperture holds the necessary action depth at the selected lens and distance. |
| Victory | Follow the winner after the decision, hold the pose or belt handoff, then return to a wide. |

## Native bindings and lighting

Use the existing CinematicCamera module linkage, adding it to the Mac project's module dependencies if needed. Apply `ApplyLens` before the existing CineCamera evaluates its view. Apply `ApplyView` to the fresh view and `ApplyPostProcess` after evaluation. Connect player settings and the M1 depth-of-field quality flag to the inputs. For a plain gameplay camera, use the hard-camera profile with the director's standard sharp view. Preserve the existing impact shake control.

Bind the light scales to audited fixtures. Bind each crowd tier once through its shared material instance, using the arena's own authored parameter. Keep those bindings independent of the ring key. Use the local Cody portal volume for the portal fog channel and hand the existing emitter its cue explicitly. Blend venue cues by presentation time. Reset to Match at the bell or on an entrance skip. Use the cell lighting modes during lowering and roof action, then restore Match.

Calibrate manual exposure in the actual Unreal arena first. Check a cool neutral ring key, contact shadows, bright canvas texture, warm readable front rows, and a dark upper bowl. In entrance views, compare faces and white gear at the portal through the lighting change. Preserve separate highlights on fixtures and cloth. Start with conventional shadow maps, mesh LODs and a small dynamic-light budget for the base M1 profile. Compare the supplied AEW crowd references and the [2K26 lighting measurements](../../../gauntlet/refs/lighting_2k26.md). The profile values are starting multipliers for calibrated baselines.

## Show beams

Drive the moving heads from the same arena cue and clock as the lighting and music. Pass seconds from the downbeat and the measured beat length to each `BeamBinding` after evaluating the current camera. Keep that clock running across cuts and use the current cue time on a seek. Use the existing motion setting if the project exposes one. Fixture phase offsets produce mirrored fans without kicks or strobes.

| Cue | Fixtures and placement |
|---|---|
| `ShowOpen`, `CodyReveal`, `Entrance` | Place paired uplights behind and outside the portal, fanning out above the wall. Aim the over-wall downlights onto the reveal and ramp lip. Aim the overhead movers into the high bowl. The opening has the widest sweep and the reveal keeps more light on the stage mark. |
| `StagePyro` | Blend toward this cue shortly before the existing music or pose marker so the movers settle as the rockets fire. The cue has no independent pyro trigger. Keep visible shafts lower than the flame and leave the calibrated exposure steady. |
| `RampWalk` | Aim the soft follow light at the wrestler's smoothed chest mark. Dim the stage fixtures as the wrestler moves away. Set the follow light's shaft strength to zero or a faint level. |
| `EntrancePose`, `Victory` | Park the movers and use a top or rear three-quarter key aimed at the authored apron, ring or victory mark. Keep the extra beam off for introductions and faceoff. |
| `CellLower`, `CellRoof` | Cue a short neutral downlight behind the cage as it lowers. During roof action, keep the wrestler and the steel under the existing roof key and use a faint static background shaft beyond the cell. Restore `Match` when the roof is clear. |
| `Match` | Clear the additional beams on the bell, entrance skip and restart. Existing ring, tier and stage base levels keep the ordinary ringside and hard-camera look. |

The active view sees shafts across the background, with no sweep through the central action or into the hard camera. `BeamShaftVisibility` fades the shaft between 14° and 7° of the lens sightline. Keep the full pan and tilt envelope of the actual light clear of that sightline in the arena layout. The fade controls the rendered shaft and the authored position controls spill. The sampled 2K26 cell and entrance material supports these placements. The cue timings and gains in this patch are Aegis starting values. [Crown Jewel entrance fixtures](https://support.wwe2k.com/hc/en-us/community/posts/50825331335955-Lights-Don-t-Animate-or-Change-Color-in-Crown-Jewel-Arena) · [2K26 cell gameplay still](https://beebom.com/wwe-2k26-review/#a-strong-showing-between-the-ropes)

Bind the shaft, head mesh and optional light to a movable +X-facing pivot, with each binding's `RestAim` set to the authored relative rotation. Beam fixtures take their values from `BeamBinding`. Keep the base ring and stage fixtures on their existing bindings. Rebuild bindings if the arena or material instances are recreated. A missing follow target switches the follow spot off.

The [shaft mesh](Aegis_BeamShaft.obj) is an open 32-triangle frustum with a lens pivot. Import at centimetre scale with the tip pointing along the fixture's +X local axis. Disable collision and shadow casting. Stretch along X for the throw and adjust Y/Z together for the beam width. Use a two-sided, unlit additive material with depth testing. Wire `BeamIntensity` × beam colour × the absolute normal-to-view dot raised to 2.5 × the length mask into emissive, then multiply by a `DepthFade` mask so the shaft softens against the stage and truss. The length mask ramps up over the first 4% and falls off as `(1 - t)^1.6`, with `t` running from the lens to the tip. Check the imported UV orientation, or use the local axial position for `t`. Use a material instance per shaft. Start with four stage shafts and a few overhead accents, with physical lights only where the scene needs their spill. Keep decorative shafts shadowless and disable volumetric scattering on paired lights while the shafts are in use to avoid a second cone.

## Validation

The standalone C++ tests cover deep live coverage, both-subject focus, a once-per-shot pull, camera history reset, settings off, victory pose optics, tier separation, cue blending and abrupt reset. Beam checks cover phase from music time, offset and sweep limits, motion off, settling through pyro, the roof cue and hard-camera shaft fade. Run them from this directory.

```sh
c++ -std=c++17 -Wall -Wextra -Wshadow -Werror -pedantic AegisBroadcastLookTest.cpp -o /tmp/aegis-broadcast-look
/tmp/aegis-broadcast-look
```

The adapter needs a native Unreal compile and scene bindings. Capture both slot orders through introductions, a full walking entrance, Cody's pyro, the bell, the hard-camera master, a committed and a countered finisher, a count, a cell climb, and the win. Check focus and exposure on the first frame after every cut and after skip and restart. Use the existing PIE capture and GPU tools, then repeat in the packaged Apple Silicon build. Check the 16.67 ms frame budget on M1/16 GB with the crowd, fog, depth of field and cell in view.
