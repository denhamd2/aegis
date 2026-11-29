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

## Validation

The standalone C++ tests cover deep live coverage, both-subject focus, a once-per-shot pull, camera history reset, settings off, victory pose optics, tier separation, cue blending and abrupt reset. Run them from this directory.

```sh
c++ -std=c++17 -Wall -Wextra -Wshadow -Werror -pedantic AegisBroadcastLookTest.cpp -o /tmp/aegis-broadcast-look
/tmp/aegis-broadcast-look
```

The adapter needs a native Unreal compile and scene bindings. Capture both slot orders through introductions, a full walking entrance, Cody's pyro, the bell, the hard-camera master, a committed and a countered finisher, a count, a cell climb, and the win. Check focus and exposure on the first frame after every cut and after skip and restart. Use the existing PIE capture and GPU tools, then repeat in the packaged Apple Silicon build. Check the 16.67 ms frame budget on M1/16 GB with the crowd, fog, depth of field and cell in view.
