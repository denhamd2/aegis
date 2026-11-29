# Roman and Cody match mannerisms for Unreal 5.9

These ten original clips attach to the existing match pose state and winner
sequence. They use the roster's neutral bases with planted feet.
A short posture change has a different job from a crowd taunt.

| Wrestler | Gesture | Match cue |
|---|---|---|
| Roman | Checks and cinches the right glove | Short neutral reset while safely separated. |
| Roman | Leans toward the opponent and beckons with the palm | After a controlled knockdown in the heat, inside the existing taunt budget. |
| Roman | Turns his head to the referee and opens a hand | After a confirmed kickout and a completed cover exit. |
| Roman | Briefly sets the right fist | Before a safe Superman Punch setup when the loaded montage lacks that gesture. |
| Cody | Exhales, dips and nods | Short neutral reset while safely separated. |
| Cody | Lifts one hand to rally the crowd | After an earned comeback opening, inside the existing taunt budget. |
| Cody | Sinks, breathes and refocuses | After a confirmed kickout and a completed cover exit. |
| Cody | Lifts his chin briefly after a Bionic Elbow | After the actual elbow lands and the attacker has safely recovered. |
| Roman | Raises his right fist and surveys the crowd | Winner pose after a confirmed finish. |
| Cody | Recovers his breath, raises a fist and looks across the bowl | Winner pose after a confirmed finish. |

Roman's opponent-directed pauses and fist cock draw on his mid-match
trash-talk reel and the WrestleMania XL Saturday match coverage. Cody's
brief upward glance follows the Bionic Elbow tribute to Dusty documented
by WWE. His rally and winner poses take the direction of his crowd-facing
acknowledgements. The glove reset, count reactions and breath-nod are
short Aegis interpretations of those personas.
[WWE Roman trash-talk reel](https://www.wwe.com/videos/roman-reigns-has-the-best-trash-talk)
· [WrestleMania XL Saturday ringside report](https://www.pwtorch.com/site/2024/04/06/leclairs-wwe-wrestlemania-xl-night-1-report-alt-perspective-detailed-coverage-of-rock-reigns-vs-rhodes-rollins-ripley-vs-lynch-gunther-vs-zayn-more/)
· [WWE on Cody's Bionic Elbow tribute](https://www.wwe.com/shows/wrestlemania/saturday)
· [WWE on Cody's crowd rally](https://www.wwe.com/shows/wwe-crown-jewel/2024)
· [WWE WrestleMania victory footage](https://www.wwe.com/videos/cody-rhodes-conquers-the-bloodline-to-win-the-wwe-universal-title-wrestlemania-xl-sunday-highlights)

## Connect to match flow and victory

Keep one `Mannerisms` instance per wrestler for the match. Pass the existing
phase, an increasing presentation event ID and the safe grounded window at
60 Hz. Ask for a pose after the AI has considered an earned cover, finisher,
legal attack or required defence. Record it only once the native pose state
accepts the clip. The selection has a global 3.5-second spacing rule and
a 12-second repeat limit for an individual gesture. A cue can be skipped when
the opponent can engage or the current action window is too short.

Use normal pose cancellation on player action, hit, grapple, fall and state
exit. Award the usual taunt meter only for the permitted crowd-rally or beckon
cue. Keep the neutral and near-fall mannerisms on the master camera. The
victory lookup runs on confirmed match resolution and feeds the existing
victory director, with its existing follow and pose optics and light cues.
Keep the loser Down throughout the celebration. Roman's entrance finger raise,
his running Spear setup and Cody's entrance WHOA retain their event tracks.

## Roster reachability

The read-only audit runs the Unreal import table serializers against the
verified retained bundle from `e50966c` plus the updated clip exporter.
Count distinct move IDs on the shared configured roster, including primary
signatures and finishers and any move that can be selected in multiple
contexts.

| Roster | Move IDs | Previously had no mapped clip | Direct mappings repaired | Native sequence routes to verify |
|---|---:|---:|---:|---:|
| Roman | 33 | 1 | Running Clothesline | 0 |
| Cody | 32 | 6 | Running Clothesline, Tope Suicida, Springboard Disaster Kick | 3 |

The audit found source assets for all mapped clips and the three custom
sequences. Wire the remaining native cases through their existing state
machines. Crossbody uses `Crossbody_Leap` and `Crossbody_Land` with a
defender bump. Top-rope Moonsault uses `Moonsault` against an already
Down opponent. Figure Four uses two held submission roles and the submission
resolver. Verify the resolved asset, contact or lock, interruption and exit
in each native route. A populated move row establishes asset receipt only.

Track legal windows, committed attempts and landed contacts per wrestler and
move. Keep each move in its existing context and meter tier. Apply
`VarietyWeight` to the legal, already phase-appropriate candidates beside
the native score. It favours little-seen options and reduces recent repeats
without eliminating a legal fallback. Retain identity and deliberate
combinations. Verify Roman's corner and running Spears as separate routes,
then run both slot orders against Cody and Kenny. For any move absent from
the seeded runs, exercise its exact legal setup once and use the counters to
distinguish an unavailable route, selection starvation and a failed contact.

## Rebuild and tests

```sh
blender -b --python-exit-code 1 --python author_match_mannerisms.py -- \
  --authoring-dir "$AEGIS_AUTHORING_DIR" --output match_mannerisms_60fps.glb
blender -b --python-exit-code 1 --python verify_match_mannerisms.py -- match_mannerisms_60fps.glb

c++ -std=c++17 -Wall -Wextra -Wshadow -Werror -pedantic AegisMatchMannerismsTest.cpp -o /tmp/aegis-gestures
/tmp/aegis-gestures

python3 audit_roster_move_coverage.py --shared-checkout "$AEGIS_SHARED_CHECKOUT" \
  --bundle "$AEGIS_BUNDLE" --output /tmp/aegis-move-coverage.json
```

Pass `--native-trace` with the Unreal run's counters as a JSON object keyed by
`roman` and `cody`, then move ID, with integer `legal_windows`, `attempts`
and `lands`. The Blender export check measured at most 0.88 cm of foot drift
on the source rig. The two winner clips run 132 ticks and the match gestures
run 26–58 ticks. The C++ checks passed for cue eligibility, cooldowns,
taunt gating, winner selection and the legal move variety weights. Validate
native retargeting, AI hooks, the director and Mac packaging before recording
the batch as playable.
