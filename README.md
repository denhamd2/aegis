# aegis

An original 3D wrestling vertical slice (Godot 4.6, Forward+, Jolt), built
with the Gauntlet Loop pattern — builder/critic rounds judged against a
measured reference corpus.

The game ships fully original wrestlers, movesets, and branding. WWE 2K
footage is used only as a *measurement* reference (frame timings, camera
framing, HUD layout) — no extracted models, textures, audio, or likenesses
enter this repo.

**What comes next:** the owner's
[`incremental quality plan`](gauntlet/refs/incremental_quality_plan.md), with
22 ordered Mac releases and [crowd-lighting references](gauntlet/refs/crowd_lighting_2026_11_07/README.md).
[`next_steps.md`](gauntlet/refs/next_steps.md) retains backlog status and earlier work.

## Layout

- `game/` — the Godot project. Core systems live in `game/core/`
  (`fsm/`, `grapple/`, `combat/`, `minigames/`, `camera/`, `replay/`,
  `capture/`); `game/resources/` holds the `MoveDef` tuning surface;
  `game/assets/characters/` holds the CC0 retargeting base mesh (see its
  `CREDITS.md`); `game/tests/` holds gdUnit4 tests.
- `game/scenes/roman_match.tscn` — playable Roman model variant using the
  supplied character asset and the shared controller/animation systems.
- `gauntlet/anchor/ARCHITECTURE.md` — the contract gauntlet builders may
  not violate. Read this first.
- `gauntlet/refs/` — the reference corpus: measured timings, camera
  behavior, HUD layout, and feel, all traceable to footage under
  `gauntlet/refs/raw/` (gitignored — drop clips locally). `refs/ring.md`,
  `refs/stage.md` and `refs/arena.md` additionally record the external ring,
  entrance set and ice-hockey arena the build's *look* is matched to; like the
  footage, they are reference-only and no asset from them is committed.
- `gauntlet/status/` — `slices.json` + the generated
  `gauntlet-status.html` tracking every gauntlet slice's round count,
  verdict, and current largest gap.
- `tools/capture/` — the capture harness driver (`run_capture.sh`), the
  evidence gate (`evidence_gate.py`) that must pass before any critic sees
  a capture, and the status-page generator.
- `tools/blender/` — `arena_bowl.py`, which builds the seating bowl and shell
  (`game/assets/environment/arena_bowl.glb`) from the constants in
  `game/core/arena/arena_builder.gd`, and `build_arena.sh`, which runs it. The
  .glb is committed; Blender is not needed to build, run or test the game.
- `.github/workflows/` — `ci.yml` (affected-suite selection, gdUnit4 suite,
  evidence-gate fixtures, status-page staleness).

## The front end

The game boots into `game/scenes/title.tscn` — the landing screen: the
wordmark, a menu (FIGHT / CONTROLS / QUIT), and the wrestler select that
picks the two men who walk to the ring. The roster lives in one table,
`game/core/ui/roster.gd`, and holds the two characters the repo has models
for; adding a third is an entry plus its model scene, and nothing in the
screen names a wrestler.

The whole screen is drawn rather than built from themed Control nodes (see
`game/core/ui/title_screen.gd` for why), so it lays out identically at any
resolution the window is given. The controls card reads the live `InputMap`,
so a rebind in `project.godot` cannot leave it lying.

`game/scenes/play.tscn` is unchanged and still goes straight to a match with
no menu — it is what `tools/capture/` and the probes point at.

Two probes cover the screen:

```
xvfb-run -a godot4 --path game --resolution 1600x900 \
    tools/probe/title_shots.tscn -- --out /tmp/title.png   # every phase
xvfb-run -a godot4 --path game --resolution 1280x720 \
    tools/probe/title_launch.tscn -- --out /tmp/launched.png  # pick -> match
```

`tools/probe/title_video.tscn` records the whole opening — landing screen,
select, VS card and the match it launches — as a frame sequence to encode:

```
xvfb-run -a godot4 --path game --resolution 1280x720 --fixed-fps 30 \
    tools/probe/title_video.tscn -- --out /tmp/frames --match-seconds 45
ffmpeg -framerate 30 -i /tmp/frames/f_%05d.jpg -c:v libx264 -crf 21 \
    -pix_fmt yuv420p out.mp4
```

`--fixed-fps 30` against the project's 60Hz physics is two physics ticks per
rendered frame and a fixed delta, so one saved frame is exactly 1/30s of match
time and encoding at 30 plays back at real speed. Frames are JPEG: a minute of
720p PNG is over a gigabyte, and the difference does not survive H.264 anyway.
Recording is far slower than real time under llvmpipe — budget ~20 minutes of
wall clock for a 50-second capture.

The whole show — title, WATCH, select, both entrances, the match to its finish,
the post-match and the menu — is `tools/capture/show_reel.sh` (stage 8):

```
GODOT_BIN=godot4 tools/capture/show_reel.sh /tmp/show 1280x720 7
```

It simulates the show with the 3D off, plans the frames QA needs from the
timeline that run writes (`show_sections.py plan`), runs the show again
drawing only those, rebuilds the sound from the sound log, and writes
`qa/` (stills and a contact sheet per section, `index.md`) and `clips/`
(the bell and the finish, full motion with sound). `FULL=1` records every
frame instead, for a machine with a GPU: on llvmpipe a drawn arena frame
costs ~3 s at any resolution, so a 16-minute show is ~25 hours.

### Is anybody floating?

`tools/probe/floating_probe.tscn` takes each wrestler's **lowest bone in world
space, every tick**, and reports the highest that per-tick minimum ever gets:

```
godot4 --headless --path game --fixed-fps 6000 \
    tools/probe/floating_probe.tscn -- --seeds 1,2,3 --budget 20000
```

A man standing, lying, rolling or being thrown always has some part of him at
or near the canvas; a man floating has none. Written because the retarget bug
that parked Roman's whole body at y=2.0 through every knockdown was invisible
to every other instrument in the repo — `ladder_probe` and `pin_probe` read
state and signals, and the fault was entirely in where the bones were.

A brief excursion is the game working, so the report distinguishes them: an
excursion above 1.20m has to last 30 ticks (half a second) to count as a
float. Measured on seeds 1-3 after the fix, every excursion is inside
`GRAPPLE_HOLD` and lasts 6-15 ticks — a man in the air mid-throw.

### The roster is what the AI probes fight

The four AI-vs-AI probes — `ladder_probe`, `pin_probe`, `feel_probe` and
`reachability_probe` — attach roster wrestlers through the same
`TitleScreen.configure_match()` call the title screen launches a match with.
They default to **Roman vs Cody**, and take `--wrestlers` to say otherwise:

```
godot4 --headless --path game --fixed-fps 6000 \
    tools/probe/ladder_probe.tscn -- --seeds 1,2,3
godot4 --headless --path game --fixed-fps 6000 \
    tools/probe/ladder_probe.tscn -- --seeds 1,2,3 --wrestlers cody,roman
```

Each run prints the pair it fought before its first seed, and an id that is
not on the roster stops the probe rather than falling back to a default —
a probe that quietly fought somebody else has measured nothing.

`scenes/match.tscn` stays the light fixture with no model on it: the suite
instantiates it in ten places, several per test, and `roman_reigns.glb` alone
is 52MB. The models are attached per run, in the probe.

**This does not move any measurement in this README.** Combat resolves from
MoveDefs and the seed, never from the mesh, and `ladder_probe --seeds 1,2,3`
returns byte-identical output before and after the change — same winners,
tick counts, momentum peaks and state histograms. It costs load time only:
41s to 54s for three seeds.

## Where it runs

The Mac build is the delivery platform: `.github/workflows/mac.yml` exports
the `macOS` preset (universal, `forward_plus`) and publishes it as the
`mac-latest` release. `game/export_presets.cfg` also keeps a Linux desktop
preset for local parity; it is not published.

Web publishing was retired in ID 7. There is no Pages workflow, no Pages
deployment and no Web export preset. Entries below that mention the browser
build are a development log: they describe work done while it existed, not a
current delivery target. The `gl_compatibility` fallbacks in rendering code
stay, because they are renderer support rather than publishing.

## Current phase

**Phase 0 (anchor infrastructure)** is scaffolded: project skeleton, core
system stubs, replay/determinism plumbing, capture harness, evidence gate,
CI, and the architecture contract.

**Phase 2 (grey-box MVP)** is scaffolded on top of it: `game/scenes/match.tscn`
wires two capsule wrestlers (`wrestler.tscn`), a box ring (`ring.tscn`),
`MatchCamera`, and `MatchReferee` into a playable loop — locomotion, strikes,
tie-up → grapple → move → hit-react/down, pin cover → kickout minigame →
three-count win, and one scripted AI opponent (`WrestlerAI`).

This has been verified against a real Godot 4.6.3-stable binary (headless),
including running full matches under `--fixed-fps` (which decouples
simulation from wall-clock time — ~27x faster than real time here) to
actually watch matches play out rather than guess from reading code. That
process is what caught every bug below; each was found by an actual
contradiction in simulated match state, not by inspection.

**A full match now reaches a three-count.** `godot4 --headless --path game
--fixed-fps 6000 scenes/match.tscn` prints `Match won by WrestlerB via
pinfall` in a couple of real seconds. Getting there required fixing, in
order of discovery:
- Untyped-Variant compile errors, and exported `Node`-typed fields silently
  staying null when assigned via `NodePath` in a flat `.tscn` (fixed by
  resolving explicit `NodePath` exports in `_ready()` — this also caught
  `WrestlerController.ai` never actually being wired to its `AI` child node).
- `GrappleRig` never resolving without a paired animation clip; the grapple
  move resolver discarding the attacker's chosen move; an AI range-priority
  bug that meant tie-ups never triggered; `CombatSystem` leaking orphan
  `Node` instances (now `RefCounted`).
- A striking wrestler could keep re-hitting an already-`DOWN` opponent,
  re-triggering `_go_down()` and resetting the getup timer forever — added
  an `UNHITTABLE_STATES` gate.
- The AI never sought a pin cover at all — added "opponent is down, walk
  in" behavior.
- The actual root cause of one wrestler never taking damage: `strike_move`
  is one shared `MoveDef` **resource** loaded once from a `.tres` and
  referenced by both wrestlers, and the code was tracking "has this attack
  already landed" via `move.set_meta("applied", ...)` on that shared
  resource — both wrestlers were fighting over the same flag. Fixed by
  moving that flag onto the wrestler instance instead of the resource.
- Momentum ("→ signature → finisher") was being applied to the defender
  taking damage instead of the attacker landing the hit — split
  `CombatSystem.apply_move()` into `apply_damage()` (defender) and
  `apply_momentum()` (attacker).
- `PinMinigame`'s kickout marker sweeps its entire range once per attempt,
  so "marker enters the window" as a bare win condition meant every pin
  auto-kicked-out before a three-count could land, regardless of window
  size. Replaced with a fill-meter: kickout progress only accumulates on
  ticks where the window is entered *and* the defender is actually
  pressing, and must cross a threshold — so window width (driven by
  attacker momentum and defender damage) now actually matters.
- Wrestlers kept processing input after the match ended and threw an
  illegal FSM transition trying to act from `PIN_DEFENDER` — both freeze
  (`set_physics_process(false)`) on `match_won`.

`gdUnit4` v5.0.0 (the tag CI originally pinned) doesn't compile against
Godot 4.6 — CI now pins v6.2.1, confirmed working (7/7 tests, 0 errors, 0
failures, 0 orphans).

## Roman Reigns: immediate next implementation block

The Roman variant's new content is real, but the project still has one
explicit Phase 3 gate to clear before the Roman package can be defended as
"playable": the live match path must reliably reach the paired moves, not
just the direct harness path. The immediate execution plan is:

1. Finish the missing Phase 1 reference measurements in `gauntlet/refs/`:
   - strike active/recovery timing
   - reversal window length
   - three-count cadence
   - ring-crossing run speed
   - feel/input latency
2. Stabilize the normal tie-up → grapple path in the live match flow:
   - AI closing behavior
   - grapple eligibility checks
   - move selection and handoff back to the FSM
3. Complete the remaining paired Roman grapple/reversal moves to bring the
   library up to the `ARCHITECTURE.md` scope.
4. Validate each move through the real match loop, not just through direct
   `GrappleRig.begin()` harnesses.
5. Tune the move timing and damage/momentum values only after the live path is
   trustworthy, using the measured corpus as the source of truth.

This is the current Phase 3 bottleneck for Roman Reigns: content exists, but
it still needs to be proven reachable and calibrated in the actual match
loop before the build is ready for gauntlet tuning.

Known Phase 2 gaps, honestly:
- Strikes now read and connect properly, but how *often* a wrestler should
  strike rather than grapple traces to no reference measurement — see "Fix:
  strikes that connected with air, and the kick the rig didn't have" below.
  The kick is also a posed leg on a borrowed stance, not an animation
  anyone authored.
- Both finishes are reachable now and the three-count follows the measured
  cadence — see "Fix: the match could only end one way" below. What is not
  settled is the *split*: how often a real match should end by pinfall
  rather than submission traces to no measurement, so the constants that
  decide it were chosen to make both happen, not to match anything.
- Not played by a human yet — verification above is scripted/AI-vs-passive
  simulation, not a playtest with a gamepad. Whether the match *feels*
  right is unconfirmed regardless of whether it mechanically completes.
- Two identical AI opponents (same stats, same seed, no tie-breaker) used to
  be flagged as a mutual-knockout deadlock risk; investigating it found the
  real mechanism was different (a scene-tree-order bug in tie-up entry, not
  a hang) — fixed, see "Fix: AI-vs-AI tie-ups were decided by scene order,
  not contest" below.
- `GrappleRig` now has all 18 paired moves `ARCHITECTURE.md` scopes (12
  grapple + 6 reversal), each with a root trajectory and both role pose
  clips, reachable through per-tier seeded move pools — see "Feature: the
  moveset ARCHITECTURE.md scopes, all 18 of it" below. Nothing falls back
  to the grey-box timer any more. They are authored but **not tuned**:
  frame data, damage and momentum are internally consistent by tier and
  trace to no reference measurement, which under `ARCHITECTURE.md`'s
  reference-driven-tuning rule means none of the numbers may be defended
  as "how it should feel" yet.
- Irish whip, running attacks, and reversals had FSM states but nothing
  drove them, as of this writing — now wired end to end with real rope
  collision physics, see "Feature: irish whip, running attacks, and a
  hidden reversal-window consumer" below. Submission was in the same boat
  earlier and is also now wired (see "Feature: wire submissions into the
  referee and AI" below) — pin/kickout, submission/tap-out, and the whip
  loop are all real, reachable paths now. The AI didn't *initiate* a whip
  or attempt a reversal itself when the base feature shipped; it now does
  both (see "Feature: AI whip and reversal decisions" below) — first-pass,
  seeded, momentum-gated and reaction-delay-gated respectively, not tuned
  against any reference data (`gauntlet/refs/timings.md` marks both
  reversal-window length and run speed "pending").
- Tie-up resolution was a placeholder rule (lower player index wins) as of
  this writing; now a real mash contest — see "Feature: fix the tie-up
  resolution placeholder" below.
- Grapples used to be posed with borrowed single-character clips (attacker
  lifts, defender goes limp) over paired clips that animated only the two
  root transforms. The five existing paired moves now have authored,
  per-role, full-body bone tracks generated by a checked-in pose-stitching
  pipeline — see "Feature: real bone-level paired performance, stitched from
  the clip library" below, which also covers the two live bugs it exposed
  (grip IK frozen for every paired move; thrown bodies ending half a metre
  under the mat). The breadth followed in "Feature: the moveset
  ARCHITECTURE.md scopes, all 18 of it".

## Bugfix: the AI never actually grappled, and why

A 45-second real capture (`godot4 --write-movie`, real OpenGL render) turned
up something the earlier "Match won by pinfall" checks never caught: an
AI-vs-passive match is just an infinite strike loop. Frame-stepping the
capture and cross-checking it against an instrumented headless run (state
transitions + landed hits + position, logged every tick) found the real
cause in `WrestlerAI.poll_input()`: the only branch that produces movement
was `distance > strike_range`, so the moment the AI closed to strike range
(1.6m) it stopped advancing forever — `tie_up_range` (1.3m) is *closer*
than `strike_range`, so it never had a reason to cover the remaining 0.3m.
This is deterministic, not unlucky: any AI using that decision order
settles at strike range and never ties up, every time — which is exactly
why grapples never fired naturally in any of the 11 seeds tested in an
earlier session, or in the seed used for the capture.

Fixed by making the AI keep closing all the way to `tie_up_range`
regardless of whether it's already in strike range, striking
opportunistically while still approaching rather than treating a strike as
a reason to stop (`core/ai/wrestler_ai.gd`) — matching the class's own
pre-existing doc comment ("strikes when not in [tie-up] range") that the
old code didn't actually implement.

That fix immediately exposed a second, more serious pre-existing bug it
had never been able to reach before: `WrestlerController._process_free_movement()`
force-transitions the *opponent* into `TIE_UP` with no check on the
opponent's current state. The first real tie-up attempt fired while the
opponent was still in `HIT_REACT` — an illegal transition per
`WrestlerFSM.LEGAL_TRANSITIONS` — and `WrestlerFSM.transition_to()`'s
`assert()` only *logs* an illegal transition, it doesn't block it, except
the state assignment lines never execute (an assert failure aborts the
rest of the function in this Godot version), so the opponent's FSM state
silently failed to change while `_process_tie_up()` went on to assign it
the attacker role and shove it toward `GRAPPLE_HOLD` anyway — from a state
that transition was *also* illegal, and *also* silently dropped. Net
effect: a permanent deadlock, both wrestlers frozen, the instant a grapple
was ever attempted while the opponent wasn't idle/walking. Fixed by gating
the tie-up attempt on both wrestlers actually being in a state
`LEGAL_TRANSITIONS` allows into `TIE_UP` (`IDLE`/`LOCOMOTION`) before
touching either FSM.

Verified against the real Godot binary: 7/7 unit tests hold, and a fresh
instrumented run (same method as above) now shows a real, varied match —
repeated tie-up → grapple_suplex/signature_backbreaker → hit-react cycles,
a real knockdown, and the referee correctly starting a pin sequence — with
zero illegal-transition errors across 8 different seeds (1, 2, 3, 4, 5, 7,
9, 11).

**This surfaced a third, real gap, left as-is rather than silently
rebalanced:** the pin sequence now genuinely starts, but the AI-controlled
defender mashes the kickout input every single tick (its documented
grey-box behavior for `PIN_DEFENDER`) and the kickout window is generous
enough at realistic damage levels that it escapes essentially every
attempt — so the match can loop through pin attempts indefinitely without
ever reaching a three-count. The referee's count/reset logic is correct
(checked directly, not assumed); this is a balance question about
`CombatSystem.kickout_window_fraction()` and the AI's kickout behavior,
which `ARCHITECTURE.md` explicitly reserves for gauntlet-round tuning, not
something to fix incidentally while chasing a logic bug. Also worth
noting: `WrestlerController._process_tie_up()`'s "lower player index wins"
placeholder rule means whichever wrestler is index 0 wins *every* tie-up
deterministically — combined with the fix above, this means the passive
"player" slot (`player_index = 0`) will now always end up as the grapple
attacker in an AI-vs-passive match, not the AI.

## Phase 3 progress: retargeting base mesh

`game/assets/characters/wrestler_base.glb` (and `_root_motion` variant) is
Quaternius's **Universal Animation Library** (Standard, CC0) — a 65-bone
skinned humanoid rig with 43 animations (`Idle`, `Walk`, `Jog_Fwd`,
`Sprint_Loop`, `Punch_Jab`, `Punch_Cross`, `Hit_Chest`, `Hit_Head`,
`Death01`, `Roll`, …). `wrestler_bone_map.tres` maps 52 of its bones onto
Godot's `SkeletonProfileHumanoid` (fingers/root partially unmapped — no
equivalent bones on this rig or no canonical slot). `scenes/wrestler.tscn`
now instances this mesh as the visual, with the original `CapsuleShape3D`
kept for collision only; `WrestlerController` autoplays `Idle` on ready so
it doesn't sit in bind pose.

Verified against the real Godot binary: imports cleanly, a real
(non-headless, OpenGL/llvmpipe) render shows the mesh in a proper idle
pose at ring scale (not a capsule, not a T-pose), and the full match
still completes via pinfall with the mesh wired in — 7/7 unit tests still
pass. See `game/assets/characters/CREDITS.md` for attribution and the
provenance note (stand-in mesh only — no WWE-derived assets).

**Per-state animation switching now goes through a real `AnimationTree`
blend graph**, the long-term design `ARCHITECTURE.md` calls for — not a
direct `AnimationPlayer.play()` switch anymore. `WrestlerController`
builds an `AnimationNodeStateMachine` at runtime in `_build_animation_tree()`:
one `AnimationNodeAnimation` per `WrestlerFSM.State` that has a usable clip
(`STATE_ANIMATIONS`), and one `AnimationNodeStateMachineTransition` per
`WrestlerFSM.LEGAL_TRANSITIONS` edge between two such states, cross-fading
over 6 ticks. Built from those two tables at runtime rather than hand-authored
as a `.tscn` sub-resource graph, so it can't drift from the FSM's actual
state/transition set. `_on_fsm_state_changed` now calls
`AnimationNodeStateMachinePlayback.travel()` instead of `play()` directly —
xfade sequencing and state ordering are the engine's job.

Verified against the real Godot binary: 7/7 unit tests and full-match
pinfall completion still hold with the tree wired in, and a real OpenGL
render captured 12 ticks into `STRIKE` shows the wrestler genuinely
mid-`Punch_Jab` (fists up, weight forward, arm extended) — confirming the
state machine is actually driving the blended pose, not just leaving the
player on its previous clip. `WrestlerFSM.State.keys()`-driven mapping
still covers every state that has *a* usable clip on this rig — most are
close matches (`HIT_REACT` → `Hit_Chest`, `DOWN`/`PIN_DEFENDER` →
`Death01`); a few are honest placeholders standing in for content that
doesn't exist yet (`TIE_UP`/`GRAPPLE_HOLD` → `Interact`, `FINISHER` →
`Sword_Attack`, `GETUP` → `Roll`, the closest-available ground-to-standing
clip in this library, not a real getup animation). Transition curves
beyond a flat cross-fade, and the paired grapple animations below, are
still real remaining work.

Critically, **no paired grapple animations exist yet** — this
single-character rig covers locomotion, strikes, and getups, but the
plan's "no free CC0 paired grapple animations exist" constraint still
holds: those 12 grapple + 6 reversal moves still need authoring in
Blender as two-rig scenes, which is Blender work I haven't attempted.

Still open before the gauntlet (Phase 4) can start:

- **Phase 1** — populate `gauntlet/refs/` from real WWE 2K (or WWF No
  Mercy emulator, as fallback) footage. Now has both stills and one real
  frame-stepped gameplay clip: `camera.md`/`hud.md` cite labeled crops from
  user-provided WWE 2K25/2K26 screenshots (framing/composition, HUD layout
  and color), and `timings.md` has four real frame-stepped measurements
  from a downloaded WWE 2K26 gameplay clip (`gauntlet/refs/raw/video/`,
  gitignored) — a getup animation duration (~2.10s, slower than this
  project's `GETUP_TICKS` placeholder), a strike startup (~8 ticks @ 60Hz,
  close to `strike_jab.tres`'s 6), a submission hold-to-break duration
  (~2.5s), and a tie-up-engaged lower bound. `hud.md` also gained a
  gameplay-confirmed element the screenshots missed: a red/blue submission
  "HOLD" contest meter. Still pending: strike active/recovery (couldn't
  isolate a single non-mutual strike), reversal window length, three-count
  cadence (this clip's only visible finish is inside a slow-motion replay
  package, explicitly not used), ring-crossing run speed, and all of
  `feel.md` (input latency needs a visible input overlay, which broadcast-
  style gameplay footage doesn't have) — more clips would help most here.
- **Phase 3 (remainder)** — 16 of the 18 paired grapple/reversal moves
  (see below: three so far — suplex, signature backbreaker, finisher
  piledriver — have real first-pass paired animations; the AI/tie-up path
  to actually reach them in a live match is a separate,
  still-open gap).

## Phase 3 progress: first paired grapple animation (suplex)

`grapple_suplex.tres` (`resources/animations/`, an `AnimationLibrary`) is
the first real two-skeleton paired animation for `GrappleRig` — no
Blender (unavailable in this environment; confirmed installable via `apt`
but not attempted at that scale), authored directly as a Godot `Animation`
resource via script: `POSITION_3D`/`ROTATION_3D` tracks on both wrestlers'
root transforms for the whole-body throw arc, plus `ROTATION_3D` tracks on
a handful of arm/spine bones (`upperarm_l/r`, `lowerarm_l/r`, `spine_01`)
for the grab/lift posing. `scenes/match.tscn` wires it into `GrappleRig`'s
`animation_player`/`anchor` exports (via the `node_paths` mechanism, not
a plain `NodePath` literal — this project's own README already documents
that pattern once being necessary for typed-`Node` exports).

Getting this actually visible took two real bug fixes, not just content
authoring:
- **Each wrestler's own single-character `AnimationTree` (built in
  `_build_animation_tree()`, added in the previous `AnimationTree` commit)
  keeps driving its `Skeleton3D` every idle frame regardless of what
  `GrappleRig` is doing** — with both active, whichever processes later in
  scene-tree order silently wins each frame, and the paired animation was
  invisible even though it was genuinely playing. Fixed with
  `WrestlerController.set_grapple_animation_override()`
  (`anim_tree.active = false`/`true`), called by `GrappleRig.begin()` /
  `_on_animation_finished()` — `GrappleRig` now owns both skeletons' poses
  for the move's duration, not just their physics processing, matching the
  ownership boundary `ARCHITECTURE.md` already states for transforms.
- **`AnimationPlayer` defaults to idle/wall-clock-paced playback, not the
  physics tick** — cosmetic-only, so it can't desync a replay's gameplay
  state, but it does mean a captured tick wouldn't reliably show the same
  pose across different render framerates, undermining frame-labeled
  captures. Set `callback_mode_process` to
  `ANIMATION_CALLBACK_MODE_PROCESS_PHYSICS` on both this rig's
  `AnimationPlayer` and (while already in the area) each wrestler's own
  `AnimationTree`, which had the same latent gap from the earlier commit.

Verified against the real Godot binary: 7/7 unit tests and full-match
pinfall completion hold across 11 different match seeds (1, 2, 3, 4, 5, 7,
9, 11, 13, 17, 19) with zero script errors. A direct-invocation test
harness (bypassing AI/RNG — see gap below) confirmed the animation
actually renders: real OpenGL captures at three ticks through the move
show a genuine two-body arc — attacker lifting, defender airborne with
real separation at some ticks, both near-fully occluded at the literal
apex (physically expected: the defender is directly over/in front of the
attacker at that instant from this fixed camera angle, not a bug), then
separating again as they come down.

Honest gaps, not smoothed over:
- **This is 1 of 18 required moves** (12 grapple + 6 reversal per
  `ARCHITECTURE.md`'s scope) and the biomechanics are a first-pass
  grey-box, not a good suplex — some rotation timing looks off (the
  defender reads as further into the "falling" rotation earlier than
  intended), most likely from chaining several large-angle Euler-derived
  quaternion keyframes without visually iterating in a real editor. Not
  fixed here; this is exactly the kind of curve a gauntlet builder tunes
  with the animation actually visible, not blind.
- **No live match currently reaches this animation.** Testing across 11
  seeds with a temporary counter confirmed `GrappleRig.begin()` is never
  called naturally by any of them — `WrestlerController._process_tie_up()`'s
  placeholder resolution and the AI's tie-up-seeking behavior are rare/
  fragile enough (a pre-existing gap this README already flagged) that no
  real match exercises the grapple path at all in this sample. The
  animation and its wiring are real and directly verified; a live match
  actually playing it is a separate, still-open problem.

## Phase 3 progress: ring/arena art

`scenes/ring.tscn` replaced the single box-and-tape grey-box with actual
ring geometry, still built entirely from primitives (no Blender, no
external textures — everything's a `StandardMaterial3D` on a `BoxMesh` /
`CylinderMesh`): four corner posts with turnbuckle pads, three-tier ropes
(top/middle/bottom, each its own color) instead of one bare strand, a dark
apron skirt around the mat, and an arena floor extending beyond the ring
into darkness. `scenes/match.tscn` swapped the single `DirectionalLight3D`
for a four-point overhead `SpotLight3D` rig (consistent warm-white color
and energy across all four, two shadow-casting) plus a `WorldEnvironment`
for ambient fill — aimed at `VISUAL_BAR.md`'s "ring lighting reads as one
scene, not independently-lit props," even though that bar itself is still
a placeholder pending Phase 1 reference footage.

Verified against the real Godot binary: imports cleanly, 7/7 unit tests
and full-match pinfall completion still hold (this is pure visual/lighting
geometry with no `StaticBody3D` changes to the collidable mat), and a real
OpenGL render shows both wrestlers clearly legible inside the roped ring
against the dark arena, not a bare box.

Explicitly not attempted here: entrance ramp/stage, crowd, ringside
barricades, or any GPU-only material work (normal maps, canvas texture) —
those are further art passes, not required to clear "ring/arena art" as a
grey-box step.

See `gauntlet/anchor/ARCHITECTURE.md` for the full contract and
`gauntlet/refs/VISUAL_BAR.md` / `FEEL_BAR.md` for the anchor docs each
gauntlet round is judged against.

## Phase 3 fix: the suplex's bind-pose limbs, and a retimed arc

The first paired-animation pass (above) silenced each wrestler's own
`AnimationTree` for the move's duration and hand-authored a handful of arm/
spine bone tracks on top of the root-transform throw arc, to avoid the two
fighting over the same `Skeleton3D` bones. That traded one bug for a worse
one: every bone the clip *didn't* cover (legs, remaining spine, head, the
other arm) had nothing driving it once the `AnimationTree` went inactive,
so both wrestlers snapped to bind pose — arms straight out, legs straight —
for the whole move, visible in a real render even though the throw arc
itself was correct.

Root cause: the conflict was never inherent to having both systems active,
only to both writing the *same data*. `GrappleRig`'s paired clip only ever
needs to own the whole-body root transform (the throw trajectory); it never
needed the individual bones at all. Removed the bone tracks from
`grapple_suplex.tres` and `set_grapple_animation_override()` /
`_set_pose_override()` entirely — each wrestler's `AnimationTree` now stays
active throughout a grapple, continuously posing its own skeleton (idle/
strike-adjacent pose, not a real grab/lift pose yet — a separate, honest
gap, not one this fix claims to close), while `GrappleRig` drives only the
root transforms both wrestlers are parented under. Two systems, disjoint
data, no ownership hack required.

While already touching the clip, retimed the throw arc: the original had
the defender already well into the inverted/falling rotation by ~40% of
the clip and reaching peak height at 70%, which read as too fast a
"falling" read before the lift had visually finished. Re-keyed both
position and rotation tracks so the defender's rise, apex (peak height
~2.4 units, hit at 53% of the clip), and descent are each a clearer,
separated beat.

Verified against the real Godot binary: 7/7 unit tests still pass. A
direct instrumented run (same tick-logging method as earlier verifications)
confirms the grapple now fires *naturally* from a live match's own AI/tie-up
path (not just the earlier direct-invocation harness that bypassed AI/RNG)
— tie-up → grapple_suplex fires at tick 725, root positions and rotations
follow the retimed curve exactly (apex at animpos≈0.53), the animation
finishes cleanly (`animplaying` false, both wrestlers back to independent
FSM states), and a second natural grapple fires later in the same run with
zero script errors or warnings across the whole capture. Full-match
pinfall completion (`scenes/match.tscn` under `--fixed-fps 6000`) was not
re-confirmed this pass — it now runs long enough to exceed a 60s wall-clock
check, consistent with the already-documented kickout-escapes-every-attempt
gap above, not a regression from this change (the grapple/animation path
that changed here has no interaction with pin/kickout logic).

## Phase 3 progress: two more paired moves (backbreaker, piledriver)

`resources/animations/paired_moves.tres` replaces `grapple_suplex.tres` as
`GrappleRig`'s single `AnimationLibrary` — same "" (default) library key so
`animation_player.has_animation(move.animation_pair_id)` keeps working by
bare name, now holding three clips instead of one: `grapple_suplex`
(unchanged), and two new ones, `signature_backbreaker` and
`finisher_piledriver`, filling in the animations for `MoveDef` resources
that already existed and were already wired into `match.tscn`'s
`signature_move`/`finisher_move` exports but had no clip to play (falling
back to `GrappleRig`'s grey-box timer path — no visible animation).
`finisher_move` itself wasn't wired into `match.tscn` at all before this;
it is now, on both wrestlers. **2 of 18 required moves now have real
animations, up from 1.**

Built with the same script-authored, root-transforms-only approach as the
suplex (`../WrestlerA`/`../WrestlerB` `POSITION_3D`/`ROTATION_3D` tracks
only, no bone tracks — see `grapple_rig.gd`'s class doc for why bone
tracks on a paired clip are a trap). Backbreaker: pulled in, hoisted across
a raised knee (peak height ~1.55, well below the suplex's ~2.4 overhead
hold — this move never lifts higher than shoulder height), arched, then
lowered flat onto the mat past the attacker's far side. Piledriver: pulled
in, hoisted fully inverted (peak height ~2.2, same order as the suplex's
overhead hold), driven down between the attacker's legs, then rolled out
flat.

**A real geometry bug, caught and fixed before shipping, not smoothed
over:** the root sits at the wrestler's feet, so a rotated body's far end
(the head, `BODY_HEIGHT` = 1.8 units away) sits at world height `root_y +
BODY_HEIGHT * cos(flip)` — whenever that's negative, the far end is below
the mat, not just clipped into it but fully invisible (backface-culled by
the floor). A first-draft backbreaker curve dropped the root height to
near-zero *before* its rotation had finished swinging through the
vertical-inverted range, so most of the defender's body computed to a
negative world height every frame during the back half of the drop — direct
OpenGL captures (`xvfb-run --rendering-driver opengl3`, a temporary
in-scene harness calling `GrappleRig.begin()` directly, same verification
method as the suplex) showed only the attacker standing alone, with a
single stray limb fragment on the mat where the rest of the body should
have been — not a bind pose this time, a body that had gone almost
entirely below the floor. The piledriver's descent had the identical bug
for the same reason (its own height curve dropped below the clearance
`BODY_HEIGHT * |cos(flip)|` needs at that instant). Fixed by keeping each
move's height key at or above that clearance requirement at every sampled
point — for the backbreaker, by never rotating past ~115° off horizontal
in the first place (it's a knee-height rack, not an overhead hold, so nothing
requires it to swing through a full inversion); for the piledriver, by
matching the suplex's own already-proven height/rotation pairing instead of
inventing a steeper new one. Re-verified with the same direct-capture method
after the fix: both moves now show a fully separated, fully visible
defender at every sampled tick from grab to landing.

Verified against the real Godot binary: 7/7 unit tests still pass with the
new scene wiring (renamed `AnimationLibrary` resource, added `finisher_move`
export on both wrestlers). Direct-invocation OpenGL captures (bypassing
AI/RNG, same method noted above) confirm both new clips render correctly
mid-move — no bind-pose limbs, no invisible/underground body parts — at
15%, 50%, and 85% through each animation.

Honest gaps, not smoothed over:
- **This is 2 more of 18 required moves** (12 grapple + 6 reversal per
  `ARCHITECTURE.md`'s scope), same first-pass grey-box caveat as the
  suplex: biomechanics are plausible, not motion-captured, and a gauntlet
  builder should expect to retune the curves with the animation visible,
  not blind.
- **Not directly confirmed firing via their own momentum-gated path in a
  live match** (i.e. specifically observed as the clip `GrappleRig` played,
  not just that damage/momentum totals climbed) — verified here only via
  direct `GrappleRig.begin()` invocation. The follow-up fix below confirms
  grapples in general now fire rapidly and reliably in a live match and
  push a real match all the way to a knockdown/pin, which makes it very
  likely `can_signature()`/`can_finisher()` do eventually pick these over
  the base grapple (momentum passes both the 60 and 100 thresholds within
  the first several landed grapples at `grapple_suplex.tres`'s own 18
  momentum-gain per hit), but that specific selection wasn't independently
  logged and confirmed this pass.
- **What happens in the few ticks right after each animation ends, once
  `GrappleRig` hands control back to each `WrestlerController`'s own
  physics, was not verified end-to-end** — only checked here via the same
  direct-invocation harness that bypasses the controller's own
  `_resolve_grapple_move()` FSM handoff, so it doesn't exercise the real
  post-move transition path. The suplex's existing live-match path (once
  it fires) already goes through that handoff correctly; these two moves
  should too by the same wiring, but it wasn't independently re-confirmed
  this pass.

## Bugfix: every landed grapple dealt zero damage

Went looking for why a live match still didn't seem to progress even after
the AI/tie-up fix above, expecting to find grapples firing rarely. An
instrumented run of the real match scene (state transitions + `_pending_hits`
size + total damage, logged every tick — not a direct `GrappleRig.begin()`
harness this time, the ordinary AI/physics path) found the opposite: the AI
reaches a tie-up almost immediately (~t44) and a grapple resolves roughly
every 65 ticks after that, forever — 3600 ticks logged, seed after seed,
without a single knockdown. The tie-up→grapple cadence itself was never the
problem.

The actual bug, confirmed by logging `_pending_hits` and `combat.total_damage()`
side by side: `WrestlerController._resolve_grapple_move()` puts the defender
into `MOVE_EXEC` (required — `GRAPPLE_HOLD` can't legally reach `HIT_REACT`/
`DOWN` directly per `WrestlerFSM.LEGAL_TRANSITIONS`), then applies the hit
through the same deferred `_pending_hits` queue strikes use.
`MatchReferee._resolve_pending_hits()` checks the *target's own current
state* against `UNHITTABLE_STATES` before applying damage — and `MOVE_EXEC`
is on that list, for an unrelated reason (stopping a wrestler already
mid-strike-startup from taking a second simultaneous hit same-tick). Since
the defender is sitting in the `MOVE_EXEC` we *just put them in*, every
queued grapple hit was silently dropped the instant it was queued: logged
data showed `b_pending` cycling `1 -> 0` every cycle while `b_dmg` stayed
`0.0` for the full 3600-tick run. With grapple damage never landing, and the
AI permanently within `tie_up_range` after the first successful tie-up (so
`WrestlerAI` never has a distance-triggered reason to strike again either —
see its own `distance > tie_up_range` gate), nothing after the first tie-up
could ever push total damage toward the 200 needed for `_go_down()`. Every
match was a closed loop by design of the two fixes interacting, not a rare
edge case.

Fixed by having `_resolve_grapple_move()` apply the defender's damage
directly (`opponent.combat.apply_damage(move)`) and drive the
`HIT_REACT`/`DOWN` follow-up itself, instead of routing through
`_pending_hits`. That queue exists specifically so `MatchReferee` can
arbitrate two wrestlers landing hits on each other in the *same* tick
regardless of scene-tree node order (see its own doc comment) — a grapple
has exactly one deterministic attacker already fully resolved by the time
`_resolve_grapple_move()` runs, so there's no ordering race to arbitrate and
no reason to pay the `UNHITTABLE_STATES` cost that queue carries.

Verified against the real Godot binary: 7/7 unit tests still pass. Re-ran
the same instrumented method: `b_dmg` now climbs `28.0 -> 56.0 -> 84.0 ->
112.0` across four consecutive landed grapples (28 = `grapple_suplex.tres`'s
`damage_head + damage_torso + damage_arms + damage_legs`, exactly as
expected), with the defender correctly cycling `MOVE_EXEC -> HIT_REACT ->
IDLE` each time instead of snapping straight back to `IDLE` untouched.

**Follow-up: confirmed end-to-end, not just arithmetically likely.** The
first pass at a longer run timed out (real-wall-clock-paced headless
physics makes a 90-second match's worth of ticks slow to simulate without
`--fixed-fps`) — re-ran the same instrumented match with `--fixed-fps 600`,
which decouples physics from wall-clock pacing (5 seeds x 90 game-seconds
completed in ~16 real seconds). **All 5 seeds (1-5)** reached a real
knockdown and a correctly-started pin: `b_dmg` crossed the 200 threshold
(204.0 in every seed tested) and both wrestlers landed in
`PIN_ATTACKER`/`PIN_DEFENDER`, not stuck looping. None reached a full
pinfall *win* inside the 90s window — expected, not a new gap: this is the
already-documented, separately-scoped kickout-escapes-nearly-every-attempt
balance issue (`ARCHITECTURE.md` reserves that kind of tuning for gauntlet
rounds), not something this fix touches.

**Also worth flagging:** an earlier commit's own verification note (the
"AI never actually grappled" bugfix above) claims a confirmed "real
knockdown" across 8 seeds. Given `UNHITTABLE_STATES` (with `MOVE_EXEC` on
it) predates that commit — `git log -S` traces it to `812c7d3`, well before
`7072628` — that specific knockdown claim looks hard to reconcile with what
this session found: no code path available at that time could have pushed
damage to 200 through grapples (they were broken the same way), and reaching
it through strikes alone would need ~40 landed jabs at 5 damage each, far
more than a short pre-tie-up approach produces. Left as-is rather than
edited after the fact — flagging the discrepancy here instead, since this
session's own re-verification is what should be trusted going forward, not
retroactively rewriting what an earlier one claimed.

## Bugfix: kickout escaped nearly every pin attempt

Picked up the balance gap the previous entry deliberately left alone: once a
pin genuinely starts, the match should sometimes end in a real pinfall. The
prior 5-seed `--fixed-fps 600` run confirmed pins were starting correctly but
never once closed out within 90 seconds.

Root cause, found by reading the actual mechanics rather than guessing at
numbers: `PinMinigame` (`game/core/minigames/pin_minigame.gd`) is a timed
fill-meter — a marker sweeps `[0,1]` twice across the 180-tick pin
(`MatchReferee.PIN_COUNT_TICKS`), and the defender needed 30 accumulated
ticks of "input held AND marker inside the target window" to escape. That
was designed assuming a press-limited, human-speed input signal (a human's
`strike` only reads `true` on the exact tick of a *new* press —
`Input.is_action_just_pressed`). But `WrestlerAI.poll_input()`
(`game/core/ai/wrestler_ai.gd:24-27`) returned a literal `true` held for
*every* tick of `PIN_DEFENDER`, with no reaction delay and no re-press
requirement — the AI was never actually playing the timing minigame, just
banking every qualifying tick the marker happened to sweep through. Doing
the math on what a correctly rate-limited input could achieve against a
30-tick threshold showed it would need 20-33 presses/second sustained for
3 seconds — not achievable by a human or a reasonable AI stand-in, so this
wasn't a single-file fix: the input model and the threshold were two
independently-authored pieces that had never actually been exercised
together.

Fixed both sides together:
- `WrestlerAI` now presses like a human would: a `kickout_reaction_ticks`
  delay (10 ticks) before the first attempt, then re-presses no faster than
  `kickout_press_interval_ticks` apart (5 ticks), and only when the marker
  is actually in the target window at that tick — the same information a
  human sees on the minigame's own marker/target-zone UI, not omniscience.
  No RNG involved, so `ReplaySystem`/capture-harness determinism is
  unaffected.
- `PinMinigame.PROGRESS_THRESHOLD` dropped from 30 to 12 — calibrated
  against the rate-limited policy above, not picked in isolation.

Verified two ways. A new `game/tests/test_pin_minigame_kickout.gd` (5 new
unit tests, 12/12 total passing alongside the existing suite) drives
`WrestlerAI._should_press_kickout()` directly against `PinMinigame.tick()`
across the window fractions `kickout_window_fraction()` actually produces:
a badly damaged defender (window 0.05) essentially never escapes, a
high-momentum-attacker pin (window 0.3) rarely does, and the band
0.3→0.35→0.4→0.45→0.5 is neither flat-0% nor flat-100% and never gets
*easier* as the window narrows — the direct regression check for the
original bug, which made every window in that band ~100%. A separate test
locks in the actual mechanism fix: presses are provably rate-limited, never
held every tick.

Then a live-match probe (`--fixed-fps 600`, same wrapper-scene pattern as
the prior entry, extended to a 300s-per-seed budget) against real
`match.tscn`, all 5 seeds (1-5): **every seed now reaches a genuine pinfall
win** (`match_won` fires with `method="pinfall"`), something no seed did
before this fix at any tested duration. Per-attempt logs show plausible,
non-degenerate press counts (11-12 out of a 180-tick pin, never 0 and never
~180), confirming the AI is actually playing the rate-limited minigame
rather than trivially winning or losing it.

**Follow-up: the flat-0.40-forever gap noted above was a second, separate
bug — not a deeper tuning question.** Traced it by logging every FSM state
change around a pin cycle instead of guessing: on a kickout, `_end_pin()`
resets the defender straight to `DOWN` and the attacker straight to `IDLE`
— and since they're still standing right next to each other from the pin
that just ended, `MatchReferee._check_for_cover()` (which only checks
current state and distance, nothing else) re-matched and started a *new*
pin on the very next physics tick, every time:
```
t803 A: PIN_ATTACKER -> IDLE        B: PIN_DEFENDER -> DOWN   (kickout succeeds)
t804 A: IDLE -> PIN_ATTACKER        B: DOWN -> PIN_DEFENDER   (pin_started again — same numbers)
```
The defender's `GETUP_TICKS` timer got set but never once ran down —
`DOWN`'s own per-tick countdown (`_process_down()`) never got a second tick
before the referee already restarted the pin — and the attacker's AI never
got a chance to throw a new strike or grapple either, since its own
`poll_input()` sees the opponent as still `DOWN` and just walks in for
another cover. So `combat.total_damage()` and attacker `combat.momentum`
were frozen at whatever they were at the *original* knockdown for the rest
of the match: not a saturation or formula issue, a state-machine one — the
`DOWN -> GETUP -> IDLE` recovery sequence those constants clearly intend
was being skipped entirely after every kickout.

Fixed with a `_cover_eligible` flag on `WrestlerController` (default
`true`, so a genuine fresh knockdown is still immediately coverable, which
is correct): `MatchReferee._end_pin()` clears it on a kickout, and
`_process_timed_state()` restores it once the wrestler actually reaches
`IDLE` again (the shared handler for both `GETUP -> IDLE` and
`HIT_REACT`/`STUNNED -> IDLE`, harmless to set unconditionally there since
it's already `true` in the latter two cases). `_check_for_cover()` now
requires it alongside its existing checks.

Re-ran the same live 5-seed probe after this fix: the window now genuinely
moves between attempts instead of repeating —
`t648 dmg=204.0 window=0.396 ... -> KICKOUT` then
`t991 dmg=218.0 window=0.335 ... -> PINFALL`, in every one of the 5 seeds —
confirming a real hit lands (`dmg` 204.0 → 218.0) and narrows the window in
the gap between pin attempts, exactly as `kickout_window_fraction()`
intends. All 5 matches now resolve in **2 pin attempts** instead of the
previous run's 2-88, and finish by roughly t1150-1172 instead of dragging
out to t7000-14700 — a real near-fall followed by a real finish, not a
long coin-flip grind. Full unit suite (12/12, including the new kickout
tests above) still passes unmodified; this fix touches
`match_referee.gd`/`wrestler_controller.gd` state handling only, not
`combat_system.gd`'s formula or the kickout-minigame calibration.

## Feature: wire submissions into the referee and AI

Submission code has existed for a while — `WrestlerFSM.State.SUBMISSION_ATTACKER`/
`SUBMISSION_DEFENDER`, `SubmissionMinigame` (a deterministic dual-ring
break-point race), `CombatSystem.submission_break_rate()`, and
`WrestlerController.begin_submission()` — but nothing ever called it.
`MatchReferee`'s own doc comment claimed it drove "pin or submission
resolution"; in reality it had zero references to submission anywhere.
Previously logged as a known Phase 2 gap: "submissions have FSM states and a
minigame, but aren't yet driven by the referee or AI." This pass wires it up
end to end and, in the process, found and fixed two real bugs verification
turned up rather than guessed at.

**Bug 1 — dead on arrival:** `WrestlerFSM.LEGAL_TRANSITIONS` had no entry
transitioning *into* `SUBMISSION_ATTACKER` from any state. The first time
anything called `begin_submission()`, its own `fsm.transition_to(SUBMISSION_ATTACKER)`
would have hit the `assert()` in `WrestlerFSM.transition_to()`. Never caught
because nothing had ever exercised the path. Fixed by adding
`SUBMISSION_ATTACKER` to `LEGAL_TRANSITIONS[IDLE]` and `[LOCOMOTION]`, in the
same place `PIN_ATTACKER` already sits in both.

**Bug 2 — a guaranteed-loss race, same category as the kickout bug above:**
`submission_break_rate()`'s `limb_factor` is `1.0 + limb_damage/100`, so the
attacker's rate is always >= 1.0 even on a fully undamaged limb. The
existing `defender_rate := 0.9` constant loses that race unconditionally —
attacker reaches the break point at `100/1.0 = 100` ticks worst case,
defender at `100/0.9 = 111` — the attacker always arrives first, regardless
of which limb or how damaged it was. Deciding *when* to attempt a submission
also needed a rule: added `CombatSystem.most_damaged_limb()` and a
`SUBMISSION_LIMB_THRESHOLD = 70` (70% of `MAX_LIMB_DAMAGE`) gate in
`MatchReferee` — a downed opponent's most-damaged limb crossing that
threshold triggers a submission attempt on that limb instead of a pin. That
gate means the attacker's *realistic* rate at the moment a submission can
even start is never below `1.0 + 0.70 = 1.7`, so `defender_rate` was
retuned to `1.8` — inside the actual reachable band, not the theoretical one
— to make it a genuine contest instead of another guaranteed one-way race.

New `test_submission_minigame.gd` (4 cases) confirms the retuned rates
produce a real contest across that band (defender favored at the threshold
floor, attacker favored at a fully-capped limb, not flat one way across
it) and that the defender's hold input is load-bearing (never holding never
escapes). `CombatSystem.most_damaged_limb()` got its own 2 cases in
`test_combat_system.gd`. Full suite: 18/18, 0 errors, 0 failures.

**Bug 3, caught only by the live probe, not the unit tests:** the unit
tests exercise `SubmissionMinigame`'s rate math directly and passed cleanly
— but the first live 5-seed `--fixed-fps 600` run showed every single
submission attempt ending in an escape, regardless of how damaged the
targeted limb actually was. Root cause: `begin_submission()`'s
`combat.submission_break_rate(target_limb)` reads `combat` unqualified,
which is `self` — the **attacker's own** `CombatSystem`, not the
defender's. The attacker's own limb is rarely damaged on the same limb it's
targeting, so `attacker_rate` was silently floored near 1.0 every time,
regardless of the defender's real damage. Fixed by calling it on
`defender.combat` instead. This is exactly why this project verifies
against the real Godot binary rather than trusting a plan and unit tests
alone — this bug lived entirely in *which instance* a correct-looking method
call was made on, invisible to both.

Live 5-seed verification after the fix: no illegal-FSM-transition
assertions fire, and every seed reaches a genuine submission win
(`Match won by WrestlerA via submission`) around t699. Honest gap, not
smoothed over: all 5 seeds play out identically, and pin never triggers in
this default match. Both are explained, not mysterious — this project's
tie-up resolution is a known placeholder ("lower player index always
wins," already logged as a Phase 2 gap), so the same wrestler is
deterministically the grapple attacker every match regardless of which
side is AI-controlled; and the current 4-move default roster (jab, suplex,
backbreaker, piledriver) damages torso hardest across the board, so torso
reliably saturates to its own 100-damage cap before total damage ever
reaches the 200 needed for a knockdown — meaning `SUBMISSION_LIMB_THRESHOLD`
is always crossed at torso's absolute ceiling in this specific roster, not
at some mid-range value, and `SubmissionMinigame` has no RNG of its own to
vary that fixed outcome. To confirm the pin branch (unchanged by this
pass, just moved into the same decision function,
`_check_for_downed_opponent_action()`) was not broken by the refactor, it
was independently re-verified with `SUBMISSION_LIMB_THRESHOLD` temporarily
forced unreachable: all 5 seeds still reach a real pinfall, at the same
`dmg=204.0 -> 218.0` progression already confirmed above, then reverted.
Whether submissions should be reachable at less-than-fully-capped limb
damage in real play is a moveset-tuning question (`MoveDef` damage ratios
across limbs, `ARCHITECTURE.md`'s designated tuning surface), not a code
question — left as an open gauntlet-round gap alongside
`SUBMISSION_LIMB_THRESHOLD`/`defender_rate` themselves, both still
first-pass values.

## Feature: fix the tie-up resolution placeholder

`WrestlerController._process_tie_up()` resolved every single tie-up with a
hardcoded rule: "whichever wrestler entered the tie-up first (lower
player_index...) wins" — in practice `WrestlerA` won every tie-up in the
game, regardless of anything either wrestler did. Already a named Phase 2
gap, and it became directly visible this session: the submission-wiring
live probe above showed all 5 seeds playing out byte-identically, entirely
because of this rule.

The placeholder's own comment already named the intended replacement — "a
stand-in for a reaction-time contest" — and `gauntlet/refs/timings.md`'s
tie-up section backs that up: the reference footage shows a "grapple-contest
reticle UI visible continuously" for at least 1.07s before the clip cuts
away unresolved (a lower bound only, explicitly caveated as not a full
measurement). So the real reference game treats this as an active,
on-screen contest, not an instant lookup.

Built a real interactive mash contest: new `TieUpMinigame` — unlike
`PinMinigame`/`SubmissionMinigame` (each has one automatic side and one
mashing/holding side), this one is symmetric: **both** wrestlers press
`grapple`, and whichever accumulates `PROGRESS_THRESHOLD` (10) qualifying
presses first becomes the grapple attacker. Since it's a shared two-party
contest with no natural single owner, resolution moved off the individual
wrestlers' own `_physics_process()` (which only worked by both wrestlers'
identical timers happening to stay in lockstep) and into `MatchReferee`,
matching the same pattern already established for pin/submission
(`_tick_pin()`/`_tick_submission()`) — both sides' input is read from one
shared tick, not two independent ones. `WrestlerAI` got a rate-limited mash
policy (`_should_press_tie_up()`, same reaction-delay/press-interval shape
as the kickout one) so it presses `grapple` at a human-plausible rate
during the contest, not held every tick.

New `test_tie_up_minigame.gd` (3 cases) confirms the more-frequent presser
wins, a single press alone isn't enough, and the contest is fully
deterministic (no RNG anywhere in `TieUpMinigame` — a pure function of both
sides' press ticks). Full suite: 21/21, 0 errors, 0 failures.

Live 5-seed `--fixed-fps 600` verification: no illegal-FSM-transition
assertions anywhere in any of the 5 runs. In the project's default match
config (`WrestlerA` passive, `WrestlerB` AI-controlled — the same config
every live probe this session has used), `WrestlerB` now wins every tie-up
(`a_progress=0.0 b_progress=10.0`, resolved at tick 83, ~1.4s) —
**flipping** the old bug (a fixed, unconditional `WrestlerA` win) into a
*causally real* one: whoever actually contests wins, and here that's the
only side that ever presses anything. Matches still resolve correctly
end-to-end afterward (grapple → damage → eventual submission win, same
shape as the prior section, just with the winning side now flipped to
match who's actually fighting). Honest note, not smoothed over: this
config still produces identical results across all 5 seeds, for the same
reason already documented above — a fully passive wrestler and a
deterministic AI leave nothing for `match_seed` to actually vary here.
`TieUpMinigame`'s own unit tests (above) already confirm the mechanism
supports either side winning, symmetrically; the live match's one-sided
result is a property of this specific default config, not of the fix.
`PROGRESS_THRESHOLD`, `tie_up_reaction_ticks`, and
`tie_up_press_interval_ticks` are all first-pass values, open to later
gauntlet-round retuning like the kickout/submission constants before them.

## Fix: AI-vs-AI tie-ups were decided by scene order, not contest

README's own "Known Phase 2 gaps" named a real risk: "two identical AI
opponents, same stats, same seed, no tie-breaker, can deadlock in a
mutual-knockout loop." Testing it directly (both wrestlers set `is_ai =
true`, live 5-seed `--fixed-fps 600` probe against real `match.tscn`) found
matches do complete every time — no hang — but every single tie-up was won
by the same wrestler (`WrestlerB`), every seed, by exactly one tick
(`TieUpMinigame` progress at resolution was always `(a=9.0, b=10.0)`, never
closer). Not a coincidence: `WrestlerController._process_free_movement()`
used to force the *opponent* directly into `TIE_UP` via
`opponent.fsm.transition_to(...)`, called from whichever wrestler's own
`_physics_process()` happens to run first in the scene tree (always
`WrestlerA`, first child under `Match`). The forced wrestler's FSM state
changes mid-tick, before its own `_physics_process()` has run — so if it's
later in the scene tree, its `WrestlerAI.poll_input()` sees `TIE_UP`
already in effect and starts counting mash ticks one tick early, every
time. With two AI instances using identical, jitter-free mash timing (no
RNG in that policy, by design), that one-tick head start was the entire
contest.

Fixed in two parts, matching the pattern already used for pin/submission
entry:
- **Entry moved into `MatchReferee`.** Wrestlers now just record intent
  (`_wants_tie_up_this_tick`, mirroring `_kickout_input_this_tick`); a new
  `MatchReferee._try_start_tie_up()` — running after both wrestlers'
  `_physics_process()` for the tick, same reasoning already established for
  `_resolve_pending_hits()`'s deferred-hit queue — decides when to actually
  transition both wrestlers into `TIE_UP`, uniformly, on a tick where
  neither side has already acted. This also keeps the illegal-transition
  guard the old inline version had (both wrestlers must already be in a
  state `WrestlerFSM.LEGAL_TRANSITIONS` allows into `TIE_UP`), just
  relocated to the new call site.
- **`WrestlerAI.setup_jitter(match_seed, player_index)`** applies a small
  (±2 tick), deterministic per-instance offset to `tie_up_reaction_ticks`/
  `tie_up_press_interval_ticks`, derived from `(match_seed, player_index)` —
  not per-tick RNG, so `ReplaySystem` determinism is unaffected. Wired in by
  `match_setup.gd` for any wrestler with `is_ai = true`. Without it, two
  identical AI configs tie on literally every single tie-up even after the
  ordering fix above (confirmed: reran the fix with jitter disabled first,
  saw exact `a_prog == b_prog` ties every time). With it, two AI opponents
  now genuinely diverge per match seed.
- **Explicit, seeded tie-break** (`MatchReferee._break_tie_up_tie()`) for
  the case both sides still cross `PROGRESS_THRESHOLD` on the exact same
  tick — now a real, reachable case rather than a hypothetical, since
  jitter narrows but doesn't eliminate it. Resolved with a seeded coin flip
  (`match_seed` + the current tie-up's tick count), not by which branch an
  `if`/`elif` happens to check first — that was the original placeholder
  bug's own shape, and leaving it implicit here would have just relocated
  it rather than fixed it.

New tests: `test_wrestler_ai_jitter.gd` (3 cases — jitter is deterministic
per `(match_seed, player_index)`, two different `player_index` values
diverge across a range of seeds, jitter never produces a non-positive
interval) and `test_match_referee_tie_break.gd` (2 cases — the tie-break is
deterministic per `(match_seed, tick)`, and both wrestlers can win it across
a range of seeds). Full suite: 26/26, 0 errors, 0 failures.

Live verification, real Godot binary, both wrestlers `is_ai = true`, 5
distinct match seeds (previously-undiscovered bug: the existing probe
pattern's `-- --match-seed=N` CLI flag was never actually read by
`match_setup.gd`, so every earlier "multi-seed" run in this session,
including the original tie-up fix above, silently ran the same seed=1 five
times — harmless for those fixes since they weren't testing seed-driven
variance, but worth naming since it's exactly the kind of stale assumption
this fix depends on getting right; the wrapper `.tscn` now sets `match_seed`
directly as a scene-property override instead):
- All 5 seeds resolved (no timeout, no illegal-FSM-transition assertions),
  with genuinely different match lengths (1107–1226 ticks) — no longer
  byte-identical.
- The winner varies by seed: `WrestlerB` won 3/5, `WrestlerA` won 2/5 — the
  direct confirmation the outcome is no longer pinned to one side by scene
  order.
- Confirmed the default human-vs-AI `match.tscn` config (only `WrestlerB` is
  AI) still resolves correctly after the refactor — unaffected by this fix
  in practice (a passive player never presses grapple), but the entry path
  it depends on changed, so this was checked directly rather than assumed.

`TIE_UP_JITTER_TICKS` (±2) is a first-pass value, same caveat as the other
tuning constants above — open to retuning once this matters for real
gauntlet-round balance rather than just breaking a deterministic tie.

## Feature: a power-tier grapple move, and a hidden attacker/defender bug

Continuing the "one more paired move" pattern from the backbreaker/
piledriver pass: the existing three paired moves (`grapple_suplex`,
`signature_backbreaker`, `finisher_piledriver`) turned out not to be
interchangeable options but a strict momentum-gated priority ladder inside
`WrestlerController._process_grapple_hold()` — `finisher_move` if
`combat.can_finisher()` (momentum >= 100), else `signature_move` if
`combat.can_signature()` (momentum >= 60), else the ungated base
`grapple_move`. There was no rung between the base grapple and signature
tiers, so a fourth `grapple_*.tres` file on its own would have been
unreachable content, the same "no live match currently reaches this"
gap already flagged for the original suplex before referee wiring fixed
it. Making a new move actually playable meant extending the ladder, not
just authoring a clip: added `CombatSystem.POWER_THRESHOLD := 30.0` /
`can_power()`, a new `@export var power_move: MoveDef` on
`WrestlerController`, and one more rung in `_process_grapple_hold()`
between the base grapple and signature checks. `power_bodyslam` fills it —
attacker lifts the defender to a shoulder-height carry (peak ~1.25, well
below the suplex's ~2.4 overhead hold or even the backbreaker's ~1.55) and
slams flat. Deliberately kept the swing angle capped at 90° (never
inverted), the same geometry-bug class the backbreaker pass already caught
once (`grapple_rig.gd`'s class doc: a rotated body's far end sits at
`root_y + BODY_HEIGHT * cos(flip)`, negative once flip passes 90°) — capping
the swing avoids it outright rather than tuning around it. Authored the
same script-driven way as the other three (`Quaternion` composition rather
than hand-typed components, to build correct unit quaternions by
construction instead of by arithmetic care), root-transform-only tracks, no
bone tracks.

**A real bug found while verifying it, not specific to this move:**
`GrappleRig`'s paired clips are authored once against fixed node names —
every existing clip's tracks target the literal `../WrestlerA` (always the
grounded/lifting role) and `../WrestlerB` (always the thrown role), not
"attacker"/"defender". A direct-invocation probe running the new move twice
— once with `WrestlerA` as the real attacker, once with `WrestlerB` — found
the unmodified clip always applied the lifter's motion to whichever node is
literally named `WrestlerA`, regardless of who was actually attacking: with
`WrestlerB` as the real attacker, the clip lifted the *attacker* into the
air and left the defender standing on the mat, exactly backwards. This
isn't new to `power_bodyslam` — it's latent in all three prior clips too —
and it's no longer a hypothetical: this session's earlier tie-up fix made
`WrestlerB` (the AI in the default match config) a genuine, reachable
grapple attacker, not just `WrestlerA`.

Fixed in `GrappleRig`: `begin()` now calls `_play_retargeted()`, which
duplicates the clip's `Animation` resource, rewrites its two wrestler
tracks' `NodePath`s to point at the real attacker/defender nodes for this
call (`WrestlerA`-named track → attacker, `WrestlerB`-named track →
defender), swaps the duplicate into the shared `AnimationLibrary` under the
same name for the duration of the move, and restores the original
afterward. Never mutates the original `Animation` in place — it's one
`Resource` instance shared by every match/replay, the same shared-Resource
hazard `MoveDef`'s own doc comment already flags elsewhere in this
codebase. Confirmed fixed via the same direct-invocation probe, both
attacker/defender directions: the lifter's motion now always follows the
real attacker regardless of which physical node that is, with matching
OpenGL-captured poses either way (see `_apply_root_motion()`'s neighboring
code — root motion itself remains a no-op either way, since no
`root_motion_track` is configured on this project's `AnimationPlayer`, an
existing, unrelated detail this fix didn't touch).

Verified against the real Godot binary:
- New `test_grapple_move_selection.gd` (5 cases: each momentum tier boundary
  selects the right move, and a missing `power_move` falls back to the base
  grapple) plus 2 new `can_power()` boundary tests in
  `test_combat_system.gd`. Full suite: 33/33, 0 errors, 0 failures.
- Direct-invocation OpenGL capture (`xvfb-run --rendering-driver opengl3`,
  same method as the suplex/backbreaker/piledriver passes) at 4 ticks
  through the move, both attacker directions: no bind-pose or negative-
  height invisibility bugs, correct lift/carry/slam posing throughout, and
  (after the fix above) motion correctly follows the real attacker either
  way.
- Live 5-seed `--fixed-fps 600` probe against real `match.tscn` (default
  config, `WrestlerB` AI): `power_bodyslam` is reached and selected in
  every seed at momentum 40–50, sitting cleanly between `grapple_suplex`
  (momentum 4–22) and `signature_backbreaker` (momentum 60) in the observed
  move sequence, with matches still resolving cleanly to a submission win
  and no illegal-FSM assertions.

`power_bodyslam.tres`'s frame/damage/momentum values are a first-pass
estimate, same caveat as every other `MoveDef` constant in this project —
open to retuning once this matters for real gauntlet-round balance. This
brings the paired-move count to 4 of the 18 `ARCHITECTURE.md` scopes (12
grapple + 6 reversal) — 14 remain, all still on `GrappleRig`'s grey-box
frame-count fallback.

## Feature: irish whip, running attacks, and a hidden reversal-window consumer

`WrestlerFSM.LEGAL_TRANSITIONS` already had every edge this needed
(`GRAPPLE_HOLD -> IRISH_WHIP`, `IRISH_WHIP -> [RUN, HIT_REACT]`,
`RUN -> RUNNING_ATTACK`, `RUNNING_ATTACK -> [IDLE, HIT_REACT, DOWN]`) but
`WrestlerController` had zero handling for `IRISH_WHIP` and a dead case for
`RUNNING_ATTACK` (it called `_process_active_move()`, but nothing ever
called `_start_move(RUNNING_ATTACK, ...)` to enter it). `"reversal"` was
read from input every tick and never consumed anywhere, despite
`MoveDef.reversal_window_start/end` and `is_in_reversal_window()` already
existing and being unit-tested in isolation — `strike_jab.tres` even
already had a real window (6-9) waiting on a consumer that never showed up.
`scenes/ring.tscn` had decorative rope meshes but no collision on them at
all. Chose real rope collision + physics rebound over a scripted/timed
abstraction (the option this project would otherwise default to, matching
pin/submission/tie-up's own timer/threshold abstraction style) — a
deliberate scope decision, not a "more work" default.

**The loop, matching what the FSM table already encoded:** attacker whips
the defender into `IRISH_WHIP` (real velocity launched toward the ropes);
the defender physically collides with a rope, rebounds
(`velocity.bounce(normal) * IRISH_WHIP_REBOUND_DAMPING`), and the FSM
legally carries them into `RUN`; a fixed-tick autopilot phase
(`IRISH_WHIP_RETURN_TICKS`) steers them back toward the *original attacker*
with real `RUN_SPEED` velocity rather than handing control back
immediately (which would let normal movement-input processing stomp the
rebound's velocity the very next tick); once in range, a `strike` press
fires `RUN -> RUNNING_ATTACK`, resolving through the same
`_process_active_move()` path `STRIKE` already uses. No new input action —
holding `run` while resolving a grapple in `_process_grapple_hold()` whips
instead of the normal power/signature/finisher-tier resolution.

**Reversal**, for the first time, actually reads
`reversal_window_start`/`end`: the target of an in-flight `STRIKE` or
`RUNNING_ATTACK` can press `reversal` while the attacker's move is inside
its own reversal window to cancel the incoming hit, force the attacker into
`HIT_REACT`, and keep the move's momentum as a small comeback reward — not
a full counter-move system, just negating the hit. `MOVE_EXEC` (a
grapple move resolved via `GrappleRig`) is deliberately excluded:
`_resolve_grapple_move()` enters and resolves `MOVE_EXEC` synchronously
within one `_physics_process()` call, no ticks pass in between, so by the
time a referee tick runs, a grapple-driven `MOVE_EXEC` is already over —
there's no multi-tick window for a reversal to observe without restructuring
how grapple moves resolve, which is out of scope here.

**Scene-order bias, a third time this session:** reversal's outcome
depends on reading the *opponent's* same-tick state
(`_active_move`/`_move_ticks_remaining`), the same shape already fixed
twice this session (tie-up entry, pending-hit resolution) by deferring to
`MatchReferee`, which runs after both wrestlers' own `_physics_process()`
each tick. Each wrestler only captures `_wants_reversal_this_tick` intent
during its own tick (in `_process_free_movement()` for a free-standing
wrestler, and — a detail easy to miss — also in `_process_grapple_hold()`'s
non-attacker early-return, since a grapple's defender sits in
`GRAPPLE_HOLD`, not a free-movement state, while the paired move plays);
`MatchReferee._check_for_reversal()` checks both wrestlers after both have
acted and applies it. Running-attack triggering stays wrestler-local — only
the rebounding wrestler is ever in `RUN` in this flow, so there's no
symmetric scene-order race to fix there the way there was for tie-up entry.

Building the direct-invocation live probe surfaced a real bug in the
probe itself worth naming honestly: an early version wrote
`_wants_reversal_this_tick` directly from the probe's own coroutine,
between physics frames — which raced wrestler A's own
`_process_free_movement()` (reading real, always-`false` `Input` state in
headless mode) and got silently clobbered before `MatchReferee` ever saw
it, so the reversal never fired. Driving the real `Input.action_press()`
path hit the same wall (likely a physics-tick vs. input-processing cadence
mismatch under `--fixed-fps` headless). Fixed by calling
`referee._check_for_reversal()` directly from the probe at the moment the
window opens, rather than racing the engine's own scheduled call to it —
the move/FSM state being checked (wrestler B's real, physics-driven
`RUNNING_ATTACK` progress) stayed entirely live; only the moment the
referee's own check function ran was manually triggered.

Verified against the real Godot binary:
- New `test_running_attack_selection.gd` (5 cases: fires when in range with
  strike pressed, and each individual gate — no strike, out of range, no
  `running_attack_move`, unhittable opponent — correctly blocks it) and
  `test_match_referee_reversal.gd` (4 cases: reverses inside the window,
  does not outside it, does not without reversal intent, does not out of
  range). Full suite: 42/42, 0 errors, 0 failures.
  (Both new test files needed `add_child()` on their `WrestlerController`
  instances, not just `auto_free()` — `CharacterBody3D` defers
  `global_position` to the physics server, which only exists once a node
  is actually inside a `SceneTree`; outside the tree, `global_position`
  writes silently no-op, discovered when a "does not fire out of range"
  test failed because the position change never took effect.)
- Live direct-invocation probe inside a real `match.tscn` context (real
  ring collision, real referee, `WrestlerB` still genuinely AI-controlled):
  attacker forced into `GRAPPLE_HOLD` and whipped via
  `_process_grapple_hold({"run": true})` — everything downstream ran for
  real. Position/velocity trace showed a genuine physical rebound (not a
  teleport): launched at 9.0 m/s, climbed to ~2.1m by tick 10, bounced
  around tick ~17 near the rope's 3.1m collider, then RUN_SPEED-steered
  back at exactly -7.0 m/s. `WrestlerB` (AI) pressed `strike` on its own
  once back in range — confirming the existing distance-based opportunistic
  strike logic already covers landing a running attack with *no* AI code
  changes needed, since `RUN` was already in `poll_input()`'s allowed-state
  gate. The hit landed cleanly at tick 39 with no illegal-FSM assertions in
  the no-reversal trial; in the reversal trial, arming reversal at
  frame_offset 7 (inside `running_attack_clothesline.tres`'s 7-12 window)
  correctly cancelled the hit, transitioned the attacker to `HIT_REACT`
  instead of landing, and credited the reverser 10.0 momentum — no
  `MOVE_LANDED` signal fired at all.
- Regression check: re-ran the earlier power-tier-reachability probe (5
  seeds, default match config, unrelated to this feature) unchanged —
  identical `LANDED`/`MATCH_WON` sequences and tick counts to before this
  change, confirming the shared code paths this touched
  (`_process_free_movement()`, `_process_grapple_hold()`) didn't disturb
  normal play. (First attempt at this regression probe accidentally
  replaced `match_setup.gd`'s own script on `match.tscn`'s root node
  instead of wrapping it — the same mistake this session's own history
  already flagged once before — caught by an all-seeds 20000-tick timeout,
  fixed by wrapping instead of replacing.)

`IRISH_WHIP_LAUNCH_SPEED` (9.0), `IRISH_WHIP_REBOUND_DAMPING` (0.85),
`IRISH_WHIP_RETURN_TICKS` (45), and `running_attack_clothesline.tres`'s
frame/damage/momentum/reversal-window values are all first-pass —
`gauntlet/refs/timings.md` explicitly marks reversal-window length and
ring-crossing run speed "pending" (no reference footage found), so none of
this is cited, just chosen to land somewhere contested rather than
degenerate. Confirm/retune later against real reference capture, not by
feel. Honest gaps, not smoothed over: the AI never *initiates* a whip
(never presses `run` during its own grapple decision) and never attempts a
reversal — both reachable-but-basic-AI gaps, consistent with how
`TIE_UP_JITTER_TICKS` was flagged earlier. Grapple-move (`MOVE_EXEC`)
reversal isn't reachable either, for the structural reason described above
(synchronous resolution, no multi-tick window) — only `STRIKE` and
`RUNNING_ATTACK` are.

## Feature: AI whip and reversal decisions

The irish whip feature above deliberately scoped the AI out: `WrestlerAI.
poll_input()` never set `"run": true` during its own `GRAPPLE_HOLD` (so it
never whipped) and never set `"reversal": true` (so it never attempted a
reversal) — confirmed directly: `poll_input()` had no `GRAPPLE_HOLD` case at
all, falling through the generic `if not controller.fsm.is_in([IDLE,
LOCOMOTION, RUN]): return {}` guard, and nothing in the free-movement branch
ever set `"reversal"`.

**Whip decision:** a new `GRAPPLE_HOLD` case in `poll_input()`, attacker-only
(mirrors `WrestlerController._process_grapple_hold()`'s own early return for
the non-attacker side — the defender has nothing to press mid-grapple, and
grapple-move (`MOVE_EXEC`) reversal is structurally unreachable regardless,
per the base feature's own writeup). Never whips once
`combat.can_power()` is already true — spending a grapple on a whip (no
direct damage) instead of the stronger power/signature/finisher escalation
would waste earned momentum. Below that threshold, a seeded coin flip
(`whip_chance`, default 0.3) deterministic per `(match_seed, player_index,
_grapple_attempts)` — a new per-instance counter, incremented each grapple
attempt, giving each one its own reproducible-but-varying roll rather than
repeating the same outcome all match (same shape as
`MatchReferee._break_tie_up_tie()`'s `match_seed * 4096 + tick` seeding,
keyed off an attempt counter since a whip decision is one-shot per grapple,
not per-tick).

**Reversal decision:** a new per-tick check in the free-movement branch
reads the opponent's `_active_move`/`fsm.current_state`/
`_move_ticks_remaining` (already public fields) and, when the opponent is
in `STRIKE` or `RUNNING_ATTACK` with the computed frame offset inside
`is_in_reversal_window()`, tracks how long the window has been open. Only
presses `"reversal"` once that exceeds `reversal_reaction_ticks` (default
2) — the same reaction-delay shape as `kickout_reaction_ticks`/
`tie_up_reaction_ticks` (a stand-in for human reaction time), sized small
on purpose: existing windows are only 4-6 ticks wide (`strike_jab.tres`
6-9, `running_attack_clothesline.tres` 7-12), so the AI can plausibly still
land it before the window closes, not so it's guaranteed. A real but
imperfect response, not a trivial dominant strategy.

**A real bug found by turning this on, not introduced by it:** the first
live AI-vs-AI probe hung on 4 of 5 seeds (20000-tick timeout, no match
ever completing) once whips started happening. Instrumented position/state
logging traced it to `scenes/ring.tscn`'s rope `CollisionShape3D`s: sized
to match only the *visual* rope height (0.25-1.45) when they were added,
which was never actually tested against a wrestler at anything but a
freshly-reset Y position. Live play found wrestlers can settle at a
noticeably drifted Y position after certain paired-move hit-reactions
(observed as low as -0.5) — the paired clips' final keyframes aren't
necessarily a standing pose, and nothing resets root height afterward (a
pre-existing gap this pass doesn't fix at the source, just works around).
A wrestler whipped from that drifted height flew straight underneath the
rope collider forever — confirmed via a direct position/velocity trace
showing X growing unbounded tick after tick while Y stayed pinned at the
drifted value. Fixed by making the collider generously tall (8.0m,
centered on the rope's existing y=0.85 anchor) rather than chasing the
exact drift range. All 5 seeds resolved cleanly afterward.

Verified against the real Godot binary:
- New `test_wrestler_ai_whip.gd` (3 cases: never whips at/above
  `POWER_THRESHOLD`, deterministic per `(match_seed, player_index,
  attempt)`, both outcomes occur across a range of attempts — the direct
  regression guard against an always-on/always-off degenerate roll) and
  `test_wrestler_ai_reversal.gd` (4 cases: no press before the reaction
  delay elapses, presses once past it inside the window, resets when the
  opponent leaves the move state, never presses outside the window at
  all). Full suite: 49/49, 0 errors, 0 failures.
- Live AI-vs-AI probe (both wrestlers `is_ai = true`, matching the method
  established for the earlier tie-up work), 5 seeds, `--fixed-fps`: whips
  happened in 4/5 seeds (0-2 per match), reversals landed in 3/5 seeds,
  normal power/signature/finisher escalation happened in all 5 — not
  degenerate either direction. All 5 matches resolved cleanly (no
  illegal-FSM assertions) after the rope-collider fix above.
- Regression check against the *default* human-vs-AI `match.tscn` config
  (the baseline used throughout this session): match length and exact
  landed-move sequence changed from before this pass (e.g. seed 1: 970 ->
  1168 ticks) — traced this down before accepting it, since a silent
  length change is exactly the kind of thing worth double-checking rather
  than shrugging off. Confirmed it's the AI legitimately choosing to whip
  the passive `WrestlerA` sometimes now (previously impossible), not a
  bug: `WrestlerA` gets thrown, has no AI/reversal/running-attack logic of
  its own (passive), settles somewhere near `WrestlerB` once the whip's
  return-autopilot phase ends, and `WrestlerB` re-approaches and strikes
  again before resuming its normal escalation — a real, expected behavior
  change, not a regression, and both wrestlers still resolve to a clean
  submission win with no errors either way.

`whip_chance` (0.3) and `reversal_reaction_ticks` (2) are first-pass values,
same caveat as every other tuning constant in this project —
`gauntlet/refs/timings.md` has no whip-decision or reversal-reaction-time
citation to tune against yet. This closes the "AI never initiates a whip or
attempts a reversal" gap the base feature flagged; the AI still doesn't
attempt a grapple-move reversal specifically, but per that feature's own
writeup, no wrestler (human or AI) can — it's structurally unreachable.

## Feature: a paired reversal-counter animation, and a physics-capsule bug it exposed

Continuing the "one more paired move" pattern: reversal previously just
snapped the countered attacker straight to `HIT_REACT` with no distinct
visual — a real, working mechanic (see the base feature above) with no
payoff to look at. `reversal_counter` fills that in: the reverser braces
and shoves, the countered attacker stumbles backward and dips toward the
mat before recovering, authored the same script-driven way as the other
four paired clips (`Quaternion` composition, root-transform-only tracks).
Unlike those four, there's no fixed "attacker"/"defender" MoveDef slot for
it — a reversal can be thrown by either wrestler against either move type —
so `MatchReferee._apply_reversal()` now calls the *reverser's own*
`GrappleRig` reference directly (reverser in the "attacker"/lifter role,
countered wrestler in the "defender"/thrown role), the same
`GrappleRig.begin()` entry point every other paired move already uses.
Finalizing `HIT_REACT`/momentum now waits for `grapple_finished` (the same
async shape `_process_grapple_hold()`/`_on_grapple_finished()` already use)
instead of resolving immediately — added `MatchReferee._reversing`, guarding
`_check_for_reversal()` from re-triggering on a later tick against the same
still-`STRIKE`/`RUNNING_ATTACK`-state attacker before the animation finishes
(would otherwise hit `GrappleRig.begin()`'s "already active" assert on the
very next referee tick).

**A real bug found live, not introduced by the content itself:** the first
AI-vs-AI probe with this move wired in hung on 2 of 5 seeds, always right
after a reversal landed. Instrumented per-tick logging during the
`HIT_REACT` window found the countered wrestler drifting ~0.74m downward in
Y over 20 ticks — with `velocity` reading exactly `(0,0,0)` on *every
single tick* of the drift, ruling out the first, more obvious suspect
(leftover velocity from the whip-return autopilot or a rope bounce, which
got fixed anyway — see below). The real cause: this clip's original final
keyframe left the countered wrestler's rotation tipped ~90° (representing
"knocked flat"), and paired clips retarget directly onto the
`CharacterBody3D` root, so that rotation carries the wrestler's own
collision *capsule* along with it — tipped that far, the capsule partly
submerges in the floor collider once physics resumes, and Jolt's
de-penetration response drags the whole body downward hunting for a new
resting position, exactly matching the observed zero-velocity drift.
Fixed by having the final keyframes recover back toward upright (peaking
near -90° mid-fall, same as `power_bodyslam`'s own momentary peak, but
settling around -30° by the end) rather than staying tipped over — the
same "peak-then-recover" shape `power_bodyslam` already used safely,
which this draft's tail hadn't followed.

**A second, real but ultimately unrelated bug fixed along the way:**
while chasing the above, found `WrestlerController._start_move()` (backing
`STRIKE`/`MOVE_EXEC`/`RUNNING_ATTACK`/`HIT_REACT`) never reset `velocity`
on entry — any of those states can be entered with stale velocity still
sitting on the body from whatever came before (most concretely, the
whip-return autopilot's `RUN_SPEED` steering, or a rope bounce's
`velocity.bounce(normal)`, which can carry a small off-axis component if
the collision isn't a clean face hit), silently consumed by
`move_and_slide()` on every subsequent tick in a state that never manages
velocity itself. Didn't turn out to be this bug's cause (velocity was
confirmed zero throughout), but it's a real latent hazard independent of
the animation fix — fixed by zeroing `velocity` in `_start_move()` itself,
and kept even though the specific hang it was first suspected of causing
turned out to have a different root cause.

Verified against the real Godot binary:
- Extended `test_match_referee_reversal.gd` with
  `test_reverses_via_paired_animation_when_grapple_rig_present` (4 cases
  covering the no-`grapple_rig` synchronous fallback already existed; this
  adds the async path: `_reversing` is true and the attacker hasn't moved
  to `HIT_REACT` yet immediately after `_check_for_reversal()`, then
  resolves correctly once `grapple_finished` fires). Full suite: 50/50, 0
  errors, 0 failures.
- Direct-invocation OpenGL capture (same method as every prior paired-move
  pass), both reverser-identity directions: clean posing throughout, no
  bind-pose or invisible-limb bugs, matching motion regardless of which
  wrestler reverses (confirming `_play_retargeted()`'s fix from the
  power-tier pass still holds here too).
- Live AI-vs-AI probe, 5 seeds, `--fixed-fps`: reversals landed in 3/5
  seeds, all 5 matches resolved cleanly to a submission win with no
  illegal-FSM assertions and no hangs, after both fixes above.
- Regression check against the default human-vs-AI `match.tscn` config:
  same clean resolution as before this pass (submission win, ~1150-1270
  ticks depending on seed), confirming the `_start_move()` velocity-reset
  change didn't disturb normal play.

This brings the paired-move count to 5 of the 18 `ARCHITECTURE.md` scopes
(12 grapple + 6 reversal) — 13 remain. `reversal_counter.tres`'s frame data
is a first-pass placeholder like every other `MoveDef` constant in this
project; it's cosmetic-timing-only here since `_apply_reversal()` doesn't
read its damage/momentum fields at all (the reversed move's own momentum is
what the reverser keeps, per the base feature).

## Fix: four defects a real capture showed, and the one that wasn't a bug

A 15-second AI-vs-AI capture reviewed on video turned up four complaints —
the wrestlers start facing away from each other, they never grapple, they
"point at each other," one "clichés into a fall to the mat," and one partly
sinks into the ring. Chasing each one against the running engine (a live
instrumented probe over 6 seeds, plus frame-stepped OpenGL captures) found
three real bugs, one already-documented placeholder, and one confidently-
argued diagnosis that measurement flatly disproved.

**The wrong one, recorded because it nearly shipped.** The obvious cause for
"pointing" looked like `STATE_ANIMATIONS`: the table asks for `Idle`, `Walk`,
`Sprint`, `Push` and `Crouch_Idle`, and parsing `wrestler_base.glb`'s JSON
chunk directly shows the library containing `Idle_Loop`, `Walk_Loop`,
`Sprint_Loop`, `Push_Loop`, `Crouch_Idle_Loop`. Since `_build_animation_tree()`
skipped a missing clip with a bare `continue`, that would have silently
de-animated IDLE/LOCOMOTION/RUN — most of a match's runtime — which fit the
symptom exactly. It is also wrong: Godot's glTF importer strips the `_Loop`
suffix on import (it marks the clip as looping), so all 18 mappings resolve.
Writing the guard test *before* the fix is what caught it — the test passed
on the unmodified code. `tests/test_state_animations.gd` is kept as the
regression guard, and the silent `continue` is now a `push_error()`, since
the failure mode it hides is real even though it wasn't happening here.

**1. Spawn facing (real).** `match.tscn` had `WrestlerA` at `(-1.5,0,0)` with
an identity basis (forward `-Z`) and `WrestlerB` at `(+1.5,0,0)` yawed 180°
(forward `+Z`), while their separation runs along **X** — both perpendicular
to the line between them. Measured live: forward dotted with the direction to
the opponent was exactly `0.0` on tick 1. Nothing corrected it, because
`_process_free_movement()` only called `look_at()` inside
`if direction.length() > 0.1`, aiming at the *movement* vector, and hits and
tie-ups gate on distance with no facing term. Fixed by rotating both spawn
transforms to face along X, and by adding
`WrestlerController._turn_toward_opponent()` — a fixed-rate yaw toward the
opponent on any tick with no movement input, stepped per physics tick rather
than by wall clock so `ReplaySystem` determinism is unaffected. Both spawns
now measure `1.0`.

**2. "They never grapple" (not a bug — a legibility problem).** The
instrumented run shows the opposite of what the video suggests: tie-up at
tick 45, `GRAPPLE_HOLD` at 120, then six completed paired moves (suplex ×3,
bodyslam ×2, backbreaker) before a submission finish. They grapple
constantly. What's missing is that the FSM stays in `GRAPPLE_HOLD` for the
whole throw and `GRAPPLE_HOLD` maps to the `Interact` placeholder clip, so
both wrestlers hold a one-armed reaching pose — which is also the literal
source of complaint 3, "they point at each other." The paired clips carry
only `position_3d`/`rotation_3d` tracks on the two root nodes (by design, see
`grapple_rig.gd`'s header — an earlier attempt at bone tracks left every
un-animated bone stuck in bind pose), so a suplex moves the bodies through a
correct arc while the skeletons never do anything grapple-shaped. Left as-is:
this is the 13-remaining-paired-moves content gap, not a logic fault.

**3. "Clichés into a fall to the mat" (working as coded).** `DOWN` and
`PIN_DEFENDER` map to `Death01`. Already flagged as a placeholder above;
unchanged this round.

**4. Sinking into the ring (real, three compounding causes).** Measured
before the fix: the defender spent **1536 of 1800 ticks** off the mat, and
the post-whip low point was **y = -0.50**.
- *The mat wasn't at y=0.* The ring `Floor` box is 0.2 thick centred at the
  origin, putting its top surface at `y = +0.1`, while the wrestler capsule's
  bottom — the feet — sits at the body origin `y = 0`. Everything that placed
  a wrestler at `y=0` (spawns, `GrappleAnchor`, every baked paired-move
  position track) put it 0.1 m under the mat. Fixed with a single
  `position = Vector3(0, -0.1, 0)` on the `Ring` root, which moves floor,
  ropes, colliders, posts and apron together and makes `y = 0` mean "standing
  on the mat" everywhere.
- *Paired clips left the body rotated.* `grapple_suplex` ends with the thrown
  wrestler at **pitch 90°**, and the collision capsule is rigidly attached to
  the `CharacterBody3D` — so an upright capsule ends up lying horizontal, half
  of it below the mat, and the floor depenetrates it upward by exactly one
  radius. Confirmed live: the defender rose from `y=0` to `y=0.400127` over
  three ticks with **zero velocity**, contact normal straight up, collider
  named `Floor`. `GrappleRig._level_bodies()` now rebuilds both bases from
  yaw alone before resuming physics — lying down is a *pose* (DOWN's clip),
  never a body orientation. README already records this same mechanism biting
  `reversal_counter`, where it was worked around by re-authoring that one
  clip; this handles it for every clip including the unwritten ones.
- *Nothing ever pulled anyone back down.* `move_and_slide()` ran every tick
  but `velocity.y` was never written anywhere in the codebase — there was no
  gravity at all — so any vertical displacement was permanent. That is why
  the older post-whip drift persisted instead of self-correcting.
  `_apply_gravity()` now applies Godot's default 9.8 m/s² whenever the body
  is off the floor. Paired moves are unaffected, since `GrappleRig._suspend()`
  disables `_physics_process` on both bodies for the duration.

Also fixed alongside: `GrappleRig._separate_bodies()` pushes the pair apart to
their combined capsule radii plus a 0.15 m margin before physics resumes — 4
of the 5 paired clips finish closer together than one capsule diameter
(`finisher_piledriver` ends 0.14 m apart, `signature_backbreaker` 0.28 m).
Exact tangency was measured to be insufficient on its own: at precisely 0.8 m
the defender still climbed to `y=0.4`, because `move_and_slide()` treats the
shallow upper part of the attacker's lower capsule cap as walkable floor.

Verified against the real Godot binary: 58/58 unit tests pass (8 of them new,
across `test_state_animations.gd` and `test_wrestler_facing.gd`, both with
zero orphans); 6 seeds (1, 2, 3, 5, 7, 11) all complete with zero script
errors and a min Y of -0.026 m; off-mat ticks dropped from 1536 to ~254, and
those remaining are legitimate mid-throw airborne arcs. A fresh 1280×720
OpenGL capture shows the pair squared up and standing on the mat at tick 0,
and suplexes that read as throws.

**Still open, named rather than quietly dropped:** `GrappleRig._align_to_anchor()`
teleports both wrestlers to the anchor — the world origin — for every paired
move, wherever they were standing. Fixing it means making the paired clips'
position tracks relative to the anchor instead of absolute in `Match` space,
which is a change to the animation authoring convention rather than a code
fix.

## Fix: the rig was mounted backwards, and grapples had no poses

A second video review of the same capture still reported no facing, no
grappling, "one keeps falling whilst the other one is pointing," intermittent
stacking, and — the useful detail — *"when the other falls I don't see the
attacker hitting him or lifting him up."* Three real causes, all confirmed
against the running engine and against rendered frames.

**The measurement lesson first, because it caused a wrong "fixed" claim.**
The previous round reported facing solved on a measured
`forward · to-opponent = 1.0`. That number was correct and the conclusion was
wrong: it measures the `CharacterBody3D` node, and the *rendered character*
disagreed with the node by 180°. A transform-space assertion cannot verify
what the camera sees. Anything about how the game *looks* now has to be
checked by opening rendered frames.

**1. The character model faced backwards.** Parsing
`assets/characters/wrestler_base_root_motion.glb` directly, the rig's own
forward-locomotion clips translate its `root` node along **+Z**: `Walk_Loop`
`dZ=+1.3`, `Jog_Fwd_Loop` `dZ=+5.0`, `Sprint_Loop` `dZ=+5.5`, all with
`dX=0`. Godot treats **-Z** as forward, which is what every `look_at()` and
`-basis.z` in this project assumes. `scenes/wrestler.tscn` had no
compensating rotation on `CharacterModel`, so aiming a wrestler at his
opponent rendered him facing exactly away — visible in the capture as both
wrestlers extending an arm *outward, past each other* during a tie-up, and as
the "attacker" standing pointing away from the man he had just thrown. Fixed
with a 180° yaw on `CharacterModel`, guarded by
`tests/test_wrestler_model_orientation.gd` so it doesn't get tidied away.

**2. Both roles played the same clip through a grapple.** Paired clips
animate only the two root transforms, and the FSM stays in `GRAPPLE_HOLD` for
a whole rig-driven move (`MOVE_EXEC` never fires — confirmed live), where
`STATE_ANIMATIONS` mapped both wrestlers to the `Interact` one-armed reach.
So the attacker did an idle gesture while the victim's rigid body arced past
him: mechanically a suplex, visually nobody grappling anybody. Added
`ATTACKER_STATE_ANIMATIONS` / `DEFENDER_STATE_ANIMATIONS` overrides on top of
the shared table — attacker `PickUp_Table` (a real bend-and-lift), defender
`Death01` (limp) — resolved through `clip_for_state()` and applied by
pointing the state-machine node at the right clip just before travelling.
Each wrestler builds its own `AnimationNodeStateMachine`, so this is
instance-local and needs no duplicated transition edges;
`MatchReferee._resolve_tie_up()` already assigns `_is_grapple_attacker`
before transitioning either FSM, so the role is known when the signal fires.
`TIE_UP` also moved from `Interact` to `Push`, a two-armed shove that reads
as a collar-and-elbow lock-up.

**3. Every paired move teleported the pair to ring centre.**
`GrappleRig` aligned both wrestlers onto `GrappleAnchor`, which has no
transform override in `match.tscn` and therefore sits at the world origin.
`_compute_pair_transform()` now builds a per-call frame at the pair's own
midpoint, yawed along the attacker's facing and clamped inside the mat (a
suspended body ignores collision for the clip's duration, so a throw started
against the ropes would sweep through them). `_play_retargeted()` bakes that
frame into the duplicated clip's keys — positions by the transform, rotations
by its yaw — so the animation doesn't drag the pair back to the origin on its
first frame. Baking into the copy the rig already duplicates keeps playback
deterministic and avoids a post-animation hook that would have to run after
the `AnimationPlayer` child updates, which node order doesn't give us.

Verified against the real Godot binary: 69/69 unit tests pass (11 new across
`test_state_animations.gd`, `test_wrestler_model_orientation.gd` and
`test_grapple_rig_placement.gd`, all with zero orphans); seeds 1, 2, 3, 5, 7
and 11 all complete with zero script errors and no Y regression (min
-0.026 m, off-mat ticks unchanged at ~250-300, all mid-throw arcs). And
this time **checked on the pixels**: a fresh 1280x720 capture shows a genuine
collar-and-elbow tie-up with hands meeting and feet braced, an attacker bent
under the victim mid-lift, and moves playing where the wrestlers stand.

**Still the real gap:** these are borrowed single-character clips, not two
rigs gripping each other. Genuinely interlocked paired animation — hands on
the opponent, weight transferring between them — still needs bone tracks
authored in Blender against two rigs, which is the same content gap as the
13 unwritten paired moves. `grapple_rig.gd`'s header records why bone tracks
can't simply be added to the existing clips.

## Feature: grip IK, so the hands actually land on the opponent

The paired grapple clips animate only the two root transforms, and each
wrestler's skeleton is posed by its own single-character clip, which has no
idea another body exists. So an attacker performed a lifting motion *near*
the defender and never touched him — the "I don't see the attacker hitting
him or lifting him up" complaint, which no amount of clip-swapping fixes.

Two `SkeletonIK3D` chains per wrestler (`upperarm_* -> hand_*`) now pull the
hands onto the opponent while gripping. `SkeletonIK3D` derives from
`SkeletonModifier3D`, so it runs *after* the `AnimationMixer` writes the pose:
the clip supplies the body, IK places the arms on top. Contact is therefore
emergent, and holds for every move including the 13 paired clips still
unwritten, instead of being keyframed one clip at a time. The rig is built at
runtime next to `_build_animation_tree()`, for the same reason that is —
derived from the bone names rather than drifting from them, and no editable
children needed on the instanced `.glb`.

Targeting: a squared-up wrestler grips the opponent's `spine_03` (upper
chest); a lifting attacker grips `pelvis` instead, because mid-throw the
victim's chest is overhead and behind and reaching for it puts the arms
nowhere useful. Each target is *clamped* onto its arm's reach sphere rather
than rejected when out of range — measured, an arm spans 0.547 m while the
paired clips hold the two bodies 0.8–1.2 m apart, so a hard reach test never
engages at all. Clamping gives the honest in-between: arms fully extended
toward the opponent when he's beyond reach, hands genuinely on him once he
isn't. Blend ramps by a fixed step per physics tick, never a wall-clock lerp,
so `ReplaySystem` determinism is unaffected.

### Three engine traps this hit, all worth knowing

- **`TwoBoneIK3D` does nothing on this build.** It is the modern,
  non-deprecated node and was the first choice. In an isolated three-bone
  skeleton with the chain resolved, the target set, `influence` at 1 and
  `active` true, the tip bone never leaves its rest pose. `SkeletonIK3D`
  lands the same tip within 0.005 m of the same target. Hence the deprecated
  node.
- **`Skeleton3D.get_bone_global_pose()` returns the *pre-modifier* pose.** A
  custom `SkeletonModifier3D` that demonstrably rotates a bone still reports
  its rest position through that call, while a `BoneAttachment3D` on the same
  bone reads the real, post-modifier position. This very nearly buried the
  whole approach: it made a working modifier look broken. Measure modifier
  output with a `BoneAttachment3D`, or by rendering.
- **`BoneAttachment3D` deadlocks against an IK modifier on the same
  skeleton.** Fine for the isolated diagnosis above; adding one to a wrestler
  that has grip IK hangs the process. So the unit tests cover the rig and the
  targeting maths only, and the pose itself is verified by rendering.

Also: configure `root_bone`/`tip_bone` *before* adding the `SkeletonIK3D` to
the tree. Each assignment rebuilds the solver chain immediately, so setting
them on an already-parented node makes the first one resolve the other end to
`-1` and log `build_chain` errors every frame while doing nothing.

Verified against the real Godot binary: 82/82 unit tests pass (13 new, zero
orphans); seeds 1, 2, 3, 5, 7 and 11 all produce **identical** match outcomes
to the build without IK — same winners, same finishes, same min Y (-0.026 m),
same off-mat tick counts — confirming this is presentation-only and cannot
change a match. And checked on the pixels: close-up renders show the hands
interlocked in a tie-up and the attacker's arms wrapped round the victim's
waist during a lift, where the same frames without IK show arms hanging in
the clip's own pose.

**Still not a full two-body performance.** IK places the hands; it doesn't
produce weight transfer, counter-balance, or a defender who grips back.
Genuinely interlocked paired animation remains the content gap, and is the
same work as the 13 unwritten paired moves.

## Feature: real bone-level paired performance, stitched from the clip library

The gap the section above ends on — "IK places the hands; it doesn't produce
weight transfer, counter-balance, or a defender who grips back" — is closed
for the five existing paired moves. `paired_moves.tres` used to be the whole
performance: two `position_3d`/`rotation_3d` tracks per move on the two
`CharacterBody3D` roots, with each skeleton independently playing a borrowed
solo clip (`PickUp_Table` for the attacker, `Death01` for the defender) that
had no idea another body existed. Now every move has an authored, per-role,
full-body pose track: 55 bone rotations plus the pelvis translation, keyed
through the throw.

### Why pose-stitching, and not Blender

Blender is not installed here, and installing it would not have helped with
the part that is actually hard. Hand-animating 18 moves × 2 roles × 65 joints
is the work; the file format is not. The rig already ships **43 CC0 clips**,
which between them contain almost every pose a wrestling throw needs — a
crouch-and-drive (`Push`), a load (`PickUp_Table`), an overhead extension
(`Sword_Attack`), an airborne body (`Jump`), a limp one (`Death01`), an
impact (`Jump_Land`). So poses are *sampled* out of those clips, at measured
times, and sequenced.

Two files, mirroring the `MoveDef` split between tuning data and code:

- **`game/resources/animations/paired_recipes.gd`** — the tuning surface. Per
  move, per role, a list of `{"t": <time in the output clip>, "clip": <source
  clip>, "at": <time to sample it>, "bones": {<per-bone Euler nudges>}}`. The
  file header carries the measured table of which `at` values in which clips
  give which pose, so a retune is a two-number edit, not a search.
- **`game/tools/anim/build_paired_poses.gd`** — the generator. Run
  `godot4 --headless -s res://tools/anim/build_paired_poses.gd` from `game/`.
  It derives its track list and paths from a real clip on the rig rather than
  hardcoding them, evaluates every rotation track and the pelvis position
  track of each source clip at `at`, applies the recipe's offsets, and writes
  one key per bone per beat. Output is
  **`game/resources/animations/paired_poses.tres`**, committed, and
  byte-identical across runs.

Every pose in the result is a real frame of real animation; the recipe only
chooses and sequences them. That is what keeps them human-looking without a
single hand-typed quaternion.

### The constraint that shaped the design

**Two `AnimationMixer`s must never write the same `Skeleton3D`.** So the
generated bone tracks cannot live in `paired_moves.tres` alongside the root
tracks — that clip is played by the `AnimationPlayer` on `Match`, and each
wrestler's own `AnimationTree` already owns its skeleton. Instead each move
becomes three clips:

```
grapple_suplex             paired_moves.tres  -> the two root transforms, on Match
grapple_suplex__attacker   paired_poses.tres  -> bone tracks, on wrestler A's own tree
grapple_suplex__defender   paired_poses.tres  -> bone tracks, on wrestler B's own tree
```

`paired_poses.tres` is registered as a named library on each wrestler's
`AnimationPlayer` at `_ready()`, so clips resolve as
`paired/grapple_suplex__attacker`. `GrappleRig.begin()` starts both halves on
the same physics tick and the generator gives them the same length as the
root clip, so they stay in sync with no new synchronisation machinery. A move
with no recipe resolves to `""` and falls back to the old borrowed clip, so
this degrades rather than breaks.

### Two live bugs the measurements exposed

Neither was visible without instrumenting the running match, and one of them
was a defect in what shipped last round.

- **Grip IK was frozen for the entire duration of every paired move.**
  `GrappleRig._suspend()` calls `body.set_physics_process(false)` on both
  wrestlers — and `_update_grip_ik()` was being driven from the controller's
  `_physics_process`. So the IK targets and the blend weight froze at their
  last tie-up values the instant a grapple started, which is precisely when
  they need to track. Measured: the defender's blend sat pinned at `1.00` for
  a whole suplex. `GrappleRig` now drives `update_paired_presentation()` on
  both bodies from its own `_physics_process` while a move is active; the
  same blend now ramps `1.00 -> 0.00` across the throw as intended. The grip
  IK from the previous section never actually tracked an opponent
  mid-grapple until this fix.
- **Every throw ended with the victim 0.55 m under the mat.** Measuring the
  defender's basis at the end of a suplex gave `Y = (0.00, 0.01, -1.00)` — a
  90° face-down pitch that the trajectory never undid. Because the model's
  origin is at its **feet**, a body pitched flat at root `y = 0` hangs its
  entire length below the mat, until `_level_bodies()` snapped it back a tick
  after the clip finished. That is the "he partly sinks into the ring" report.
  Fixed as content, in `paired_moves.tres`: for every wrestler whose position
  track peaks at `y >= 0.30`, the rotation keys at and after landing are set
  back to that track's first key. Quaternion shortest-arc interpolation makes
  this *continue* the rotation to a full 360° rather than reversing it, so
  the flip still reads as a flip. The victim's pelvis now ends at `+0.06`.

Both are guarded by tests: `test_thrown_bodies_land_upright()` is strict for
bodies that actually leave the mat, and `test_no_move_ends_with_a_body_on_its_face()`
is the looser 45° invariant that catches the class of bug for everything else.

### One recipe fix that only the pixels showed

The suplex apex originally sampled `PickUp_Table@0.80` for the attacker.
That is a waist-height carry — and with the victim's hips up at 1.6 m, IK
clamped the attacker's arms at full stretch *below* him, which reads exactly
like he let go at the top. Swapped for `Sword_Attack@0.40`, an overhead
extension, and re-rendered. No test would have caught this; it is why the
close-up render pass exists.

### Verification

Against the real Godot binary: **96/96 unit tests pass** (14 new in
`game/tests/test_paired_poses.gd`), orphan count unchanged at the
pre-existing baseline of 105. Seeds 1, 2, 3, 5, 7 and 11 produce **identical**
winners, finishes, tick counts, min Y (-0.026 m) and off-mat counts to the
build before this change — presentation-only, as intended. An instrumented
AI-vs-AI run confirms all five moves fire, both roles receive their generated
clips, and each move's defender grip window is the length its recipe asks
for. And on the pixels: six-beat close-up contact sheets for all five moves
show a braced clinch with interlocked hands, a load, a lift, an inverted apex
with contact maintained, impact, and the victim flat on the mat.

**What is still missing** is breadth, not depth: 5 of the 18 moves
`ARCHITECTURE.md` scopes have this treatment. The other 13 still have neither
a `MoveDef` nor an animation and resolve on a timer.

## Feature: the moveset ARCHITECTURE.md scopes, all 18 of it

The section above closed the depth half of the paired-animation gap for the
five moves that existed. This closes the breadth half. `ARCHITECTURE.md`
scopes **12 grapple + 6 reversal** paired moves; there were 5, and the other
13 had neither a `MoveDef` nor an animation, so they fell through
`GrappleRig.begin()`'s grey-box branch and resolved on a bare timer.

New: `grapple_hiptoss`, `grapple_snapmare`, `grapple_armdrag`,
`power_spinebuster`, `power_gutwrench_slam`, `power_fireman_carry_drop`,
`signature_neckbreaker`, `finisher_facebuster`, and the reversals
`reversal_hiptoss_counter`, `reversal_arm_wringer`, `reversal_duck_under`,
`reversal_back_body_drop`, `reversal_go_behind`. Each is a `MoveDef`, a root
trajectory, and attacker/defender pose recipes.

### One move slot per tier was the actual blocker

Authoring 13 moves would have produced 13 unreachable files: a wrestler had
exactly one `MoveDef` per tier (`grapple_move`, `power_move`,
`signature_move`, `finisher_move`), and `MatchReferee` one
`reversal_counter_move`. So each tier gained a pool alongside its slot, and
the attacker draws from `[the tier's move] + pool` at the moment he commits.

The draw is **seeded, not random** — `match_seed * 8192 + player_index * 131
+ draw count`, following `WrestlerAI.setup_jitter()`'s established shape and
deliberately using different multipliers so the two decisions don't move in
lockstep. Which move plays feeds damage and momentum and therefore the match
result, so an unseeded draw would break replay determinism outright. An
empty pool returns the tier's own move every time, which is exactly the
behaviour before pools existed; a pooled move whose weight-class range
excludes this opponent is skipped.

### Trajectories are generated too, and in degrees

`paired_moves.tres` holds each move's *root* half: a position and rotation
track on each of the two `CharacterBody3D` nodes. Hand-keying 13 more of
those as quaternion arrays was not reviewable, so
**`tools/anim/build_paired_moves.gd`** bakes them from a `TRAJECTORIES`
block in `paired_recipes.gd` where a rotation key is `[t, pitch, yaw, roll]`
in **degrees**. A full flip is then a legible run of pitch values
(`0, -90, -200, -310, -360`) instead of a column nobody can retune.

The generator only writes the clips named in `TRAJECTORIES`. The original
five arcs stay hand-keyed and untouched, verified byte-identical after a
run — a re-run cannot perturb an arc a shipped match outcome depends on.

It also enforces two invariants that exist because both were violated in
practice:

- **A thrown wrestler must land upright.** Any arc peaking at y >= 0.30 must
  end at the rotation it started at. This is the suplex bug from the section
  above, now impossible to reintroduce.
- **No root key may sit below the mat.** Discovered here, the hard way. The
  first generated pass took the match's minimum body height from -0.026 m to
  **-0.260 m** across every seed, because the new arcs expressed crouches,
  knee-drops and kneeling finishes as *root dips* — and the model's origin is
  at its feet, so a negative root y is not a crouch, it is his feet through
  the canvas. Those all belong in the bone recipe, where the pelvis drops
  inside a body whose feet stay planted. With the arcs flattened to mat level
  and the crouch left to the poses, minimum height is back to -0.024 m.

  Enforcing that invariant then failed on **`finisher_piledriver`**, which
  ships with the attacker's knee-drop authored as a root dip to -0.15 m. It
  had never shown up in a seeded run because a finisher needs momentum no
  AI-vs-AI match reaches before a submission ends it. Fixed rather than
  excused: the test asserts the invariant across every clip, including the
  hand-keyed ones.

### Verification

**109/109 unit tests pass** (13 new in `game/tests/test_paired_moveset.gd`),
orphans unchanged at the pre-existing baseline of 105. The new suite covers
the moveset matching ARCHITECTURE.md's count, every animation having a
`MoveDef` and every paired `MoveDef` having both recipes, trajectories keying
both roots and spanning their whole clip, the mat-level invariant, the draw
being reproducible from the seed and reaching more than one move, weight-class
filtering, and — the one that would have caught the unreachable-files
mistake — every authored move actually being reachable from `match.tscn`.

Unlike the previous commit this one is **expected to change match outcomes**,
because moves that used to resolve on a grey-box timer now resolve on an
animation signal, and because the draw introduces variety where there was
one move per tier. Checked accordingly, over seeds 1, 2, 3, 5, 7 and 11:
every match completes, no script errors, no wrestler leaves the mat, minimum
body height back at baseline, and each match now draws **4-8 distinct moves**
where it previously replayed the same handful.

Rendered all 13 at six beats. The throws read as throws — clinch, load,
inverted apex with contact kept, descent, impact, victim flat — and the
reversals read as reversals, with both men staying on their feet through a
turn, a duck-under or a go-behind.

**What is honestly still missing** at the end of all this: the moves are
authored, not *tuned*. Frame data, damage and momentum values are internally
consistent by tier but trace to no reference measurement —
`gauntlet/refs/timings.md` still marks the relevant entries pending, and
`ARCHITECTURE.md`'s reference-driven-tuning rule means none of these numbers
may be defended as "how it should feel" until they do.

## Fix: the evidence gate, the replay chain, and the HUD were all fiction

`ARCHITECTURE.md` has two sections describing machinery this repo did not
have. Reading the call graph rather than the prose:

| The contract says | What was there |
| --- | --- |
| "Same seed + same replay must always produce the same `compute_end_state_hash()`", enforced by `test_determinism.gd` | `ReplaySystem.advance_tick()` had **no callers** — `current_tick` sat at 0, so a recording overwrote frame 0 every tick and playback fed that one frame to the whole match. `test_determinism.gd` hashed a hand-built dictionary twice and never ran a match |
| "Every capture produces `capture_manifest.json`… validated **before any critic sees the capture**" | `CaptureHarness.configure/on_tick/finish` had **no callers**; nothing parsed `run_capture.sh`'s `--capture-replay`/`--capture-output`; no manifest was ever written |
| The gate checks "HUD presence" | There was **no HUD** — no `CanvasLayer`, `Control` or `Label` in any scene — though `gauntlet/refs/hud.md` sat measured and unused |
| `run_capture.sh` drives Movie Maker mode | It passed `--headless` alongside `--write-movie`. Headless renders nothing |

So `run_capture.sh` exited 2 ("round is void") on every invocation it had
ever had. Three commits, in dependency order, make it real. The replay and
HUD halves have their own sections above; this one is the gate.

### Beats come from the match, not from a table

`configure(output_dir, replay, beat_frames)` wanted a `label -> tick` map,
which nothing could ever have supplied: no one knows before a match which
tick its apex or its pinfall lands on. Each beat is now taken the first time
its event fires — `tie_up` when both wrestlers are in `TIE_UP`, `apex` half
a clip after `grapple_started`, `impact` on `move_landed`, `pin_start` on
`pin_started`, `three_count` on a pinfall.

### The pin path was unreachable, which is why no capture could pass

Two of the five beats are pin beats, and **zero of 24 seeded AI-vs-AI
matches ever attempted a pin.** Not luck — structure. A wrestler was knocked
down at 200 total damage (`MAX_LIMB_DAMAGE * 2.0`); `MatchReferee` routes a
downed opponent to a submission once his worst limb passes 70 and to a pin
otherwise; and every `MoveDef` loads torso damage heaviest, so torso was far
past 70 long before the total reached 200. Every knockdown was therefore a
submission, and the entire pin/kickout system — minigame, three-count,
tuning notes, tests — was reachable only by forcing it.

Knockdown is now its own constant, `WrestlerController.KNOCKDOWN_DAMAGE`,
set below the damage at which one limb crosses the submission threshold, so
an early knockdown is a pin and a late one is a submission. Measured across
twelve seeds: 0 pin attempts before, 1–2 per match after. This is a
*reachability* value and the code says so — `gauntlet/refs/timings.md` has
nothing to measure it against, and it is chosen as what makes both finishes
occur, not as a claim about feel.

A pin**fall** still never happens: kickouts remain easy by design
(`PinMinigame.PROGRESS_THRESHOLD` was deliberately lowered to 12 in an
earlier round so kickouts were achievable at all), so every pin is escaped
and the match goes on to a submission. Making a pinfall a realistic finish
is kickout balance, which is a tuning slice, not this one.

### So the manifest expects what the match could reach

Demanding all five beats from every capture would void every capture this
project can produce — not because the capture is broken but because the
match legitimately had no pinfall in it, and a gate that fails on correct
input is not a gate. `tie_up`, `apex` and `impact` are always required; the
two pin beats are required only if a pin or a pinfall actually happened, and
skipped ones are named in the manifest with their reason so a critic can see
what the capture does and does not show.

### `hud_present` is measured, and the first version of it was wrong

The gate exists to catch a capture that *claims* a HUD, so this had to come
off the pixels. The first version sampled the two bottom corners for luma
variance, reasoning that a dark plate with bright bars stands out.

The negative test — hide the HUD, re-run, the gate must fail — **passed
anyway**. At the apex beat the bottom corners hold the bright ring mat
against the dark hall and measure 0.61 range with no HUD at all. Measured
across every beat frame of both runs, the real separator is the vitality
bar's green: 41–42% of each corner probe with the HUD, **0.0% without it, on
every frame**. That is what it keys on now.

### Verification

**136/136 unit tests pass** (10 new in `game/tests/test_capture_gate.gd`),
orphans unchanged at the pre-existing baseline of 105. The reachability test
fails against the old knockdown threshold with the diagnosis printed in
full, and the two `hud_present` tests use the exact synthetic frame that
fooled the variance check.

End to end, for real: `tools/capture/run_capture.sh` records a replay,
replays it under `xvfb-run` with the OpenGL3 driver, dumps four labelled
beat frames, writes a manifest, and `evidence_gate.py` prints **`EVIDENCE
GATE: PASS`** — the first time in this project's history. Hiding the HUD and
re-running prints **`EVIDENCE GATE: FAIL (round is void) — hud_present is
false`**.

Unlike the two commits before it, this one **changes match outcomes**, because
`KNOCKDOWN_DAMAGE` is a gameplay value. Checked accordingly over seeds 1, 2,
3, 5, 7 and 11: every match completes, no script errors, nobody leaves the
mat, minimum body height no worse than baseline, and pins now occur in every
match.

## Fix: strikes that connected with air, and the kick the rig didn't have

"Still glitchy for the moves" — so this is what measuring the strikes found,
all of it verified against the running game rather than read off the code.

### Punches landed from well outside a punch's reach

`STRIKE_HIT_RANGE` was **1.8 m**. Running forward kinematics over
`Punch_Jab`'s own tracks puts the fist **0.76 m** ahead of the wrestler's
origin at its contact frame, and the opponent's capsule radius is 0.4 m, so
a punch can honestly reach a body centred up to ~1.16 m away. An
instrumented match recorded strikes landing at **1.60 m** — more than half a
metre of clear air between the fist and the man taking the damage. Now
1.15 m, and the same instrumentation records them landing at 0.95 m.

### The punch was cut off at 38% of itself

`strike_jab.tres` ran 20 ticks (0.333 s) while `Punch_Jab` is 0.87 s, so a
third of the punch played and the arm cross-faded back to idle still
travelling forward. Nothing scales an `AnimationNodeAnimation`, so the clip
and the MoveDef simply disagreed and the FSM won.

Clips are now generated to match the state that plays them
(`tools/anim/build_strike_clips.gd`, recipes in
`resources/animations/strike_recipes.gd`), in three kinds: a **trim** (keys
past a cutoff dropped), a **retime** (all key times scaled), and a
**stitch** (a pose sequence sampled from other clips, with optional
per-bone offsets — the same technique the paired grapples use).

The jab is retimed by 0.13/0.22 so its contact frame lands on tick 8. That
is not arbitrary: `gauntlet/refs/timings.md` measures a real strike's
startup at ~4 frames of 30 fps footage, 0.13 s, and this clip contacts at
0.22 s. After the retime the animation and `startup_frames` finally
describe the same punch. `STUNNED` and both hit reactions are generated the
same way — `STUNNED` ran 45 ticks against an 0.43 s clip, so the pose froze
for the last 19.

### Everyone flinched identically

Every hit played `Hit_Chest`, so a jab to the jaw and a spinebuster to the
ribs produced the same reaction. The reaction is now chosen from where the
move did its damage — head-dominant hits snap the head, everything else
folds the body.

Wiring that up exposed why it looked broken even after the clips were
right: `_on_fsm_state_changed()` **overwrote** the node's clip with the
static table value immediately after `_play_strike_clip()` and
`_play_hit_reaction()` set it. Every kick played the jab and every reaction
played the torso flinch, while the generated clips themselves were fine all
along. Clip requests are now a one-shot override the handler consumes.
Making it strictly one-shot mattered too: a first version left a request
queued when its transition never happened (a hit that knocked the wrestler
down instead), and it was then spent on an unrelated hit later — measured
mis-picking 2 of 10 landed moves.

### The rig has no kick, and no pose to build one from

43 clips and not one throws a leg. Measured: the highest a foot ever gets
*relative to the hips* is **−0.22 m** — `Jump_Start`'s airborne tuck, still
below the pelvis. `Sprint`'s "raised" foot is a stride at ground level. A
first attempt stitched from those rendered as a man throwing a punch,
because the only thing moving was Sprint's arm swing.

So the leg is posed on top of a real stance, with the axis and angles found
by rotating `thigh_l` about each axis in turn and reading the foot back
through FK:

| pose | result |
| --- | --- |
| `thigh_l −70, calf_l +90` | knee at hip height, heel tucked — the chamber |
| `thigh_l −75, calf_l 0` | foot 0.80 m high, 0.78 m forward — a front kick to the body |
| `thigh_l −25, calf_l +25` | foot just off the mat — the step |

Verified on the generated clip itself, independently of rendering: the foot
rises to 0.70 m high and 0.73 m forward at tick 9, and the hands never move.

### The AI threw one punch per match

Strikes were only possible between `tie_up_range` (1.4 m) and
`strike_range` (1.6 m) — a 0.2 m shell a closing wrestler crosses in two
ticks — and once inside 1.4 m it grappled, every time. An instrumented
match bore that out exactly: one strike exchange at tick 20 during the
opening approach, then twenty grapples and not another punch thrown. The AI
now chooses between striking and tying up in close, on a seeded draw, and
only when the opponent is actually inside a fist's reach — a test caught
that tie-up range (1.3 m) reaches further than a strike can land (1.15 m),
which would have put the whiff straight back in.

### Verification

**148/148 unit tests pass** (12 new in `game/tests/test_strike_clips.gd`),
orphans unchanged at the pre-existing baseline of 105. Rendered side-on at
3-tick intervals: the jab plays its full arc into the opponent's head, and
the kick chambers, extends and recovers. Over seeds 1, 2, 3, 5, 7 and 11
every match completes, no script errors, nobody leaves the mat, minimum
body height at or better than baseline, and each match now lands **3–10
jabs and 6–13 kicks** where it previously landed one strike in total.

This changes match outcomes — strikes are gameplay — and makes matches
longer (1500–3100 ticks against 1000–1700), because a strike does less
damage than the grapple it replaces. Whether that trade is the right one is
a feel question, and `gauntlet/refs/timings.md` has nothing to settle it
with: the strike-to-grapple ratio traces to no reference measurement.

## Fix: the match could only end one way

Every match ended by submission — **twelve of twelve seeds, zero pinfalls**.
The pin path had a kickout minigame, a three-count, a HUD count, its own
tests and its own tuning notes, and had never once decided a match. Three
separate things were wrong, each found by instrumenting a real match rather
than reading the code.

### The kickout curve was calibrated for damage no match reaches

`kickout_window_fraction()` scaled against `MAX_LIMB_DAMAGE * 4.0` — 400,
every limb destroyed. Measured: wrestlers are knocked down between **101 and
184** total damage, and across that entire range the window only moved from
0.59 to 0.46. So every pin was escaped. Scaled to the range matches actually
occupy (`KICKOUT_DAMAGE_REFERENCE = 200`), the same span now runs 0.39 down
to 0.05 — early covers are kicked out, late ones are not.

### The referee sent a spent wrestler to a submission

The rule was "worst limb past 70 → submission", with no upper bound — so a
knockdown became a submission exactly when the man was most pinnable. Traced
over one match: knockdowns at 101, 111, 121 and 136 all became pins the
defender escaped, and the first at 146 became the submission that ended it.
A worn-down opponent is now covered instead (`PIN_PREFERENCE_DAMAGE`).

### Two fixed thresholds cannot produce two finishes

Flipping the rule flipped the outcome — **12 of 12 pinfalls, no
submissions**. The reason is measurable: the worst limb tracks total damage
at a near-constant **~0.49** at every knockdown, so any pair of fixed
thresholds on those two quantities is really one threshold, and whichever
finish it selects is the only one that ever happens. A hard threshold on a
monotonically rising quantity is not a decision, it is a schedule.

So the thresholds now deliberately *overlap*, and inside the overlap a
seeded draw decides whether the attacker covers or reaches for the hold —
the same shape as the grapple-tier and counter draws, and reproducible from
the match seed like everything else that changes a result.

That exposed one more stale number: `defender_rate` was a flat **1.8**,
chosen when holds only started above 70 limb damage (an attacker band of
[1.7, 2.0], so 1.8 sat inside it). Lowering the threshold to 55 moved the
band to [1.55, 2.0] and left 1.8 above almost all of it, so every submission
the referee started was one the defender was guaranteed to escape — the old
pin bug, exactly mirrored. It is derived from the constant now, so moving
the threshold again cannot silently make one side unbeatable.

### The three-count was evenly spaced, and a real one isn't

`gauntlet/refs/timings.md` frame-stepped a real three-count at native 30 fps
with no sampling gaps: **"1"→"2" ≈ 1.25 s, "2"→"3" ≈ 1.00 s**. The referee
hangs on the first slap and speeds up into the third. This was an even
1.00 s apart — the one shape the reference says it does not have. The count
now follows the measured schedule.

The same measurement also caught how the digits *render*: "1" is on screen
~0.63–0.67 s and "2" ~0.37–0.43 s, with a silent gap of ~0.55 s before the
next pops in. So the count is not a number sitting there incrementing — it
flashes, disappears, and comes back, which is most of what makes a
three-count tense to watch. The HUD does that now.

The lead-in from the cover to "1" is still 60 ticks and is the one number
here that no measurement covers — the reference clip's count starts
on-camera at "1".

### Verification

**151/151 unit tests pass**, orphans unchanged at the pre-existing baseline
of 105. The reachability test was rewritten: it used to assert a wrestler
goes down *before* any limb qualifies for a submission — the property that
made pins possible at all — and now asserts the stronger one that both
finishes are reachable, deriving the crossing point from the move's damage
split rather than stepping to it in 28-damage chunks, which is too coarse
to separate two thresholds twelve apart.

Over sixteen seeds: **11 pinfalls and 5 submissions**, no timeouts, with 0–3
near-falls per match and matches running 747–2052 ticks (12–34 s). Before
this it was 12 submissions, 0 pinfalls, 0 near-falls that mattered.

Outcomes change throughout — this is the finish, so that is the point. What
is *not* settled: the split between the two finishes, `PIN_PREFERENCE_DAMAGE`,
`SUBMISSION_ESCAPE_LIMB` and the 50/50 draw are all reachability values
chosen so both endings occur, and `gauntlet/refs/` has nothing measuring how
often a real match should end each way.

## Gauntlet: opening the visual slices (round 1)

Twelve gauntlet slices had sat at round 0 since Phase 0 with the same
largest gap — "phase 4 not yet started." This opens three of them:
**ring/arena presentation**, **wrestler look & materials**, and **HUD/UI**.

Two things had to happen before a visual round could mean anything.

### The rule about software renders had nothing enforcing it

`ARCHITECTURE.md` says llvmpipe captures are good for timing and feel
slices only, and `VISUAL_BAR.md` says to "confirm the capture was
GPU-backed before citing a visual gap." Nothing recorded which renderer
produced a capture, so there was no way to confirm it: the rule rested
entirely on whoever ran the capture remembering how they ran it, and the
evidence gate — the thing that stands between a capture and a critic —
could not tell a GPU frame from an llvmpipe one.

Every manifest now records `video_adapter` and `gpu_backed`, and
`evidence_gate.py --visual` (`VISUAL_SLICE=1 tools/capture/run_capture.sh`)
voids a software-rendered capture for a visual slice. Void, not lost: the
ratchet does not move and the round is re-run on hardware with a GPU. CI
covers both directions against fixtures.

**This applies to the round below.** Every capture here is llvmpipe, so
lighting consistency and material believability — priorities 2 and 3 of the
visual bar — are **not judged**, and the slices record them as unjudged
rather than passed.

### "Silhouette readability" was not a measurable claim

The bar's first priority is "silhouette readability at match-camera
distance," which is exactly the kind of thing `ARCHITECTURE.md`'s
reference-driven-tuning rule exists to stop a critic asserting from taste.
`tools/refs/measure_frame.py` makes it a number: relative luminance
(Rec. 709, linearised sRGB) of named regions, plus a `void_fraction` for
how much of a frame is flat, featureless background. The same code reads a
reference still and one of our own captures, so the two are comparable.

Measured off `frames/wide_standoff_broadcast_angle.jpg`, and this shaped
everything below: a wrestler separates **from the mat by value** (ΔL
0.24–0.31, both wrestlers darker than the mat) and **from the other
wrestler by hue** — the reference's two wrestlers are only 0.070 apart in
value. Those are two different mechanisms and copying one for the other
gets it wrong.

### What the first real look at the game found

Nobody had looked at a rendered frame of this project against that bar. The
baseline capture, measured:

| | baseline | after round 1 | reference |
| --- | --- | --- | --- |
| ΔL wrestler A ↔ mat | **0.014** | 0.172 | 0.240–0.310 |
| ΔL wrestler B ↔ mat | 0.156 | 0.170 | 0.240–0.310 |
| ΔL wrestler ↔ wrestler | 0.142 | 0.002 (by design — hue instead) | 0.070 |
| flat-void fraction | **0.618** | 0.289 | 0.010–0.066 |

- **Both wrestlers were the same man.** They instance the same `.glb` with
  the same CC0 placeholder materials, so the apex frame of a paired move —
  the money shot of the whole grapple system — was a single orange blob.
  One of them was also 0.014 in luminance from the mat he was standing on,
  which is no silhouette at all.
- **62% of the frame was flat nothing**, at standard deviation 0.000 across
  the entire upper third. Not "dark" — the reference is dark up there too —
  but empty: no arena was modelled above mat level.
- **The vitality bar was measuring a match this game does not play.** It
  divided damage by `MAX_LIMB_DAMAGE * 4.0` (400) while
  `kickout_window_fraction()` had been rescaled to
  `KICKOUT_DAMAGE_REFERENCE` (200), so a wrestler at the 101–184 damage a
  knockdown actually happens at showed **54–75% health**. Its own comment
  claimed the two shared a denominator, and the test asserting that passed
  anyway — at 400 damage the kickout window is clamped to its floor either
  way, so both halves were true of different scales. A test that cannot
  fail when its property becomes false is not testing it.

### What round 1 changed

- Per-wrestler attire colourways (`attire_body` / `attire_accent` on
  `WrestlerController`), applied as **surface overrides duplicated from the
  mesh's own materials** — both wrestlers share one `Mesh` resource, so
  writing to its materials colours both, the same shared-resource trap that
  once made a `MoveDef`'s "applied" flag leak between wrestlers. There is a
  test that the shared material is still the `.glb`'s own.
- The mat holds its value but is tinted, so the darkened attire has
  something to read against — the reference's mat/wrestler relationship,
  not a colour preference.
- A grey-box arena: barricades, two raked crowd tiers with a generated
  noise albedo (generated, not captured — IP guardrail), hall walls and
  rafters. House light on the crowd is carried by the material rather than
  by lights aimed at the stands, because a fill rig out there would spill
  onto the mat and ring lighting belongs to a different slice.
- The HUD divides by `KICKOUT_DAMAGE_REFERENCE`, and each plate carries a
  flash of its wrestler's own `attire_accent` — read off the wrestler, not
  copied into the HUD, so the man in the ring and the bar in the corner
  cannot drift apart. The reference plates carry a portrait in that slot;
  there are no portraits yet, so it holds something the game can source.

`test_wrestler_colorway.gd` asserts both halves of the measured
relationship against the shipped match scene, on albedo, so it needs no
renderer — which is the point, given the renderer rule above.

### Verification

**156/156 tests pass**, orphans unchanged at the pre-existing baseline of
105. Three captures were run end to end through `run_capture.sh` and the
evidence gate; the numbers in the table above are `measure_frame.py` output
on their `tie_up` beat frames, not estimates.

### What this round did not settle

- Every capture was llvmpipe, so **lighting consistency and material
  believability are unjudged**, by the rule this round added enforcement
  for. Those need a GPU round on real hardware.
- Silhouette separation improved twelvefold and is still **below the
  reference band** (0.17 against 0.24–0.31). Closing it further means
  changing ring lighting, which is the unjudged variable above — so it
  stops here rather than being tuned blind on a software render.
- The void fraction is 0.289 against a 0.010–0.066 reference. The arena is
  no longer nothing; it is grey-box boxes. No entrance stage, no ring skirt,
  no crowd motion.
- **Camera framing is still at round 0, and round 1 found the bug it starts
  from:** `MatchCamera.cut_to_finisher()` and `cut_to_three_count()` have no
  callers anywhere in the project, and both set a mode whose only effect is
  to make `_physics_process` return early. So the scripted cuts `camera.md`
  measures are not merely unimplemented — calling one would freeze the
  camera for the rest of the match.
- The wrestlers are one CC0 mannequin at two tints. No distinct body types,
  no faces, no attire geometry.

## Gauntlet: camera framing (round 1)

The visual round left camera framing at round 0 with the bug it starts from
already found: `MatchCamera.cut_to_finisher()` and `cut_to_three_count()`
had **no callers anywhere**, and both set a mode whose only effect was an
early `return` at the top of `_physics_process`. The scripted cuts
`camera.md` measures were not merely unimplemented — calling either one
would have frozen the shot for the rest of the match.

The framing was worse than the cuts. `distance = clamp(separation * 1.6,
4.0, 9.0)` evaluates to 2.24m at tie-up range, which clamps to the 4.0m
floor, so the camera sat at its minimum through every grapple in the match
and a wrestler filled **0.29** of the frame. Measured against the
reference, that is *wider than its widest shot* at the closest moment of
the fight.

### Fill is the measurement; distance is what gets solved

`gauntlet/refs/camera.md` gained numbers a still can actually give up —
read off the frames with a pixel grid:

| framing | subject fill | far mat edge |
| --- | --- | --- |
| strike exchange (`mid_strike_exchange.jpg`) | 0.675, 0.708 | ~0.59 |
| wide standoff (`wide_standoff_broadcast_angle.jpg`) | 0.32, 0.41 | ~0.66 |
| impact spot (`close_impact_table_spot.jpg`) | — (prone) | ~0.49 |

This also **corrects** that file's earlier reading, which called the strike
exchange "roughly half the frame height." Measured, it is closer to
two-thirds.

FOV is not derivable from a still, and fill does not settle it either —
fill is a function of *both* focal length and distance. One more measured
statement pins the pair: the standoff camera sits "just outside the near
ropes", which in this ring is ~3.2m from centre. The lens that puts a 1.8m
subject at 0.69 fill from ~3.5m is **41° vertical**, and Godot's 75°
default cannot reach the measured fill without putting the camera 1.7m from
the wrestlers — inside the ring.

Running the projection backwards through both frames at that lens gives
(0.74m apart → 3.49m out) and (2.58m → 6.73m), so the camera's response to
separation is the line through them:

```
distance = 2.19 + 1.76 * separation
```

Two points, two parameters, nothing free. Worth being clear about what that
is worth: the separations are *derived*, not observed — they depend on the
fill measurement and on a FOV that is itself derived. It is defended as
reproducing two measured frames, not as a measurement of how a real camera
tracks. A separate containment guard keeps both men on screen past the
distance the fit can reach (corner to corner is 8.49m in this ring, where
the fit wants 17.1m against a 9.0m ceiling); its width limit is labelled in
the source as an engineering value, explicitly not a reference number.

### The ropes

All twelve rope segments were red/white/blue — a boxing convention. Every
rope in every reference frame is white, clearest in the near-rope foreground
of the standoff shot, so they are white now, and they read as a framing
element instead of three coloured stripes competing with the wrestlers'
colourways.

Camera height was then set by what it puts in frame rather than picked off
`camera.md`'s "chest-to-head" range. Measured by unprojecting the near ropes
at a range of heights: at 1.65m only the top rope lands inside the frame; at
**1.45m** the top and middle both do. The bottom rope sits 24° below the
view axis and cannot be recovered without backing off further than the
measured fill allows. The trade is the horizon — 0.622 of frame height
against 0.599 at 1.65m — which sits between the reference's 0.59 and 0.66,
where an intermediate shot should be.

| | before | after | reference |
| --- | --- | --- | --- |
| subject fill, tie-up range | 0.29 | 0.51 | — (interpolated) |
| subject fill, measured separations | 0.29 | 0.66 / 0.36 | 0.675–0.708 / 0.32–0.41 |
| flat-void fraction | 0.618 | **0.110** | 0.010–0.066 |

Note what that last row now means: most of the drop from 0.289 came from
the 41° lens cropping the hall out of frame, not from more arena being
built. The ring/arena slice's recorded gap says so.

### The cuts fire, and one of them cannot

Unit tests cover the mode logic. What they cannot show is whether a live
match ever *reaches* a cut — and this repo's history is a list of systems
that were correct and never called, so a probe ran five seeds and logged
every mode transition.

**Correction, found by the next section's probe:** those five runs loaded
`match.tscn` directly, which leaves `WrestlerA` on the human slot with
nothing driving it — `MatchSetup` only forces both sides onto the AI when
it is recording a replay. They were AI-vs-*passive* matches, not AI-vs-AI,
and WrestlerA landed zero moves in all five. The conclusions below hold and
were re-confirmed on real AI-vs-AI matches, but the momentum figure quoted
here was measured one-sided; see the corrected numbers in the next
section.

`THREE_COUNT_CUT` fires in four of five seeds, and the camera **moves while
cut** — the freeze is genuinely gone.

`FINISHER_CUT` fired **zero times**, and the reason is not the camera:

- Peak momentum across those five matches was **50–59**.
  `SIGNATURE_THRESHOLD` is 60 and `FINISHER_THRESHOLD` is 100, so neither
  the signature nor the finisher tier fired in any match.
- Reaching a finisher needs momentum at its absolute ceiling. A signature
  costs exactly 60 and is checked immediately below the finisher in
  `_pick_tier_move()`, so a wrestler who reaches 60 spends it at his next
  grapple; closing the remaining 40 needs roughly seven strikes landed with
  no grapple in between.

So **the top two rungs of the move ladder do not fire in a real match**.
That is a combat-tuning finding, not a camera one, and it is left as-is
rather than quietly rebalanced from inside a camera slice — but it means the
finisher cut is wired and unobservable, and the HUD's momentum threshold
ticks mark two rungs nobody reaches.

The return to `FOLLOW` after a three-count cut is unit-tested but not
observed live either: every pin in those seeds was the winning one, so the
cut correctly persisted to the end of the match and never had a kickout to
return from.

### Verification

**166/166 tests pass**, orphans unchanged at the pre-existing baseline of
105. Framing assertions go through `Camera3D.unproject_position()` —
projection maths, no renderer — so they hold under the headless CI run that
`ARCHITECTURE.md` forbids judging visual slices on. Three captures were run
end to end through `run_capture.sh` and the evidence gate; every number
above is `tools/refs/measure_frame.py` output or a pixel-grid read, not an
estimate.

### What this round did not settle

- FOV is derived, not measured, and the fit's separations are derived from
  that same FOV. A frame-stepped clip with a known render resolution could
  measure both properly.
- Cut *duration* is not invented — a finisher cut lasts as long as its
  paired move, a three-count cut as long as the pin — but `follow_speed`,
  `cut_speed` and the cut's aim point are project values, and `camera.md`
  still marks ease curves pending.
- The camera holds whichever side of the ring it started on; nothing cuts
  around the axis, and no reference measurement covers when it should.
- The bottom near rope is out of frame at every framing the fill
  measurement permits.

## Fix: the move ladder was scaled to a meter no match fills

`ARCHITECTURE.md` names "momentum → signature → finisher" as part of the
core loop. It was not in the loop. Four authored moves —
`signature_backbreaker`, `signature_neckbreaker`, `finisher_piledriver`,
`finisher_facebuster` — and their paired animations could not appear in a
match, and the HUD's momentum threshold ticks marked two rungs nobody
reached.

### What was actually wrong

Found by the camera slice's probe, then measured properly. First, a
correction to how that probe ran: loading `match.tscn` directly leaves
`WrestlerA` on the human slot with nothing driving it — `MatchSetup` only
forces both sides onto the AI when recording a replay — so the first runs
were AI-vs-**passive**, and WrestlerA landed zero moves in all seven seeds.
Re-run with both sides on the AI:

| | winner's momentum earned | landed moves |
| --- | --- | --- |
| seven AI-vs-AI seeds | 59, 63, 64, 64, 64, 75, 64 | 7–13 |

`SIGNATURE_THRESHOLD` was **60** and `FINISHER_THRESHOLD` was **100**.

Two things follow, and the second is the real bug:

- A winner crosses 60 on the move that *finishes the fight*. In all seven
  seeds **peak momentum equalled total momentum earned**, which means
  nothing was ever spent: the meter passed the signature gate and the match
  ended before another grapple could draw on it.
- `FINISHER_THRESHOLD` was `MOMENTUM_MAX`. A finisher needed the meter
  pinned at its ceiling, while a signature costing 60 sat one branch below
  it in `_pick_tier_move()` — so any wrestler who used his moveset spent the
  meter before it could fill. The top rung was unreachable by construction,
  not by tuning.

This is the same mistake the kickout window had before
`KICKOUT_DAMAGE_REFERENCE`: a scale no match ever occupies.

### The fix

The ladder is expressed against `MOMENTUM_REFERENCE` — the momentum a match
actually affords a winner — instead of against the meter's ceiling:

| | was | now |
| --- | --- | --- |
| power | 30 | 12 |
| signature | 60 | 24 (costs 8) |
| finisher | 100 (= ceiling) | 32 (costs 32) |

The economy feeds back on itself, which took two measured iterations rather
than one: firing the ladder shortens the match, so a winner now earns 40–55
instead of 59–75. At a finisher threshold of 45 the signature fired in all
ten seeds and the finisher in **none** — peak momentum landed at 27–44, one
point short. At 32 it fires.

Over ten AI-vs-AI seeds, where the top two tiers previously fired in zero:

| tier | matches it fires in |
| --- | --- |
| power | 9 / 10 |
| signature | 6 / 10 |
| finisher | 5 / 10 |

Finishes stay varied — 4 pinfalls, 6 submissions — and matches run
629–1899 ticks.

### Invariants, so this fails loudly next time

`test_momentum_ladder.gd` asserts the shape rather than the feel: no tier
sits at the meter's ceiling; the tiers are ordered; the whole climb
(signature + finisher) fits inside what a match affords — the check that
would have caught 60 + 100 against 64 earned; no move costs more than the
tier that unlocks it; and a signature must not price the finisher out of the
rest of the match.

### What this did not settle

- Every number here is a **reachability** value. `gauntlet/refs/` measures
  nothing about how often a wrestler should hit a signature or a finisher,
  so none of them may be defended as how it should feel.
- A match reaches a signature **or** a finisher, rarely both: the two gates
  sit 8 apart, so a wrestler who passes 24 without grappling sails to 32 and
  takes the finisher instead. Real matches usually build through one to the
  other.
- `MOMENTUM_REFERENCE` is kept at the pre-change 64 because that is the
  economy the fractions were derived against; post-change earnings settle at
  40–55. Re-deriving it from the new figure would chase its own tail.

## Gauntlet: the arena the ring stands in (round 2)

`slices.json` opened the ring/arena slice at "reference wins" with a gap line
that undercut its own headline: flat-void fraction had dropped 0.618 → 0.110,
but *"most of the later drop came from the camera slice's 41-degree lens
cropping the hall out of frame, not from more arena being built."* The hall was
four rotated boxes with a noise texture on them.

### Build or download

The first question was whether to download an arena rather than build one.
Searched Sketchfab's downloadable index (via its API), itch.io, Quaternius,
Kenney and OpenGameArt. The answer was build, and the licence rule was widened
to CC0 + CC-BY (`ARCHITECTURE.md`) to make sure that answer was not just an
artefact of a narrow filter. It was not:

- **Branded arenas are barred and would be anyway.** `WWE2K22_WCCW_ARENA` is a
  157k-triangle rip of shipped game assets; `Def Jam Arena` likewise; the
  WrestleMania stage models are trademarked trade dress. Someone tagging a rip
  CC-BY does not make it theirs to licence.
- **The best-looking generic candidate was not generic.** "Wrestling Ring
  Arena" (10k tris, CC-BY) has a **WWE RAW logo baked into its apron texture**.
- **No CC0 or CC-BY arena *bowl* exists at all** — every wrestling result is a
  *ring*, which `ring.tscn` already has.
- **The one clean, usable hit was not worth it.** "Low poly stadium/sports
  arena seats" (CC-BY, 5 chair props) is real and unbranded, but at ~776 tris a
  seat the ~500 empty seats in the bowl would cost 400k triangles — four times
  the whole arena's budget — for chair silhouettes sitting behind seated crowd
  figures 12–30m away in a dark hall.

The decisive argument is not scarcity, though. **The ring's dimensions are
load-bearing for measurement.** `camera.md` derives the 41° lens from the ropes
sitting at 3.1m; `match_camera.gd` picks its 1.45m eye height by unprojecting
those rope heights; `test_camera_framing.gd` pins `MAX_SEPARATION := 8.49` to
the 6m mat and `grapple_rig.gd` pins `RING_HALF_EXTENT := 2.0` to it. Dropping
in third-party ring geometry invalidates that whole chain. So the ring did not
change at all — the hall was split out into `scenes/arena.tscn`, generated by
`core/arena/arena_builder.gd`.

What *was* downloaded is textures: four CC0 ambientCG materials
(`assets/environment/CREDITS.md`), Color and Roughness only at 512px. Normal
and AO maps were skipped deliberately — see "what this did not settle".

### What the hall is now

A 20-row raked bowl (12 lower, concourse, 8 upper) with ~3,900 spectators in
one `MultiMeshInstance3D`, an entrance stage with ramp, tunnel mouth and video
wall on the −Z side the default camera looks down, and an overhead truss.
95k triangles total, built in under a millisecond.

All cosmetic: nothing in `arena_builder.gd` creates a `CollisionObject3D` or
joins a physics layer, and the crowd's idle bob is a vertex shader reading only
`TIME` and `INSTANCE_ID`, so it cannot reach `compute_end_state_hash()`.

### Three bugs the measurements caught

The first capture made the number **worse** — 0.125 → 0.265. More geometry than
before, most of it too dark to count as anything. Chasing that found three real
defects, none of which inspection would have shown:

1. **The house light was computed in the wrong colour space.** Emission
   resolves as `srgb_to_linear(albedo) * energy`, but the compensation divided
   by the *sRGB* luminance. Same formula, six-fold different result depending on
   albedo: the stage backdrop rendered at 0.0026 linear against a 0.014 target
   while the bowl's brighter albedo landed on 0.017.
2. **The concourse was not cut around the stage.** The seating rows were, the
   walkway between the tiers was not, so it closed the gap the rows left and
   walled the entrance off — a solid block filling the centre of frame behind
   the ring. Found with a false-colour render, not by reading the code.
3. **Ambient was credited too generously.** It returns far less on vertical
   faces than on upward-facing treads, so the bowl's risers sat below the void
   floor while its treads sat on target — one material reading two ways
   depending on which way a face pointed. Emission now carries the house level,
   which is orientation-independent.

The house level itself is not a taste call: `VISUAL_BAR.md` measures the
reference footage's crowd at relative luminance **0.014**, and
`measure_frame.py` counts a pixel as void below **0.0025**. A real arena's
stands sit about five times above the void floor — dim, but never black.

### Measured

| beat | void before | void after |
| --- | --- | --- |
| tie_up | 0.110 | 0.007 |
| impact | 0.127 | 0.009 |
| apex | 0.176 | 0.009 |
| pin_start | 0.149 | 0.011 |
| three_count | 0.065 | 0.006 |
| **mean** | **0.125** | **0.008** |

Regression: gdUnit4 **172/172, 0 errors, 0 failures** (unchanged from
baseline); matches complete on seeds 1, 2, 3, 5 and 7 with **zero illegal FSM
transitions** and both finish types; and the recorded replay's
`replay_end_state_hash` is **byte-identical** to the pre-change baseline
(`176140666b5d…`), which is the direct evidence that none of this reached
gameplay. Capture wall-time went 2m58s → 3m25s on llvmpipe.

### What this did not settle

- **0.008 is now below the reference band's 0.010 floor.** We have marginally
  *fewer* black pixels than broadcast footage does. This number is no longer a
  gap to close and should not be pushed further.
- **Lighting consistency and material believability remain UNJUDGED.** Every
  capture here is llvmpipe and `evidence_gate.py --visual` voids them for a
  visual slice. The CC0 materials are therefore *unevaluated, not validated* —
  no claim is made that the hall looks good, only that it is covered and lit to
  a measured level. `VISUAL_SLICE=1 tools/capture/run_capture.sh` is the command
  to re-run on GPU hardware; it is expected to fail here, for the renderer
  reason and no other.
- Normal/AO maps were skipped because they would cost llvmpipe fill rate to
  serve a bar that cannot be judged. One line per material to add back.
- Bowl rake and truss layout trace to **no reference measurement**; they are
  coverage decisions, held to the same rule as the momentum ladder. Stage
  proportions now trace to `gauntlet/refs/stage.md`, and the bowl's *plan*,
  seat value and stair nosings to `gauntlet/refs/arena.md` — which is what
  that sentence used to say was missing. Its rake, row counts and tier heights
  are still coverage decisions and are not claimed otherwise.
- The hall is built to **rink scale** — 60.96 x 25.91m of ice with 8.53m
  corners, the ring in the middle of it, the boards and the bowl measured out
  from there, and ~1,490 folding chairs filling the floor between the
  barricade and the boards. `gauntlet/refs/arena.md` has the derivation.
- The hall is **empty** — the two-box crowd impostors were removed on
  request, and the seats themselves (individual, at `SEAT_PITCH`, with the
  aisles left clear) are what fills it. That closes this bullet's old
  complaint that the crowd had no faces, no limbs and no reaction to the
  match by removing the crowd, not by fixing it; a hall with people in it
  again is a separate slice and would start from
  `arena_builder.gd`'s history. The stage has no branding and no entrance
  sequence uses it.

## Gauntlet: wrestler look & materials (round 2)

The only slice still reading "reference wins". Its gap line: *"one CC0
mannequin at two tints, no distinct body types, no faces, no attire geometry,
one material per man"*, with silhouette separation at 0.172 dL against the
reference's 0.24–0.31.

### The measurement was comparing two different things

`test_wrestler_colorway.gd` asserted that a wrestler's **albedo** sat 0.24–0.31
in relative luminance from the mat's albedo — and passed, at 0.379. But
0.24–0.31 is a number `tools/refs/measure_frame.py` read off **rendered pixels**
of a reference still. Albedo and rendered luminance are not the same space, and
the gap was not small: the shipped build measured **0.161** in its own frames
while passing a suite that claimed 0.379. A gate reading a different quantity
from the one it names is not a gate.

So the band moved to where it can be measured. `--silhouette-shot <prefix>` on
the capture harness renders the standoff plus a segmentation mask keying the
mat and each wrestler (gear included), and `tools/refs/measure_silhouette.py`
averages the beauty frame inside each key — the same three pairings
`VISUAL_BAR.md` tabulates, off our pixels. A mask rather than rectangles,
because a rectangle over a wrestler also catches mat, rope and shadow.

That tool had to live in the harness, not in a `-s` script: a `-s` SceneTree
script does not register the project's `class_name` globals, so every script
with a typed `WrestlerController` field fails to compile there,
`_apply_colorway()` never runs, and both men render in the .glb's own gold. The
first version measured exactly that and reported the two wrestlers as
identical — an artefact of the probe.

### The band was unreachable, not just missed

First measurement of the real build:

| | ours | reference |
| --- | --- | --- |
| mat luminance | 0.276 | 0.46 |
| mat ↔ wrestler A | 0.253 | 0.24–0.31 |
| mat ↔ wrestler B | 0.137 | 0.24–0.31 |
| wrestler ↔ wrestler | 0.116 | ≤ 0.07 |

**Our mat rendered at 0.276.** A wrestler cannot sit 0.24–0.31 *below* a mat
that dark — the ceiling is 0.276. The ring rig went 2.2 → 4.5, which is what
makes the absolute comparison mean anything at all: these are absolute
luminances, so a broadcast still and our render are only comparable once the
brightest surface they share is matched. Spot range is 10m and the arena bowl
starts at 9m, so the hall is untouched (its void fraction is unchanged at
0.008).

The blue/red split had its own cause: the ring light is warm (1, 0.96, 0.88),
so red attire gains and blue loses. The colourway had been chosen in albedo
space, where that does not show up.

### Skin is the mechanism the reference is describing

The deeper problem was the one the gap line named. The mannequin is a single
skinned mesh with **one colour over the whole body**, so a wrestler's average
luminance *was* his attire colour — and an attire colour dark enough to clear
the mat by 0.24 puts the two men far more than 0.07 apart the moment their
hues differ. Those two halves of the reference cannot both hold on a
monochrome body.

A real wrestler is mostly **skin** — a mid value — with saturated gear over
part of it. That is what lets both men sit at the same luminance while their
colours differ. So the mannequin's body became skin and the colourway moved
onto gear that is actually there: `core/match/wrestler_attire.gd` builds 15
pieces per man — trunks, belt, boots over calf and foot, boot cuffs, kneepads,
elbow pads, wristbands — as bone attachments.

Geometry rather than a texture because the rig's UV layout is unknown, and
bone attachments follow the pose through every paired move. Every bone on this
rig runs **+Y toward its child** (verified off the .glb), so a piece is placed
by naming its bone and how far along it sits. `BoneAttachment3D` resolves its
bone from its *parent*, so grouping the pieces under a tidy `Attire` node left
the whole outfit piled at the wrestler's feet — each attachment has to be a
direct child of the `Skeleton3D`.

### Measured

| | before | after | reference |
| --- | --- | --- | --- |
| mat luminance | 0.276 | **0.458** | 0.46 (anchor) |
| mat ↔ wrestler A | 0.253 | **0.290** | 0.24–0.31 |
| mat ↔ wrestler B | 0.137 | **0.291** | 0.24–0.31 |
| wrestler ↔ wrestler | 0.116 | **0.001** | ≤ 0.07 |

All four inside the band. Regression: gdUnit4 **175/175, 0 errors, 0 failures**
(172 before, plus three new); seeds 1, 2, 3, 5, 7 all finish with **zero
illegal FSM transitions**; the replay end-state hash is **byte-identical** to
the pre-arena baseline; and the arena slice's void fraction is unmoved.

`test_wrestler_colorway.gd` now asserts the renderer-independent *mechanisms*
rather than a number it cannot see: skin darker than the mat (at an albedo
threshold, explicitly not the reference's rendered 0.24), the two complexions
within 0.07 of each other, hue separation, that the gear carrying the colourway
exists, and that the two men are built differently.

### What this did not settle

- **wrestler ↔ wrestler at 0.001 is arguably tuned too flat.** The reference's
  own two men differ by 0.07; ours now differ by nothing. Inside the band, but
  it is the edge of it, and it was not aimed at.
- **No faces, and one body.** Both men are still the same CC0 mannequin; their
  builds differ only in gear width (`physique_bulk` 0.94 vs 1.12), because
  `test_wrestler_model_orientation.gd` rightly pins `CharacterModel` to no
  scale and real proportion work needs Blender.
- **The gear is untextured cylinders.** Grey-box, and sized against the rig's
  own proportions — `gauntlet/refs/` measures nothing about gear proportions,
  so none of it may be defended as how it should look.
- **Lighting consistency (priority 2) and material believability (priority 3)
  stay UNJUDGED**, as they were: every capture is llvmpipe and
  `evidence_gate.py --visual` voids it. Raising the ring rig to 4.5 is a
  lighting change whose *measurable* consequence is checked and whose
  appearance is not.

## Gauntlet: the grapple chain (round 1)

The slice's gap line had sat at "phase 4 not yet started" since Phase 0, with
one concrete complaint appended after the momentum ladder was rescaled:

> a match reaches a signature OR a finisher rather than both: they sit 8
> apart, so a wrestler who passes the signature gate without grappling sails
> to the finisher instead

That is exactly what a probe found, and two mechanisms behind it — neither of
them the threshold arithmetic the gap line blamed.

`game/tools/probe/ladder_probe.tscn` runs AI-vs-AI matches headless and
records, per seed, which tier every landed move was drawn from, the momentum
trace, FSM state entries, and how the match ended:

```
godot4 --headless --path game --fixed-fps 6000 \
    tools/probe/ladder_probe.tscn -- --seeds 1,2,3 --trace
```

A wrapper scene rather than a `-s` script, for the reason the wrestler-look
round documented: a `-s` SceneTree script does not register the project's
`class_name` globals, so every script with a typed `WrestlerController` field
fails to compile there.

### Both rungs never fired, and the reason was not the 8-point gap

Ten seeds on the shipped build: a signature fired in **3**, a finisher in
**7**, and **both in 0**. Every one of those seven finishers was thrown by a
wrestler who had never landed a signature — the rung was skipped, not spent.

The gap line's arithmetic is right as far as it goes. The signature band is
`SIGNATURE_THRESHOLD`..`FINISHER_THRESHOLD`, 24 to 32, eight points wide. But
a tier gate is only ever *read* at a grapple, and momentum keeps rising
between grapples: a power move gains 10–12 and strikes gain 4–6 apiece, so a
wrestler earns 10–20 between two consecutive grapples. Seed 2's trace shows it
plainly — a jab carried him from 32 to 36, and the next grapple resolved as a
finisher from a man who had thrown no signature.

A band narrower than the momentum earned between two reads cannot be observed.
Widening it would be tuning a number nobody measured to paper over that, and
the same class of bug would come back the moment any gain changed.

**Ordering is a property of the chain, so the chain records it.**
`CombatSystem.tier_reached` holds the highest rung a wrestler has actually
*landed* this match, and each gate now asks for the rung below it as well as
the momentum to pay: a power move needs a landed grapple, a signature needs a
landed power move, a finisher needs a landed signature. Recorded on landing
rather than on selection — a grapple that gets reversed was never thrown.

A move's tier is still which slot it was drawn from (`MoveDef` carries no tier
field), so `WrestlerController.tier_of()` reads it back off the pools, and
`is_finisher()` — which `MatchCamera` uses to decide whether a cut is worth
taking — is now one case of it rather than a second, separate answer to the
same question.

### The chain barely ran at all, because knockdown was a latch

The bigger finding was in the state-entry counts. Both wrestlers entered
`GRAPPLE_HOLD` **exactly three times, in every single seed** — a suspiciously
flat number for a system with seeded per-match variation — while 6 to 13
strikes landed. A match was playing two or three of the eighteen authored
paired moves and then producing no more tie-ups at all.

The cause: knockdown was `combat.total_damage() >= KNOCKDOWN_DAMAGE`. That is
a test on a quantity that only ever rises, so the first crossing latched it
true for the rest of the match and **every later hit, a 4-damage jab
included, put the man back on the mat**. From ~100 damage onward the match was
strike → knockdown → cover → kickout → getup → strike, because the AI's
"opponent is down, walk in" branch owns every tick a wrestler spends down.

This is the same shape as the bug the previous round fixed in the kickout
window and the one before it in the momentum ceiling: a *scale* or an *event*
expressed as a bare comparison against a running total. A knockdown is an
event, so it is now measured from the last one — `_damage_at_last_knockdown`,
and a wrestler goes down again once he has taken another `KNOCKDOWN_DAMAGE`
*since*. Damage itself still accumulates untouched, so the pin and submission
gates that read it are unaffected.

### Measured

Ten AI-vs-AI seeds (1–10), same seeds and same budget before and after:

| | before | after |
| --- | --- | --- |
| seeds where a signature fired | 3 | **9** |
| seeds where a finisher fired | 7 | **4** |
| seeds where both fired | **0** | **4** |
| seeds where the chain skipped a rung | 7 | **0** |
| grapple moves per match (mean) | 2.8 | **3.6** |
| strikes per match (mean) | 6.6 | 9.2 |
| knockdowns per match (mean) | 1.3 | 0.6 |

All ten seeds still reach a real finish (pinfall or submission), both finishes
still occur, and the chain is walked in order in every seed that climbs it.
The finisher becoming *rarer* is the honest consequence of no longer being
reachable by skipping: it is now the fourth grapple of a chain rather than a
gate a jab can cross.

Regression: gdUnit4 **190/190, 0 errors, 0 failures** (175 before, plus
fifteen new); seeds 1, 2, 3, 5, 7 all finish with **zero illegal FSM
transitions**; and a recorded replay played back twice produces a
byte-identical end-state hash
(`83ae893794d5f9ea8a2b26feb45460d5e18c596c50cde7a4acc49d1b083219db`). The
hash *changed* against the pre-round baseline, which is expected and not
hidden — this round deliberately changes what a match does; determinism is the
contract, not the value.

### What this did not settle

- **The chain is tight against what a match affords.** A full climb needs four
  grapple resolutions and a match now affords 3.6 on average, which is why the
  finisher lands in 4 seeds of 10 rather than most. That ratio is an artefact
  of the constants, not a measured target: `gauntlet/refs/` says nothing about
  how often a real match should reach a finisher.
- **Nothing here is reference-tuned.** `POWER_THRESHOLD`, `SIGNATURE_THRESHOLD`
  and `FINISHER_THRESHOLD` are unchanged and remain reachability values; the
  frame data, damage and momentum on all 18 paired moves still trace to no
  measurement. `timings.md` marks strike active/recovery and reversal-window
  length pending, and has nothing at all on strike-to-grapple ratio.
- **A match can still be won almost entirely with jabs.** Seed 8's winner
  finished on 66 unspent momentum having landed one grapple and one power
  move, taking the match with 8 strikes. Strikes feed the same meter the
  grapple chain spends, and `close_strike_chance` (0.45) is an unmeasured
  first-pass value.
- **Paired-move *quality* is untouched.** This round is about whether the
  chain runs and in what order. Whether the 18 moves read well — the other
  half of the slice's name — needs a GPU-backed capture, and every capture
  here is llvmpipe, which `evidence_gate.py --visual` voids for exactly that
  judgement.
- **Still AI-vs-AI.** No human has played a match on a gamepad.

## Gauntlet: the pin and the kickout (round 1)

This slice had never had a round — its gap line was still Phase 0's "phase 4
not yet started" — but the code was further along than that implied, and the
reference corpus already held a frame-exact three-count. So the round started
by measuring both sides of that comparison rather than either alone.

`game/tools/probe/pin_probe.tscn` runs AI-vs-AI matches headless and
reconstructs every fall and every hold: the count each cover reached, whether
the defender kicked out and how much of the meter he filled, the window he was
given and the damage and momentum that produced it, both submission rates, and
the method the match ended on.

```
godot4 --headless --path game --fixed-fps 6000 \
    tools/probe/pin_probe.tscn -- --seeds 1,2,3 --trace
```

`MatchReferee` exposes no signal for a fall ending, so episodes are rebuilt by
polling `is_pin_active()`/`pin_count()` once per physics frame — enough,
because the referee latches the count for exactly the reason the HUD needs it
latched.

### The count was already measured; the lead-in into it was not

`COUNT_TICKS = [60, 135, 195]` puts the slaps 1.25s and 1.00s apart, which is
the cadence `timings.md` frame-stepped at native 30fps with no sampling gaps.
That half was right, and the entry in `timings.md` claiming "no
referee/pinfall-count system exists in code to compare against" was simply out
of date — corrected in this round.

The first number was not measured. `match_referee.gd` said so itself: the
lead-in from the cover to "1" "keeps its existing 60 ticks and is the one
number here still owed a measurement". So this round measured it, walking the
same pinfall backwards from the known "1" onset at 1091.000s:

- **cover applied — 1087.400s** (`frames/pin_cover_applied.jpg`)
- **referee settles into counting position — ~1089.467s**
  (`frames/pin_ref_in_position.jpg`)
- **count "1" — 1091.000s**

That is **3.60s** cover-to-"1", and the interesting part is the split:
**~2.07s of it is the referee walking across the ring.** This project has no
referee actor — nobody crosses anything, a cover starts where the footage has
him already down — so the comparable half is the **~1.53s** from
referee-in-position to the first slap, i.e. 92 ticks. `COUNT_TICKS[0]` is now
92, and the count no longer starts half a second early. Adopting the whole
3.60s would have imported two seconds of an actor that does not exist here.

While frame-stepping that window, the pin's on-screen UI got recorded into
`hud.md` too: the cover puts exactly two things on screen, the count digit and
an "L1 / CANCEL" prompt that arrives at 1089.067s — with the referee, not with
the cover. **No marker, no target window, no defender-side fill bar anywhere
in the sequence**, which is what this project's `PinMinigame` is built out of.
That is one instance and it is logged as one: this cover ended in a clean
three-count with no kickout, so a defender-side meter that only appears when
the defender is contesting would be absent for exactly that reason.

### Lengthening the count moved the kickouts, which is the real finding

Making the fall 227 ticks instead of 195 without touching anything else made
every kickout land *before* the referee's first slap instead of after his
second. `PROGRESS_THRESHOLD` (12.0) had been calibrated against a 195-tick
fall — its own comment says as much — so a longer count with an unchanged bar
is simply an easier one, and an escape stopped reading as a near-fall at all.

The bar is rescaled by the same 227/195 the fall grew by (12.0 → 14.0) and
`test_pin_count_schedule.gd` now guards the coupling rather than either
number, because this is the same shape of defect the previous two rounds
found: two constants that must move together, with nothing making them.

### The submission was a comparison wearing a contest's clothes

Ten seeds, five holds, every single one resolving in **61–63 ticks** with the
loser's ring at **0.96–0.99** of its break point. A photo finish every time is
not a close contest; it is a tell.

The mechanism: `attacker_rate` rose with the targeted limb (`1.0 + limb/100`)
while `defender_rate` was **flat** (`1.0 + SUBMISSION_ESCAPE_LIMB/100` = 1.6),
and the referee only starts a hold in a narrow band of limb damage straddling
that same crossover. So the two rates were always within a couple of percent
of each other, both bars climbed monotonically to the same break point, and
the outcome was `limb > 60.0` — a threshold comparison, decided before the
first tick, with the defender's input contributing nothing but "held".

Two changes, both keeping the crossover the old code was built around:

- **The defender's rate now mirrors the attacker's around
  `SUBMISSION_ESCAPE_LIMB`** instead of sitting flat. He still wins exactly
  when the limb is under 60 — that property has its own doc comment and is
  preserved — but the margin now grows with the damage instead of being the
  same sliver everywhere.
- **A dead heat is resolved by a seeded flip.** With mirrored rates a limb
  sitting exactly on the crossover makes them identical, and 2 of 10 seeds
  landed there. `_tick_submission()`'s `if/elif` was quietly awarding those to
  the attacker — "the attacker wins ties" as a rule nobody chose, hidden in
  the checking order. That is the tie-up bug this project already fixed once,
  and it is fixed the same way.

`BREAK_POINT` moved 100 → 240, which is the one number here with a
measurement behind it: 240 at the crossover rate is 150 ticks, and
`timings.md` frame-stepped a real hold at **~2.5s** (673.00s → 675.5s) from
applied to the referee's break signal. Holds now run 146–151 ticks. Read the
caveat in `timings.md` before treating that as settled — it is a rope-break
cycle rather than a hold played to a tap, and it is a single instance.

### Measured

Ten AI-vs-AI seeds, same seeds and budget on both sides.

| | before | after |
| --- | --- | --- |
| kickouts landing at the "2" or later | 3 of 3 | 3 of 3 |
| falls reaching a three-count | 6 | 6 |
| hold duration | 61–63 ticks (1.02s) | **146–151 ticks (2.44s)** |
| loser's ring at the end of a hold | 0.96–0.99 | **0.94–1.00** |
| dead heats resolved by `if/elif` order | 2 | **0** |
| pinfall / submission / unfinished | 6 / 4 / 0 | 6 / 4 / 0 |

The count schedule is the part that actually moved against the reference:
the lead-in went from 1.00s to the measured 1.53s, and a fall from 3.25s to
4.53s in total.

Regression: gdUnit4 **205/205, 0 errors, 0 failures** (190 before, plus
fifteen new — a suite pinning the count schedule to `timings.md`, a suite for
the submission tie-break, and a rewritten submission-race suite). Ten seeds
finish with zero illegal FSM transitions. A recorded replay played back twice
gives a byte-identical end-state hash
(`4523f7af52c3f99110629ca4d4593753f5068c24288e4efaf6ad87919b146439`); it
differs from the previous round's, as it must, since this round deliberately
changes what a match does — determinism is the contract, not the value.

### What this did not settle

- **The submission still isn't a contest, it's a steeper comparison.** Both
  rings climb monotonically off constant rates; the defender's only input is
  "held", which the AI holds every tick and a human would too. There is no
  decision in it — no timing, no target, nothing like `PinMinigame`'s window
  or `TieUpMinigame`'s press race. The slope makes the *result* legible; it
  does not make the hold playable.
- **The referee's own gating band is what flattens it.** Holds start only
  where `SUBMISSION_LIMB_THRESHOLD` (55) and `PIN_PREFERENCE_DAMAGE` (140)
  allow, which is a limb band of roughly 55–65 straddling the crossover — so
  however steep the slope, every hold in practice starts near the tie. Both
  of those constants are reachability values.
- **Four of ten matches still end on the first knockdown**, ~10s in, because
  a submission is available there and resolves the moment it starts. Nothing
  in `gauntlet/refs/` measures how long a match should run or how many
  near-falls it should have, so this round did not touch it.
- **A match still has one or two covers, and a kickout only in 3 of 10
  seeds.** The second fall of a match is always at the 0.05 window floor
  (damage past `KICKOUT_DAMAGE_REFERENCE`), so it is arithmetically
  unescapable — the fall is a formality. Whether that is right is not
  measurable against anything in the corpus.
- **`PROGRESS_THRESHOLD`'s base 12.0 is still unmeasured.** What changed is
  that it can no longer drift when the count length does; how hard a kickout
  should be remains a first-pass value.
- **The kickout minigame has no UI.** The HUD draws the count and the hold
  meter and nothing the defender could play a kickout against, so the
  minigame in this slice's name is currently unplayable by a human. The
  reference frames don't settle what that UI should be either — see the
  caveat logged in `hud.md`.
- **Still AI-vs-AI.** No human has played a match on a gamepad.

## Gauntlet: locomotion & strike feel (round 1)

`gauntlet/refs/timings.md` had carried a "pending" on strike active/recovery
through two searches. Both had ended the same way: the source clips are
continuous mutual trading, with no window where one wrestler strikes an
opponent who isn't striking back. This round went looking a third time, and
found one.

`game/tools/probe/feel_probe.tscn` measures the cadence side: how long every
FSM state actually lasts in ticks, how landed strikes are spaced inside an
exchange, and how far apart the two men are over a whole match.

```
godot4 --headless --path game --fixed-fps 6000 \
    tools/probe/feel_probe.tscn -- --seeds 1,2,3 --trace
```

Durations come from observed state occupancy rather than from reading the
constants back, so a state that ends early reports what it actually was.

### An isolated strike, at last

`wwe2k26_footage_01.mp4`, 230.3s–231.5s: Lesnar throws a big cocked overhand
blow at an opponent standing passively who never counters, and the camera
holds one continuous shot across the whole action — which in this clip is
close to the longest available, since it cuts roughly every two seconds in
this region. Every frame inspected at native 30fps:

- **windup start 230.333s** (`frames/strike_heavy_windup_start.jpg`; still
  neutral one frame earlier)
- **contact 230.633s** (`frames/strike_heavy_contact.jpg`)
- **guard reset ~231.367s** (`frames/strike_heavy_guard_reset.jpg`), settled
  into a neutral stance by ~231.433s

So **startup ~0.300s (9 frames), contact-to-fight-ready ~0.73–0.80s**, whole
action ~1.03–1.10s.

**The finding is not the numbers, it's that they disagree with the other
instance.** The jab measured at 668.3s has a ~4-frame startup; this has ~9.
Strike frame data in the reference is not one number, which means any single
startup shared across strike moves is wrong by construction. This project
shares `startup_frames = 8` between `strike_jab.tres` and `strike_kick.tres`.
The jab's 8 is the measured one — `timings.md` still said it was 6, stale
since someone already adopted the measurement — and the kick's is unexamined.

`running_attack_clothesline.tres` is this project's heavy strike, and it was
paced like a light one: startup 14 ticks against a measured 18, and recovery
16 ticks (0.267s) against a measured 0.73–0.80s — about a third of it. A
heavy strike whose recovery is a third of the reference's isn't a
commitment, it's a jab that hurts more. Now 18 and 46.

Video cannot separate *active* from *recovery* — a hitbox has no visual
signature — so the measured quantity is `active_frames + recovery_frames`
together, and the test asserts it that way.

### The getup was measured against the wrong constant

`timings.md` measured two getups and was explicit that they are a two-speed
mechanic rather than sample variance: ~2.10s rising by himself, ~1.14s with
an "R1 INSTANT RECOVERY" prompt visible at rise-start. It then compared both
against `WrestlerController.GETUP_TICKS = 90` and concluded the project sat
"between the two measured speeds".

That was the wrong quantity. `GETUP_TICKS` is how long a wrestler lies
**prone**; the rise itself was an unnamed literal `20` inside
`_process_down()` — **0.33s, about a sixth of the measured default rise** —
applied identically whether he beat the count or the timer simply ran out.
The project had the two-speed distinction on the prone side (an input cuts
`DOWN` short) and then threw it away on the rise.

Both are named now, and the rise carries the two numbers the corpus asked
for: `GETUP_RISE_TICKS = 126` (2.10s) and `GETUP_RISE_FAST_TICKS = 68`
(1.14s), chosen by whether the wrestler pressed his way up. Measured over
ten seeds, `GETUP` went from 20 ticks flat to 126.

### Measured

Ten AI-vs-AI seeds, same seeds and budget on both sides.

| | before | after |
| --- | --- | --- |
| `GETUP` duration | 20 ticks (0.33s), always | **126 ticks (2.10s)** |
| heavy strike, contact to fight-ready | 21 ticks (0.35s) | **51 ticks (0.85s)** |
| `STRIKE` duration | 31.2 ticks mean | 31.2 ticks mean |
| landed strikes / match | 9.2 | 7.7 |
| gap between strikes in an exchange | 30.8 ticks (0.51s) | 30.8 ticks (0.51s) |

Regression: gdUnit4 **216/216, 0 errors, 0 failures** (205 before, plus
eleven new pinning the getup pair and both strikes' frame data to
`timings.md`). Ten seeds with zero illegal FSM transitions. A recorded replay
plays back twice to a byte-identical end-state hash
(`4523f7af52c3f99110629ca4d4593753f5068c24288e4efaf6ad87919b146439`).

### What this did not settle

- **The AI never runs, so the running attack never happens.** `RUN` entered
  6 times in ten matches and every one of them was the *whipped* wrestler's
  rebound autopilot; `RUNNING_ATTACK` entered **zero** times. `input["run"]`
  is only ever set inside `GRAPPLE_HOLD` by the whip decision, so a standing
  AI has no way to charge. An authored move with its own `MoveDef`, its own
  reversal window and its own tests never fires in AI-vs-AI play — which
  also means this round's retune of it is measured against the reference but
  unexercised in a match. Giving the AI a charge behaviour needs a frequency
  nobody has measured, so it is named here rather than guessed at.
- **The fast getup is likewise unexercised.** A human can press up; the AI
  has no policy for it, so all four rises in ten matches took the default
  2.10s. How often a wrestler should take the quick recovery is unmeasured.
- **There is no neutral.** `IDLE` was entered 218 times for a mean of **3.2
  ticks** — the wrestlers blip through it between actions and never stand
  in it. Mean separation over whole matches is **0.96m** against a
  1.15m strike range, and the two never get further apart than 3.29m in a
  ring several times that wide. So there is no spacing, no circling, no
  standoff: two men permanently inside punching distance. Whether that is
  wrong is not measurable against `gauntlet/refs/` — ring-crossing run speed
  is still marked pending there, after a survey that found no usable sprint
  — but it is the largest single difference between how this plays and how
  the footage looks.
- **`MOVE_SPEED` (3.5) and `RUN_SPEED` (7.0) remain unmeasured**, for the
  same reason: nothing in the corpus times a wrestler crossing the ring.
- **The jab's own active/recovery is still unmeasured.** The isolated
  instance is a heavy blow; a jab's recovery needs a jab, and the two
  differ by more than 2x in startup so one cannot stand in for the other.
  `STUNNED_TICKS` (45) gets a lower bound only — the struck man is doubled
  over for ≥0.4s with no citable end frame.
- **Still AI-vs-AI, and `FEEL_BAR.md` says that is not enough.** A feel
  slice is signed off only after a human plays a match on a gamepad. Nobody
  has.

## Gauntlet: the renderer every visual number was measured on

Two visual slices had sat at "contested" for two rounds with the same
sentence in each gap line: *lighting consistency and material believability
remain UNJUDGED — every capture is llvmpipe and `evidence_gate.py --visual`
voids them for this slice.* That reads like a hardware problem waiting on
better hardware. It was not.

### The rule was aimed at the wrong thing

`ARCHITECTURE.md` barred software renders from visual slices. But two
different things had been rolled into one word:

- **The pipeline** decides what the renderer can do at all. Forward+ has
  SSAO, SSR, SDFGI and volumetric fog and tonemaps one way; Compatibility
  has none of them and tonemaps another. Its pixels are not the game's
  pixels.
- **The rasteriser** decides how fast those pixels arrive. A CPU is slow.
  It is not wrong.

`project.godot` ships `forward_plus`. `run_capture.sh` forced
`--rendering-driver opengl3`. So every capture this project has ever taken
went through the pipeline the game does not ship — and the ban on software
rendering, which was about the *other* variable, is what stopped anyone
noticing, because it meant no visual capture was ever examined closely.

The manifest could not have caught it either. `rendering_driver` was read
from `ProjectSettings`, which reports `forward_plus` during a Compatibility
run too. It is now `RenderingServer.get_current_rendering_method()`, which
reports what actually ran.

### What the shipping renderer measures

Same scene, same `measure_silhouette.py`, one frame apart:

| pair | `gl_compatibility` | `forward_plus` (ships) | reference |
| --- | --- | --- | --- |
| mat luminance | 0.458 | **0.172** | 0.43–0.49 |
| mat ↔ wrestler A | 0.290 | **0.094** | 0.24–0.31 |
| mat ↔ wrestler B | 0.291 | **0.044** | 0.24–0.31 |
| wrestler ↔ wrestler | 0.001 | **0.050** | 0.00–0.07 |

Round 2's headline — *all four figures inside the reference band* — was
true of a renderer nobody plays on. On the shipping one, three of the four
are outside it and the mat sits at 37% of its exposure anchor. `void_fraction`
moves the same way: 0.008 on Compatibility, **0.063** on Forward+, which
retires round 2's warning that the number had gone below the reference floor
and must not be pushed further. It had not.

One figure got *better*. A↔B is 0.050 against the reference's own 0.070,
where Compatibility flattened it to 0.001 — so round 2's note that the two
men were "arguably tuned too flat" was an artefact of the renderer, not of
the colourway.

And one thing only Forward+ shows: `_house_lit()`'s emission compensation
**over-returns**, so the crowd is now the brightest thing in the frame. The
reference's crowd sits at 0.014, *behind* bright ropes.

`test_wrestler_colorway.gd` never failed through any of this, and was right
not to: it asserts renderer-independent albedo mechanisms. That is exactly
why it kept passing while the rendered numbers were wrong. A test that
cannot see the defect is not a broken test; it is a test of something else.

### The rule now

`forward_plus` is admissible for a visual slice **whatever rasterised it**,
carrying a recorded `software_rasterised` caveat. `gl_compatibility` stays
void. And **no software capture of either pipeline may support a performance
claim** — frame cost is precisely what a CPU rasteriser gets wrong, so the
gate grew `--performance` for that half. CI asserts all four cases.

Nothing here says the game looks good. It says the game can now be looked at.

### Three tools the loop did not have

Every measurement in the repo read *named regions* — this mat, that
wrestler. Nothing compared a whole frame to a reference frame, which is
what priorities 2 and 3 of `VISUAL_BAR.md` actually are.

- **`tools/refs/compare_frame.py`** compares the statistics a look is made
  of — tone percentiles, local contrast, saturation, warm/cool balance, edge
  density at two scales — rather than pixels, because our frame and a
  broadcast still share no geometry, pose or camera, so a pixel diff would
  measure the framing and nothing else. It letterboxes-crops first; the wide
  standoff reference is mostly black bars.
- **`--art-shots`**, six fixed cameras (wide broadcast, ringside low, ring
  corner, mat close, stage wide, crowd bank). A beat capture frames whatever
  the match was doing, so two rounds of a slice never look at the same
  pixels and "did this round improve the ring" is not answerable from them.
- **`tools/gauntlet/round_check.sh`** — suite, evidence gate and replay hash
  as hard gates, every measured bar reported against a stored baseline.

Priorities 2 and 3 have numbers for the first time, and they are not close:

| | ours | reference |
| --- | --- | --- |
| fine detail (edge density) | 0.145 | 0.567 |
| coarse detail | 0.097 | 0.312 |
| highlights (p95) | 0.206 | 0.427 |
| saturation | 0.218 | 0.306 |
| mean luminance | 0.083 | 0.168 |

The highlight figure is the one to read twice: at p95 0.206 against 0.427,
essentially nothing in our frame carries a specular highlight.

### Verification

gdUnit4 **216/216, 0 errors, 0 failures**. The capture passes
`evidence_gate.py --visual` under the amended rule and prints its caveat.
`replay_end_state_hash` is recorded as the baseline for every round that
follows, which is how a cosmetic change proves it stayed cosmetic.

### What this did not settle

- **Nothing about how the game looks has changed yet.** This round moved the
  measuring apparatus, not the pixels. Every gap above is still open.
- **The exposure anchor has to be re-solved on Forward+**, and that is a
  lighting job. The ring rig going 2.2 → 4.5 in round 2 solved a
  Compatibility exposure problem.
- **No performance claim is available from this machine at all**, and none
  is made. Volumetric fog, lightmaps and crowd LODs all cost real frame time
  that is unmeasured here.
- `compare_frame.py`'s tolerances are engineering values chosen to flag
  roughly the right things. They trace to no reference measurement.

## Gauntlet: the ring, its lighting and its materials (round 3)

Three builders in parallel, in separate worktrees with disjoint file
ownership, each running its own bounded loop against `VISUAL_BAR.md`, with
this session as the standing critic between rounds. The first round of any
visual slice ever judged on the pipeline the game ships.

### What landed

- **Lighting** (`core/lighting/arena_lighting.gd`, new). A real rig replaces
  emission-as-lighting: ring key and top fill on the truss, a cool rim pair, a
  twelve-fixture house wash aimed outward at the bowl, a stage wash, and fog
  volumes the key fixtures light through. Tonemap, glow and SSAO on the
  Environment; ambient down from 0.35 to a bounce floor of 0.06.
  `_house_lit()` survives, demoted from *the* lighting to a floor for faces no
  fixture reaches — with the argument, which is correct, that emission has no
  falloff, casts no shadow and puts no rim on anything, so a hall lit by it
  cannot satisfy priority 2 in principle.
- **Materials** (`core/materials/material_library.gd`, new). One resolver for
  named materials: full map sets, texel density expressed as a physical
  `tile_metres` rather than a repeat count, metallic asserted 0.0 or 1.0 in
  code, mipmaps back on. Candidate colour maps were *scored* rather than
  chosen by eye — rescaled to the pixel size their tile actually occupies in
  the wide shot and run through the edge count — and four of six measured
  0.000–0.034 at that scale, i.e. flat colours with a file behind them.
- **The ring** (`core/ring/ring_builder.gd`, new). Sagging rope tubes at three
  heights, turnbuckle pads with straps and buckles, post caps, a pleated
  apron, steel steps, and a woven canvas carrying an original centre mark. The
  frozen dimensions are asserted at runtime rather than merely commented, and
  the ring's colliders stay authored in `ring.tscn` untouched: rope *sag* is a
  displacement of the rendered mesh only.

### Measured

Forward+, software-rasterised, against `wide_standoff_broadcast_angle.jpg`:

| | before | after | reference |
| --- | --- | --- | --- |
| saturation | 0.220 | **0.311** | 0.306 |
| mat luminance | 0.172 | 0.359 | 0.43–0.49 |
| highlights p95 | 0.210 | 0.473 | 0.427 |
| mean luminance | 0.083 | 0.111 | 0.168 |
| fine detail | 0.327 | 0.273 | 0.614 |
| coarse detail | 0.212 | 0.202 | 0.343 |
| void fraction | 0.063 | 0.015 | 0.010–0.066 |

gdUnit4 **216/216**, and `replay_end_state_hash` **byte-identical** — which
is the whole evidence that three agents rebuilding the look of the game
touched no gameplay.

### The critic's own tools were wrong twice, and a builder caught both

This is the part worth keeping. `compare_frame.py` was written here to give
priorities 2 and 3 numbers for the first time. A builder disputed its output
instead of accepting it, and was right twice:

1. **It compared a 1280×720 render to a 640×364 still without resampling.**
   Edge density is a rate per pixel, so our frame spread the same incident
   over four times the area. One unchanged frame measures 0.147 native and
   0.315 at the reference's size.
2. **It thresholded an absolute *linear* gradient.** A surface cannot produce
   a gradient larger than its own level, so at the 0.014–0.020 linear the
   house-lit hall renders at, the threshold demanded 50–70% local contrast
   while the mat cleared it with 2%. Measured: edges registered on 0.089 of
   dark pixels against 0.199 of bright ones — a 2.2× bias against exactly the
   surfaces the arena is made of.

Both fixed. The deficit survives at about **1.8×**, stable across every
threshold tried, so the direction was right and only the magnitude was wrong.
Every number this project published from the broken version — including the
briefs the builders were working to — was overstated and has been restated.

A third caveat, found while tuning: the video wall owned 36.5% of the
above-p95 pixels, and dimming it cost fine detail **0.361 → 0.273**. A large
blown rectangle against a dark backdrop manufactures edges and glow
gradients, so edge density can be inflated by the very defect being fixed.
The lower number is the honest one.

### What this did not settle

- **The exposure anchor is still unfinished.** The mat reads 0.359 against a
  0.43–0.49 band. It moved a long way from 0.172 and it is not there.
- **Fine detail is 0.273 against 0.614**, the largest open gap on the board,
  and it went *down* on the landed build for the reason above.
- **The turnbuckle pads are the wrong shape** — full-height squared-off
  towers where a real pad is a fat cushion at rope height. They dominate the
  ring-corner shot.
- **The crowd is still two-box impostors**, and at ring-corner range they read
  as flat rectangles. **Ringside is still a black void**: no announce table,
  no chairs, no barricade detail.
- **No performance claim is available from this machine**, and none is made.
  Volumetric fog, a twelve-fixture wash and 1K map sets all cost frame time
  that is unmeasured here.
- Fixture count, fog density, rope sag depth and turnbuckle proportions trace
  to **no reference measurement**. They are coverage decisions, named as such.

## Match the ring and ringside to an external reference (round 4)

Not a gauntlet round. A direct instruction: make the ring and the ringside
area look like [this Sketchfab
model](https://sketchfab.com/3d-models/wrestling-ring-76f8cc19b9ad458685313bad672ea49c)
as closely as possible.

**The asset is not in this repository and never will be.** Sketchfab's API
reports `isDownloadable: false` with no licence grant. It is matched by hand as
a *visual reference*, which is exactly the treatment `gauntlet/refs/` already
gives the WWE 2K stills, and what `ARCHITECTURE.md`'s IP guardrail requires.
The observations are written down in `gauntlet/refs/ring.md`; the image is not
committed, per the convention in `refs/raw/README.md`.

Three decisions were taken with the user before any code moved: ringside is in
scope but the entrance stage, truss and upper bowl are not; the palette matches
the reference *fully*, branding included; and the lighting rig is untouched.

### What changed

The ring was a branded broadcast ring and is now a plain one. Canvas: the blue
field, the chevron centre mark, the two secondary marks and the painted border
are gone, leaving white canvas with wear, scuff streaks and deep panel seams.
Ropes: thin, black, near-taut, no tape wrap. Posts: square matte-black slabs,
axis-aligned, no steel caps. Turnbuckles: the 0.37 × 1.13m branded vinyl pads,
their straps and buckles and the whole `_pad_vinyl()` texture are deleted, and
each rope now ends in a sleeve and a clevis. Skirt: flat neutral grey, no print
band, no folds. Steps: their own `ring_steps` key, bare bright metal.

Ringside: the barricade became a run of discrete panels with cap rails and
outward legs; the slab got its scored panel grid; and the first four rows of
the lower bowl were flattened onto the floor and filled with 470 imported
folding chairs on their own MultiMesh — pointedly *not* sharing the crowd's
material, because `_crowd_material()` is a vertex shader that bobs whatever it
touches and a breathing chair is worse than no chair.

### The result: the silhouette bar, finally

All four of `VISUAL_BAR.md`'s figures are inside their bands, for the first
time on the renderer the game actually ships:

| | before | after | reference |
| --- | --- | --- | --- |
| mat luminance | 0.359 | **0.456** | 0.43–0.49 |
| mat ↔ wrestler A | 0.208 | **0.306** | 0.24–0.31 |
| mat ↔ wrestler B | 0.199 | **0.296** | 0.24–0.31 |
| wrestler ↔ wrestler | 0.009 | 0.010 | 0.00–0.07 |

This is not a lighting fix and no lighting was touched. It is arithmetic the
ring owned the whole time: the blue mat rendered *below* its own exposure
anchor, and a wrestler cannot sit 0.24–0.31 beneath a mat that is only at
0.359 — the ceiling was the mat. A white canvas raised it.

The value was solved, not picked. Two measured points (linear albedo 0.402 →
0.359 and 0.801 → 0.590) fit `rendered ≈ 0.692 · L^0.719` through this
tonemap, and 0.46 comes back as effective albedo ≈ 0.78 sRGB. The first pass
at a white mat, taken by eye, landed at 0.590 — overshooting as badly as the
blue one undershot.

### The cost, booked rather than buried

Measured on `wide_broadcast` against the same reference still:

| | before | after | reference |
| --- | --- | --- | --- |
| saturation | 0.311 | 0.216 | 0.306 |
| warm/cool | −0.337 | −0.153 | −0.333 |
| coarse detail | 0.209 | 0.137 | 0.343 |
| fine detail | 0.361 | 0.320 | 0.614 |
| void_fraction | 0.015 | 0.024 | 0.010–0.066 |

Saturation and warm/cool went from dead-on to clearly outside. That is the
instruction, not a slip. The reference is near-monochrome, the mat is 212k of
921k pixels in that frame, and replacing a blue mat carrying a high-contrast
mark with a neutral white one carrying wear cannot move those numbers any
other way.

What could honestly be recovered was recovered. The ringside tints were pulled
*halfway* back toward the hall's cool push rather than all the way to neutral,
at identical linear luminance so `_house_lit()` returns the same energy and the
house level is untouched. And the canvas seams were widened from 1.4cm to 4cm —
a number set by the measurement rather than by the thing being modelled, since
coarse detail is read off a heavily downscaled frame in which a 1.4cm seam does
not exist at all. That bought coarse detail 0.124 → 0.137. Going further would
mean putting decoration back on the mat, which is the thing the instruction
removed.

### Two things the white mat exposed

Both were already there and both were hidden by the blue.

The canvas weave has a 4-texel period, and its normal map re-lights it every
frame — which is precisely what that normal map is *for*, and precisely why the
two thread directions resolved into diagonal corduroy across the entire mat the
moment the field went white. Fixed by jittering each thread's own weight so the
pattern cannot beat with the pixel grid, and by cutting `CANVAS_RELIEF` from
4.0 to 1.5.

`ring_post` carried Metal032, which brings a *polished-metal roughness map*,
and a roughness map multiplies the scalar — so raising `roughness` to 0.94 did
nothing and the posts kept a hard vertical specular streak that read as moulded
plastic. The key now carries no map at all, which is also what the reference
shows: flat black padding returns almost nothing.

### Unchanged, and verified so

Suite 216/216, 0 failures, 107 orphans, exit code 101 — byte-identical to the
pre-round baseline, `test_determinism`, `test_replay_roundtrip`,
`test_camera_framing` and `test_wrestler_colorway` included. No
`CollisionObject3D` was created, moved or resized: the four `ring_ropes` bodies
`wrestler_controller.gd` bounces off, the 6m mat, the mat surface at y = 0 and
the ropes at ±3.1 are all where the measurement chain left them.

### Not judged here

- **The folding chair has no licence.** It arrived as a bare FBX with no
  licence file, no author and no source URL. This was raised against
  `ARCHITECTURE.md`'s "'free to download' is not a licence" rule, and the
  project owner decided to use it anyway. Recorded in
  `assets/environment/CREDITS.md` under its own heading rather than filed
  beside the CC0 scans, so nobody later mistakes it for one.
- **Material believability** remains UNJUDGED under llvmpipe, as every previous
  visual round has said.
- **No performance claim.** 470 chairs at 1448 triangles is 680k triangles in
  one draw call, on top of everything already in the hall. It was never
  measured on hardware and nothing here claims it is cheap.
- **`fine detail` is still far short** (0.320 against 0.614) and this round did
  not close it. Cutting the weave's relief to kill the corduroy cost some of
  it; `normal_scale` was returned to 0.75 to get part of that back, which is a
  compromise between two defects rather than a fix for either.

## Gauntlet: the Roman model's face and hair (round 2)

Not a scheduled round either. The user looked at a pair of art shots and asked
why one of the two Roman Reigns was bald and appeared to have holes in his
trousers, then — after a Sketchfab reference of the source model — why the
hair, beard, eyes and eyebrows were all sitting in the wrong place. Seven
passes.

### One bug was behind three of the four complaints

The model is rigged on **two** skeletons, and the split is not head-vs-body,
it is **body against everything worn**: 114 bones drive body, head, eyes, mouth
and teeth; 471 bones drive bottoms, beard, hair, wrist tape and shoes.

`WrestlerController` applied `physique_height` to `get_game_skeleton()`, and
`_find_body_skeleton()` selects `bone_count < 200` *by design* — so the
471-bone skeleton was never scaled at all. Measured on a live match:

| | body skeleton | worn skeleton |
| --- | --- | --- |
| WrestlerA | 0.98 | 1.00 |
| WrestlerB | 1.05 | 1.00 |

That single line explains all three reported defects at once. B's head was
inflated 5% inside hair that stayed at 1.0, so his scalp pushed through the
crown and he rendered bald while A, at 0.98, did not — one model, two heights,
reported as "they look like different men". The same mismatch pushed the body
through the trousers, which is the tan blotching on the thighs and shins that
had previously been patched with `GROW_FIXES` as though it were a skinning
disagreement. And it sat the beard on a face 5% larger than the beard was
fitted to.

The fix is `RomanModel.apply_physique_height()`, which scales every skeleton
the model is rigged on. `WrestlerController` falls back to the old
single-skeleton path when the model does not implement it, so the base rig is
untouched.

### The user was right twice, and I said otherwise twice

A drift test showed the beard-to-head offset was **constant**, and I read
"constant" as "correct" and reported back, twice, that the beard was not
misplaced. It was constant *and* wrong: a fixed offset is exactly what a
5%-larger head under an unscaled beard produces. Both times the user said it
still looked wrong, and both times they were describing the real bug. The
measurement was sound; the inference from it was not.

### The rest of the face

- `hair_ALPHA_skinned_001` (`Material.012`) had **no albedo texture at all**
  and drew as a solid slab z-fighting the real hair. Hidden — and confirmed to
  render nothing even when un-hidden and handed a mask.
- `eyelash_skinned` had no mask and was the black bar across the eyeball;
  `eye_caruncle_skinned` was sampling the *body* atlas and was the pink
  crescent under the lid. Both hidden. The eye reads correctly on the existing
  iris and pupil geometry.
- Beard and scalp moved from `ALPHA_SCISSOR` to `ALPHA_DEPTH_PRE_PASS`. A
  scissor threshold is a binary keep/drop; strand cards need the gradient.
- The beard mask was repainted by **interleaving horizontally-shifted copies**
  of itself, taking ≥0.5 alpha coverage from 0.0963 to ≈0.29 against the scalp
  mask's 0.3204. That adds strands *between* strands. Dilation was tried first
  and is wrong: at radius 7 it fattens each existing strand until the moustache
  renders as a slab.

### Verified

Hair- and beard-to-head offsets are constant to four decimal places across 200
frames of live match (the change at frame 200 is a yaw permuting x and z at
identical magnitude, not drift). QA leg shots are clean front and side, both
wrestlers, across faceoff, tie-up and action. Suite 246/246 throughout.

### Process note worth keeping

Godot serves textures from `.godot/imported/`, so a plain run renders the
**old** mask after the generator has written a new one. Two comparison renders
were wasted and a wrong conclusion nearly published — "dilation does nothing" —
before the cache was suspected. `godot4 --headless --path game --import`
between generating and looking. It is now written at the top of
`tools/assets/build_roman_hair_alpha.py`.

### The probe earned its keep on its first working frame

`extreme_poses.gd` ran properly for the first time and immediately falsified a
claim written two commits earlier. The comment above `GROW_FIXES` said the
0.006 grow "still covers ordinary skinning disagreement in extreme poses". It
does not: HIT_REACT, WrestlerB, frame 17 has an open hole at the hip with skin
through it.

That is *not* the scale bug coming back — the systematic 5% mismatch is gone,
and this residual is ordinary skinning disagreement under deformation. The
bottoms grow went 0.006 → 0.018, which closes the hole on the same seeded
frame with no visible inflation at the waistband or knee. 0.018 is not the
minimum; it was tried first and worked, and the intermediate values were never
rendered. The comment now says so.

Hair and beard hold up across all three states the probe reached (HIT_REACT,
DOWN, GETUP): no clipping through the mat, no detachment, no crown showing.

### What this round did not settle

- **Beard edge definition and the hairline's fringe** are still softer than the
  reference. Both are strand-card *geometry*: no threshold, blend mode or mask
  edit reaches them, so closing the gap means editing the cards themselves.
- **Pin and submission poses are unverified.** `tools/probe/extreme_poses.gd`
  covers DOWN, MOVE_EXEC, HIT_REACT and GETUP — the states a match reaches
  early. The pin states need the momentum ladder climbed first, which does not
  finish under a software rasteriser.
- The probe was committed once **with a parse error** (Variant inference on
  `WrestlerFSM.State.keys()`), which meant a background run failed silently
  while the silence was being attributed to a slow rasteriser. Found with
  `--check-only`; fixed in its own commit rather than amended away.

## Fix: the shipped build was neither Roman nor a clean canvas

Two defects reported off the deployed Pages build, both real, both mine.

### The deployed game was not Roman vs Roman

`project.godot` ships `scenes/match.tscn`, and `match.tscn` never set
`character_model_scene`. So it used `WrestlerController`'s default,
`wrestler_base.glb` — the box-built mannequin. Every Roman frame in this repo
came from `scenes/roman_match.tscn`, which overrides that property and which
**nothing ships**. Ten commits of work on the Roman model reached the
screenshots and never reached the game.

The first attempt set the model on `match.tscn` directly, and CI rejected it:
**246 tests, 2 errors, 6 failures**, all in `test_wrestler_colorway.gd`, all
`null instance` on `.mesh` and `.scale`. That suite reaches into the
*mannequin's* node structure — the gear meshes, the head meshes, the
`Mannequin` MeshInstance3D — and the Roman model has none of them.

Two corrections belong here, because both were asserted before they were
checked. The commit that made this change predicted that suite would "pass,
and measure something the frame no longer contains"; it did not pass, it broke
outright. And the commit that fixed it blamed a **ten-minute** CI slowdown
from the 52MB model. There was no slowdown: the tests step ran **42 seconds**
and failed on assertions. That figure came from polling the GitHub job API
across container suspensions and reading repeated `in_progress` as elapsed
time — the same misreading as the `pgrep` one in the round above, one layer
out.

The split below is still right, and for the reason the failures show rather
than the one first given: a test fixture and the shipped scene were the same
file, and the fixture's structure is load-bearing for a suite that the shipped
scene has no obligation to satisfy.

They are separate now. `scenes/play.tscn` inherits `match.tscn`, attaches the
Roman model to both slots, keeps `WrestlerA` human, and is what
`run/main_scene` points at. `match.tscn` goes back to the mannequin and stays
the light fixture the suite builds against. It is the same split
`roman_match.tscn` already used for the AI-vs-AI probes.

One consequence, stated rather than buried: `attire_body`, `attire_accent`
and `skin_tone` are **inert for rendering in the shipped scene**. The Roman
model brings its own textures and nothing in `RomanModel` reads those
properties. `test_wrestler_colorway.gd` still asserts on them, and still
passes — but it asserts against `match.tscn`, which is no longer what anybody
plays, so it now guards a colourway that reaches no shipped pixel. The same
applies to the `wrestler ↔ wrestler ≤ 0.07` figure in `VISUAL_BAR.md`: two
instances of one model are trivially identical, so that number stops being
evidence of anything. Both want revisiting; neither was changed here.

### The canvas had ruled black lines across it

Round 4 widened the panel seams from 1.4cm to 4cm to buy back the coarse
detail the deleted centre mark had been carrying, and deepened them to a flat
`-0.26` trench with a flat `+0.060` lip. Two hard steps. On a near-white mat
that is five black stripes ruled across the largest surface in the frame, and
that is exactly how it was reported.

The seam is now one smoothed profile — feathered dip, feathered lips — with
the trench cut from 0.26 to 0.10. Measured on the generated texture, the
column contrast across a seam falls from **78 to 45** of 255.

`SEAM_HALF` did not move. Round 4's own note says width is the part that
survives the downscale the coarse-detail metric reads, and depth is the part a
viewer reads as a painted line; this trades the second and keeps the first.

**Not measured: the coarse-detail figure.** Re-running `compare_frame.py`
needs a `wide_broadcast` capture, and captures do not complete in this
environment — the container suspends between turns, so a render that takes
minutes of CPU never accumulates them. The expectation from round 4's own
reasoning is that the drop is small, since width is unchanged. That is a
prediction, not a result, and it is not being recorded as one.

## Feature: depth fog for the browser build (the second attempt)

The hall reads flat in the browser because `FogVolume` is Forward+ only —
Godot's Web platform falls back to `gl_compatibility`, `_build_fog_volumes()`
returns early there, and the far stands end up at the same clarity as the
ropes. `Environment` fog *is* supported on that renderer, so it can put air
back.

**Attempt one failed and is worth recording.** It used the default
`FOG_MODE_EXPONENTIAL`, which begins at the near plane: it fogged the mat and
the wrestlers along with the hall, and the result was a grey wash. It moved
numbers and it made the frame worse, so it was reverted.

`FOG_MODE_DEPTH` is what that attempt lacked. It takes a begin distance, so
the fog can start *beyond the ring* and never touch the subjects. The camera
sits 3.2–9.0m from the pair's midpoint and the far ropes are at most 3.1m past
it, so no ring geometry is ever more than ~12.1m from the lens. `FOG_BEGIN` is
13.0.

The first pass at *this* attempt was also wrong, in the opposite direction:
`fog_light_energy` at 1.0 against a tint of `(0.62, 0.68, 0.86)` made the fog
**add** light, turning a dark arena milky white. The fog colour is the value
distant geometry fades toward, so in a dark hall it has to be dark.
`FOG_ENERGY` is 0.12, landing the tint just under the crowd's own level.

Measured on the same `gl_compatibility` frame, before against after:

| region | before | after | delta |
| --- | --- | --- | --- |
| mat centre | 0.4466 | 0.4466 | **+0.0000** |
| wrestlers | 0.0758 | 0.0761 | +0.0003 |
| near chairs | 0.0247 | 0.0252 | +0.0005 |
| mid crowd | 0.0001 | 0.0024 | +0.0023 |
| upper crowd | 0.0023 | 0.0147 | +0.0125 |

That is the whole claim: nothing in front of the ropes changes, everything
behind them gains depth. **These are compatibility-renderer numbers and
`VISUAL_BAR.md` rules those void for judging the bar — that still stands.**
They are a before/after differential inside one renderer, not a gauntlet
measurement, and they are not offered as one.

Forward+ is untouched and verified so: instantiating `play.tscn` headless
(which reports `forward_plus`) leaves `fog_enabled = false` and
`volumetric_fog_enabled = true`. That same fact means **the test suite never
exercises this path** — headless is Forward+, so the guard always takes the
early return. It is covered by rendered frames only, via
`tools/probe/compat_shot.gd`.

`fog_sky_affect` is 0.0 and that is load-bearing rather than tidiness: the
background is a flat near-black and `VISUAL_BAR.md` bands `void_fraction` at
0.010–0.066. Letting fog lift the void would eat that band directly, and
lifting the void was part of what made both failed passes read as a wash.

## Fix: no lines on the canvas at all

The softened seams still read as lines, and the project owner asked for a mat
without any. They are deleted — not softened again. `_canvas()` now draws
weave, wear noise, the streak fields and the centre traffic darkening, and
nothing with an edge. The `SEAM_*` constants are gone; `CANVAS_PANEL` stays as
the documented 1.2m mill width for whatever models panels next, since the next
attempt should be a normal map or an albedo shift rather than a line.

**The cost, measured rather than warned about.** `compare_frame.py` on the
same fixed-park Forward+ frame, seams against no seams:

| | with seams | none | delta |
| --- | --- | --- | --- |
| edge_density_coarse | 0.1116 | 0.1088 | −0.0028 |
| edge_density_fine | 0.3222 | 0.3176 | −0.0046 |
| tile_contrast | 0.8472 | 0.8471 | −0.0001 |
| mean_luminance | 0.0965 | 0.0968 | +0.0003 |

Far smaller than round 4's framing of the seams would suggest, and the reason
is that most of their contribution had already gone when the trench was cut
from 0.26 to 0.10 in the previous change. What was deleted here was the
remainder.

**These are not comparable to round 4's 0.137.** That figure came from the
`wide_broadcast` shotlist frame; this is `tools/probe/compat_shot.gd`'s fixed
park, which sees a different amount of ring and hall. It is a valid
before/after differential on one identical framing and nothing more. The
shotlist number has not been re-measured.

This is a look decision overriding a measurement, stated as such. If coarse
detail ever has to be recovered it comes from the weave, the wear and the
streaks — not from putting lines back.

## Fix: the apron banner was cropped, and the browser was over-saturated

Three things reported off screenshots. Two were real defects; one was a doubt
that a measurement settled.

### The banner was showing a third of itself

`ApronNorth`/`South`/`East`/`West` used a `BoxMesh`, and Godot unwraps a box
into a **3x2 atlas** — measured, not assumed:

```
outer face (normal 0,0,1):  u=[0.000..0.333]  v=[0.000..0.500]
```

So the apron sampled the **left third, top half** of a 1929x544 banner. The
AEW mark is centred and the right-hand TNT roundel is at the far edge, so
neither was ever inside that window. The `uv1_scale = (2,1,1)` that was meant
to fix the aspect just stretched the crop to `u=[0..0.667]`.

The mesh is a `QuadMesh` now — one face, clean `u=[0..1] v=[0..1]`, verified
the same way. The box's 0.1m of thickness is not missed; `refs/ring.md`
describes a flat hanging skirt.

The first version of this fix then showed the banner **twice** per side, on
the reasoning that one copy stretched across a 7.333-aspect face would be
2.07× too wide for a 3.546-aspect image. That reasoning was right and the
conclusion was not: tiling is not the only way to keep proportions. One copy
now, fitted rather than stretched or repeated —

```
scale.x  = 7.3333 / 3.5460 = 2.0681     the face is 2.07 banners wide
offset.x = -(2.0681 - 1) / 2 = -0.5340  centre it
texture_repeat = false                  clamp, do not tile
```

— which works because both edge columns of the supplied artwork are its own
near-black cloth, sampled rather than assumed: left `(2,2,2)`, right
`(34,38,37)`. The clamp extends that fabric, so the marks sit centred on an
unbroken skirt with no visible join.

A second bug came out with it. `ApronEast` and `ApronWest` both carried
`rotation.y = +1.5708`, which was harmless on a box (all six faces draw) and
would have made West face *into* the ring as a single-sided quad. West is
`-1.5708` now.

### The browser build really was over-saturated

Reported by eye, confirmed by `compare_frame.py`, and the interesting part is
that **the two renderers err in opposite directions**:

| | mean_saturation | reference |
| --- | --- | --- |
| compatibility (browser) | 0.394 | 0.306 |
| forward_plus (native) | 0.201 | 0.306 |

`match.tscn` sets `adjustment_saturation = 1.22`. That lift is right for
Forward+, which sits *under* the reference — and it was being applied to a
renderer already sitting over it. `COMPAT_SATURATION` now overrides it to
**0.82** on compatibility only, same guarded pattern as the depth fog, giving
**0.312 against the reference's 0.306**.

0.82 was solved, not picked, and the first guess was wrong: reasoning that
`0.394 / 1.22 ≈ 0.32` predicted 1.0 would land it, and 1.0 actually measured
0.351. The adjustment is not linear in the way that arithmetic assumed.

### The wrestlers are not floating

Raised as a doubt off a screenshot, which cannot settle it — at that distance
a foot on the canvas and a foot a centimetre above it are the same pixels.
Reading the lowest vertex of each wrestler's rendered mesh in world space,
after 90 frames of live match so the pose is real rather than the spawn frame:

```
WrestlerA  lowest_vertex_y = -0.0121   mesh = shoes_skinned
WrestlerB  lowest_vertex_y = -0.0130   mesh = shoes_skinned
```

The mat surface is `y = 0`. Both are ~1.2cm *below* it — sunk very slightly
into the canvas, not floating above it. That is inside a shoe sole's
thickness and reads as contact. Not a defect, and now measured rather than
argued about.

**Still not judged: the apron's brightness.** The artwork is complete but it
renders dark, because the rig is top-down and the skirt hangs below the mat in
its shadow. Round 4 recorded that a *bright* apron band took `void_fraction`
to 0.002 against the 0.010–0.066 band, so lifting it is a known-dangerous
direction, and `void_fraction` needs the silhouette harness, which does not
complete in this environment. Left alone deliberately rather than changed
blind.

## Fix: apron logos sized and centred, and the feet question settled properly

### Bigger, and centred on the ink rather than the box

The banner rendered once at the artwork's own proportions, and the logos still
read small. The cause was not the mesh or the fit: the **supplied image**
carries wide dark-cloth margins, so the marks occupy only part of a picture
that already spanned the apron full-height. Bigger therefore meant cropping
that margin, not stretching.

Measured off the artwork at a threshold that separates the marks from cloth
highlights: marks span `v 0.246–0.721` (47.4% of image height) and
`u 0.094–0.913`. Holding the no-distortion ratio `scale.x/scale.y = 2.0681`
and solving for the marks filling 70% of the apron's height gives
`scale (1.4012, 0.6775)` — a 1.48× magnification, marks at 70% of height and
58% of width, `scale.x/scale.y` exactly 2.0681 so nothing is stretched.

The first attempt at centring was **subtly wrong and looked it**. Centring the
marks' *bounding box* put it at apron `v = 0.5000` exactly — and it still read
as sitting low, which is what was reported. The reason is that the ink is
bottom-heavy: "WRESTLING" and the mass of the AEW block sit lower than the
sparse "ALL ELITE" line above. The bounding box was centred; the visual weight
was not, landing at `v = 0.5133`. Centring the **brightness-weighted
centroid** (`v 0.4925`) instead moves the art up 0.0090 in v, about 1.3% of
the apron height, and puts what the eye reads on the centre line.

### The wrestlers are standing on the canvas

Asked twice, and the first two answers were built on measurements that do not
support them. Both are recorded in `tools/probe/apron_and_feet.gd` so neither
gets repeated:

- **Mesh AABB** (`-0.0121` / `-0.0130`, reported earlier as settled). For a
  *skinned* mesh `get_aabb()` returns the rest pose and does not follow the
  animation. The tell was there and I missed it: both wrestlers returned the
  same two numbers in completely different poses, across separate runs.
- **Bone global pose.** It does move with the animation, but its heights
  disagree with the rendered frame — during a strike it put `J_Head` *below*
  `J_Hips` with the feet above both, an upside-down wrestler, while the render
  of that same frame shows him upright. Whatever space those poses are in, it
  is not the one the mesh is drawn in.

What settles it is making the question visual: camera above and outside,
looking down at the feet so the near-white canvas fills the frame behind them.
A black boot against a white mat shows a centimetre of gap plainly. **In both
IDLE and STRIKE, for both wrestlers, the soles are in contact.** Supporting
facts from the scene: the canvas mesh top is at `y = 0.0000` and each
wrestler's capsule bottom is at `y = 0.0000`.

An intermediate test — camera *at* mat level, so the canvas is edge-on at the
horizon — appeared to show a 15cm gap and was wrong: at that distance it was
framing the other wrestler's boot at a different depth. It is not in the probe.

## The entrance set: a curved video wall, two lit rings, a floor that reflects

The entrance end of the hall was grey-box, and honestly labelled as such: a
flat 14 x 5.4 box called `StageScreen` with a doc comment explaining that it
was *deliberately* blank ("a logo there would be branding"), two plain boxes
and a lintel for `TunnelMouth`, and a matte deck. The note above at
"Gauntlet: the arena the ring stands in" listed the missing entrance sequence
under what that round did not settle. This round settles the set, though not
the sequence — there is still no walk-out.

The owner supplied five photographs of the AEW *Dynamite* set and the
graphics-package clip that plays on its wall, and asked for the stage to match
them. `gauntlet/refs/ring.md` is explicit that the entrance stage, ramp, truss
and video wall "have no counterpart in the reference", so this work was
unconstrained by the ring reference; the photographs become its reference
instead, and they are committed with the rest of the corpus at
`gauntlet/refs/stage/`, recorded in a new `gauntlet/refs/stage.md`.

The clip is third-party broadcast material carrying a real promotion's marks.
It is filed in `game/assets/environment/CREDITS.md` under provenance
UNVERIFIED, beside the folding chair and for the same reason: the owner's call
on the owner's repository, recorded so nobody reading the tree later mistakes
it for something licensed.

### Godot cannot play MP4, and the fix has a second job

Godot's built-in video backend is Ogg Theora and nothing else, so the supplied
MP4 had to be transcoded. `tools/assets/build_stage_video.sh` is that
conversion, committed rather than run once by hand. Quality 4, measured: q7
encodes the 78-second clip at 53MB and q4 at 23MB with no difference this wall
can show — it is 18m of geometry seen from 28m away through a bloom threshold,
which is not where a bitrate is worth spending.

The script also cuts one still frame, and that still is the more interesting
asset of the two, because it does two jobs that turn out to be the same job:

**Captures must be frame-identical.** `CaptureHarness.ART_SHOTS` exists so
round N and round N-1 can be compared frame for frame, and `stage_wide` looks
straight at this wall. A freely playing video destroys that — the frame on the
wall becomes a function of how fast the machine decoded.

The obvious fix is to play and then seek to a fixed position. That is not
available: **`VideoStreamPlayer.stream_position`'s setter is a no-op for
Godot's built-in Theora backend.** So `StageVideo` does not start the player
at all under `--art-shots`, `--silhouette-shot` or `--capture-output`; it
binds the still through the same code path instead, and every capture then
renders the same pixels by construction. The same still is the fallback when
the clip is missing or fails to decode, which is why it is one asset and not
two.

Verified, by capturing the art shots twice and diffing:

| region of `stage_wide` | pixels differing between two runs | max delta |
| --- | --- | --- |
| the video wall | 0.032% | 10/255 |
| the portal rings | 0.072% | 13/255 |
| the stage deck | 0.013% | 1/255 |

The wall is stable. The *whole frame* is not byte-identical — 1.3% of it
differs — and that predates this change: `crowd_bank`, which contains no stage
geometry at all, differs on 2.6% of its pixels, because the crowd's bob shader
is driven by `TIME`. Worth stating plainly rather than claiming a determinism
the shot list never had.

### The screen's brightness cap, revised on purpose

The old flat panel was capped at a self-emissive level of 0.35, and the note
on it recorded why: at 1.35 the screen owned the frame's top 5% of luminance
(p95 0.633 against the reference still's 0.427) with 36.5% of the blown pixels
inside the one grid cell it occupied.

That measurement was taken of a *blank* panel whose whole area sat at one
value. A picture's mean is far below its peak, and the set is now matched to
photographs in which the wall is plainly the brightest thing in the building.
So the cap was revised upward and re-measured rather than inherited. 1.10 was
tried first and is too much — it clipped the clip's own highlights and the
logo came back as a white slab with the colour gone, which is the same failure
1.35 had. 0.55 is where it landed.

Measured on `forward_plus` at 1280x720, before and after this round:

| | `stage_wide` p95 | `wide_broadcast` p95 | `stage_wide` void | `wide_broadcast` void |
| --- | --- | --- | --- | --- |
| before | 0.420 | 0.485 | 0.001 | 0.009 |
| after | 0.484 | 0.501 | 0.001 | 0.009 |

The broadcast framing — the one `compare_frame.py` defaults to — moved by
0.016 of p95 for a wall that went from blank to carrying a lit picture. The
void fraction did not move at all, and both frames sit *below*
`VISUAL_BAR.md`'s 0.010–0.066 band at both ends of the comparison, so that is
a standing property of these two framings and not something this round did.

The exposure anchor is untouched, which is the number that actually gates the
round:

    mat luminance          0.472   inside reference 0.43-0.49
    mat <-> wrestler_a     0.309   inside reference 0.24-0.31
    mat <-> wrestler_b     0.240   inside reference 0.24-0.31
    wrestler <-> wrestler  0.069   inside reference 0.00-0.07

That is not luck. Every fixture added for this set is **range-limited**, and
the range is the safety mechanism rather than the aiming: the nearest mat
corner to an accent fixture is 18.5m away and every one of them is capped at
12m, so none of them can reach the mat with six metres to spare.
`test_stage_set.gd` and the accent constants' own comments carry that
argument, so a later fixture cannot re-introduce the spill just by being added
without the thought.

### SSR is on, where SSIL and SDFGI stay off

The deck reflects. That needed two edits that are really one: `ssr_enabled` on
the Environment, and `arena_stage_deck` dropped from roughness 1.0 to 0.26 —
SSR shows nothing on a matte floor.

0.14 was the first value, with `ssr_fade_in/out` at 0.15/2.0, and it was a
mirror: the portals came back off the deck with their shapes still legible,
which is a wet floor rather than a lacquered one and pulled as much attention
as the fixtures casting it. 0.26 with 0.4/1.2 blurs the return and lets the
deck hold what is nearest it rather than the whole length of the stage.
Measured over the deck band of `stage_wide`:

| | mean | p95 |
| --- | --- | --- |
| 0.14, fade 0.15/2.0 | 0.068 | 0.255 |
| 0.26, fade 0.4/1.2 | 0.043 | 0.122 |

Still glossy enough for the reflection to exist, which is the property
`test_stage_set.gd` guards rather than the exact value. The deck also sets `roughness_map: false`,
a new `MaterialLibrary` spec flag, because DiamondPlate009's rebanded scan
multiplies the scalar and a deck that mirrors in patches is a floor nobody has
ever mopped.

The Environment's existing comment block rules SSIL and SDFGI out because they
**accumulate over frames**, and `ART_SETTLE_FRAMES` is 3 while
`SILHOUETTE_SETTLE` is 90 — an effect converged in one measurement and not the
other makes the two disagree about the same scene. Godot's SSR is a
single-frame screen-space trace with no temporal accumulation, so it is
identical at frame 3 and frame 90. That is the property that admits it, and
the double-capture diff above is what verified it rather than assuming it.

`gl_compatibility` has no SSR, so the Web build renders that deck as a
low-roughness dark floor with tighter specular highlights and no reflection in
it. `ArenaLighting._apply_compat_environment()` now clears the flag explicitly
on that path — the flag is inert there anyway, and a duplicated Environment
that sets things which do nothing is a worse description of what that renderer
will do. Same class of recorded difference as the fog note above; not a defect
to paper over with a fake mirrored plane.

### Three ways the geometry was wrong first

**The wall was invisible.** Geometry correct, UVs correct, material correct,
and nothing on screen — the panel was being culled. Godot's front faces are
**clockwise** from the front, which `_add_box` has always obeyed without
saying so (its UP face lists corners that run top-left, top-right,
bottom-right when viewed from above), and the new curved emitters listed
theirs the other way. Every one of them now goes through a single `_add_quad`
that takes corners counter-clockwise and reverses once, so the convention
lives in one place instead of in six.

**The bezel surfaced through the picture**, as two dark chevrons across the
top of the wall. The frame was built from the same *sagitta* as the face it
frames, and a wider chord bowed by the same amount is a **different circle**:
the two arcs cross mid-panel. `_sagitta_for()` inverts `_arc_radius()` so the
bezel is built on the picture's own circle, and stays behind it everywhere.

**The portals were the wrong shape three times**, each caught by the owner off
the render, and the sequence is worth recording because every wrong one was a
plausible reading of the same photograph.

They were **closed rings** first: no doorway, and a closed circle reads as a
neon hoop hung on a wall. Then an **omega** — which is simply what you get by
opening a ring with a gap at the bottom, because the curve carries past the
sides and round toward the floor, the ends finish pointing inward, and the
outward feet needed to plant them are exactly an omega's serifs. Then an
**arch on two straight legs**, which fixes the serifs by stopping the curve at
the sides and in doing so stops it reading as a circle at all.

It is **a circle with the bottom cut off by the deck**. The fix was to stop
describing the shape and describe the *situation*: place the circle so its
lowest point sits 0.25m below the deck, and let the tube end wherever it meets
the floor. `_portal_cut_angle()` derives the crossing from that one number, so
the ends cannot float above the deck or bury themselves in it, and the result
is a circle by construction rather than by resemblance — 308 degrees of it,
with a 2.2m opening at deck level.

`test_stage_set.gd` asserts the situation rather than the silhouette: the
tube's lowest geometry sits one tube-radius below the deck, the sweep is
between 280 and 330 degrees, and the deck crossing is below the horizontal on
both sides — which an arch's is not.

The slat fans inside them were wrong twice over. Built `house_lit` first, they
vanished: at hall level, inside an unlit recess, there is nothing for them to
catch — they are strip fixtures in the photographs, so they are self-emissive
now, at 0.26 against the ring's 1.12 so the ring stays clearly the brighter of
the two and the depth survives. Then they rendered as one solid glowing wedge
that pulled the eye off the ring, because 13 slats across 52 degrees are 0.15m
apart at the outer radius and each was 0.18m wide. Narrow strips at a lower
level is the version that reads as what it is: texture inside the portal, seen
and not looked at.

### One thing left alone

The lighting truss crosses the wall from `stage_wide` — the ray from the
camera through the truss at `z = -11, y = 7.6` lands at `y = 10.75` on the
screen plane, inside its upper band. It only became visible when the wall got
bright. It is real geometry in the right place reading as rigging, which is
what an arena looks like, so it stays.

### The wall painted itself over the game

Shipped, deployed, and caught on the live build: the clip was playing across
the middle of the screen, on top of the 3D, as well as on the wall.

`VideoStreamPlayer` is a `Control`, so it has to be parented somewhere that
draws. It was in a `CanvasLayer` at `layer = -128`, on the belief that a
negative layer puts it behind the 3D world. **It does not.** A layer value
orders a CanvasLayer against *other CanvasLayers*; 3D is always drawn behind
every canvas item, so there is no layer value that hides a Control behind the
scene. `expand = false` compounded it: with expand off the player draws at the
clip's native 1280x720 and ignores the 2x2 rect it was given, which is why the
overlay was as big as it was.

The player now lives in a `SubViewport` -- 2x2, `disable_3d`, its texture never
read. That is the only placement that gets both halves: it renders to its own
target and is never composited into the window unless a `SubViewportContainer`
asks for it, while its children still process, so the decoder runs and
`get_video_texture()` fills. Reproduced on `gl_compatibility` before the fix
and confirmed gone on both renderers after it, with the clip still on the wall.

**Why no test caught it** is the part worth keeping. Every suite runs headless,
and `StageVideo` skips the player entirely under the headless display server --
so the branch that shipped the bug was the one branch no test could reach. The
placement is now built by a static `_make_feed()` that needs no renderer, no
clip and no display server, and three tests assert it directly: the player is
under a `SubViewport`, there is no `CanvasLayer` or `SubViewportContainer` in
that subtree, and `expand` is on.

## Fix: the entrance set on the browser renderer, and a test three comments claimed existed

The compatibility renderer has no HDR buffer, so emission above 1.0 clips flat
to white instead of rolling off the Filmic curve the levels were solved
against. Measured before the fix, on the same frame: the portal band rendered
at **2.89x** of forward_plus and the video wall at **1.71x**, while the
house-lit surfaces around them went darker. Three corrections, each measured
separately because the surfaces clip differently:

| | constant | re-measured against forward_plus |
| --- | --- | --- |
| video wall | `COMPAT_SCREEN_GAIN` 0.48 | **0.97x** |
| portal rings | `COMPAT_EMISSIVE_GAIN` 0.46 | **0.86x** |
| stage fixtures | `COMPAT_STAGE_GAIN` 1.0 | mat control **1.02x** |

`_house_lit()` deliberately takes no gain: it targets ~0.015 linear, well under
1.0, so it cannot clip and scaling it would only darken the hall.

`COMPAT_STAGE_GAIN` is 1.0 because `COMPAT_LIGHT_GAIN` (0.15) exists to hold
the mat on `VISUAL_BAR.md`'s 0.43-0.49 anchor, and the entrance fixtures cannot
reach the mat. Scaling them bought the anchor nothing and cost the whole set.

### Three claims in `arena_lighting.gd` that were not true

The file cited `test_stage_lighting.gd` three times. **It did not exist**, and
before writing it no test in the suite referenced `Light3D`, `spot_range` or
`light_energy` at all. Writing it caught two overstatements:

1. *"Every fixture built for the entrance set therefore takes a range of 12m."*
   False for the stage wash, which takes 28m against a nearest mat corner at
   17.25m. It is kept off the canvas by being **aimed away** — 77.5 degrees off
   a 44-degree cone — which is a real guarantee but a weaker one than range,
   because re-aiming is a smaller edit than re-ranging. The test now asserts
   the disjunction (out of range **or** off axis) over all ten fixtures and
   pins the stage wash's reason separately.

2. *"Rec.709 luminance of the old (0.72, 0.74, 1.0) is 0.7581 and of this is
   0.7574, a difference of 0.0007."* All three figures wrong. Re-measured:
   0.7545 against 0.7489, a difference of **0.0056** on raw sRGB components
   (0.0068 linearised) — eight times the claim. It threatens no anchor, because
   that fixture cannot reach the mat, but "hue only" was overstated.

Both comments now carry the measured numbers, and `COMPAT_EMISSIVE_GAIN`'s
"within a few percent" is corrected to the 0.86x it actually reads.

### Open, and deliberately not chased

The backdrop's **far edges** render at **0.20-0.22x** of forward_plus, while
the same panel between the rings — where the accent shafts land — reads 1.09x
and the truss above it 0.99x. That is not one of the three constants (the
backdrop's `_house_lit` reach change from 2.6 to 1.1 is renderer-neutral) and
I could not establish the cause from this frame. It is recorded rather than
tuned away: re-solving one constant to chase a number while another in the same
frame is unexplained is how the comments above came to overstate themselves.

## Cut the moves that did not read, and gave the AI match a shape

The finisher, power and reversal moves were removed — all twelve MoveDefs,
their trajectories, their baked pose clips, and their wiring — because their
generated performances did not hold up on screen. A paired throw that does not
read is worse than no paired throw: it costs the match a second of animation
that says nothing happened. What is left of the paired moveset is three basic
grapples and two signatures.

Removing them made three consequences that had to be handled rather than
absorbed:

- **The reversal mechanic went with its animations.** A reversal cancelled an
  incoming strike and played `reversal_counter.tres` through `GrappleRig`, so
  with the counters gone there was nothing for it to play. `MatchReferee`'s
  `_check_for_reversal`/`_apply_reversal`/`_finish_reversal`, the AI's
  reaction-delay press, and the controller's `_wants_reversal_this_tick` are
  all gone. `MoveDef.reversal_window_start/end` are **kept**: they are measured
  frame numbers (the jab's 8-11 came off the clip's own contact frame), and
  re-measuring them later is more work than carrying them.
- **A signature became unreachable.** `can_signature()` required
  `tier_reached >= Tier.POWER`, and nothing can record a power tier any more —
  so the two signatures still shipped would have been silently dead rather
  than deliberately retired. The gate now asks for a landed grapple.
- **`build_paired_moves.gd` was append-only.** The first five moves' arcs were
  hand-keyed straight into `paired_moves.tres` and the generator only ever
  added to it, so deleting a recipe left its trajectory in the library
  forever. It prunes clips with no recipe now, which makes the library a
  function of the recipe file the way every other generated resource here
  already is.

### The AI match: one grapple, then punches and kicks, then a pinfall

Every close-range decision used to be a seeded coin flip between a strike and a
tie-up, weighted so the grapple chain carried the match. Measured before this
change over three seeds: **four tie-ups and 4 to 11 strikes per match**, and
two of the three matches ended by submission.

The AI now presses grapple only until a grapple has actually landed — read off
`CombatSystem.tier_reached`, which is written the moment a grapple resolves —
and strikes for the rest of the match. The Irish-whip roll in `GRAPPLE_HOLD` is
gone with it: with one grapple in a match, spending it on a whip means matches
that never show a grapple at all. `_begin_irish_whip()` itself is untouched for
a player who presses run in a hold.

The referee no longer chooses between a cover and a submission either. Every
finish is a cover, because a match is supposed to end with one wrestler pinning
the other. The submission subsystem — minigame, both states,
`begin_submission()` — is still wired and still tested; nothing starts one.

Measured after the change, twelve AI-vs-AI seeds, `feel_probe` and
`ladder_probe`:

| | before (3 seeds) | after (12 seeds) |
| --- | --- | --- |
| finishes | 2 submission, 1 pinfall | **12 pinfall** |
| grapple moves per match | 4 | **1.0** |
| strikes per match | 4-11 | **16-42** |
| match length | 673-1679 ticks | 1026-2899 ticks (17-48s) |
| knockdowns per match | — | 1.9 |

### Two more strikes, so the match is not one punch repeated

A match made of strikes needs more than two of them. Both new ones are cut to
their own **measured** contact frame rather than to an assumed one, by a new
`tools/anim/measure_strike_contact.gd` — it rebuilds each frame's pose from the
clip's own tracks over the rest pose and walks the parent chain by hand, for
the reason the existing recipes already record: neither `AnimationPlayer.seek()`
nor `set_bone_pose_rotation()` reaches `get_bone_global_pose()` in a `-s`
script, so every naive sample reads back identical rest values.

- **`strike_cross`** — the rig's own `Punch_Cross`, the only strike not drawn
  from the mocap pack, so it is a visibly different punch rather than the jab
  at another speed. Measured: the right fist peaks **0.683m** in front of the
  pelvis at **t=0.300s** of the 1.0s clip. Retimed by exactly 2/3, which puts
  contact on tick 12.
- **`strike_kick_heavy`** — the same measured roundhouse as `strike_kick` at
  two thirds speed (1.5x its 0.633s bake). Retiming scales the contact frame
  with everything else: 0.133 × 1.5 = 0.200s, tick 12.

Neither lands on the 0.133s the jab does, and that is the point: that figure is
`gauntlet/refs/timings.md`'s measurement of a *jab's* startup, not of every
strike's. A match whose strikes all share a startup is a match with one strike
in it.

### The signature is the finish

A follow-up, and the reason the numbers above moved: the AI now hits a
signature before it covers. It reaches for one — a second tie-up — only when
the opponent is **within one signature of a knockdown**, measured from his
last one rather than from his total (`WrestlerAI._opponent_is_ripe()`, against
the *weakest* move in the signature pool, since the move is drawn by a seeded
pick when the grapple resolves). Momentum crosses `SIGNATURE_THRESHOLD` after
four or five strikes, long before anybody is hurt enough to pin, so an AI that
threw a signature as soon as it could afford one would throw it in the opening
exchange and finish the match with jabs.

That needed one gate changed. `can_signature()` asked for a landed rung below
it, and only the winner of a tie-up lands anything — so the man who lost the
opening lock-up could never throw a signature however long the match ran. The
first attempt at fixing that had him lock up again purely to earn the rung, and
it measured **5.5 tie-ups a match against 8 strikes**: the grapple loop this
whole change exists to get away from. The gate now asks the meter alone. What
keeps a signature from being the first move of a match is that momentum starts
at zero, and `test_combat_system.gd` pins both halves of that.

Measured over twelve seeds afterwards:

| | strikes only | with the signature finish |
| --- | --- | --- |
| finishes | 12 pinfall | 12 pinfall |
| signature fired | 0 seeds | **12 of 12** |
| winner's last move before the pin | strike | **signature in 11 of 12** |
| grapple-chain moves per match | 1.0 | 4.4 |
| strikes per match | 16-42 | 16.7 mean |
| match length | 17-48s | 25-48s |

The twelfth seed ends on a strike, and honestly: that winner had already spent
his signature on an earlier cover the opponent kicked out of, and was back
under `SIGNATURE_THRESHOLD` when the knockdown came. Holding the strikes back
until the meter refilled would stall the match, since landing strikes is where
momentum comes from.

`ladder_probe.gd` reports that "last move before the pin" figure now, and its
chain-order check was wrong after the cut in the other direction — it read a
signature thrown over an empty power slot as a skipped rung, so it reported
every seed as out of order while the order was exactly as intended.

### Left alone, and why

The **signature** moves were not removed — they were not among the ones called
out, and both are now the finish of every AI match (see above).

**WrestlerB wins 9 of 12 seeds.** That skew predates this change (the
before-measurement has him taking 2 of 3) and nothing here addresses it.

## Every animation in the match, authored again from scratch

The clips did not look good, and the reason was not the numbers in them —
it was that nothing in the loop could see them.

The previous pass authored all 29 clips as per-bone Euler degrees against a
remembered axis map. Rendered on the rig for the first time this pass (six
frames each, three camera angles, `bpy` + Cycles CPU — EEVEE cannot open
`libEGL` in this container), it was one defect repeated everywhere:

| clip | what it actually played |
| --- | --- |
| `Idle_Ready` | a mannequin standing still for 57 frames, arms hanging |
| `Tie_Up_Collar` | the same mannequin, small torso twist — two men standing near each other, not a lock-up |
| `Strike_Forearm` | never raised a hand; the "contact" frame has nothing arriving |
| `Pin_Cover` | a hunched crouch that never reaches the man on the mat |
| `Getup_Rise` | **read correctly** — the one clip whose performance lives in the hips rather than the arms |

`upperarm_r.Y` does not raise the arm from a T-pose rest, it lowers it. A
table of joint angles gives you no way to notice that, which is why the
defect survived a pass that was otherwise careful about timing.

### Poses are now positions, not angles

`tools/blender/rig_pose.py` is a solver: two-bone IK for both arms and both
legs, absolute targets in armature space, with a pole for each joint. A pose
says **where the hands and feet are**, in metres, and the joints are solved
to match.

That is the whole point. A pose is now a claim that can be checked on a
rendered frame:

- a foot at `up=0.104` is planted on the mat (measured ankle height)
- a fist at `fwd=0.56, up=1.40` is at the end of a thrown punch, at head height
- a hand at `fwd=0.52, up=1.46` is on the back of the other man's neck
- a hip at `up=0.55` is a knee resting on the canvas — the thigh is 0.400 long

Measured rest geometry it solves against: 1.651 tall, shoulders 1.441,
pelvis 0.917, ankles 0.104, arm reach 0.547, leg reach 0.829.

Three defects came out of the render loop that a table of angles had hidden,
and each is recorded at the line that fixes it:

- **fingers splayed instead of closing.** The curl is about a finger bone's
  local *X*; local Z (tried first) splays them sideways in the plane of the
  palm and renders as a claw. An open hand reads as a slap at any speed.
- **elbows winged out.** The default elbow pole is down and slightly behind
  the hands, not outward.
- **the spine ignored the hips.** Every bone was set to an *absolute*
  armature-space orientation, so the torso stood vertically while the pelvis
  lay back: `Down_Supine` rendered as a man doing a sit-up on the canvas.
  `spine` and `head` now compose with `hips`, cumulatively down the chain.

### What is in the 29 clips

Contact frames are placed at each move's own `startup_frames` fraction, so
retiming in `resources/animations/strike_recipes.gd` lands the hit on the
tick the MoveDef declares — `strike_jab` 9/31 ticks is frame 5 of 16,
`strike_cross` 12/40 is frame 6 of 20, `strike_kick` 8/35 is frame 5 of 20,
`strike_kick_heavy` 12/57 is frame 6 of 29. Timing follows the combat
reference: anticipation 4–8 frames, action 2–4 and always the shortest,
follow-through 4–8, recovery 8–16.

The locomotion cycles are real cycles now — contact, down, passing, up, per
`walk-cycle.md` — authored in place, so the planted foot travels backward
through its stance phase and the engine's translation supplies the ground
speed. `Run_Drive` has a flight phase with nothing on the mat at frames 7
and 17, which is the whole difference between a run and a fast walk. The
idle's feet never move at all, which is what keeps a looping idle from
sliding.

`Strike_Kick_Heavy` finishes by **stepping** the kicking foot back into the
stance rather than sliding it there; the recovery is 40 ticks because the
reference puts a heavy strike's length in recovery, never in a slower action
phase.

### The bake reads a cache, and the cache lies

Rebuilding the `.glb` and re-running the two bake scripts produced a
`strike_clips.tres` that was **byte-identical to the committed one**.
`godot4 --headless -s <script>` does not reimport a changed asset first, so
both generators had been reading the previous import of `wrestling_clips.glb`
out of `.godot/imported/`. The sequence is:

```
python3 game/tools/blender/wrestling_clips.py
godot4 --headless --import                          # <- not optional
godot4 --headless -s res://tools/anim/build_strike_clips.gd
godot4 --headless -s res://tools/anim/build_paired_poses.gd
```

Without the middle line the bakes silently succeed against stale data and
report the right clip count while doing it.

### Godot was throwing away two thirds of every clip

The clips were right in Blender and still wrong in the game, and the reason
was one line in `assets/animations/wrestling_clips.glb.import`:

```
animation/remove_immutable_tracks=true
```

That drops any track whose value does not change *within the clip*. These
clips deliberately pose the whole body and then hold most of it still — so
`Idle_Ready` arrived in Godot with **23 tracks out of 65 bones**, and every
bone it held steady (both legs, both hands, every finger) was silently
deleted and left holding whatever the `AnimationTree` happened to be
blending from. That is precisely the fault
`test_every_authored_clip_poses_the_whole_body` exists to catch, and it
could not see it: the test counts tracks in the baked `.tres`, which is
built from the already-stripped import.

Set to `false`, the same clip imports with 195 tracks (65 bones × position,
rotation, scale) and the fingers survive. `strike_clips.tres` roughly
doubles, to 1.2 MB. That is the correct trade: this project's clips are
whole-body by design, so "the value never changes" is information, not
redundancy.

### How closed a hand is, is a number

The finger curl runs 0 (open) to 1 (fist), and the useful values were read
off rendered frames rather than picked:

| value | reads as |
| --- | --- |
| 0.0 | a flat palm pressing a shoulder into the mat |
| 0.45 | a loose hand hanging off a stunned man |
| 0.6 | a grip closed around a collar, an arm, a waistlock |
| 0.75 | a guard |
| 1.0 | a thrown fist |

Below about 0.5 the fingers are still mostly straight, and the hand reads as
a **claw**, not a grip — the tie-up shipped one pass at 0.3 and looked like
a man about to scratch someone.

### Left alone

Clip **names and lengths are unchanged**, so `strike_recipes.gd`,
`paired_recipes.gd`, both MoveDef tables and the getup's beat positions
(`GETUP_RISE_FAST_TICKS` cuts this clip off partway through, so the beats
are behavioural) all still describe the same clips. Nothing in the FSM,
`GrappleRig` or the MoveDefs was touched.

## The whole venue is built in Blender now

The bowl and the shell were already `tools/blender/arena_bowl.py`'s model. The
ring, the entrance set, the ramp, the truss, the floor and the barricades were
still generated in GDScript with `SurfaceTool`. They are all one pipeline now:

| model | built by | parts |
| --- | --- | --- |
| `arena_bowl.glb` | `arena_bowl.py` | seating bowl, rink, aisles, suite fascia, shell |
| `ring.glb` | `ring.py` | posts, rope terminations, twelve rope spans, apron frame, steel steps |
| `entrance_set.glb` | `entrance_set.py` | stage deck, ramp, backdrop, portals, video wall, truss |
| `ringside.glb` | `ringside.py` | floor slab, decking joints, barricades |

`tools/blender/venue.py` is the shared foundation: the constant parser, the one
game↔Blender frame conversion, and the primitives — bevelled boxes, wedges,
parallel-transported swept tubes, arcs and four-chord lattices.
`tools/blender/build_venue.sh` rebuilds any or all of them.

The split is the one the bowl established. **Blender owns shape. Godot keeps
owning look, physics and anything that moves** — every part is dressed by name
from `MaterialLibrary`, because the hall's tints are solved against measured
luminance targets in `VISUAL_BAR.md` and a colour picked in Blender cannot know
about them. Colliders, the ring canvas texture, the video feed and the seat
instancing all stay in GDScript.

Every dimension is still **read out of the GDScript that declares it**, never
retyped. Four constants that only existed inside an array, a dictionary or a
sum are now plain numbers, because a number the parser cannot see is a number
the mesh would have to duplicate.

### What the move actually bought

Not "it looks better in Blender" — three specific things GDScript could not do:

- **The ramp was a staircase.** `arena_builder.gd` said it outright:
  "axis-aligned boxes are all this file builds". So a 25.7 m ramp falling
  1.45 m shipped as **eighteen 8 cm steps**. The note argued the steps were
  under a pixel of rise from any camera in the shotlist — true of the *treads*,
  false of the **edge**: a stepped ramp has a stepped silhouette against the
  floor from every angle that sees it side-on. It is one wedge now, with a
  fascia down each flank and a nose at the bottom instead of a 1.45 m cliff.
- **The truss was sixteen boxes**, with a comment hoping they would "read as
  truss rather than as bare pipe". Overhead truss is the one piece of an arena
  that is unmistakably a lattice from every angle. It is four chords on a
  square section with alternating diagonals bay by bay.
- **Edges.** Ring posts, apron rails, steps and the stage lip carry real
  chamfers; turnbuckle sleeves and barricade cap rails are round. A perfectly
  sharp 90° edge takes no highlight from the house rig, and a box cap rail
  takes one on a single facet where a tube takes one along its length.

### Two faults found on rendered frames, not reasoned about

- **An open sheet has no outside.** `recalc_face_normals` finds the outside of
  a closed solid; for a sheet it picks a direction, and that direction is
  arbitrary. A sheet facing the wrong way is **invisible** under backface
  culling, not merely dark — the video wall rendered as nothing at all with its
  UVs, its material and its bound still frame all correct. `venue.finish` now
  takes an explicit facing for open sheets and bores.
- **Reversing faces is not the same as winding them correctly.** The reversal
  re-pairs each loop with its UV, and the picture came back on the wall rotated
  180°. Only the picture on the wall settles which way round a UV goes.

### The tests moved with the geometry

`test_stage_set.gd` measured the deleted builder functions directly. Its
invariants now measure the committed model, the way `test_arena_bowl.gd`
measures the bowl — plus two new ones:

- **the wall must FACE the ring**, which is the culling bug above, now guarded;
- **the ramp run must sit at no more than two distinct depths**, which is what
  a wedge is and a staircase is not.

The bezel test keeps its intent in a stronger form. It used to assert that
`_sagitta_for` inverts `_arc_radius`; it now asserts the thing that arithmetic
was *for* — the frame must never surface through the picture anywhere, which is
what went wrong when the two were built on different circles and the wall grew
two dark chevrons across its top.

### A trap worth repeating

`godot4 --headless -s <script>` does **not** reimport a changed asset first, and
neither does a test run. After `build_venue.sh`, run `godot4 --headless --import`
before baking, testing or capturing — otherwise everything downstream keeps
reading the previous import and reports success while doing it.

All four models rebuild byte-identical. 341 tests pass, and every change was
checked against a before shot through `CaptureHarness`'s art shotlist.

## Round: the strikes connect, and the feet stop skating

A review of the animation set against the clips the game actually loads, on
the question "are these smooth and natural, and do punches land with collision
detection". Six defects, all measured, all closed on the numbers rather than on
a description. New tooling under `game/tools/` reproduces every figure below.

### Punches had no collision detection at all

`_in_range(STRIKE_HIT_RANGE)` was the whole hit test: one 1.15 m sphere between
the two capsule **origins**, shared by every strike, evaluated on each tick of
the declared active window. It never asked where the limb was. Three
consequences, each measured on `strike_clips.tres`:

- **One range for four limbs.** The striking limb ends up 0.42 / 0.55 / 0.82 /
  0.82 m in front of the origin for jab / cross / kick / heavy kick. A single
  1.15 m test landed the jab through a third of a metre of clear air and cut
  both kicks short of where the boot actually was. The 1.15 was honest once —
  0.76 m of fist plus the 0.4 capsule — but it was measured on a `Punch_Jab`
  clip that no longer exists.
- **No direction.** `_turn_toward_opponent()` runs only in the idle branch of
  `_process_free_movement()`, and nothing updated facing during `STRIKE`, so a
  punch thrown while strafing away connected.
- **No height.** A boot to the midsection and a jab to the jaw tested
  identically against the opponent's origin.

`MoveDef` now carries a measured `contact_offset` and `contact_radius`, baked
by `tools/anim/measure_contact_offsets.gd`. `_strike_reaches()` places that
sphere in the attacker's own space and intersects it with the opponent's
capsule, so facing and height fall out of the geometry rather than needing
their own gates. It is arithmetic on two transforms — **not** a Jolt query, and
deliberately not a read of the live skeleton, either of which would put
physics or per-model retargeting into gameplay state and break replay hashes.
Moves with no authored volume (grapples, paired moves, timed stubs) keep the
proximity test, which is the right one for them: `GrappleRig` places both
wrestlers itself.

Measured reaches now: jab 1.17 m, cross 1.07, kick 1.37, heavy kick 1.35.

### The jab was rotating away from its own punching arm

The worst clip in the set, and the cause was one sign. Its contact pose twisted
the spine **-16°**, which is the direction that drives the *right* shoulder
forward — on a left-hand jab. That put the left shoulder at fwd **-0.119**,
behind the body's origin, so the furthest the fist could reach was 0.42 m while
the pose table asked for 0.56. That target is 0.685 m from a shoulder with
0.544 m of arm, and `_two_bone_ik` clamps to `(l1+l2)*0.995` and solves along
the direction, so the truncation ate almost the whole forward component.

Frames 5 and 8 both truncated onto the same reach sphere and collapsed into
nearly the same pose, which moved the clip's actual peak to tick 18 — six ticks
past the window `strike_jab.tres` applies damage in. What shipped was 7 cm of
ooze at 2.83 m/s where the cross manages 7.20.

The twist is positive through contact now and the clavicle protracts, which is
what a real jab does with its shoulder. Measured after: **0.305 m of travel at
5.89 m/s, peaking on the declared contact tick.**

The cross is what made this diagnosable rather than guessable: every one of its
targets sits inside the reach sphere, and it measured perfectly through the
identical code path.

`tools/blender/reach_audit.py` now reports this class of defect. It finds **174
of 720 limb targets still beyond reach** across the other clips — worst
`Getup_Rise` f22 at 0.56 m short, then `Finisher_Drive`, `Move_Exec_Impact` and
`Pin_Cover`. Those are not fixed here, but they are no longer invisible.

### The locomotion cycles skated 6.6x and 7.3x

Skate is a **rate** error during the planted phase, not a stride-length one: a
run covers most of its ground in flight, where nothing is planted and nothing
is constrained. Comparing stride against `speed * cycle_time` condemns every
correct run cycle ever authored. What matters is backward travel divided by
time planted:

| | delivered | required | |
| --- | --- | --- | --- |
| `walk_stalk` | 0.42 m/s | `MOVE_SPEED` 3.5 | 6.6x |
| `run_drive` | 2.01 m/s | `RUN_SPEED` 7.0 | 7.3x |

Contact *duration* is the free variable, not stride: the leg caps a planted
foot at about ±0.30 m either side of the hip, so a faster gait is bought with a
shorter, harder contact and more air — which is what sprinting is. Both cycles
are now generated by `_gait()` from the speed they are played at rather than
tabled by hand, because the invariant cannot be held by hand. Measured after:
**walk 3.48 m/s, run 6.87/6.88 m/s.** No gameplay constant changed.

This also closed the loop seam by construction. `run_drive` was popping its
left forearm **0.132 m every 0.667 s** because frame 0 named elbow poles and
the closing frame did not, so the IK solved the same hand target two ways. The
generator computes the closing frame identically to frame 0.

### Contact frames disagreed with the MoveDefs

Three of four strikes applied damage on a tick when the limb was somewhere
else. `startup_frames` now equals each clip's measured peak, with
`total_frames()` held constant so no clip outruns the state that plays it:

| | was | now |
| --- | --- | --- |
| `strike_jab` | 9, peak at 18 | 10 |
| `strike_kick` | 8, peak at 14 | 14 |
| `strike_kick_heavy` | 12, peak at 11 | 11 |

`strike_cross` was already aligned and is unchanged.

### One left open, deliberately

The running attacks have the same misalignment — `running_clothesline`'s arm
peaks at tick 30 and both `running_attack_*.tres` apply damage at 18 — but the
fix is NOT the one applied above, and the suite is what said so. That 18 is
`0.300s`, measured off reference footage (`timings.md`: windup 230.333s,
contact 230.633s), and `test_strike_and_getup_timings.gd` pins it there along
with the 0.73–0.80s recovery. ARCHITECTURE.md's reference-driven tuning rule
makes `gauntlet/refs/` the authority, so the MoveDef is correct and the CLIP is
what disagrees with it.

Closing it properly means retiming `running_clothesline` so the arm peaks on
tick 18, which is a clip-authoring change with its own measurement, not a
number to move here. Its contact offset is therefore baked at tick 18 where
damage actually lands — the limb is 0.382 m out rather than the 0.500 m it
reaches later — giving the move a 0.90 m range, which is honest about the
clip as it stands.

### What was already right

Worth recording, because it is most of the pipeline: Bezier with
`AUTO_CLAMPED` handles throughout, the bake is byte-deterministic, loop flags
are correct in the baked library, `idle_ready` and `tie_up_collar` plant their
feet to within 1–4 cm, hit reactions already route head-vs-torso by damage, and
the 6-tick xfade on a physics-clocked `AnimationTree` is sound.

### New tooling

- `tools/anim/measure_contact_offsets.gd` — bakes each strike's contact point.
  Re-run after **any** change to a clip or to `startup_frames`.
- `tools/anim/gait_audit.gd` — planted-foot rate and loop seams. Fails on
  skate.
- `tools/blender/reach_audit.py` — pose targets the rig cannot reach;
  `--sweep` reports the shoulder geometry that decides a punch's extension.
- `tests/test_strike_contact_volume.gd` — pins the consequences: per-move
  range, no landing backwards, height is read, grapples keep the old test.

### The trap that cost the most time here

A strike's hit rate is **not** a measure of whether the contact test is right.
`strike_connect_probe.tscn` reports the *closest approach* during a strike, not
the gap at the tick contact was tested, so its miss distances cannot be read as
"the fist was this far away and still missed". The test that settles it is the
geometric one, at known transforms — which is what `test_strike_contact_volume`
is for.

## Round: they were fighting side-on the whole time

Follow-on from the strike-contact round above, and the thing it found is bigger
than anything in it.

### The regression I shipped

Making contact per-move broke the AI's spacing, and I did not notice because I
read the wrong number. `WrestlerAI` holds `circle_distance` 1.10 m and gated
strikes on `STRIKE_HIT_RANGE` 1.15 — constants chosen when that single number
was every strike's reach. Once each move reached only as far as its own limb,
the cross topped out at **1.07 m**: the AI stood at 1.10 and every cross it drew
missed by three centimetres.

Fixed in the clip rather than the standoff, because a rear-hand cross thrown off
a rotating torso is the *longer* punch: `Strike_Forearm`'s contact now drives
and protracts the right shoulder the way the jab does mirrored, and reaches
0.679 m against the jab's 0.655. The AI gates on
`WrestlerController.shortest_strike_reach()` — the shortest move in its own pool,
since `_pick_tier_move()` chooses, not the AI. `test_ai_spacing.gd` keeps the
band and the measured reaches agreeing.

That took the hit rate from 24.6% to 27.8%. Which was the clue that the
diagnosis was wrong.

### The actual reason strikes did not connect

`strike_connect_probe` reported miss distances of 0.77–1.15 m, and I read them
as spacing. They are the **closest approach at any point during the strike**,
not the gap on the tick contact is tested — a completely different quantity. The
probe now measures the contact tick itself, and splits misses by cause:

```
misses by cause, measured ON the contact tick:
  out of reach  1      off to the side 49
  gap beyond this move's own reach: median -0.36 m
  angle off the attacker's facing:  median 97 deg
```

**49 of 50 misses were sideways.** The opponent was a comfortable 0.36 m *inside*
reach; the attacker was pointing 97 degrees away from him.

`_process_free_movement()` called `look_at()` on the input direction. For a
wrestler circling an opponent that direction is tangential — so he walked the
circle facing the way he was going, shoulder to the other man, for the whole
match. A wrestler circling an opponent *strafes*: eyes, guard and hips on him,
feet carrying him sideways.

The old hit test hid this completely. A 1.15 m sphere between two capsule
origins does not care which way anyone points, so two men could fight an entire
match side-on and land everything. Directional contact is what made it visible.

`_turn_toward_opponent()` during startup — added in the previous round — could
not dig out of it either: `TURN_RATE_PER_TICK` is 0.12 rad/tick and two men
circling opposite ways swing the bearing between them by ~0.11 rad/tick, so an
attacker entering `STRIKE` 90 degrees off recovers about 8 degrees across a
whole jab. It is the backstop; facing while circling is the fix.

Inside `FACE_OPPONENT_RANGE` (2.5 m — `WrestlerAI.run_engage_distance`, this
project's existing line between a fight and a traversal) a moving wrestler now
faces his opponent. Outside it he looks where he is running.

| | before | after |
| --- | --- | --- |
| strikes landed | 24.6% | **70.7%** |
| missed off to the side | 49 of 50 | **2 of 3** |
| median miss angle | 97° | 63° |

Strikes thrown per match fell from 115 to 41, which is the healthy half of it:
the match now ends because someone gets hurt.

### Two lessons worth keeping

**A probe's number means exactly what it measures.** "Median miss 1.00 m" sent
me looking at spacing for two rounds. The probe reports the contact tick now,
and says in its own output which quantity is which.

**A loose gate hides everything behind it.** Every defect in both rounds was
invisible while contact was a proximity sphere — wrong reach, wrong contact
frame, and a match fought side-on all resolved identically. Tightening the gate
did not cause these; it revealed them.

### Documentation

`gauntlet/anchor/MATCH_FLOW.md` is new: the intended shape of a match — grapple,
strikes, signature, pinfall — what decides each contest, what is deliberately
absent (reversals, submissions, a neutral game) and why, and a table of the
cross-file invariants with the test or tool that enforces each. It owns no
numbers; every quantity is quoted from the file that owns it.

`FEEL_BAR.md` is rewritten. Its priority #1 was reversal windows — a mechanic
that had been removed, judged against a number `timings.md` still lists as
`(pending)`. Every bar now names what settles it, because a bar with no enforcer
cannot be judged, only asserted, which is exactly how that entry survived.

## Round: rendering a frame, which found three things measurement had passed

Every claim in the two rounds above was closed on forward kinematics and
headless probes, with the caveat recorded each time that no frame had been
looked at. Looking at one found three defects, all of which the numbers had
passed cleanly.

Rendered through `tools/probe/clip_shot.tscn` on **forward_plus** (software
Vulkan via lavapipe, so `software_rasterised` applies and no performance claim
is made from it), plus `tools/probe/arena_shot.tscn` for the in-match frame.

### The run had its arms tucked together at the moment a foot landed

`_gait()` phased the arm and hip swing on `sin(2*pi*phase)`. The contact
windows start at phase 0 and 0.5 — exactly where sine is zero — so the arms and
hips were at their NEUTRAL midpoint on both contact frames and at their extremes
mid-flight, which is precisely backwards. It rendered as a man jogging with his
guard up rather than driving. Now `cos`.

The planted-foot rate was correct throughout, before and after. No measurement
in the project could have caught this.

### The wrestlers were walking on points

`foot_*` places the ankle and says nothing about which way the boot points, so
the foot inherited the shin's rotation: a leg swung out in front carried the toe
down with it. Lengthening the stride to fix the skate made a pre-existing fault
much more visible. `_gait()` now drives `ankle_*` through a heel-strike →
toe-off roll, and the rig's rest pose stands with its soles flat, so 0 is flat
regardless of the leg above.

### The sprint was leaning backwards

`Run_Drive` carried `spine=(24, ...)` under a comment reading "torso drives
forward at 24 degrees". Measured, spine lean is negative-forward: at -18 the
head sits 0.159 m in front of the pelvis, at +24 it sits 0.107 m **behind** it.
The clip has been reclining since it was authored and the comment has been wrong
just as long. Now -18, with the head countering the lean and the arm swing
lowered to match (at the old height the lead fist ended up covering the face
once the torso came forward).

`Walk_Stalk` had the same sign and is now upright. Note `STANCE` still carries
+12 — a slight backward lean every clip in the set inherits. Correcting that
moves all 29 and is its own job.

### What the frame confirmed

The facing fix is visible: `arena_shot` puts the two wrestlers squared up
chest-on at 1.13 m, which is what `_turn_toward_opponent()` while circling was
for. The jab reads as a punch — guard closed at rest, arm driven out and torso
rotated at contact.

### A pre-existing bug this turned up

`tools/capture/run_capture.sh` **hangs on the shipped default seed.**
`match.tscn` ships `match_seed = 1`, and seed 1 produces a match where the two
never throw a strike at all — confirmed at 0 thrown over a 20000-tick budget.
The recording step therefore never terminates, so the whole capture/evidence
path is unreachable out of the box.

Verified pre-existing, not caused by this work: the same seed measures 0 thrown
on `2b75477`, the commit before any of it, in a clean worktree. Seeds 2 and 3
finish normally. Not fixed here — it is an AI/reachability bug, not an animation
one — but it is the reason no capture in these rounds went through the project's
own harness.

### The lesson, again

Both previous rounds ended by noting that no frame had been looked at. Three
defects were sitting in the gap that note described, and two of them
(`sin` vs `cos`, and a torso leaning the wrong way for years) are things a
single rendered frame answers instantly and no amount of forward kinematics
ever will. The project's own rule already says this: close appearance claims on
pixels. These rounds are what it costs not to.

## Round: the bowl has people in it

The arena's crowd, modelled in Blender and animated by a vertex shader.

### It had one, and it was two boxes

A crowd was removed in 7b91d0e — impostors, a 0.42 x 0.58 x 0.30 torso with a
0.21 cube on top, one block per seat. It went because `gauntlet/refs/arena.md`
measures an **empty** bowl, and the seats were rebuilt from a rail into ~3,500
individual seats so an empty bowl would read.

`gauntlet/refs/lighting.md` now measures four **full** ones. The two reference
sets disagree about whether this building has people in it, and this follows
the second: measured across the art shotlist, the empty bowl put 3.1% of
`crowd_bank` below 0.01 relative luminance against the references' 38–50%, and
an empty stand is most of that gap.

### What is modelled

`tools/blender/crowd.py`, built and exported with the rest of the hall by
`tools/blender/build_arena.sh`. Nine boxes a person — hips, torso, head, two
arms, two thighs, two shins — posed sitting down, every one a different size,
leaning a different way, with its arms somewhere else. Four arm postures
(hanging, forearms on knees, folded, both up), a per-person lean, knee spread,
and scale from 0.88 to 1.08. 7% are standing, because a row where every head is
at one height is the most obviously generated thing a crowd can do.

Shirt colour and skin tone come from two palettes, jittered per person. The
shirt palette is recovered from the removed crowd, which sized it against a
measurement: the reference crowd sits at relative luminance 0.014, so a bright
crowd is not closer to the reference, it is further from it. Variance is the
point, not brightness.

Placement walks the same curve `build_seat_row` does — same pitch, same aisle
and stage-gap exclusions — at 0.86 fill.

### Budget, which is in vertices and not triangles

A flat-shaded box cannot share a vertex between two faces, so a nine-box figure
is 216 vertices rather than 72. The whole lower tier at that detail exported a
**52 MB** .glb against the hall's 5.6. Two changes brought it to 18 MB:

- **Smooth shading on the crowd only.** Cuts the vertex split, and a softly
  shaded figure at 20m reads as a person where a faceted one reads as a box.
- **LOD by row, not by tier.** The first four rows get the nine-box figure;
  everything behind gets a four-box one that keeps the head-neck-shoulder
  silhouette and the break between torso and lap, and drops the limbs.

840 near figures, 4,874 far, 70 standing. 455k triangles for the hall, up from
102k. That is a real cost and the seats underneath it — 80k triangles of them —
are now mostly hidden, which is the trade 7b91d0e made in the other direction.

### Animation

A vertex shader, which is what the old impostors used and the reason
ARCHITECTURE.md's cosmetic-motion clause is worded as it is: it runs on the
render thread, reads only TIME and the mesh's own attributes, writes nothing
back, and so cannot touch gameplay state or move a replay's end-state hash.
Thousands of skinned spectators is not an option that runs.

The bob is scaled by height above the seat so feet stay planted and heads move
most — a figure translated bodily reads as a hovering cutout — with a lateral
sway on a different period so the bowl does not pulse as one organism.

**The phase is a UV, and that took two attempts.** The old shader keyed off
`INSTANCE_ID`, which worked while the crowd was a MultiMesh; baked into the
bowl's mesh every figure shares one id, and the whole stand would bob in
unison. Colour alpha was the obvious place to put a per-figure phase and it
does not survive: rgb arrives intact, every alpha comes back 1.0, because
nothing in Blender's exporter or Godot's importer preserves an alpha no
material reads as transparency. A UV channel carries it through.

That failure is silent — the shirts still vary, so the bowl looks right and
stands still — which is why `test_arena_crowd.gd` asserts the phase spread
directly rather than trusting the export.

### Measured

`crowd_bank`, relative luminance below 0.01: **3.1% → 11.7%**. The references
are 38–50%, so this is a step, not an arrival: the stands are still
self-illuminated rather than lit (see `lighting.md`'s ablation), which is the
next item and the one that governs.

372 tests pass. The bowl rebuilds byte-identical across two runs.

## Round: the ringside chairs have people in them

The bowl got its crowd last round. The seats nearest the camera — the folding
chairs on the floor, between the barricade and the ring — were still empty,
and there was a half-finished slice in the working tree meant to fill them.

### Instanced, not baked

The bowl's crowd is baked into `arena_bowl.glb` because twenty rows on a curve
means no two people are alike. The floor is the opposite problem:
`arena_builder.gd` already computes a transform for every folding chair
(`_floor_seat_row`), so the fans want to be *instanced* against transforms
that exist. A MultiMesh draws one mesh, so the variety moves: six poses
(`tools/blender/floor_crowd.py`) times per-instance size, yaw and shirt.

The figures are built facing `+Z`, the frame the chair prop is modelled in, so
they drop onto a chair's transform untouched, lifted by `CHAIR_SEAT_HEIGHT`
onto the seat pan. The shader took a `phase_source` parameter because a
MultiMesh instance cannot vary `UV.x`; ringside uses `INSTANCE_ID × φ`.

### Three things were wrong, and only one of them was visible in the code

**The build script did not build the model.** `floor_crowd.py`'s docstring
opened by claiming `build_arena.sh` built it. It built the bowl and `exec`'d.
A committed asset with no reproducible build path is one nobody can safely
change, so the script was extended rather than the docstring corrected.

Extending it exposed why nobody had: *every* exporter here segfaults on exit
under the `bpy` module, after the `.glb` is written and closed. Under
`set -euo pipefail` that aborts a build after its first model — which means
`build_venue.sh all` had been silently building one of four for anyone
without a `blender` on PATH. `tools/blender/bpy_exit.py` leaves via `os._exit`
once the export has returned, so a real crash still surfaces as one.

**The fans rendered as pale white blocks.** Only the frame showed this. The
palette is deliberately written twice — `CROWD_SHIRTS` in GDScript, the same
numbers in `crowd.py` — but the two halves do not arrive the same way.
`crowd.py`'s values go through the glTF importer, which decodes sRGB (0.72
arrives in the mesh as 0.479). A MultiMesh instance colour gets no decode: it
reaches `COLOR` exactly as written, so a linear 0.21 displays around 0.5. Same
palette, two colour spaces, and the ringside crowd came out half a stop bright
in the seats closest to the camera. `_crowd_shirt` now returns
`.srgb_to_linear()`.

**The fans had no faces.** The figures are authored white for cloth and a
darker grey for skin, and none of it was reaching the game.
`floor_crowd.py` never wired a `ShaderNodeVertexColor` or passed
`export_vertex_color="ACTIVE"`, so glTF wrote the layer as `COLOR_1` — a
secondary attribute Godot's importer ignores. Every fan came back one flat
value. `arena_bowl.py` has had the fix since the bowl's crowd shipped; this
is the same two lines.

That last one is the failure `test_arena_crowd.gd`'s header warned about, in a
model written after the warning. It is invisible in Blender, invisible in the
exporter's log, and nearly invisible on a frame. `test_floor_crowd.gd` asserts
it directly: two distinct values per figure, the shirt at 1.0 and the skin
below it. On the model as it shipped, that test fails.

### Measured

378 tests pass (372 before, plus six). `floor_crowd.glb` rebuilds
byte-identical across two runs, and the script's restructuring leaves the other
four models byte-identical too.

`contact_probe --seeds 1,2,3` returns 985/1931/2494 ticks with the crowd and
985/1931/2494 without it — checked by stashing the slice, not by assuming.
Arena geometry does not reach the simulation.


## Round: match the ring to the AEW references

Five changes, all read off the owner's reference photographs, and one of them
moves a measured number.

### The apron edge is a padded roll, not a lip

The edge was a flat 0.2m band in dark neutral grey, described in the code as
"the shadowed lip between a white mat and a dark skirt". The reference has no
such lip. The apron edge is a fat padded bolster; the skirt's own printed
vinyl wraps over it, and the corner chevron runs up the skirt and across the
roll. Flat and dark, it read as a hard black line drawn round the ring.

It is a half-round of radius 0.10 whose axis sits one radius inboard of the
skirt plane, so its widest point is flush with the skirt and its crown stands
proud of the skirt's top edge — which is the thing that tells a padded edge
from a folded one. Mapping u 0..1 per side puts the graphic's chevrons on the
corners, exactly as they land on the skirt below. A flat light strip between
the mat edge and the roll is the apron a wrestler stands on.

Both new quads came out wound backwards on the first try and rendered as
nothing at all; the normals were worked by hand from the cross products rather
than guessed at.

### Two black bars, and where they came from

Reported from a frame after the roll landed. `build_apron` put a dark box
0.17 deep centred on the skirt plane, so its outer face sat at 3.285 — further
out than the roll (3.20) and the skirt (3.20) both. It drew in front of the
new roll as a black band running the whole way round the ring.

It is deleted rather than moved. The roll is the apron edge now and does the
job that lip was standing in for. Its other stated purpose — keeping the strip
dark for VISUAL_BAR.md's `void_fraction` floor — is unaffected in the only
direction that matters: removing a lit surface can let more dark through, and
the floor is a minimum.

### The rope connectors are on the ropes

Two earlier goes were wrong in opposite directions. The sleeve started at 0.115
pointing inward from the post face, which was right for a bare corner and broke
out through the pad's rounded edge once there was a pad; shortening it to 0.055
buried it completely. The reference shows what neither could: a dark clamp on
the white rope itself, at the point it meets the cushion. So the fitting moved
onto the rope, straddling the line where the pad's edge crosses it.

### The steps are silver

Raising the tint from 0.62 to 0.80 did nothing visible. `DiamondPlate009`'s
colour map is a warm rusted steel and it MULTIPLIES, so the steps kept
rendering a muddy tan whatever the tint said. `albedo_map: false` is what
made them silver — the case the library's own `SPEC_DEFAULTS` note describes,
a surface whose tint is the point. The plate's normal and roughness maps still
carry the grid the photograph shows.

### The canvas, and the anchor it moves

The owner supplied the AEW mat artwork; it is mapped 1:1 over the square.

**It takes the mat off its exposure anchor, and this is not hidden.** Measured
on a clean patch of mat in `wide_broadcast`, relative luminance goes from
0.443 mean / 0.466 median to 0.322 / 0.326. The old value sat essentially dead
on the reference 0.46 that an earlier round solved ring exposure against; the
new one is about 30% below it.

Nothing in the suite pins it — 381 tests still pass — because the mat value is
measured by the capture gate, not by gdUnit. The artwork is applied as
supplied rather than quietly brightened to hold the anchor: lifting someone's
supplied art to satisfy a number is a decision for whoever owns the look, not
a silent correction. Re-solving ring exposure against the new canvas is the
fix when that call is made.

### Checked and not changed

The steel steps' POSITION. The reference shows them butted hard against a
corner post, which is where they already stood.

381 tests pass. `ring.glb` rebuilds byte-identical, and
`contact_probe --seeds 1,2,3` is unchanged at 985/1931/2494.


## Round: the post behind the pads, and the connector between them

Both reported from a frame, and the first is a mistake this file has now made
three times in the same corner.

### The post was coming through the cushions

The pad clears the post on the corner diagonal -- that relationship was
already reasoned out and already asserted. The assertion was `pad_inner <
post_inner`, which passed: 4.111 against 4.133, 2.2cm of clearance.

The pads carry a 4.5cm bevel. A bevel pulls the front of a box BACK by up to
its own width, so across most of the cushion's face the post's inner corner
stood through it -- a faint chevron on every pad, visible from inside the ring
and invisible to the test.

This is the third time the same shape of error has been made at this corner:
a fitting that clears a pad's flat face and shows at its rounded edge. The
first two were the sleeve at 0.115 and then at 0.055. So the number moved
where it can be tested: `TURNBUCKLE_PAD_BEVEL` now lives in `ring_builder.gd`
with the clearance it eats into, rather than in `ring.py` with the other bevel
widths, and the test asserts `clearance > bevel` instead of `clearance > 0`.
The pad moved inboard, 3.013 -> 2.979, taking the
clearance to 7.0cm; at the old 3.013 the strengthened test fails.

### There was no connector, because nothing modelled one

The reference's corner is not three plain cushions. Every rope ends in a flat
steel bracket with a row of bolt holes, bolted through the pad into the post,
and it is the only light-coloured thing in a corner otherwise made entirely of
matte black -- which is exactly why its absence read as "featureless" rather
than as "missing part".

Twelve plates, one per rope height per corner, centred ON the pad's inner face
so half the depth is buried and half stands proud: a plate bolted through a
cushion, not a box parked against one. They take the steps' bare steel rather
than the post's paint. `test_every_pad_carries_a_connector_plate` pins the
"stands proud" half, because a plate pushed fully inside the cushion is
invisible and would pass any test that only counted geometry.

*(Superseded -- see "the white blocks come off the turnbuckles" below. The
plates rendered as white blocks and were removed; this round is kept as the
record of why they were added.)*

The rope clamps from the previous round stay: in the reference those are the
black sleeving on the rope either side of the bracket, and they are a
different part doing a different job.


## Round: the AEW mark on the turnbuckle pads

The owner supplied the pad artwork. Placing it took four goes, and three of
the four failures were invisible in the sense that mattered — nothing was
missing, it was just wrong.

### A decal, not a mapping

The pads are bevelled boxes built through `venue.py`'s `_beveled`, and
anything that goes through `finish()`'s `projected` set gets a world-metre
planar projection: right for tiling cloth, useless for landing one logo the
right way up, once, on one face of twelve boxes. So the artwork is a flat quad
with authored UVs sat 4mm proud of each cushion, and the cushion's rounded
silhouette is left alone behind it.

The quad is inset from the pad's full size by the bevel on each side, so it
lands on the flat of the face rather than on the rounding. Those two numbers
are literals rather than `WIDTH - 2 * BEVEL`, because `venue.py` parses its
constants out of `ring_builder.gd` and takes plain numbers only — an
expression there stops the ring exporting at all. A test holds them to what
they mean.

### Three ways to get a quad wrong

**The projection overwrote the UVs.** `TurnbuckleFaces` is excluded from
`projected` now.

**`recalc_face_normals` reversed the winding.** It finds the outside of a
closed solid; each of these quads is an open sheet and its own connected
component, so it had nothing to go on. `finish()` already had `face_toward`
for this, and it cannot help here: it takes one direction per part, and twelve
quads on four diagonals have area-weighted normals that sum to nothing. So
`finish()` grew a third escape, `keep_winding`, for a part whose facing is
authored.

**The authored winding was itself half wrong.** The quads were built from the
same `(-sx, 0, sz)` tangent the pads and connectors use. Either perpendicular
will do for placing a symmetric box, but a quad's winding is a cross product
and its sign follows the parity of `sx*sz` — so two corners of four came out
facing the crowd. `(-sz, 0, sx)` is parity-independent.

None of the three rendered as an absence. The material is two-sided, so a
backwards quad shows its logo MIRRORED — glaring on a letterform, and on any
tiling texture something that would never have been caught. That is why
`test_every_pad_artwork_quad_faces_the_mat` measures the shipped normals
rather than trusting the frame.

### The connectors moved twice

They were centred on the pad face, which was a fair reading of the reference
until the face had artwork on it — a steel plate parked over the middle of the
logo. The reference puts the bracket at the rope end anyway. The first move
kept them 0.20 wide at +/-0.15, which against a 0.43 face left only a sliver
of logo showing through the middle; 0.10 at +/-0.205 puts them on the
cushion's ends where the ropes enter.


## Round: re-solving the exposure anchor

The mat is an exposure ANCHOR, not a bar: VISUAL_BAR.md wants it at 0.43-0.49
relative luminance, because the wrestler figures are absolute luminances and
comparing those to a broadcast still only means anything once the brightest
surface both share is matched. The supplied AEW canvas has a field of 0.636 in
sRGB where the old one was near-white, so the same rig rendered a much darker
mat and the anchor went with it.

### Solved on top_energy, empirically

`arena_lighting.gd` names the lever itself: straight-down top light lands on a
horizontal mat far more than on a standing figure, so it buys mat luminance
without flattening the mat<->wrestler gap the way the key or the rim would.
Measured with `tools/refs/measure_silhouette.py` on forward_plus, which is the
only renderer these numbers mean anything on:

| top_energy | mat | mat<->A | mat<->B |
| --- | --- | --- | --- |
| 5.0 (was) | 0.252 | 0.091 | 0.103 |
| 12.0 | 0.330 | 0.132 | 0.160 |
| 18.0 | 0.387 | 0.160 | 0.201 |
| **24.0** | **0.437** | 0.185 | 0.236 |

Solved empirically rather than by arithmetic, because the curve compresses as
it climbs the filmic shoulder: +0.078 for the first seven units, +0.050 for
the last six.

**The mat was already below its anchor before the canvas landed.** 0.252
against a 0.46 that an earlier round claimed to have reached. So this round
fixes more than the texture change caused, and the honest reading of the
earlier "mat reaches the reference 0.46" is that it did not survive whatever
came after it.

### What the sweep corrected in the file's own comment

`top_energy`'s comment said a standing torso's N.L under a downlight is "near
0". That is true of a chest and false of a wrestler: over the sweep the mat
gained 0.185 and wrestler A gained 0.092, so a figure takes about HALF the
mat's share of straight-down light. Shoulders, heads and forearms are
horizontal too.

That is why the gaps improve a long way and still do not reach 0.24-0.31:
closing them on this lever alone would need the mat near 0.55, outside its own
band. They are a genuine second problem needing a second lever (rim down, or
the wrestler materials), and they were failing before this round at 0.091 and
0.103 -- this leaves them at 0.185 and 0.236, roughly double.

### Checked, not assumed

`void_fraction` is 0.000 before AND after, so the brightening does not breach
VISUAL_BAR.md's 0.010-0.066 floor -- it was already outside it, which is a
pre-existing condition this round neither caused nor fixed. Frame sd rises
0.162 -> 0.238.

`measure_look`'s bright>0.5 goes 2.30% -> 15.56% against references of
1.46-6.12%. That is framing, not exposure: the silhouette shot is tight on the
ring so the mat is a fifth of its pixels, and a mat correctly sitting at 0.437
puts much of that fifth over 0.5. The reference frames it is compared against
are wide bowl shots that are mostly dark crowd. It is recorded here rather
than treated as a pass or a failure, because the two framings are not
comparable and measure_look.py's own docstring says so.


## Round: all four figures inside the band, on the renderer that ships

VISUAL_BAR.md's four figures are, for the first time, all inside their
reference bands on `forward_plus`:

| | before | after | reference |
| --- | --- | --- | --- |
| mat luminance | 0.437 | **0.436** | 0.43-0.49 |
| mat <-> wrestler A | 0.185 | **0.287** | 0.24-0.31 |
| mat <-> wrestler B | 0.236 | **0.253** | 0.24-0.31 |
| wrestler <-> wrestler | 0.051 | **0.034** | 0.00-0.07 |

The earlier "all four inside" result, in the round that built the harness, was
measured on `gl_compatibility` -- a renderer `project.godot` does not ship.
This one is on the shipping pipeline.

### The planned lever did nothing

The round was planned around `rim_energy`, on the strength of its own comment:
*"rim light lands on the wrestlers, and every unit of it CLOSES the 0.24-0.31
gap the bar wants."* That is a sound argument about light, and it is not what
this rig does. Holding everything else fixed:

| rim | mat | mat<->A | mat<->B |
| --- | --- | --- | --- |
| 2.2 | 0.437 | 0.185 | 0.236 |
| 1.2 | 0.435 | 0.184 | 0.235 |
| 0.6 | 0.433 | 0.185 | 0.234 |

Cutting it by 73% moved the gaps by 0.001. The fixtures are aimed across the
ring from behind, so at the spawn standoff they rake the figures at a grazing
angle and barely reach a front-facing silhouette. **So rim was left at 2.2.**
Spending the cool back light that separates a figure from a dark crowd, for
0.001 of a gap, would be paying for nothing. The comment is corrected in place
rather than deleted, because it sent this round down the wrong path first.

### It was never a lighting problem. It was one man's shorts.

Converted to absolute luminance, the failure was an asymmetry, not an offset:
WrestlerA's `attire_body` was a bright blue at 0.587 relative luminance against
WrestlerB's 0.212 -- **2.8x** -- and A was the figure that was furthest out.
Scaling A's attire and accent uniformly by 0.375 (which holds the hue, and so
`MIN_HUE_SEPARATION`) moved A from 0.185 to 0.286 on its own.

### The second dead wire

B was then 0.005 short, so the same treatment was applied to his
`attire_body` -- and the rendered figure did not move by a thousandth.

`WrestlerAttire.variant2_body()` dresses **every** one of its pieces from a
fixed colour (`DENIM`, `BOOT_BLACK`, `SHOE_WHITE`, `STEEL`, `WAIST_*`) or from
the accent. Not one reads `attire_body`. WrestlerB is `body_variant = 2`, so
his `attire_body` has never reached the screen. It is left at its original
value in `match.tscn` with a comment saying so, rather than carrying a
plausible-looking number that does nothing.

He was darkened on `DENIM` instead -- his shorts, the only surface on him
large and bright enough to matter at 0.449 -- scaled by 0.6. That took B to
0.253 and, because B rendered BRIGHTER than A, pulled A<->B *down* from 0.051
to 0.034 rather than widening it.

### A test that is now measuring a dead value

`test_the_two_wrestlers_separate_from_each_other_by_hue` asserts a hue gap
between the two `attire_body` colours. For WrestlerB that value does not reach
the screen, so for him the test pins a number with no rendered consequence --
the same failure mode as the albedo gate this suite already removed, where
"a gate that reads a different quantity from the one it names is not a gate".
It is recorded here rather than quietly rewritten, because deciding what that
test should assert instead is a design question, not a cleanup.

**Worth looking at before the next art pass:** with A in dark navy and B in
dark denim, the two men now read closer in HUE than they did. The bar wants
them close in VALUE and they are (0.034). They still separate by physique,
silhouette and B's green accents -- but the old bright-blue-versus-red
contrast is gone, and that was never what the bar was asking for.

### Checked, not assumed

`void_fraction` 0.000 before and after, unchanged. Whole-frame distribution
essentially unmoved (bright>0.5 15.56% -> 15.32%, p50 0.0294 -> 0.0292).
The frame was looked at: both men separate cleanly from the mat and neither
is muddy.


## Round: the white blocks come off the turnbuckles

The connector plates added a few rounds ago (see "There was no connector,
because nothing modelled one") are removed. `tools/blender/ring.py` no longer
builds `TurnbuckleConnectors`, `ring_builder.gd` no longer carries the
`CONNECTOR_*` constants or the material binding, and `ring.glb` is rebuilt at
8360 triangles.

### Why the part that was added on purpose came off again

The reasoning that added them still reads correctly and still produced the
wrong pixels. The reference's bracket is legible because it is a plate **with
bolt holes** catching a highlight across a matte corner; the shape of it is
what makes it a bracket. Ours had the value and neither of the other two.

At 0.10 x 0.085m, wearing `_bare_steel()`, it was the only bare-steel surface
above the apron -- so against a 0.055 cushion each plate resolved to a plain
white block. Two per rope, six per corner, stacked up the post and brighter
than the AEW artwork they were placed at the ends of specifically to keep
clear. The eye found them before it found the mark, the wrestlers or the mat.

Deleted rather than darkened. A plate that is not brighter than the cushion is
not reading as a plate, it is 96 triangles of nothing; and the honest fix --
modelling or texturing the bolt holes -- is a different piece of work. The
removal note in `ring_builder.gd` says so, so that if it comes back it comes
back with the holes.

### The test inverted rather than deleted

`test_every_pad_carries_its_connector_plates` and
`test_the_connector_plates_clear_the_pad_artwork` are replaced by one
`test_no_pad_carries_a_connector_plate`, asserted off the shipped mesh. A
regenerated `ring.glb` that quietly brings the part back now fails in the
suite rather than in someone's screenshot -- which is how the blocks were
found in the first place.

### Checked

Rebuilt twice, byte-identical both times (md5 88bc953a...), so the mesh still
diffs like the `.tres` bakes. Rendered afterwards through the match camera:
the corners read as three black cushions with the artwork clear and the ropes
running into the clamps, which is what the reference's corner is.


## Round: the mat's artwork, the corner, and the steps

Three corrections in one pass, all of them things the build had modelled and
none of them things it had looked at from the camera that ships.

### The canvas logo read rotated 90 degrees

`_build_canvas` mapped the mat's UV square u to +X and v to +Z. The broadcast
camera is anchored on -X and looks up +X (`match.tscn`), so its screen-right
is +Z and "away from the lens" is +X -- which put the logo's baseline running
directly away from the camera. Every frame of the match had the mark on its
side.

`ring_canvas.png` is drawn upright, so this is a mapping bug rather than an
artwork one, and the fix is a quarter turn of the UV square:

    u = (z + MAT_HALF) / 6    reading direction along screen-right (+Z)
    v = (MAT_HALF - x) / 6    texture-down toward the camera (-X)

Handedness was checked rather than assumed -- from the camera the mat's
(screen-right, screen-up) is (+Z, +X), whose cross product is +Y, the mat's
own normal, so the mark comes out turned and not mirrored. The render settled
it either way: ALL ELITE / AEW / WRESTLING now reads left to right.

### The corner was a pillar with bolsters on it

The post was a 0.155m square column wearing a cap plate 1.22x its own section,
and each rope ended in a cushion 0.52 x 0.24 x 0.30. Against the reference
that is a structural pillar with three bolsters: the cushions were deeper than
they were tall, the 0.35m rope spacing left only 0.11 between them so the
three read as one black column with notches in it, and the plate gave every
corner a lid.

- the post is a tube now, `POST_RADIUS` 0.052 (0.104 across, which is 4-inch
  pipe), `POST_SIDES` 12, capped with a disc proud by 6mm rather than a plate
  overhanging by a quarter of the post's width
- the pads are 0.46 x 0.15 x 0.20, bevel 0.025. The gap between cushions goes
  from 0.11 to 0.20 -- wider than the pad, which is what the reference shows

The depth is a floor, not a taste call. The pad has to clear the post's tube
on its inner face and swallow the rope ends on its outer one, and those two
faces are 0.143 apart before any bevel comes off; 0.20 is about the thinnest
cushion that spans them. `TURNBUCKLE_PAD_XZ` moves 2.979 -> 3.003 so the pad
straddles the post rather than sitting inboard of it, which is also what stops
the white rope ends poking out of the cushions.

### The steps stood at the corner without being in it

They already sat at a corner -- two sets, diagonally opposite, measured at
|z| = 2.924 against a post face at 3.095. What they did not have is the detail
every ring-steps casting has: a **45-degree corner missing from the top
tread**, which is what lets the tread pass the ring post.

Without it a flight can only stop beside a corner. So the flight now runs out
to the apron's own corner at `APRON_OUT`, and the top tread is built as a
notched prism rather than a box, `STEP_CORNER_NOTCH` 0.26 on each leg. On the
corner flank the top tread's stringer starts after the cut so it follows the
notch instead of spanning it.

### Tests

`test_the_steps_stand_at_a_corner_beside_a_post` was measuring the MEAN of the
step mesh's vertices, which moved 7cm when the tread was notched -- because a
notch redistributes vertices without moving the flight at all. It measures the
flight's extent now: far end at the apron's corner, near end a tread width
back. That is the thing the test is named for.

`test_the_top_tread_is_notched_for_the_post` is new and asserted as an
absence: no top-tread vertex lies inside the triangle the cut removes. A test
that counted geometry, or checked a bounding box, would pass just as well on a
square tread.

`test_the_turnbuckle_pad_stands_proud_of_the_post` now takes the post's
nearest point as centre-less-radius rather than as a square corner.

12 cases, 0 failures. `ring.glb` rebuilt at 8120 triangles, byte-identical
across two runs.


## Round: the rig stops being a follow-cam

Six recommendations out of the camera analysis, implemented. The through-line
is that `MatchCamera` had **one shot** — a follow-cam strapped to the pair —
and a televised match does not have one shot.

### 1. The reference was the wrong promotion, and the wrong medium

`camera.md`'s every number comes from `gauntlet/refs/raw/`, which is WWE 2K
gameplay video and WWE promotional stills. `ring.md`, `stage.md`, `arena.md`
and `lighting.md` are all measured against AEW *Dynamite* photographs. The
camera was the one subsystem calibrated against a different promotion AND a
different medium — a video game rather than a broadcast — and the file did not
say so. It says so now, at the top, before anything else.

`aew_grand_slam_broadcast.png` has been in the repo since the lighting pass.
`lighting.md` measures its luminance distribution; nobody had measured its
**framing**. Measured now, by the same pixel-grid method the rest of the file
uses:

| quantity | value | how |
| --- | --- | --- |
| subject fill | 0.072 | the standing referee spans rows 412–467 of 768 |
| depression | ~40° | the mat is a square seen corner-on; its projected diagonals give 42.5° and 38.5° |
| stage side | frame left | screen and portal left of the ring, desk right |

And the honest part: all four AEW stills are establishing wides or floor-level
ringside. **There is still no AEW reference for the framing a match is covered
in.** That gap is named in `camera.md` rather than papered over, with the
arithmetic to re-solve the master's lens the moment one arrives.

### 2 & 3. A hard camera, and a lens that belongs to the shot

These are one change, because the second is what makes the first possible.

The rig's `fov` lived on the Camera3D, so the lens was a property of the
CAMERA rather than of the shot it was taking — which is exactly why there
could only ever be one shot. `shot_fov()` now returns the lens per mode.

That matters because distance and focal length are independent, and the
difference is the whole look of a broadcast. Holding a wrestler at the same
fraction of frame from 29m instead of 3.5m takes a long lens, and the
compression it brings — a flat wall of crowd stacked behind the ring — is the
single most recognisable property of a master shot. A 32mm lens from the back
of the bowl frames the building.

`Mode.HARD_CAM` is anchored at (-28.5, 8.3, 0), and that is **not a framing
choice** — it is a seat in the building `arena_bowl.py` already builds:
`BOWL_STRAIGHT_X` 4.425 + `BOWL_FIRST_ROW` 10.13 puts row 1 at 14.56 out,
twelve `ROW_RUN` 0.95 rows plus `CONCOURSE_DEPTH` 2.6 reach 28.56, and twelve
`ROW_RISE` 0.48 rises over `FLOOR_Y` -1.10 reach 8.26. It looks down at 14.4°.
The lens is 14°, a 98mm equivalent, which frames a wrestler at 0.247 — between
the reference's 0.072 establishing fill and the handheld's measured 0.32–0.41
standoff, which is where a master belongs.

The framing solve had to stop reading the live `fov` in the same breath. The
containment guard and the fill fit both reproduce measurements taken on a
41° lens; solved against the master's 14 the guard demanded 8.6m where the fit
wants 6.7, so the engineering limit started choosing the shot. Caught by the
test that exists to catch exactly that.

### 4. The handheld stays low, and that is now correct

The recommendation was "raise the follow-cam above the top rope, OR accept it
as the ringside handheld and let the hard camera be the master". Taking the
second branch, because it is the more faithful one and it costs no
measurement: a real ringside handheld **does** shoot through the ropes. The
1.45m eye height camera.md measured is right for what that shot now is. It is
the master, 30m out and 8m up, that has to see over them — and it does.

What did change is the handheld's BEARING. It used to be read back off the
camera's own position, which worked only while nothing ever moved the camera.
One cut to the hard camera and the off-axis 3/4 angle `match.tscn` was placed
for would have been gone forever; the handheld's bearing is its own property
now.

### 5. The commentary desk

The cheapest missing thing in the wide shot, and it was missing because
nothing had ever taken a wide shot. `aew_low_angle_led_wall.jpg` shows it from
the floor; `aew_grand_slam_broadcast.png` shows where it sits.

On +Z, which is the master's screen-right — the same solve that turned the
mat's artwork the right way up. Placed by what it has to fit between rather
than by a measurement: apron at 3.20, barricade at 6.00, so a 0.72 desk
centred at 4.40 leaves 0.84 of walkway either side. Fascia, an overhanging
worktop, three monitor boxes. The overhang is the part that does the work — a
desk reads as a desk from the shadow line under its lip, and flush it is a
crate.

### 6. The shot clock

Between events the rig alternates master (7.0s) and handheld (4.5s). Events
pre-empt it and reset it, so a scheduled cut can never land in the middle of a
finish, and a finisher or three-count cut comes out onto the MASTER rather
than onto whatever was on screen before it.

The hold times are **project values and are not defended as measured**.
`camera.md` has marked cut duration pending since it was written, and a still
cannot carry a duration — all four AEW references are stills. What is defended
is the shape: master longer than handheld, both in seconds.

And a cut is now INSTANT. The rig lerped into every mode change, which was
harmless when there was one position to lerp from and is a 28m fly-in now. A
move between two angles is the one thing a vision mixer cannot do.

### Tests

19 in `test_camera_framing.gd`, 4 in a new `test_ringside_desk.gd`.

Two existing ones had to change meaning rather than numbers, which is worth
recording:

- `test_a_cut_still_tracks_the_wrestlers` asserted the camera MOVES when the
  pair does. A hard camera that moves is not a hard camera. It is now
  `test_no_shot_ever_stops_tracking` and asserts what both kinds of shot owe:
  wherever the pair goes, the shot is pointed at them — compared in PLAN,
  because every shot aims above the pair and a 3D bearing to their feet is off
  by 15° even when the framing is perfect.
- the fill and containment tests now state which SHOT they are measuring.
  Fill is a property of a shot, there are four, and the rig's default is no
  longer the one camera.md measured.

`ringside.glb` rebuilt at 1528 triangles, byte-identical across two runs.
Every shot closed on a rendered frame through the rig's own camera.

### The fog's invariant, which the master broke

Worth recording because it is the kind of thing that stays broken quietly.

`arena_lighting.gd`'s depth fog (compatibility renderer only — forward_plus
uses the volumetric rig) documents its `FOG_BEGIN` of 13.0 as chosen so that
no ring geometry is ever inside the fog: "the camera sits 3.2-9.0m from the
pair's midpoint and the far ropes are at most 3.1m past that midpoint, so no
ring geometry is ever more than ~12.1m from the lens."

The hard camera is 28.5m out, which puts the far side of the ring ~32m from
the lens — nineteen metres inside a fog begin written to stay outside it. A
constant cannot be right for both shots: 13.0 is what gives the handheld its
depth, and anything that clears the master's ring would leave the handheld's
barricade unfogged, which is the whole reason the fog exists.

So it tracks the shot, the same way the lens does — `_process` sets
`fog_depth_begin` to the camera's own distance plus the ring's reach, floored
at the measured 13.0. At the handheld's 3.2-9.0m the floor wins and every
number measured on that shot is untouched; at the master's 28.5 the ring falls
outside the fog exactly as the note always claimed.

## Round: the pose was reclining and the punches landed on a man who did not move

Two reports, one root cause between them. "Cody and Roman are standing in a
weird pose"; "when punches land, check the opponent is hit and recoils".

Three instruments were needed before any of it could be argued about, because
every existing one looked at a single wrestler or at a number with no picture
attached.

### The probes

`tools/probe/pose_compare.tscn` plays one clip on every rig the game ships —
the mannequin, Cody, Roman — through each model's own adapter, samples the live
skeleton, and normalises by that rig's own height so a taller model does not
read as a different pose. It also reports how far each bone travels from frame
0, which is the number a reaction lives or dies on.

`tools/probe/exchange_shot.tscn` squares two roster models up at a distance the
move's own measured reach covers, throws one strike, and grabs **every tick**
from wind-up to recovery with both FSM states and the contact geometry printed
beside each frame. Roman to Cody: the jab's contact lands on frame 10 and Cody
is in `HIT_REACT` on tick 11; the cross lands on 12 and he reacts on 13. The
hit machinery was never the suspect and now there is a picture of it working.

`tools/probe/clip_shot.tscn` was **lying**. It borrowed the authored library
onto a roster model raw, and those tracks name `Armature/Skeleton3D:<bone>`,
which resolves on the mannequin and on nothing else. Every track silently
failed to resolve, so the probe rendered Cody's bind pose and Roman's flat T
and labelled them with clip names. It goes through the model's adapter now and
counts resolving tracks per clip, loudly. Two clean-looking contact sheets,
neither of them of a clip.

### Roman was standing 22 cm short of the pose

Measured on `Idle_Ready`: Cody's hands land within **0.0 cm** of the
mannequin's and Roman's **22.1 cm** below them, while his head and pelvis track
to within a centimetre. So the torso retarget was sound and the arms were not.

The cause is a rest-**pose** difference on top of the rest-**orientation** one
`RomanModel`'s conversion already handles. Read off the two skeletons:

| bone | base rig | Roman |
| --- | --- | --- |
| upperarm | y 1.441 | y 1.396 |
| lowerarm | y 1.441 | y 1.330 |
| hand | y 1.441 | y 1.270 |

The base rig rests in a flat T. Roman rests in an A, the arm descending 0.126 m
across its span — about 15°. Preserving each key's offset from its own rig's
rest preserves that 15°, and since these clips are authored as absolute hand
positions in metres solved against the base rig's geometry, what has to survive
the retarget is where the hand *ends up*.

So each bone's rest is aligned first: Roman's rest bone direction rotated onto
the base rig's, measured between the bone and its first mapped child rather
than read off a bone axis, which the two rigs disagree about anyway. The roll
correction is untouched — this removes only the swing. After: hands 4.6 cm out,
and the residual is constant from frame 0 onward, which is Roman's own
proportions (his shoulders sit at 0.925 of his height against the mannequin's
0.984) rather than the retarget.

### The sign was upside down, and had been since the clips were authored

`rig_pose._euler()`'s docstring says a positive pitch "bows forward". It does
the opposite. Measured off the rest pose, one axis at a time, head taken
relative to pelvis:

| pose | head |
| --- | --- |
| spine lean −30 | 0.241 m in **front** of the pelvis |
| spine lean 0 | 0.055 m in front |
| spine lean +30 | 0.133 m **behind** it |
| hips pitch −30 | 0.374 m in front |
| hips pitch +30 | 0.278 m behind |
| head pitch ±30 | moves the head bone's origin under 2 cm either way |

That last row matters on its own: head pitch aims the face, it does not carry
the skull across the frame. What carries a head is the spine chain underneath
it — which is why a reaction table reading `head=(-24, …)` looked, on paper,
like a man being knocked backwards and measured as 6.4 cm.

`Run_Drive` found this in its own clip and fixed itself — "needed a negative
lean and for years had a positive one" — and its note says the stance still
carried +12, a recline every clip inherits, "because correcting that moves all
29 and is its own job". The wrong docstring then sent the next authoring pass
the same way round again. The **text** is fixed rather than the sign: every
clip is expressed against this convention, and flipping it would move the lot.

### What changed, and what it measures

**The stance.** `spine` 12 → −10, so a wrestler at rest is coiled over his
front foot instead of reclined off it: his head sat 4.5 cm *behind* his pelvis
and now sits 8.0 cm in front. The guard widens with it, from 0.30 m apart —
inside the 0.384 m shoulder width, elbows pinned to the ribs, rendered as a man
holding something in front of his chest — to 0.45 m.

**The reactions.** `Hit_React_Head` moved the head **6.4 cm** while
`Hit_React_Torso`, on the same rig through the same code path, moved it 33.8 cm
— a head shot shifting the head a fifth as far as a body shot is "the opponent
is hit and nothing happens", and it is a comparison inside this clip set rather
than an appeal to how a punch ought to look. It was leaning the wrong way *and*
taking five frames to get there, against `combat-animation.md`'s "2–4 frames
impact pose, snap to impact". Impact now lands on frame 2 and holds to 4.

The two reactions are now separated by **direction** rather than size: a head
shot drives the head 0.20 m backward off his heels, a body shot folds him 0.12 m
down around it. Head travel 36.0 cm and 22.6 cm respectively — which is the
head shot measuring *larger*, because a torso rocking back off a forward-leaning
stance sweeps a wider arc than one folding down. Size was the wrong thing to
assert and the test says so.

**The strikes.** All four lean forward through the punch rather than back, and
the two kicks lean *away* from the boot as the counterweight they were already
described as being. The punches hold the stance's own lean through contact
rather than bowing further into it: bowing carried the head out with the fist
and the punch stopped reading, while the measured reach never moved.

`Tie_Up_Collar` and `Grapple_Hold_Neutral` were tried the same way and put
back. Poses here are absolute hand positions, so leaning the chest in carries
the shoulders toward the hands and folds the arms up — the reach that makes a
lock-up read is worth more there than the lean, and the rendered frames said
so. That is the general shape of this file: the sign being wrong does not make
every value that compensated for it wrong.

### What holds it

`tests/test_clip_readability.gd` asserts what the clips **do**, in centimetres,
rather than what they are made of. `test_authored_clips.gd` already checks that
every clip exists, is the right length, loops when it must and poses the whole
body — all of which was true of a reaction that moved the head 6.4 cm. The new
floors are set below measured values, to catch a clip going quiet again:

| clip | measured | asserted |
| --- | --- | --- |
| `Hit_React_Head` head | 36.0 cm | > 15 cm, and backward > 0.15 m |
| `Hit_React_Torso` head | 22.6 cm | > 15 cm, and down > 0.08 m |
| `Strike_Jab` left fist | 31.7 cm | > 15 cm, and further than the right |
| `Strike_Forearm` right fist | 43.1 cm | > 15 cm, and further than the left |
| stance | head 8.0 cm ahead of the hips | > 4 cm |
| guard | hands 0.45 m apart | > 0.38 m |

Re-measured after the rebake (`tools/anim/measure_contact_offsets.gd`), every
strike's limb now peaks on exactly the tick its `MoveDef` applies damage: jab
0.654 m, cross 0.679 m, kick 0.820 m, heavy kick 0.818 m. The four `.tres`
offsets that moved are updated, `gait_audit` passes, and the glb rebuilds
byte-identical.

### What the match measures, and two things it does not

`tools/probe/strike_connect_probe.tscn` over eight AI-vs-AI seeds, after:

| seed | thrown | landed | |
| --- | --- | --- | --- |
| 2 | 22 | 16 | 73% |
| 3 | 19 | 13 | 68% |
| 6 | 18 | 12 | 67% |
| 7 | 20 | 12 | 60% |
| 8 | 14 | 11 | 79% |

Seeds 2 and 3 are **identical, thrown for thrown and landed for landed**, to
the same probe on the same seeds before any of this — which is the check that
matters for a change to `MoveDef.contact_offset`: the clips moved, the match
did not. The rest of the misses are `unhittable`, a man already down, which is
suppressed by design.

Two things that probe reports and this round did not fix, named rather than
averaged away:

- **Seeds 1 and 5 throw nothing at all** — 0 strikes over a 20 000-tick
  budget. That is not a 0% connect rate, it is no data, and the probe prints it
  as though it were the former.
- **Seed 4 throws 404 and lands 4%**, running to the budget without the match
  ending, with 383 misses filed "off to the side" at a median angle of 0° off
  the attacker's facing — i.e. facing him, inside reach, and no contact. The
  same seed threw nothing at all on the build before this one, so there is no
  clean before/after to compare it against.

Both are about match flow and AI spacing rather than about what a clip looks
like, which is why they are here as findings instead of in the diff. **They
are fixed in the round below.**

## Round: a man fell out of the ring, and nothing could see it

The two findings the previous round wrote down and did not fix. Both turned
out to be instruments lying rather than the match misbehaving — and behind one
of them, a real defect that had been eating a match at a time.

### Seeds 1 and 5 threw nothing: the match was never in the tree

`strike_connect_probe` added each match with `get_tree().root.add_child(scene)`
from inside an `await` continuation of its own `_ready()`. The scene root will
not take a child while it is setting its own up, so that call failed — on the
**first seed of every run and only that one** — with

```
ERROR: Parent node is busy setting up children, `add_child()` failed.
```

one line into a log nobody reads, and then measured a match that did not
exist. It reported as `seed 1 thrown 0 landed 0 (0%)`. "Seeds 1 and 5" was
never about those seeds: both were simply first in their list.

`contact_probe.gd` already documents this trap and `title_launch.gd` is
credited with finding it. This probe just never got the fix. It now defers the
add and waits for `is_inside_tree()`.

The reporting is fixed alongside it, because a percentage cannot tell "nobody
landed a punch" from "nobody threw one". A seed that threw nothing now prints
`NO DATA` with the reason, is excluded from the total, and makes the probe
exit non-zero.

### Seed 4 landed 4%: he was 411 km below the mat

Traced tick by tick. At t2416 of a `GRAPPLE_HOLD`, WrestlerB starts stepping
out — 2.28, 2.54, 2.74, 2.89, 2.98, 3.04, 3.07 — past the mat's own edge at
3.0. There is no floor collider out there: `scenes/ring.tscn`'s floor is 6 m
square and the arena floor has none. He fell for the remaining 17 000 ticks and
finished **411 490 m** below the ring.

Everything downstream then read as something else. The match could not end,
because a pinfall needs the attacker within `COVER_RANGE` of a downed man.
Every strike thrown at him was filed as a miss "off to the side" at a median
**0°** off the attacker's facing — facing him, horizontally inside reach,
separated only in a dimension the miss report does not print. That one seed
contributed 383 of the 386 misses in a four-seed run and took the measured
connect rate from 70% to 10%.

The route out is `GrappleRig`. It **suspends** both bodies for the length of a
paired move and drives their transforms from the clip, so neither one collides
with anything — the rope walls are not in that code path at all. Its clamp is
on the pair's **midpoint** (`RING_HALF_EXTENT` 2.0); each wrestler then sits an
authored offset away from it, and the offsets reach past the mat.

So the clamp is per wrestler now, reached from both paths that can move one:
`WrestlerController.keep_inside_the_ring()`, called after `move_and_slide()`
and from `GrappleRig._physics_process()` for the bodies it has suspended.

`RING_KEEP_IN` is 2.6 — `MAT_HALF` 3.0 less the 0.4 capsule, so his far side is
exactly on the edge. It sits deliberately *outside* what the ropes already
enforce (their inner faces are at 2.95, so `move_and_slide()` holds a walking
man at 2.55), which is the point: it never fights the ropes, it only catches a
body that was never asked to collide with them. The vertical clamp is one-sided
— nothing legitimately goes below the mat, and a ceiling would flatten every
throw in the set.

### And the probe could not tell a finish from a stall

Printing "NEVER FINISHED" for the first time turned it on for all eight seeds
at once, which is how the third bug surfaced:

```gdscript
var over := false
referee.match_won.connect(func(_w, _m): over = true)   # assigns to a COPY
```

GDScript lambdas capture locals **by value**. `over` never became true, `if
over: break` never fired, and every match this probe has ever run went the full
20 000-tick budget whatever happened in it. `contact_probe.gd` and
`floating_probe.gd` both use a one-element Array for exactly this reason; this
one did not.

### Eight seeds, after

| seed | thrown | landed | |
| --- | --- | --- | --- |
| 1 | 16 | 12 | 75% |
| 2 | 22 | 16 | 73% |
| 3 | 19 | 13 | 68% |
| 4 | 24 | 15 | 62% |
| 5 | 33 | 24 | 73% |
| 6 | 18 | 12 | 67% |
| 7 | 20 | 12 | 60% |
| 8 | 14 | 11 | 79% |

**69.3% overall, eight seeds out of eight producing data, eight out of eight
reaching a finish.** Seed 4 went 4% → 62% and now throws 24 strikes rather than
404. The remaining misses are ordinary: 5 out of reach, 9 off to the side at a
median 59° off the attacker's facing — real whiffs at a real angle, not an
artefact of a man in low orbit.

`tests/test_ring_containment.gd` holds it: the extent leaves the whole body on
the mat and stays clear of the ropes, a wrestler put outside on any axis comes
back, one below the mat is put on it and stops falling, one lifted above it is
left alone, one already inside is not nudged at all, and the rig contains the
bodies it has suspended. 411 tests pass.

## Round: a body slam, and three things that were making every throw read wrong

The power rung comes back with one move, `power_bodyslam`, keyed in Blender
beat for beat against its partner like the two signatures. The moves cut
earlier were stitched out of borrowed clips and did not read; this one was
iterated on rendered frames until it did. Getting it to read turned up three
defects that were already in every paired move and every knockdown, which is
most of what this round is.

### The throw

36 frames, 1.2 s. Lock-up, the attacker ducks in with an arm through the
legs, scoops, and the victim tips forward over the arm and rolls onto his
back in the cradle. He is held flat across the attacker's chest at 1.12 m,
hangs a beat, and is dropped flat on his back.

The victim is carried **along his own axis** and it is the attacker who turns
90 degrees under him. The man being thrown has to land lying the way
`Down_Supine` lies, or the knockdown that follows spins him a quarter-turn on
the mat; turning the attacker instead puts the victim across his chest, which
is where a body slam carries a man. The height is all bone pose -- no root
leaves the mat -- so the trajectory stays clear of the airborne-landing
invariant in `build_paired_moves.gd`.

A grapple that did not knock a man down used to hand him a standing
`HIT_REACT`, which stood a slammed man straight up out of the clip's last
frame. `MoveDef.leaves_defender_down` puts him in `DOWN` for
`THROWN_DOWN_TICKS` (45) instead. It is **not** a knockdown: it leaves
`_damage_at_last_knockdown` alone, emits nothing, and he is not
cover-eligible, so a mid-match slam neither moves the finish nor hands out a
free cover. The slam and both signatures set it; the clinch knee, which ends
on its feet, does not.

The AI reaches for it once a match: a third reason to lock up, only inside the
band between `POWER_THRESHOLD` and `SIGNATURE_THRESHOLD` (past it the same
tie-up would draw a signature mid-match) and only for the man who won the
opening lock-up, since `can_power()` still asks for a landed grapple. One try,
won or lost (`WrestlerAI._wants_power_tie_up()`).

### 1. The man being thrown stood a quarter-turn away from the thrower

`GrappleRig._transform_track_into_pair_frame()` discarded the defender's
whole root rotation key, to stop the root pitching and rolling. But every
defender key is authored at yaw -90 -- that is what makes the two face each
other -- so through **every** paired move the defender faced the pair frame's
-Z while the attacker faced him down its X. Measured: attacker facing
(-1, 0, 0), defender (0, 0, -1), on the clinch knee and both signatures. Every
authored defender half was playing 90 degrees off its partner. It now keeps
the yaw and drops only pitch and roll (`GrappleRig.defender_root_yaw()`).

### 2. `SUPINE` was face down

Authored as `hips=(-84, 0, 0)` under a comment reading "hips rolled back",
which is the pitch-sign mistake the previous round found in `STANCE`: a
negative hips pitch tips a man **forward**. Measured through the probe, the
downed man's chest pointed at (0.03, -1.00, 0) -- into the canvas. Every
knockdown, cover and pinfall was played on a man lying on his front, lower
legs sticking up behind him.

The fix is the smallest one that makes him supine without moving him: the
same pitch, rolled 180 degrees about his own spine. His head and pelvis stay
where they were, so the cover placement and the getup -- both measured off
where he lies -- are unchanged. `Getup_Rise` gains one key (frame 5, on his
side) so the half-turn back onto his front is a roll and not a quaternion
guessing its way round. The two signatures' landings now settle into it.

### 3. Every lock-up swung the pair 90 degrees and stacked them

The pair frame's -Z pointed from attacker to defender, but every trajectory
stands them at +/-0.40 along its **X**. And the lead-in slid both men to the
frame's origin -- the same point -- before the clip's first key threw each
0.4 m sideways and turned them a quarter-turn in one tick. The frame's -X is
now the line they were standing on, and the lead-in slides each man to his
own first key (`GrappleRig._role_start()`).

### Measured

Twelve AI-vs-AI seeds, `ladder_probe`, against the same seeds on the build
before this round:

| | before | after |
| --- | --- | --- |
| finishes | 12 pinfall | 12 pinfall |
| power move landed | 0 matches | 12 matches |
| grapple moves / match | 4.8 | 5.7 |
| strikes / match | 15.9 | 13.9 |
| knockdowns / match | 2.1 | 2.1 |
| length | 914-3206 ticks | 1983-3755 ticks |

Worth saying plainly: the "1.0 grapple moves per match" earlier in this log
is out of date -- the build before this round already threw 4.8, including
two to four signatures from the winner. That is not this round's to fix, and
it is recorded rather than tuned.

`strike_connect_probe` (its three default seeds): 67.1% landed, against 69.3%
over eight seeds last round. The misses that moved are `unhittable`, which is
a slammed man lying on the mat, as designed.

### Tools

- `tools/probe/paired_shot.tscn` takes `--side`, `--orbit DEG` and `--lit`,
  and holds its camera against `MatchCamera`, which had been cutting away
  from it mid-move. `state_shot` holds its camera the same way.
- `tools/blender/clip_sheet.py` renders any clip's keys on the mannequin in
  Cycles on the CPU, in about four seconds, under flat light. It is how
  `SUPINE` was caught: at match distance and under arena light a man on the
  mat is a few dark pixels either way up.

### Open, and deliberately not chased

The same sign mistake is still in clips this round did not need to touch:
`Pin_Cover` (the coverer leans back where the comment says "chest low"),
`Getup_Rise` past frame 10 (reclines as it rises), and the backbreaker and
neckbreaker defenders' mid-air beats. Each moves when its sign is flipped, so
each is its own job with its own renders. The cover also lands beside the
downed man rather than across him.

424 tests pass. The glb, both paired libraries and `strike_clips.tres` rebuild
byte-identical.

## Round: the cover leans in, and the get-up rises forward

Two clips that play in every match still carried the pitch-sign mistake the
previous rounds found in `STANCE` and `SUPINE` -- a positive lean tips a man
**back**. Both were fixed on `tools/blender/clip_sheet.py` contact sheets
first and then on the real match through `pin_shot`.

### Pin_Cover

Written as "chest low, weight through both arms into his shoulders", keyed at
hips 10-36 and spine 26-53: the coverer knelt beside the man he was pinning
with his torso tipped back away from him, arms stretched forward and down --
a man bracing not to fall over backwards. The leans are negative now, and the
palms are placed off the downed man's measured bones: from where the cover
kneels, the far shoulder is 0.75 m in front, the near one 0.35 m, both 0.15 m
toward the head and 0.22 m off the mat.

**The placement was wrong too.** `COVER_TOWARD_HEAD_M` was +0.90 along the
downed man's +Z, measured off a pose that has since been flipped end for end
and then rolled face-up. `pin_shot`'s bone print on this build:

| bone | local |
| --- | --- |
| Head | (0.00, 0.22, -0.69) |
| spine_03 | (0.00, 0.20, -0.42) |
| upperarm_l / _r | (+/-0.20, 0.14, -0.55) |
| pelvis | (0.00, 0.18, 0.00) |
| foot_l | (0.16, 0.11, +0.50) |

The body runs up **-Z**, so +0.90 knelt him past the man's boots. It is 0.40
toward the head now (level with `spine_03`), 0.55 out, and he faces square
across the body rather than at the pelvis, so his chest reaches over the
downed man's chest. `test_pin_cover_placement` asserts the new sign and the
square-across facing.

### Getup_Rise

The all-fours, one-knee, crouch and rising keys all reclined -- he came up
tipped back off his own knee. Leans negated, heads rebalanced to look ahead;
every key keeps its frame number, because the fast rise
(`GETUP_RISE_FAST_TICKS`) cuts this clip short and moving a beat changes what
a fast getup is. Side-on he now reads: back, side, tucked, over his hands,
over the planted foot, up.

### Measured

Twelve AI seeds: 12 pinfalls, each by the same wrestler as before, match
lengths within a few ticks except where a kickout's re-cover now starts from
the new spot (seed 12, +215 ticks). 424 tests pass; every bake rebuilds
byte-identical.

Still open from last round's list: the backbreaker and neckbreaker defenders'
mid-air beats.

## Round: the two signatures, the right way up

The last clips carrying the pitch-sign mistake (a positive lean tips a man
**back**; see `STANCE`) were both signatures -- the moves every AI match ends
on. Both were rebuilt against side-on and end-on `paired_shot --side --lit`
renders.

### Neckbreaker

The attacker reclined while "driving it to the mat", and the victim's root
trajectory lifted him 0.45 m on a back-drop arc pitched to -85. GrappleRig
keeps only the yaw of a defender's root key, so the pitch was discarded and
the lift was not: rendered, the victim floated straight up, draped over the
attacker's back and came down on his face.

Now nobody leaves the mat. The attacker takes the head and wrenches it down
and across to his right hip, bent over it with his knees giving; the victim
is dragged forward, twisted over (the forward-pitch-then-roll `SUPINE` and
the body slam use) and lands flat on his back with his head beside the
attacker's right boot. The trajectory is roots only -- `y` is 0 throughout.

### Backbreaker

The victim, "arched backward over the knee", was draped face-down over the
attacker's shoulder and went in head-first; its arc was hand-keyed straight
into `paired_moves.tres`, lifting his root 1.55 m with a pitch the rig threw
away.

It is built on the body slam now, deliberately: `Backbreaker_*` take
`Bodyslam_*`'s first 20 frames (the scoop, the roll onto his back across the
chest), then the attacker drops onto his right knee and brings the victim
down with the small of his back across the raised left one -- 0.20 to his
left, 0.28 in front, about 0.52 up -- arched face-up, head and legs hanging
either side. He hangs a beat and is poured off onto the mat into `SUPINE`.
The trajectory is generated from `TRAJECTORIES` like the others, and is
1.2 s where the old one was 1.0. A fix to the lift is now a fix to both
moves.

### Measured

Twelve AI seeds: 12 pinfalls, every one by the same wrestler as last round;
lengths move by a few ticks with the longer backbreaker. 424 tests pass,
including the no-root-under-the-mat and tucked-body clearance gates; every
bake rebuilds byte-identical.

That closes the list of sign-flipped clips this log has been carrying.

## Round: a cooler key, and the mat back on its anchor

### First: every render this session had been on the wrong renderer

A fresh container has no Vulkan driver. Godot says so in one line --
`Your video card drivers seem not to support the required Vulkan version,
switching to OpenGL 3` -- and carries on, so `--rendering-driver vulkan`
silently produces `gl_compatibility` frames, which VISUAL_BAR.md already
records as meaningless for the bar. On the commit whose round logged the mat
at 0.436, the fallback measured **0.341**; with `mesa-vulkan-drivers`
installed (lavapipe) the same commit measures 0.436, 0.287, 0.253, 0.034 --
the logged figures exactly. The evidence gate exists to fail that capture, and
it would have. **Install `mesa-vulkan-drivers` before measuring anything
visual**, and check for `Vulkan ... Forward+ ... llvmpipe` in the log.

Poses and motion do not depend on the renderer, so the animation rounds'
renders stand.

### Where the build actually was

On forward_plus, `fdb48e5`:

| | now | reference |
| --- | --- | --- |
| mat | 0.406 | 0.43-0.49 |
| mat <-> A | 0.265 | 0.24-0.31 |
| mat <-> B | 0.132 | 0.24-0.31 |
| A <-> B | 0.133 | 0.00-0.07 |
| warm/cool (wide_broadcast) | -0.109 | -0.333 |

Not a regression in the rig: the hard-camera round widened the silhouette
shot (the wrestlers went from 29k and 57k pixels to 6k and 17k) and nobody
re-measured. At that framing B faces the key bare-chested and reads twice A.

### What changed

The key and top were warm on purpose ("a warm key against a cool rim
separates a figure") and the frame measured warm for it -- the largest colour
gap against the broadcast still. Swept on wide_broadcast; the shipped pair is
where warm/cool comes inside tolerance before saturation overshoots:

| key / top | warm/cool | saturation |
| --- | --- | --- |
| (1.0, .975, .93) / (.95, .965, 1.0) | -0.109 | 0.273 |
| (.93, .965, 1.0) / (.90, .945, 1.0) | -0.196 | 0.342 |
| **(.88, .945, 1.0) / (.86, .93, 1.0)** | **-0.237** | **0.368** |
| (.86, .93, 1.0) / (.84, .92, 1.0) | -0.261 | 0.392 |

Cooling costs luminance, so `top_energy` was re-solved on the anchor:

| top | mat | mat<->A | mat<->B | A<->B |
| --- | --- | --- | --- | --- |
| 24 (warm) | 0.406 | 0.265 | 0.132 | 0.133 |
| 30 | 0.422 | 0.277 | 0.146 | 0.131 |
| **36** | **0.454** | **0.297** | **0.172** | **0.125** |

wide_broadcast, before -> after: warm/cool -0.109 -> -0.237 (reference
-0.333, now inside tolerance); mean luminance 0.141 -> 0.153 (0.168);
histogram distance 0.085 -> 0.087.

### Not closed, and why

- **B's gap (0.172) and A<->B (0.125)** are still out. That is B's colourway
  at this framing, not the rig -- the last time it was closed, it was closed
  on his gear -- and changing how a wrestler looks is the owner's call.
- **Highlights p95 0.641 against 0.427.** In wide_broadcast p95 *is* the mat,
  seen nearer its lit centre than the silhouette shot sees it. The anchor
  outranks it (lighting.md), so it rose with the anchor.
- **Saturation 0.368 against 0.306**, 0.002 past the critic threshold. The
  next step cooler fixes nothing that is out and puts it further over.
- **Fine and coarse detail** did not move (0.414 / 0.223 against 0.614 /
  0.343). They are geometry and texture, as lighting.md already measured --
  no light changes them.

424 tests pass.

## Measured, not changed: why the winner throws two to four signatures

Twelve AI seeds on the current build: the winner lands 2-4 signatures and the
last move before the pin is a signature in 11 of 12. Seed 2's trace shows the
shape -- a neckbreaker at 64 damage knocks the man down at 102, he kicks out
(the window is still wide at that damage), strikes, then the same neckbreaker
twice in a row, the second one pinned.

Three pacing rules were tried in a scratch checkout and **none shipped**:

| rule | winner's signatures | finish is a signature | note |
| --- | --- | --- | --- |
| as built | 2-4 | 11 / 12 | same move back to back |
| cap 2 landed, 3 strikes apart | <= 2 | 3 / 12 | loser's tie-ups become clinch knees |
| cap 2 attempts each, 3 strikes apart | <= 2 | 2 / 12 | matches longer, two winners change |
| 3 strikes apart, no cap | 0-3 | 4 / 12 | in two seeds the man with both signatures lost |

The signature is the finish *because* it is thrown repeatedly: any rule that
thins it out hands the finish to a strike. Which a match should be -- one
signature and a strike finish, or the repeated signature -- is a design call
for the owner. MATCH_FLOW.md now says so, and describes the power move.

## Round: Roman's Spear and Cody's Cross Rhodes

### Inventory, before

Roman and Cody had **identical** movesets. Every move came from `match.tscn`,
and the roster set only a model, a name and two colours:

| slot | moves |
| --- | --- |
| strikes | jab, cross, kick, heavy kick |
| running | clothesline, double-leg |
| grapple | clinch knee |
| power | body slam |
| signature | backbreaker, neckbreaker (seeded draw) |
| finisher | **empty, for everyone** |

A finisher is one man's, so it lives on the roster now:
`Roster.Entry.finisher` names a MoveDef, and `TitleScreen.configure_match()`
installs it on `WrestlerController.finisher_move`. Kenny has none yet.

### Researched first

- **The Spear** -- load low, explode forward, drive the shoulder into the
  midsection, lift him off his feet and crash him back-first. Reigns often
  throws it short-arm, a few steps from close range, which is the version
  that starts from a lock-up.
  ([Bleacher Report](https://bleacherreport.com/articles/1872566-breaking-down-why-roman-reigns-spear-is-such-an-effective-finishing-move))
- **Cross Rhodes** -- a rolling cutter: the head taken in a reverse headlock
  from behind, Rhodes spins and drops, driving the man face-first into the
  canvas.
  ([accelerator3359](https://www.accelerator3359.com/Wrestling/moves/crhodes.html),
  [TheSportster](https://www.thesportster.com/best-cutters-wrestling-wwe-randy-orton-rko-ddp-cody-rhodes-the-hardy-boyz/))

### Keyed

Both in `wrestling_clips.py`, both halves against each other, both checked on
`paired_shot --side --lit` (with a new `--dist`, because the Spear covers
2.5 m).

- `finisher_spear`, 1.4 s. Roman shoves off, loads 0.9 m back, charges 1.6 m
  in six frames into the midsection; the victim folds over the shoulder, is
  lifted and driven 0.6 m back, and both go down with Roman on top.
- `finisher_cross_rhodes`, 1.6 s. The victim is spun a half-turn by the wrist
  so his back is to Cody, his head hooked from behind; Cody leaps, spins and
  drops seated, and the victim is driven face-first beside him.

Both land the victim where the knockdown takes over -- on his back, head
toward his own +fwd -- because Down_Supine plays from exactly there. The
Spear drives him the other way, so his root yaws a half-turn in the air
while his bones counter-yaw (he keeps falling straight back in the world);
Cross Rhodes lands him face-down and he rolls over, selling it. No root
leaves the mat in either.

### What it did to the match

Twelve AI seeds, Roman vs Cody:

| | before | after |
| --- | --- | --- |
| finisher fired | 0 / 12 | 10 / 12 |
| winner's signatures | 2-4 | 1-2 |
| last move before the pin | signature 11, power 1 | finisher 5, signature 6, power 1 |
| chain order held | 12 / 12 | 12 / 12 |

The open pacing question from two rounds back mostly answers itself: a
kicked-out signature now leads to the finisher instead of to the same
signature again.

425 tests pass (a new one checks each man gets his own finisher in either
slot); every bake rebuilds byte-identical.

### Found on the way, not fixed here

`round_check.sh`'s replay recording plays the default `match.tscn`, seed 1,
AI vs AI, with no budget -- and that match **never ends**, on this build and
on `ca3e506` before any of this session's work (15 minutes at 6000 fps with
no finish). It is why the gate could not complete. Next job.

## Round: the Superman Punch and the Cody Cutter

Two more one-man moves, as signatures: `Roster.Entry.signature`, joining the
shared signature draw (the backbreaker and neckbreaker stay).

Researched first:

- **Superman Punch** (Roman) -- charges up pounding the mat, runs in, brings
  the rear leg forward as if to kick, snaps it back and leaps into a right
  hand. His signature, and the set-up for the Spear.
  ([Wikipedia](https://en.wikipedia.org/wiki/Superman_punch),
  [Sportskeeda](https://www.sportskeeda.com/wwe/top-10-signature-moves-in-wwe-sstl))
- **Cody Cutter** (Cody) -- a springboard cutter: off the ropes, the head
  caught in a three-quarter facelock in the air, driven face-first.
  ([Wikipedia: Cutter](https://en.wikipedia.org/wiki/Cutter_(professional_wrestling)),
  [TheSportster](https://www.thesportster.com/most-devastating-dangerous-effective-moves-cody-rhodes-wrestling-career-wwe-aew/))

A paired clip has no ropes in its frame, so Cody turns and runs for where
they would be and comes back off them. The punch knocks the man flat on his
back away from Roman, so -- as in the Spear -- his root yaws a half-turn as he
falls; the cutter lands him face-first and he rolls over.

**Own signature first.** Added to a one-in-three draw, Roman went twelve AI
matches without throwing the punch once. `WrestlerController.own_signature`
makes a wrestler's first signature of the match his own; later ones come from
the draw. Twelve seeds after: Superman Punch 5, Cody Cutter 11, a finisher in
12/12 (the winning move in 9), chain order held in 12/12.

427 tests pass.

## Round: 25 running moves, from a reference reel

The owner supplied a 76-second WWE 2K25 reel, "25 Running Moves that should be
your Finisher". Each move was cut out of it at 8 fps, studied frame by frame,
and recreated in `wrestling_clips.py` as a two-man paired move -- the victim's
half keyed against the hit, not borrowed from a generic reaction. All 25 are in
`match.tscn`'s `running_attack_move_pool`, so every wrestler has them.

| | |
| --- | --- |
| strikes | Running Knee Lift, Bicycle Knee Strike, Spinning Back Elbow, Single Leg Dropkick, Claymore, Cyclone Kick, Running Gamengiri, Play of the Day, Leg Lariat, Clothesline From Hell |
| stomps / charges | Cave-In, Leaping Mushroom Stomp, Spear |
| cutters / DDTs | Dragon Twist Cutter, Hoedown, Jumping Cravate Driver, Stundog Millionaire, Rolling Thunder Flatliner, Tilt-A-Whirl DDT, Last Shot |
| slams / neckbreakers | Fallaway Moonsault Slam, Float-Over Liger Bomb, Reverse Swing Neckbreaker, Rolling Codebreaker, Tilt-A-Whirl Backstabber |

Shared pieces keep them consistent and short: one run-in, one fall-back-away
(the Spear's half-turn root yaw), one face-first landing and roll-over, one
get-up. The running Spear reuses the finisher's charge; the Backstabber reuses
the Tilt-A-Whirl's orbit. Each was checked side-on (and the orbiting ones
end-on) through `paired_shot`.

### How a running attack becomes a two-man move

`WrestlerController._begin_running_paired()`: a running attack with a recipe
connects straight into GRAPPLE_HOLD -- no tie-up; he has arrived at a run --
and GrappleRig plays it exactly as it plays a throw. `WrestlerFSM` gains
GRAPPLE_HOLD from IDLE, LOCOMOTION and RUN for this. The two original running
attacks, which have no recipe, keep the old single-character path.

### Making them reachable

Every charge in a match used to be the one at the opening bell (measured:
`"RUN": 1` for both men in all twelve seeds), and it never landed. After the
opening the two never stand 2.5 m apart again. So:

- the AI no longer charges **before** the opening lock-up (the wrestlers
  spawn past charge distance, so it used to open every match with a running
  attack instead of the lock-up MATCH_FLOW.md opens with);
- while the other man is **getting up**, it backs off to charge distance and
  runs at him when he is on his feet -- at most once every 12 s
  (`make_room_cooldown_ticks`). Every getup put 4.5 running attacks in a match
  and cut its strikes from 15 to 6.

Twelve seeds: 24 running attacks landed (19 of the 25 moves), 13.2 strikes a
match, 12 pinfalls, the finisher the winning move in 11.

### A real bug the new moves exposed

`test_replay_roundtrip` diverged at tick 18. GrappleRig swaps a copy of the
move baked into the pair's frame into the AnimationLibrary while it plays --
and that library is `paired_moves.tres`, shared by every match in the process.
It was put back only on `grapple_finished`, so a match freed mid-move left the
baked copy behind and the next match played its moves in the first one's
frame. `GrappleRig._exit_tree()` now restores it.

429 tests pass; every bake rebuilds byte-identical.

## Round: a visual QA of every move

Every paired move and every clip was measured, fixed where it failed, and
looked at. Two probes do the measuring:

- `game/tools/probe/move_qa.tscn` (new) plays each of the 33 paired moves
  through the real controller path -- tie-up, GrappleRig, resolution, and
  40 ticks of the handoff into the knockdown -- and reports, per move, the
  lowest bone (limb through the mat), the closest approach of the two men's
  cores, the biggest one-tick jump of any bone, and whether the victim ends
  face-up. `--roster` runs it on Roman vs Cody, `--pops` lists every snap.
- a per-clip pass in Blender over all 89 clips, with two speed bars: 0.35
  m/frame for the torso and head, 0.6 for hands and feet (about the fastest
  a real strike moves at 30 fps).

In game, against the last commit (mannequin, the worst value in each of the
32 moves that throw or knock a man down; the clinch knee throws no one and was
already clean):

|                              | before        | after          |
| ---------------------------- | ------------- | -------------- |
| deepest limb through the mat | 0.29-0.41 m   | 0.04-0.18 m    |
| biggest one-tick snap        | 0.77-1.71 m   | 0.20-0.77 m    |

Every victim ends face-up in both. The Swinging Neckbreaker's was only
partly turned (+0.7) and is now flat (+1.0).

### What was wrong, and the fix

- **Knocked-down victims stood back up.** The knockdown handoff blended
  through MOVE_EXEC's standing clip. `_build_animation_tree` now connects every
  clip state to every other, so DOWN is reached directly.
- **Limbs whipped between keys.** Neighbouring quaternion keys had opposite
  signs, and the Bezier handles were stale after the flip. `author()` keeps
  each bone's signs continuous and refreshes the F-curves.
- **Feet and hands.** A planted foot keeps its rest orientation, yawed with
  the knee (`rig_pose.py`), instead of pointing its toes into the canvas; a
  hand on the mat lies flat.
- **Back-falls landed head-toward the attacker, then spun.** 13 moves set the
  new `MoveDef.defender_lands_head_away`: the victim falls straight back, and
  the controller turns him round on the mat in the same tick he goes down.
  `_back_fall()` gives every such fall the same beats: hit, falling, impact,
  settle.
- **Face-first falls** stagger, pitch over with the feet leaving the mat, land,
  and roll onto the back with the arms tucked (`_face_first_then_roll()`).
- **Get-ups** go through beats instead of cutting from the mat to a knee:
  lying → sit up → feet drawn in → crouch → stand; sitting → feet drawn in →
  crouch → stand; off his side → push up. The bones interpolate, not the
  targets, so without the middle beat every foot swung through the mat on the
  way under him (0.15-0.43 m deep). The same beat went into `Getup_Rise`
  without moving its existing beats (the fast get-up cuts that clip short).
- **Airborne bodies** -- flips, whirls, rolls -- carry their limbs in the
  body's own frame (`_body()`), so a tuck stays a tuck upside down. `_air()`'s
  `tuck` flag had silently stopped doing anything; it works again.
- **Speed, one move at a time.**
  - Jumping kicks chamber the knee on the take-off step, and the kick lands on
    the victim's hit frame.
  - The Fallaway's throw is spread over nine frames, not six (the victim's
    hand was moving 1.5 m a frame).
  - The Superman Punch is cocked three frames before the jaw.
  - The Codebreaker and Tilt-A-Whirl rotate at an even rate and reach for the
    mat before landing.
  - The sit-outs drop through a half-way seat.
  - Impact poses use the settled pose's elbows, which stopped arms rolling
    through the mat.

### What is left, stated plainly

- Fingers and toes still touch 0.9 m/frame on the fastest beats: kick
  take-offs, the Superman Punch's fist, the flips. The worst is 0.93.
- The underneath elbow and thumb in a face-first roll dip up to 0.13 m.
- Torso speed peaks at 0.62 on the Rolling Thunder's dive into its roll.
- `move_qa`'s MERGE flag fires on every move that holds a man chest to chest
  or in a facelock; that is contact, not interpenetration.
- The Liger Bomb and both Tilt-A-Whirls end past the probe's window (their
  victims are still in the move).
- Every move still shows a one-tick jump of the unskinned root bone when
  GrappleRig hands root motion back. That predates this round, is invisible,
  and `move_qa` no longer counts it.

### Checks

- 429 tests pass.
- Every bake rebuilds byte-identical.
- `test_clip_authoring_gate` is re-pinned.
- Ladder, 12 seeds: 12 pinfalls with the same winners. The signature and
  finisher fire in all 12, and the finisher is the winning move in 11.
- All 33 moves were rendered side-on through `paired_shot` and checked frame
  by frame.

## Round: the comeback -- matches that tell a story

A televised match is a story in a known order: shine, heat (one man in
control, the other beaten down), comeback (the beaten man fires up), finishing
stretch. Before this the man who got ahead stayed ahead. Over twelve AI seeds
the damage lead changed hands 0.2 times a match, and the loser never had a
run of his own.

**The comeback**, once per wrestler per match (`CombatSystem`'s comeback
section, `MatchReferee._update_comebacks()`; the design is in
`gauntlet/anchor/MATCH_FLOW.md`, "The comeback"):

- **Earned** by the man who is behind by 40+ damage, when the other man has
  just landed twice on him unanswered. Kicking out of a pin while that far
  behind earns one too.
- **Six seconds fired up**, counted only while he is on his feet:
  - he no-sells strikes (takes the damage, skips the flinch);
  - his strikes stagger the other man into STUNNED (a state that had a clip
    and had never been entered);
  - his strikes and throws do 1.5× damage;
  - his momentum jumps to signature level;
  - the AI throws faster;
  - he wins any lock-up against a man who is not fired up himself, so the run
    can end in his big move.
- **Ends** when the clock runs out or a knockdown cuts it off.
- **"FIRED UP"** shows on his HUD plate while it runs.

### Measured (twenty AI seeds, `ladder_probe`)

|                                            | before | after |
| ------------------------------------------ | ------ | ----- |
| damage lead changes per match              | 0.2    | 1.3   |
| the first man to fire up goes on to win    | --     | 9/20  |
| matches ending on a signature or finisher  | 12/12  | 19/20 |

- The typical match now runs heat → comeback → near-fall. Often the other man
  then fires up himself, and then comes the finish.
- Two things were tried and measured as not working, and are recorded in the
  code:
  - Counting unanswered strikes never fired: nobody takes more than two or
    three in a row here.
  - A doubled tie-up press lost to the AI's 3:1 mash-rate spread, so the
    leader threw his signature into the middle of the comeback.
- Strikes per match fell from about 13 to about 8. A comeback ends in big
  moves rather than more trading.

`ladder_probe` now reports:
- comebacks, and how each was earned;
- whether the man who came back won;
- lead changes.

With `--trace` it also shows who won each lock-up.

### Checks

- 446 tests pass, 17 of them new (`test_comeback.gd`).
- The replay hash changes, because the match plays differently. Updating the
  baseline is the owner's call.
- Not yet looked at on a rendered frame: the "FIRED UP" tag.

## Round: AEW arena lighting -- beams over the bowl, a blue crowd wash

Compared on forward_plus against the four AEW stills in
`gauntlet/refs/lighting/` with `measure_look.py`. Public sources publish no
AEW lighting plot, so the stills stayed the reference. Two gaps, both fixed off
the ring:

- **No beams.** Sixteen 6-degree moving heads on the roof grid now throw blue,
  violet and magenta shafts through the existing haze (`_build_beams()`). The
  colours are the stills' measured hues. They needed a gentler falloff than
  `_spot()`'s 1.6. At 1.6 they showed nothing even at 200 energy, which is also
  why the house wash has always measured as zero.
- **Grey crowd.** The crowd's emission was lit white. `CROWD_WASH` tints it
  blue at unchanged luminance.

`crowd_bank` saturation 0.408 -> **0.493** (references 0.487-0.665), the first
frame inside that band. Mat 0.453 -> 0.450, still inside its anchor.
450 tests pass (446 + four in `test_arena_beams.gd`). The full before/after table
and what is still open is in `gauntlet/refs/lighting.md`.

## Round: the ribbon boards carry the AEW / Dynamite artwork

The two LED ribbon boards round the suite fascia were flat amber. They now
show the owner-supplied board graphic (`materials/ribbon_board.png`, credited
in `assets/environment/CREDITS.md`), repeating every 4.25m -- the tile's own
aspect at the board's 0.55m height -- round the straights and both curved
ends. `arena_bowl.py` writes the UVs (`Part.ribbon`), and two builds of the
bowl are byte-identical.

Three renders came out a colourless white before one came out right, each for
a different reason, and all three are pinned by `test_arena_bowl.gd`:

1. **Bloom.** Holding the amber's mean luminance put the white lettering at
   ~3.2 against a 1.25 glow threshold; on a board a few pixels tall the bloom
   covered the whole thing. The level now pins the picture's peak at 1.1.
2. **Gloss.** Seen nearly edge-on, a 0.25-roughness face reflected the haze
   over its own picture. The face is matte with no specular now, as an LED
   board is.
3. **ADD.** StandardMaterial3D adds its emission colour to the emission
   texture, and the colour was white. It is black now, so the board shows only
   the picture. This was the one actually hiding the artwork: fixing 1 and 2
   left the pixels unchanged to the digit, which is how it was found.

Mat 0.450 before and after. 452 tests pass.

## Round: the overhead lighting rig, and taller ribbon boards

**The rig.** New `tools/blender/overhead_rig.py` (target `rig` in
`build_venue.sh`) builds `overhead_rig.glb` and `moving_head.glb`. The steel is
placed from the fixture positions, now named constants in
`arena_lighting.gd`, so nothing hangs in mid-air -- which the old grid had
wrong for the ring keys, and nothing at all held the beams. Ring grid, beam
ring, house ring, stage truss, accent boom, uplight stands, roof joists, four
line arrays, cyan LED edge strips. `ArenaLighting._hang_fixtures()` puts an
articulated moving head at every one of the 66 lights; bodies cast no shadow,
because a key's light sits inside its own can. Twelve roof-wash fixtures stand
on the beam ring and light the joists magenta and violet, as in every
reference still. The grid left `entrance_set.py`, which rebuilds without it.

**Ribbons 0.55m -> 0.90m.** Against the owner's crowd photograph the ribbon
is about two row rises tall -- a row of seated fans -- and 3-4ft is the usual
height of an arena ribbon board. The suite glass between the two ribbons goes
from 1.82m to 1.12m. The artwork repeats every 6.95m now.

Mat 0.450, unchanged. 458 tests pass (six new in `test_overhead_rig.gd`).
Numbers in `gauntlet/refs/lighting.md`.

## Round: the ready stance

Off the owner's match video: at the bell both men stood near straight-legged
with their fists curled together at chest height -- two men holding a beach
ball. `Idle_Ready` now loops on a new `READY` pose in `wrestling_clips.py`:
pelvis 0.78 (was 0.86 of a 0.917 rest), chest forward over the lead foot,
open hands (curl 0.3) out at belly-to-chest height with the elbows down.
`Walk_Stalk` carries the same reach and open hands, so walking in for the
lock-up no longer snaps back to the old guard. `STANCE` itself is unchanged
-- 29 clips start and end on it. Rendered on Roman and Cody, front and side,
through `clip_shot.tscn`. The glb rebuilds byte-identical; the clip gate is
re-pinned after reading `blender-animation`. Mat 0.450, unchanged.

## Round: the title screen on the owner's key art

The title and select screens now draw the supplied key art
(`assets/ui/title_key_art.png`, credited in `assets/ui/CREDITS.md`) cover-fit
behind every phase. The art carries the wordmark, so the drawn logo, beams
and ring silhouette are only the fallback if it fails to load. Everything
interactive is laid out in `SAFE_ART`, the dark centre band measured off the
art -- under the wordmark, inside both wrestlers' reach, above the floor's
hot reflections -- so nothing lands on a face or the logo. The menu, cards,
VS band and controls card are restyled in the art's own colours: gold for
the cursor and rules, violet for player 1, teal for the CPU. A dark footer
keeps the hint line readable over the smoke. Rendered at 1600x900 through
`title_shots.tscn`; the 16:9 viewport letterboxes other shapes.

## Round: the cover is a lateral press

The owner asked for the cover a match actually uses: the attacker lying face
down across the man, not kneeling beside him. `Pin_Cover` is re-authored:
onto the knees beside him, then down across his chest -- torso slightly
uphill (hips -78) because the pelvis is on the mat while the chest is on top
of him, legs sprawled back with the toes dug in, both arms over to the mat on
the far side, head up and turned to the hard camera.

Placement had to follow the pose. `COVER_LATERAL_M` is to the ROOT, and the
prone chest sits ~0.2 m in front of it, so 0.55 -> 0.20 puts the chest over
the sternum. That is closer than two 0.4 m capsules allow, and the slide was
being parked 0.8 m short -- so `_place_cover()` now adds a collision
exception between the pair, and `_release_cover_contact()` drops it only
once the pin is over AND they are 0.82 m apart; released while overlapping,
the physics step would throw one of them across the ring. `pin_shot.tscn`
measures separation 0.453 m against the 0.447 intended. 460 tests pass.

## Round: a downed man's legs stop passing through the standing one

Off the owner's match video (40 s, 60 s): the man on his back, knees up, had
his shins inside the other man's thigh and chest. A downed man is still an
upright capsule at his pelvis, so his legs and head collide with nothing, and
the AI walked straight at his pelvis from wherever it stood -- usually the
feet end.

New `tools/probe/limb_clearance.tscn` measures it on rendered bones: each limb
a capsule round its bone segment, the downed man's legs against the other's
torso, head and legs, every tick one of them is down.

| | worst overlap | ticks > 0.04 m (5 seeds) |
| --- | --- | --- |
| before | 0.119 m | 259 |
| footprint guard + chest-side approach | 0.158 m | 112 |
| + choosing a side a man can stand on | **0.105 m** | **7** |

- A downed man has a footprint -- head to feet along his own axis -- and a
  standing wrestler's velocity is steered to stay 0.55 m off it
  (`_keep_off_downed_body`, through velocity, never the transform, for the
  falls-through-the-mat reason `_tick_cover_slide` documents).
- The AI walks to the side of his CHEST on its own side
  (`cover_approach_spot`), and the referee only starts a cover from beside
  the torso (`is_beside_torso`).
- The middle row was seed 4: a man down with his head over the ropes, both
  chest-side spots clamped into one corner 0.51 m off his legs, and the
  standing man walked at it for 97 ticks. Both sides are now clamped to where
  a man can stand (2.45) and the first one clear of the body wins.

The 7 left are strikes landing near the legs, a few ticks each. Gameplay
paths changed, so the replay end-state baseline is refreshed with the
entrance round. 466 tests pass (six new in `test_downed_body_clearance.gd`).

## Round: ring entrances, with the owner's lower third

A match launched from the menu now opens with both men walking to the ring:
an establishing wide of the hall, then each wrestler out of his portal (the
opponent first, from the amber side; the player's man from the magenta),
an arms-up pose at the stage lip with his portal's accents up, a tracking
shot down the ramp under a follow spot, a broadcast cut to ringside, round
to the ring steps, up them, through the ropes and onto his mark. Then the
faceoff on the hard camera, and the bell. Enter / Space / pad A skips.

- `core/match/entrance_director.gd` runs it. It is presentation only: both
  wrestlers, their AI, the referee and the grapple rig are frozen through it,
  and match_setup does not start the replay until `bell`, so tick 0 is the
  bell either way. Every placement is a function of the tick count.
- It is OFF by default (`match_setup.entrances`) and only the title screen's
  launch turns it on -- `configure_match()` is shared with the headless
  probes, which need a live match on tick 1. Captures never get it.
- There is no collision off the mat, so the men are placed kinematically on
  each surface's height from ArenaBuilder's constants (deck, the ramp's
  wedge, the floor).
- Three new clips in `wrestling_clips.py`: `Entrance_Walk` (a generated gait
  at 1.6 m/s, upright, arms low), and `Climb_Steps` / `Rope_Step_Through`,
  keyed in WORLD space and converted to root-relative per frame so a foot on
  a tread stays on it while the director moves the root along the same line.
  Every key keeps both feet inside the leg's reach. The stage pose is
  `Win_Celebrate`. Clips play through `play_presentation_clip()`, which
  borrows the IDLE/LOCOMOTION tree nodes so every change is a cross-fade.
- The lower third is the owner's plate (checkerboard keyed out -- it was
  painted in) set in Teko Bold, laid out off his reference: subtitle in gold
  on the upper plate, name slanted with the plate, silver, top-lit. The
  subtitle is the wrestler's title if he holds one, otherwise his nickname
  (`Roster.Entry.entrance_subtitle()`); Roman is AEW CHAMPION, per the
  reference.
- The first render put the ringside camera outside the barricade, and the
  whole climb played behind barricade panels and chairs; it now stands inside
  it at the ring's -X side. The first render also walked him down the ramp in
  silhouette -- nothing in the rig lights the ramp -- hence the follow spot.

Rendered end to end with new `tools/probe/entrance_shots.tscn`.
`test_entrance_director.gd` steps a whole entrance tick by tick: no jump over
0.1 m outside the cut, bell rung, both men on their marks; plus default-off,
the freeze, skip, and the subtitle rule. 472 tests pass.

## Round: Teko across the front end

The title, select, controls and VS screens now set in Teko Bold, the face of
the entrance lower third and of the owner's AEW references, so the menus and
the broadcast graphics are one family. `TitleArt.teko(weight)` is the one
place the font is built (a cached FontVariation over the variable
Teko-Variable.ttf, weight 700 -- Teko's heaviest; there is no ExtraBold).
Teko is condensed, so at the old sizes and tracking it read small and
spaced out: type is ~1.35x larger and the letter-spacing is Teko's own,
tight. Rendered through `title_shots.tscn` at 1600x900.

## Round: Roman's entrance

Roman has his own routine (`EntranceDirector._add_roman_entrance`, off the
beat sheet in `gauntlet/refs/entrances.md`): a 1.0 m/s walk with the AEW
title draped and the ula fala on (`tools/blender/roman_props.py`,
`EntranceProps`), gold portal accents, a stop on the stage lip with a push-in
and the lower third, the title overhead, then the finger with stage gerbs
and mortar bursts (`EntrancePyro`, each cue with a flash light into the
haze). In the ring: the finger again with post sparks, the title and the ula
fala off, and his mark. His own titantron and music replace the Dynamite loop
on the wall for exactly his entrance (`StageVideo.play_entrance`); the clip
is owner-supplied and its caveats are in `assets/environment/CREDITS.md`.

The thumb that stuck out when he pointed was a retarget fault, not a clip
one: RomanModel mapped the mannequin's first finger knuckle to Roman's
`J_*F0` bones, which are metacarpals inside his palm, so every curl in every
clip bent his palm and his curled fingers splayed into a claw. Mapped
knuckle to knuckle now, and pinned by `test_fingers_map_knuckle_to_knuckle`.
`clip_shot.tscn --hand r` renders the close-up that found it. 475 tests pass.

## Round: Cody's entrance, the corner steps, the textured title, Cody's look

**Roman, second pass.** He waits for the drop in his music (45.2 s): the
titantron and arena shots carry the build, then he appears, walks at half
pace with a look-around under a dimmed house, and gets face close-ups. The
title now rides round his waist (`roman_props.py build_belt` waist/held
variants) so it never fights the ula fala, and he raises it overhead in the
ring. The title is textured from the owner's atlas
(`tools/assets/build_title_textures.py`, ORM materials in `EntranceProps`);
the atlas swatches are material references only, not geometry.

**Ring steps on the corner diagonals.** The steel steps now sit at 45°,
pointing at the posts, in the hard camera's top-left and bottom-right
corners, as they do at real shows (`ring.py build_steps`,
`RingBuilder.STEP_CORNERS`). Every route in goes over them through
`EntranceDirector._add_route_in`, and `Apron_Step` /
`Rope_Step_Through_Apron` were re-keyed for the diagonal approach.

**Cody's entrance** (beat sheet in `gauntlet/refs/entrances.md`, timed to his
music with `_secs()`): blackout, his silhouette in the portal on each
"WHOA", the hit with stage pyro and the lower third, a steadicam walk in the
coat, the turnbuckle poses, then the ring. His video and music play on the
stage screen for exactly his entrance (`StageVideo.ENTRANCES`).

**Cody's look.** His coat is a skinned mesh driven from his own skeleton by
bone name (`tools/blender/cody_coat.py`, `EntranceCoat`) and comes off in the
ring (`Coat_Off`). His hair is geometry now: eleven shells grown off the
scalp faces of his head mesh (`tools/blender/cody_hair.py`), riding a
`BoneAttachment3D` on his head bone. Measured against the three reference
photos, the hair's median colour is (192,165,134); the refs read
(130,105,86) in the press photo, (210,186,150) in the ring and (220,185,160)
at the entrance. The sides are tight and the top rounds over and lies back;
the hairline fades out onto the skin instead of ending in a dotted border.
Still short of the photos: the top reads as fine streaks rather than chunky
clumps, and the height matches the press photo more than the spikier
in-ring look.

### Checks
478 tests pass. Probes: `clip_shot.tscn --face`, `props_shot.tscn --cody`,
`belt_shot.tscn`, `steps_shot.tscn`, `entrance_shots.tscn`.

## Round: Cody's coat as cloth, Roman's title off his stomach

From the owner's entrance video: the coat "didn't look good" (read as painted
on, and the tails were wrong), and part of the title sat inside Roman's
stomach.

**The title.** It followed his hips bone's position but only his yaw, so
when his pelvis tipped and his torso leaned into the walk and the climb, his
stomach came out through the plates -- measured at up to 17 cm by the new
`tools/probe/wear_clearance.tscn`, which skins his meshes on the CPU and
tests every torso vertex in the belt's height band against the belt line.
The rest-pose waist it was built on was too small as well: his belly stands
0.21 m in front of the hips bone at the height of the centre plate's top,
not 0.16. Now `EntranceProps` turns the worn title with the pelvis's own
rotation, and `roman_props.py` builds the belt line as two half-ellipses
(deeper in front) refit to the probe's dump of every fifth entrance frame.
Worst frame now: 2 mm past the line, short of the strap's inner face.
Thighs are excluded -- a knee lifted to climb the steps comes up in front of
the plates' bottom edge, as it would under a real belt.

**The coat** (`tools/blender/cody_coat.py`, rebuilt):
- The jacket was his skin pushed out 16 mm. It is now smoothed first (it
  bridges the pec, ab and spine hollows), stood off 22 mm and pushed clear
  of him everywhere, with 5 mm of thickness (Solidify) and a dark red lining.
- The skirt was centred 12 cm in front of his hips -- the body mesh's hips
  sit at y 0.14 in its bind space, the skirt assumed 0.02 -- which is why it
  stood off his legs like a lampshade from the side. It is now measured off
  him: it starts on the jacket's own outline, rounds over his seat and falls
  nearly straight in folds to mid-shin, vented at both sides from mid-thigh.
  Its weights moved from up to 75% thigh to mostly pelvis (front panels
  0.45 to their own thigh, the back tail 0.15), so it hangs and swings.
- The open front's saw-toothed edge is straightened and turned back into
  lapels; the cuffs are cut square to the forearm; skin weighted to the
  thighs round his hips is now jacket too (it was a band of holes where his
  tights showed through).
- Fabric: a twill-and-folds normal map, mottled roughness in the ORM, and a
  little rim for the sheen cloth has at a grazing angle.

Checked on pixels with the new `tools/probe/coat_shot.tscn`, which plays the
real entrance and cuts to its own camera on the coat (front, three-quarter,
side, back; `--bone lowerarm_r` for a close-up) and on the worn title. A
nearest-surface clearance test for the coat was tried and dropped: it fires
on every edge the body passes (the open front, the cuffs, the vents).

### Checks
478 tests pass. `cody_coat.py` and `build_venue.sh roman` each rebuild
byte-identical. `wear_clearance.tscn`: title worst 0.002 m over 297 samples.

## Round: the entrances, matched to the broadcast

The owner asked for Roman's and Cody's entrances to match the real ones:
poses, gait, style, camera, timing to the music, the way in to the ring.
Discovery first: seven WWE.com entrance clips (their own MP4s, not
committed) stepped at 0.5 s with scene-cut detection, and Roman's supplied
theme measured. Everything seen is in `gauntlet/refs/entrances.md`,
"Measured off broadcast footage", tagged [V] with clip and timestamp; the
earlier [K]/[P] beats the footage contradicted are marked superseded.

**Roman is the OTC** (owner's choice; his own wall video is that era): blue,
no title. The track goes near-silent at 42.5 s and slams at **45.0 s**; the
broadcast puts the finger and the pyro on the slam, so he now walks out of
his portal at ~25.7 s, looks the building over on the lip (push-in, then a
close-up), and the finger's arm arrives on 45.0 s with stage gerbs and the
room red for 1.5 s, held to 58 s under a low wide from the ramp. The whole
ramp at 0.5 m/s on the low ultra-wide steadicam, cut to high wides and once
over his shoulder; head bowed at the foot of the steps; the finger to the
hard camera, hands on hips, the ula fala off.

**Cody**: the WHOAs play over the crowd and the dark building, not him; he
walks out of smoke in his portal on the third, backlit; the WHOA pose and
the pyro on the hit, both fists driven DOWN on the punch (it was an air
punch up), the low steadicam, **the kneel** at the top of the ramp, the low
WHOA mid-aisle, and in over the ropes with the camera low behind him.

New clips (`wrestling_clips.py`, through the `blender-animation` gate and
`clip_shot.tscn`): `Finger_Hold`, `Head_Bow`, `Hands_Hips`, `Fists_Down`,
`Kneel`, `Whoa_Low`; `Walk_Slow_Look` now carries the arms off his sides,
palms back, chin down; `Walk_Crowd` swings the head wider. New shots:
`steadicam_low`, `arena_high`, `over_shoulder`, `ramp_low_wide`,
`ramp_long`, `ring_behind_low`, `crowd_wide`, `bow_close`.

Still not matched, and why: the set's portal rings are the arena's own
pink/orange for everyone -- only his light goes blue; the middle-rope
corner pose stays (sourced, but in none of the clips measured); Cody's kneel
is partly hidden by the coat's skirt, as in C-MITB.

### Checks
479 tests pass (the clip-authoring digest re-pinned after review). The
clip and strike bakes rebuild byte-identical. `entrance_shots.tscn`
rendered every beat; timing asserted by `test_romans_finger_lands_on_the_slam`
and `test_codys_beats_land_on_the_music`.

## Round: Cody's own moveset

The owner asked for Cody's real moveset, animated and in his matches.
Researched in `gauntlet/refs/cody_moveset.md` (All Elite Moves, the 2K
sets): the WWE-era core he hits in nearly every match. Scope chosen by the
owner: the core, the Figure-Four, and the dives -- this round is the core.

New paired moves (`wrestling_clips.py`, recipes and root paths in
`paired_recipes.gd`): **powerslam**, **Disaster Kick** (standing),
**delayed vertical suplex** (held upside down, then over), **Alabama
Slam**. New strikes: **Bionic Elbow**, **dropdown uppercut** (contact
offsets measured). Cross Rhodes and the Cody Cutter were already his.

`Roster.Entry.moveset` gives a wrestler his own move per tier;
`TitleScreen.configure_match` puts the first as the tier's primary and the
rest in its pool, in place of the shared moves. Only Cody has one; Roman
still fights with the shared set.

Next: the Figure-Four as a paired submission hold (submissions are one
generic pose today), then the dives, which need out-of-ring and apron
positioning the match does not have yet.

### Checks
480 tests pass (new `test_cody_fights_with_his_own_moveset`; clip digest
re-pinned after `paired_shot` review). `move_qa --roster` on the four new
paired moves: mat, merge and pop within the house figures of the body slam
and Cody Cutter. `tools/probe/moveset_tally.tscn` over 16 seeded
Roman-vs-Cody matches: every new move thrown.

## Round: the Figure-Four

Cody's Figure-Four leglock, authored (`Figure_Four_Attacker`/`_Defender`,
6 s: grab the ankles, cross the left shin over the right knee, sit back,
three bridges while the man sits up and slaps the mat) and in his matches.
Submissions existed but nothing in a match started one; now a wrestler's
own hold (`Roster` "submission" tier -> `WrestlerController.submission_move`)
is taken once a match on the first man he has down, unless a finisher put
him there. Placement is measured off the downed man's bones: assumed from
his node's heading it put Cody over the man's head, then facing away,
before `hold_shot.tscn` showed it right.

### Checks
483 tests pass (new `test_own_hold.gd`; clip digest re-pinned after
review in `hold_shot.tscn`). Moveset tally, 8 seeds: the hold in 5
matches, every match still won by pinfall.

## Round: Cody on his music, and the lower third

The owner: Cody came out too soon, and his WHOA poses weren't on the WHOAs.
Measured: his track's sung chant starts at 22.5 s; seven broadcast clips
aligned to it by audio cross-correlation all start on the music, and all
keep him off camera until the smoke at ~22.3 s. The game had him out on an
intro swell at 6.3 s. Re-cut on the vocal onsets (`CODY_*` in
`entrance_director.gd`; `gauntlet/refs/entrances.md` "Cody, cut to his
music"): out of the smoke on the first sung WHOA, arms wide on 24.0, pyro
26.0, fists 29.0, the knee down on 36.5, the low WHOA on the held WHOAAA at
43.5. `Whoa_Arms` (5.0 s) and `Whoa_Low` (3.3 s) re-authored with living
holds -- breath, head back, a chest lift to the pyro, a push wider on the
second held WHOA -- so the poses carry their phrases.

The lower third builds on in layers instead of one fade: a light streak
wipes the plate on behind a slanted edge, the subtitle tracks in from wide,
the name's letters rise in one after another with overshoot, a shine runs
across the silver; out, the letters slip left and the plate wipes off.
`tools/probe/lower_third_shot.tscn` renders it frame by frame.

### Checks
484 tests pass; `test_codys_beats_land_on_the_music` pins every accent
within two ticks of its measured note. Clips reviewed in `clip_shot.tscn`
before re-pinning the authoring gate.

## Round: live ropes

The owner asked for rope physics that hold up when a man runs into the
ropes, stands on them, or goes through them. Research is in
`gauntlet/refs/ropes.md`.

**Research.**
- Construction specs: steel cable in a hose sleeve, tensioned at the
  turnbuckles.
- WWE 619 and springboard footage: a body bends a rope into a V that is
  stiffer near the posts, and a rope rings for a few slow swings rather
  than buzzing.
- Derived numbers: a rebound deflects the rope 0.3–0.5 m, with contact
  lasting about 0.25 s. The fundamental is about 7 Hz and the damping
  ratio 0.08.

**Before this round.** Bodies never reached the ropes. The rope colliders
stopped a man 0.35 m short of the rendered ropes, and the ropes were
static tubes.

**What changed.**
- `core/ring/ring_ropes.gd` replaces the baked rope mesh with twelve live
  strings.
  - Each is the discrete wave equation, pinned at the turnbuckles. The
    rest shape is `ring.py`'s parabola, so a ring at rest is unchanged.
  - Every wrestler is sampled into spheres along his bones each frame, and
    rope nodes are pushed out of them. A back makes a V, a boot presses a
    rope down, and a body going through parts two ropes.
  - The ropes are cosmetic and one-way: nothing pushes back on a body. The
    ropes sleep when nothing is touching them.
- **Cody's rebound before the tope** is now real. The new `Rope_Rebound`
  clip turns him side-on with an arm over the top rope, carries him 0.3 m
  into the ropes, and throws him back running. `DiveSpot` turns the root
  round on a cut (`play_presentation_clip(..., cut)`) so he doesn't spin.
- **The springboard** now puts the boot on the middle rope and the hands on
  the top one. Before, the boot was 0.14 m short of the middle rope.
- **The Irish whip** no longer bounces on the tick it reaches the collider.
  He carries on into the ropes on a half-sine (`rope_load_offset`) and is
  thrown back out. This touches gameplay only for a player's whip, because
  the AI never whips.

Measured through `tools/probe/rope_shot.tscn`:

| Beat | Peak rope deflection |
| --- | --- |
| Rebound | 0.53 m |
| Roll out | 0.35 m |
| Tope | 0.46 m |
| Roll in | 0.46 m |
| Springboard | 0.17 m |

## Round: AAA pass, items 1–4

From `gauntlet/refs/aaa_gap.md`.

**What changed.**
1. **Anti-aliasing.** MSAA 4x and TAA are on in `project.godot`. Cody's hair
   shells use alpha to coverage, as Roman's cards already did.
2. **Skin subsurface scattering.** New `core/materials/skin_look.gd` applies
   it to Roman's and Cody's skin materials, with a little transmittance for
   backlit ears and fingers. It is not applied to Kenny, whose one scan
   material covers his gear too.
3. **A ReflectionProbe over the ring** (`RingReflections` in `match.tscn`).
   Posts, turnbuckle hardware, steps and title plates now reflect the hall.
4. **SSIL.** The canvas bounces light onto the wrestlers.

**Measurement changes.**
- `CaptureHarness.ART_SETTLE_FRAMES` went from 3 to 24, so art shots are
  measured converged.
- The silhouette mask frame turns TAA and MSAA off, so its flat keys stay
  exact.

**Results.**
- The mat holds its exposure anchor (0.453).
- The before and after table is in `aaa_gap.md`.
- 490 tests pass.

## Round: AAA pass, items 5–6

**Sweat.** `core/materials/sweat.gd` builds a wet film over each man's skin
across the match.
- `SkinLook.set_wetness` makes it a clearcoat layer.
- Wetness comes from match time and damage taken.
- It is presentation only.

**Pores.** A tiling pore-and-crease normal map, generated by
`tools/assets/build_skin_detail.py`, is layered onto Roman's and Cody's skin
through a UV2 added at load. It breaks the highlight into points, which shows
most once he is wet.

**Checks.** Rendered dry and soaked through `tools/probe/skin_shot.tscn`.
Tests are in `tests/test_skin_look.gd`.

## Round: AAA pass, items 7–9

**Hair shine.** `core/materials/hair_look.gd` gives the hair an anisotropic
highlight that runs across the strands.
- Roman's hair gets a root-to-tip shade, written as vertex colour.
- Cody's roots are deepened.
- Roman's single glossy sheen now breaks into streaks along the strands.

**Soft shadows.**
- The four ring keys get a 0.35 m `light_size`, which turns on
  contact-hardening PCSS shadows.
- On the keys alone this was invisible: the shadowless top fill washed every
  key shadow out.
- So the top fill casts soft shadows too, which gives the contact pool under
  each wrestler.
- The mat measures 0.446, still inside 0.43–0.49.

**Pyro light.**
- Gerbs and the waterfall now light what is near them for as long as they
  burn: held, flickering, and cooling to orange.
- Previously a gerb's light decayed like a pop.
- The waterfall had no light at all; it now gets one light per three falls.

**Checks.** `tools/probe/hair_shot.tscn` and `tools/probe/shadow_shot.tscn`
render before and after. Tests are in `tests/test_hair_shadow_pyro.gd`.
Details are in `gauntlet/refs/aaa_gap.md`.

## Round: AAA pass, items 10–12

**Broadcast finish.**
- Depth of field on the entrance and face-off close-ups.
- A light lens vignette, which leaves the mat at 0.444, still in band.
- Grain on replay playback.
- AgX was tried against Filmic. It clips nothing, but the mat drops to
  0.340, so it is parked until the rig is re-solved for it.

**A living crowd.** `CrowdReaction` drives the crowd shader's excitement
(a jump bounce) from:
- big moves;
- covers and near-falls;
- the finish;
- the entrance pyro.

Phone flashes run through the entrances.

**Eyes that look.** `EyeAim` aims Roman's eye bones at Cody's head. Measured
off the rendered pupils: 30–34° off staring ahead, 3.5° with the aim on. No
blink, because the model has no lids or shapes.

**Checks.** `tools/probe/broadcast_shot.tscn` renders the frames. Tests are
in `tests/test_broadcast_crowd_eyes.gd`. Details are in
`gauntlet/refs/aaa_gap.md`.

## Round: the lock-up and grapple holds were backbends

The owner flagged two frames:
- the tie-up, where Roman arches back with his arms flung out and Cody's are
  crossed;
- a measurement shot of the stand-ins gripping air 2 m apart.

There were four causes:
- **Sign.** `Tie_Up_Collar`, the three `Grapple_Hold_*` clips and
  `Move_Exec_Impact` were authored with a positive hips/spine pitch under
  notes saying "bent at the waist". A positive pitch tips a man backward,
  per the STANCE note in `wrestling_clips.py`. So every lock-up and grapple
  hold played as a backbend. The pitches are negated, head included, and
  side-on renders confirm each now bends forward.
- **Grips.** During the tie-up the grip IK aimed both hands at the other
  man's chest, which is a two-handed shove. It is now a collar-and-elbow:
  the right hand behind his neck, the left on his right elbow
  (`WrestlerController._aim_collar_and_elbow`).
- **Distance.** Tie-ups were held 1.1–1.25 m apart, measured live. The models
  (never the bodies) now slide in to a 0.60 m lock-up gap and back out after
  (`_close_for_lock_up`). It is presentation only, so the replay hash is
  untouched.
- **The measurement shot.** It froze the wrestlers but not the referee, so
  the stand-ins went on into a grapple hold 2 m apart. It now stops the
  referee and returns both to IDLE. The mat reads 0.445, still in band.

**The knee to the gut, a follow-up round.** `Clinch_Knee_Attacker` and
`Clinch_Knee_Defender` had the same sign mistake. The man taking the knee
arched back to 52°, carrying his stomach away from it. The pitches are
negated on every key of both halves, so the two stay beat-locked. Side-on
renders through `paired_shot.tscn` now show him doubling over onto the
attacker. The paired bake was re-run and all 512 tests pass.

`Submission_Work` and `Finisher_Drive` also use positive pitch, but lean back
on purpose, so they are unchanged.

## Round: Cody's eyes, and the animation research

**Cody's eyes.** They are real geometry, an eyeball plus a cornea shell per
eye, but they were weighted to Head.
- `tools/assets/rig_cody_eyes.py` finds them by shape.
- It adds `Eye_L` and `Eye_R` under Head at each eyeball's centre, and moves
  their weight onto those bones.
- `CodyModel.aim_eyes` gives him the same EyeAim as Roman.
- Measured in `tools/probe/cody_eye_shot.tscn`: 24–27° off Roman staring
  ahead, and 0° with the aim on.
- The line of sight is the face's forward at rest, not the bone's own +Y.
  After the glTF round trip the bone's +Y pointed 155° away.

**Animation research.** `gauntlet/refs/animation_gap.md` sets out:
- what 2K26 does (mocap of both performers at once, position- and
  size-aware moves, in-between reactions);
- the five gaps our audit found;
- a phased plan: automated pose and pair lint, contact-first two-man
  authoring with size fitting, better transitions and foot IK, then
  match-play systems.

**Roman blinks** (`core/match/eye_lids.gd`, `RomanModel.build_eye_lids`). His
model has no lid bones or shapes, so the lids are built:
- A skin-toned spherical cap per eye, centred on the J_Eye bone. The pupil
  sits 12.2 mm from it, a human eyeball's radius, so the bone is the centre.
- Hung on J_Head, so the lids do not roll with EyeAim.
- A blink is 60 ms closing, 30 ms held, 90 ms opening, every 2–6 s, seeded.
- The cap sits inside the skin line (0.95 of the eye's radius), and the eye
  tucks to 0.8 scale while shut so the cornea does not poke through.
- The lid only sweeps the opening, from 35° above the pupil to the lower rim.

Three wrong turns were caught on `tools/probe/lids_shot.tscn` renders:
- a mirrored basis, which drew the cap inside out;
- placing the lids from the mesh put them 6 cm too high;
- a full sweep bulged over his cheek.

## Round: AgX adopted, and the first animation gate (PoseLint)

**AgX.**
- `match.tscn` uses AgX at exposure 1.7: mat 0.458 (reference 0.46), and
  clipped pixels drop from 473 to 1.
- The capture harness's mask frame uses a linear tonemap, so measurements
  hold under AgX. Filmic re-measured 0.448 through the new mask.
- The compatibility renderer keeps Filmic 1.0 and is unchanged.

**PoseLint** (`tools/anim/pose_lint.gd`, `tests/test_pose_lint.gd`,
`resources/animations/clip_intent.gd`). This is Phase 1 of
`gauntlet/refs/animation_gap.md`. Every authored clip is sampled at 11 points
and checked for:
- a bone under the mat (world-space and paired clips excepted, since those are
  placed differently at play time);
- a head snapped more than 75° off the torso;
- a hand inside its own torso;
- each tagged clip leaning the way it means to.

A self-test proves the lean check reads a backbend.

The first run found 13 real defects, all now fixed and checked on renders:
- Pin_Cover's shin 5.5 cm and toes 10 cm into the canvas;
- Getup_Rise's foot 12 cm and fingers 9 cm through the mat;
- the back foot of the entrance kneel;
- hands inside the chest on the dropdown uppercut and the dropkick.

Most were the joint-space blend between keys sweeping a limb through the
floor. Solved in-between keys fixed them, found by tracing frame by frame.

**No knee check.** Three measures of a backwards knee each misread
render-checked normal poses, so none shipped; the reasons are in
`pose_lint.gd`.

## Round: the pair check (Phase 1 complete)

**PairClearance** (`tools/anim/pair_clearance.gd`,
`tests/test_pair_clearance.gd`, probe `tools/probe/pair_clearance.tscn`).
- Every paired move runs through the real GrappleRig in the match scene.
- Each tick it measures the deepest overlap between the two bodies, modelled
  as capsules: torso, head, arms and legs.
- Limits: 5 cm body into body, and 8 cm for an arm, since a grip wraps round
  a body.

**What it found.** 32 of 37 paired moves put one body through the other by up
to 26 cm, confirmed on renders:
- the slam carries the man's belly through the lifter's head;
- the tilt-a-whirls merge torsos.

This is the root of the overlaps the owner has flagged. Fixing it is Phase 2
(contact-first two-man authoring), so the test is a **ratchet**:
- `PairClearanceBaseline` records each move's depth at the time, worst first,
  and serves as the Phase 2 queue;
- a listed move may not get worse, and an unlisted one may not go over;
- a move that gets fixed has to be deleted from the list, which then holds
  it.

**Contact sheets.** `tools/anim/contact_sheet.sh OUT Clip ...` (or
`--paired move ...`) renders side and front frames of changed clips. The clip
gate now points at it and at the two lint tests.

## Round: Phase 2a, two-man moves that touch instead of overlap

**Runtime separation** (`GrappleRig._separate_models`, `PairSeparator`).
- Each tick of a paired move, after the animation has posed both men,
  `PairClearance.push` measures how far their capsule bodies are inside each
  other past contact.
- It eases the models apart: 85% on the defender, the rest on the attacker,
  capped at 10 cm so his boots do not slide.
- It solves in up to 6 passes in the same tick, so fast impacts are caught.
  Two earlier versions fell short: a gentle step per tick (still 6/37 over),
  and solving before the animation advanced (24/37).
- It runs from a late-priority child node because GrappleRig's own order is
  part of the replay (it keeps bodies in the ring).
- Models only: bodies, positions and the replay hash never see it, and the
  offset relaxes back onto the body after the move.

**Trajectory fit** (`tools/anim/fit_paired.tscn` → `PairedFit.OFFSETS` →
`build_paired_moves.gd`).
- Records where each role's model had to be moved, in the pair frame, at each
  trajectory key.
- Bakes that into the root keys over three passes, so the bodies go where they
  touch. This is the measured stand-in for contact-first authoring.
- The fit may not lift a grounded arc past the 0.30 m "must flip" line.

**Result.** 36 of 37 moves are within the limits, against 5 before:
- lifts, spears, cutters and tilt-a-whirls go from up to 26 cm of overlap to
  about 1–2 cm, confirmed on before/after renders;
- only the Clothesline From Hell remains, 3 mm over, and stays on the ratchet.

**Follow-up.** On four moves the carried man still needs up to 30 cm of
runtime correction mid-air: Cross Rhodes, both tilt-a-whirls, and the
mushroom stomp. Their trajectory keys are too sparse there, and extra keys
where the fit peaks would take that up.

### Phase 2 — hand contact

**What each move holds** (`resources/animations/PairedContacts`).
- Every paired move is tagged: headlock (`neck`), `waist`, cradled (`legs`),
  cravate (`facelock`), Cross Rhodes' wrist-clutch (`wrist`), or `none`.
- Before this, every move aimed both hands at the chest, so on a Superman
  Punch or a clothesline the attacker reached out and held the man he was
  hitting. The 16 strikes, kicks and dives now keep their hands free.

**Reach.** `GrappleRig._pull_into_reach` draws the defender's model up to
25 cm towards a hold that is just out of reach, then re-runs the separation.
If that cannot clear the overlap it causes, the pull is undone — a hand short
of its hold reads better than a body through a body. The Cody Cutter is
exempt: pulling his head in put it in the path of Cody's legs.

**Result.**
- 14 of 21 holding moves have the hands within 5 cm of the hold (median),
  most 1–3 cm.
- Overlap stays at 36/37.
- Seven moves that spin or roll through the hold are ratcheted in
  `PairClearanceBaseline.GRIP`; the rolling codebreaker is the worst.

**Tried and dropped.** Refitting the trajectories with the pull in (30/37 —
the grip arms went through bodies).

**Probe fix.** `pair_clearance` now stops at the end of the move being
measured. The hold was starting a second move straight after the first, and
the probe was counting it.

### Phase 2 — the walk-in

Before a two-man move, GrappleRig carries both men from where they are
standing onto the move's start marks.

**The problem.** In four seeded matches the carry was:
- a median of 0.41 m, and up to 1.5 m;
- up to 124° of turn;
- always done in a fixed sixth of a second, with the feet frozen.

That is a 2.5–9 m/s glide. The direction varies too: running moves back the
attacker straight off 0.6–0.7 m, so no forward step clip could cover it.
And on the tick the move started, the feet snapped up to 0.53 m, from the
hold stance to the move's opening stance.

**The fix.**
- **Timing.** The walk-in lasts as long as stepping there would: 10–45 ticks,
  at 1.6 m/s and 240°/s, eased in and out.
- **Opening pose.** Each man blends into his first frame of the move during
  the walk-in, using a runtime one-frame clip on a `WALK_IN` blend node. The
  clip then starts without a snap.
- **`FootPlant`** (`core/match/foot_plant.gd`) is a SkeletonModifier3D that
  handles the feet:
  - it keeps each foot planted while the body moves over it, using two-bone
    leg IK;
  - it steps the feet in turn, leading foot first, planned against the
    opening pose's stance;
  - each step lifts, travels, then sets down.
  - It is presentation only, so the replay hash can't see it.

**Result** (`tools/probe/walk_in.tscn`). Total foot skating fell about 4x:
from 0.92 to 0.17 m on short set-ups, and from 1.54 to 0.36 m on the Spear.

**Ropes: start-up fix.** The rope sim sampled wrestlers in their first
frames, while the AnimationTree was still blending them in from the bind
pose. A man placed near the ropes pushed the middle rope 18 cm down with a
pose nobody sees, and it was still bouncing half a second later. The owner
spotted it on a probe render. `RingRopes` now ignores a wrestler for his
first 10 frames.

**Also.**
- `PairClearanceBaseline.MIN_CONTACT_FRAMES` is 10: a 3-frame median, like the
  Cody Cutter's, isn't judged.
- The neckbreaker's hands came off the ratchet (3.4 cm).

## Round: Phase 2 closed at real sizes, Phase 3 begins (transitions)

### Phase 2 — the real-size check

Every paired move was run through `tools/probe/pair_clearance.tscn` with the
real men, at their real sizes, in four pairings: Roman on Cody, Cody on Roman,
Kenny on Roman, and Roman on Kenny (the mismatch).

**Finding.** The models are not built alike. Measured at rest:

| | hips | head |
| --- | --- | --- |
| mannequin (clips authored on it) | 0.92 m | 1.57 m |
| Cody | 0.94 m | 1.61 m |
| Kenny | 0.92 m | 1.57 m |
| Roman | **1.03 m** | 1.69 m |

Roman is 12% longer in the leg than the man every move was authored on. So
whatever he lifts is held at a shorter man's height. Across his knee in the
backbreaker, Kenny lay 11 cm low and Roman's head went 15 cm into his back.

**The fix: size fitting.** `GrappleRig` scales the thrown man's root height by
the attacker's hip height over the mannequin's (`hip_height()`,
`AUTHORED_HIP_HEIGHT` 0.918 m). Nothing changes on the mat or along the line
between the two men.
- Roman's backbreaker on Kenny: body overlap 0.20 → 0.01 m.
- Roman's neckbreaker on Kenny: 0.03 → clean.

### Roman's clothes were not following his body

Roman is rigged on two skeletons: body and head on one, and bottoms, shoes,
hair, beard and wrist tape on the other. Both play the clip. But the grip IK,
`FootPlant` and anything else that bends the body after the clip reached only
the first. Through a body slam his wrist tape hung up to **0.82 m** from his
wrists (`tools/probe/wear_follow.tscn`), left where the clip had the hand
while the IK took the real one to Cody's thigh.

`WornFollow` (`core/match/worn_follow.gd`) runs last on the body skeleton and
copies its final pose onto the worn one. It copies rotation and position only,
because scale belongs to each skeleton's own `RomanHeadShape`. The root is
matched in world space, because the worn skeleton holds it in another axis
frame. Gap afterwards: 0.000 m.

### Phase 3 — inertialization

**Measure first.** `tools/probe/transition_pops.tscn` plays real AI matches
and reads eleven bones as drawn, in the body's own frame, every tick. At each
clip switch it records the worst change of velocity (the "kick") over the
next 10 ticks. A fast punch has speed but no kick; a pose that jumps has a
kick as big as the jump.

**The problem.** Every state was cross-faded over 6 ticks. A crossfade plays
both clips at once and averages them, so for its whole length the man is in
neither pose. And it still popped: 64% of 612 switches over two matches
kicked more than 5 cm, the worst 1.5 m.

**The fix.** `Inertializer` (`core/match/inertializer.gd`) runs first among
the skeleton's modifiers. The crossfades are now cuts. On the tick a switch
lands:
- it takes the difference, per bone, between the pose last drawn and the new
  clip's first pose;
- it fades that out on Bollo's quintic (GDC 2018, *Gears of War*), which
  starts at the bone's current speed and arrives with none, without
  overshooting;
- fade length depends on the state: 5 ticks into a hit reaction, 12 into
  going down or getting up, 9 otherwise.

Three things measurement caught along the way:
- **Capture timing.** A switch is captured when it lands on the mixer's side,
  not when it is asked for. A state machine with no crossfade reports the new
  state a tick before it outputs it, then restarts it. Captured on the request,
  nothing was carried, and running to walking popped 0.5 m at a foot.
- **Arms.** Only the hips may be cut for a half-turn on the mat. A 100° limit
  on every bone cut running arms into a guard.
- **Speed.** Carrying position alone left a kick of the old clip's full speed
  on the switch tick. Bollo's velocity term fixed it.

**Result** (same two seeded matches). Switches kicking over 5 cm fell from
64% to 40%:
- running to walking: mean kick 0.165 → under 0.05 m;
- getting up: 0.64 → 0.29 m;
- idle to strike: 0.16 → 0.10 m.

The worst that remain:
- the paired move's hand-off to DOWN (1.3 m), where GrappleRig lands the
  thrown man;
- the deliberate half-turn on the mat, which is correct on screen but counts
  in the body frame.

**Found, not fixed.** The body itself snaps its facing: 180° in one tick when
starting or stopping a run. The pose transitions are now smooth; the body's
turn is not. This is a gameplay rotation, and facing decides whether strikes
land, so it is a separate change.

### Phase 3 — landings, turns, hit reactions and in-between life

**Landing from a paired move.** When a turn-round on the mat changed the
hips by half a turn, the inertializer cut the hips but still carried every
other bone's difference. Those differences were now relative to hips facing
the other way, so the legs swung 0.67 m into the air as the man landed.
A turn-round now cuts the whole pose. The hand-off to DOWN, measured in world
view (`transition_pops --world`), is back to a 0.06 m mean.

**The one-frame flash on the mat.** `_turn_round_on_the_mat` turns the body
at once, but the matching clip lands a tick later. For that tick the man
lay turned round in the old pose, and his head flashed 1.2 m to the other
side and back. This had been there all along. The model is now held facing
the way it was until his hips show the new clip's half-turn, then released
on that tick: 2.7 → 0.46 m.

**Facing snaps.** The match snaps facing: `look_at()` on the running
direction turns a man half round in one tick at the ropes and when he slows
to a walk, 2.3 m at a hand. Facing is gameplay (it decides whether strikes
land), so the body keeps its snap. The Inertializer tracks the body's yaw,
and when it jumps more than 0.2 rad in a tick (turning is 0.12) the drawn
man turns into it over 4–14 ticks. Teleports and the deliberate turn-round
are skipped. RUN > LOCOMOTION in world view: 2.2 → 0.16 m mean.

**Hit reactions: `HitFlinch`.** A flinch laid over whatever is playing,
including a man mid-punch, who used to finish his swing without a flicker:
- **Direction:** the upper body tips away from the blow, and turns if it
  lands from the side.
- **Height:** head shots snap the neck and head, body shots fold the spine,
  and leg kicks buckle the struck knee.
- **Size:** scaled by the move's damage.
- **Shape:** it peaks in 2 ticks, rebounds once and settles in about a third
  of a second. A fired-up man no-sells it.

**Hit-stop.** On a heavy blow (a cross, a bionic elbow, a heavy kick), both
men's drawn poses hold still for 3 ticks; on medium ones, for 2. The flinch
keeps moving through it. The Inertializer holds the pose while the clip runs
on underneath, then carries it back into the clip over 5 ticks. The first
version stopped the clips themselves. That reset the AnimationTree's state
machine (current node "Start"), and the struck man then played nothing for
the rest of his reaction. It was caught by measuring before it shipped.

**In-between life: `BodyLife`.** Applies while he is standing, moving or
staggered:
- **Watching:** head and neck follow the other man (60/40, within 70° of
  yaw and 30° of pitch), and EyeAim finishes the look.
- **Breathing:** 14 breaths a minute fresh, 32 spent, and deeper as he tires.
- **Wearing down:** shoulders round and the head drops as damage mounts, on
  Sweat's scale. A man fired up straightens.

**Measurement note.** With facing smoothing in, the body-frame pop count is
no longer meaningful: the drawn body turns relative to its own frame while
it absorbs a snap. `--world`, what a viewer sees, is the reference from here.

### Phase 3 — planted feet, staggers and idle fidgets (Phase 3 complete)

**Measure first.** `tools/probe/foot_skate.tscn` reads both ankles as drawn,
in world space, over real AI matches. A foot within 4 cm of its standing
height, relative to the body, counts as on the mat. Any sideways movement
between two such ticks is skate. Before: **76 cm of slide per second a foot
was planted**. The worst states:
- circling: 3.7 m/s (one forward walk clip, played while he strafes in every
  direction);
- two-man moves: 1.35 m/s;
- getting up: 0.73 m/s;
- standing: 0.38 m/s (the body turns to face the other man and the feet
  swivel with it).

**`FootLock`** (`core/match/foot_lock.gd`) runs after everything that moves
the body and before `WornFollow`. Per foot:
- **Planted:** when the clip puts the ankle at standing height, the foot is
  pinned where it landed, and two-bone leg IK (FootPlant's solver) bends the
  leg to it.
- **Let go:** when the clip lifts it, it blends back onto the clip's swing
  over 4 ticks.
- **Stepped:** when the body drifts 14 cm off a planted foot, the foot takes
  an 8-tick lifted step under him, one foot at a time. This covers turning on
  the spot, being shoved back by a blow, and a paired move's root carrying
  him. So the stagger after a hit is steps, not a slide. This stands in for
  authored stagger-and-recover clips.

It is off during the walk-in (FootPlant has it) and while lying down.

**Result** (same two seeded matches, cm of slide per planted second):

| state | before | after |
| --- | --- | --- |
| circling | 370 | 151 |
| two-man moves | 135 | 66 |
| standing | 38 | 20 |
| striking | 40 | 10 |
| hit reactions | 76 | 4.5 |
| tie-up | 13 | 3 |
| **all planted time** | **76** | **41** |

**Tuned against jumps, not only skate.** Each setting was measured both ways
(`transition_pops --world` for jumps). A tighter lock skated less (28.5 with
getting up included, 35 without), but it cost jumps elsewhere:
- **Getting up:** the getup clips kneel and step, and pinning made the knees
  jerk, so getting up is left to the clip.
- **Going down:** a lock fading out as a man is turned round dragged his
  legs across, so a pin 20 cm from the clip's foot is now cut at once.
- **Hand-back:** it takes 7 eased ticks rather than 4.
- **Knee pole:** the leg IK's pole is now a 5 cm tie-break. At 30 cm the knee
  swung off the clip's line whenever a lock engaged mid-stride.

Some of what the jump probe still counts is a real foot stopping as it lands.

Lying down (89 cm/s) is left alone: it includes the deliberate turn-round
on the mat, where the feet swap sides.

**Idle fidgets (`BodyLife`).** Standing still, every 3–7 s a man does one
of: a weight shift onto one leg, a roll of the neck, or two small bounces.
The schedule is seeded per man, so two never move in step. FootLock keeps
the feet where they are, so the shift reads through the legs.

### The ring canvas: smooth, not denim

The owner spotted a coarse, denim-like diagonal texture over the canvas. It
was the material library's woven fabric (ambientCG Fabric036) used as the
canvas's normal and roughness maps, at a 0.5 m repeat and bump strength 0.8.

**Research.** TV wrestling rings are covered in #10 cotton duck canvas, a
heavy plain weave sold as "the same as used on TV for professional
wrestling" ([Highspots](https://highspots.com/products/2252),
[Tarps & All](https://www.tarpsandall.com/boxing-ring-covers)). Vinyl-coated
polyester is the other option, and the art is printed directly onto either
([signs101](https://www.signs101.com/threads/canvas-boxing-ring-graphics-what-type-of-material.157298/)).
Its threads are under a millimetre, so from a broadcast camera the weave is
invisible and the mat reads as a smooth, matte sheet. What does show is
broad: the cloth pulled taut to the frame and settling between the boards,
and the scuffs.

**The fix.**
- The supplied AEW artwork stays as the colour, untouched.
- No fabric maps at all.
- Uniform matte roughness of 0.84.
- A generated low-frequency normal once over the whole mat: undulations
  about a metre across, and shallow ripples parallel to each edge within
  half a metre of it.

The mat's rendered median rose from 0.397 to 0.451 in the same probe shot,
which puts it inside VISUAL_BAR's 0.43–0.49 exposure band; the weave's dark
valleys had been pulling it below.

## Round: Phase 4 begins — stamina and reversals

Phase 4 is gameplay: the 2K26 match-play systems. In order:
1. stamina and reversals;
2. moves that depend on position (corner, ropes, a downed man's head or legs);
3. chain wrestling inside holds;
4. the AI's in-between behaviour.

### Stamina

`CombatSystem.stamina` runs from 0 to 1. What spends it:
- throwing strikes (by the strike's length: a jab costs about 0.02);
- landing a grapple (0.06), or taking one (0.04);
- running;
- every reversal attempt (0.04).

It comes back at 0.15/s standing or moving, and at a quarter of that down.
The first tuning (0.1/s back, 0.03 a jab) left two AI men at 0.10 and 0.26
two minutes in, which made a long exchange one-sided.

### Reversals: parry and counter

The old counters were cut because they didn't read: a strike simply
vanished. This one is two beats nobody can miss:
- the lead forearm comes up and sweeps the punch off line;
- the rear hand comes straight back down the gap it opened.

`Parry_Counter` is a new authored clip (`strike_parry`, 0.667 s). Its
counter reuses the cross's measured contact pose, so it reaches from the
1.1 m the AI circles at, and it is a real strike (`strike_parry.tres`)
through the normal hit pipeline. The striker's own blow does nothing; he
takes the counter with the usual flinch and reaction.

**The window.** Each strike already carried measured `reversal_window_*`
frames around its contact, but nothing had read them since the old counters
were cut. They now decide reversals, opened 6 frames early so a man can
commit before the fist arrives. Pressed too early, or at nothing, he is
locked out for 30 ticks: guessing must not pay.

**The player** has the existing Reversal button.

**The AI** decides once, as the other man starts his swing: hold and read
it, or carry on. The chance is 45% fresh, falling to about a third of that
when spent (the 2K26 rule that a worn-down man stops countering). Holding
matters: at first 68 of 75 strikes were thrown into a man already swinging
back, with nothing free to parry them. The decision is seeded per attempt,
so a replay reads the same strikes.

`tools/probe/reversal_tally.tscn` counts strikes, reads, counters landed and
the stamina each man ends on, over seeded AI matches.

**Result** (seeds 2–5, Roman vs Cody):
- **Reversals:** 17 of 184 strikes read and reversed (9%), and all 17
  counters landed. Per match: 4, 5, 1 and 7.
- **Stamina** at the end: 0.73–0.98.
- **Finishes:** every match ended in a pinfall, in 4,755 to 7,676 ticks.

One earlier run, at a 30% chance, had seed 4 go 20,000 ticks and 374
strikes without a finish. With the tuned values it finishes in 5,878
ticks. The baseline run at the last commit was not conclusive, so the
cause of that stall is not established.

## Round: the wipe from wrestler select into the entrance

The select screen used to end with a static VS card, a fade to black and a
hard cut to the match. The frame also froze on black while the two picked
models loaded. Now it plays like a broadcast stinger:

- **VS card.** Each name slams in from its own side (an ease-out-back
  overshoot) on a slanted band in that wrestler's colour. Then VS punches
  in, big and settling to size, on a light flash.
- **The wipe (`MatchStinger`, `core/ui/match_stinger.gd`).** Slanted bands
  in the key art's violet and teal, with gold leading edges, sweep across
  left to right. Then the dark panel covers the screen, with a "MAIN EVENT"
  match-up card set on it. It is a CanvasLayer on the root, so it survives
  the title screen freeing itself and hides the scene swap.
- **No load freeze.** From the moment the VS card appears, the match scene
  and both picked models load on worker threads. The swap happens under the
  cover, and the match draws four frames there before anything is shown.
  Where threads are unavailable (the Web build), it falls back to an
  ordinary load, still under the cover.
- **Reveal.** The bands carry on off to the right in reverse order, panel
  first, onto the entrance's opening wide shot, with a soft flash of light.

The first render gave the bands each wrestler's accent colour, which washed
out to lavender and lime. They now use the key art's palette, deepened.

## Round: Phase 4 — working a man who is down

Before this, the standing man walked over and covered a downed opponent
every time. Now he works him first, and what he does depends on where he
is standing:

| where he stands (along the body from the pelvis) | move | hurts |
| --- | --- | --- |
| at the head (−0.55 m or further) | `ground_fist`: down on one knee, fist driven down | head |
| beside him | `ground_stomp_body`: knee up, boot down | torso |
| at the feet (+0.30 m or further) | `ground_stomp_legs`: the same stomp | legs, which Cody's Figure-Four is built on |

- **Clips.** Two new authored clips, `Ground_Stomp` and `Ground_Fist`, land
  at 0.24–0.26 m, the height of a man lying on the mat, not the canvas.
- **When.** `MatchReferee` starts one when the standing man is within 0.9 m
  of the zone's target point. That is at most 2 per knockdown, never after
  a finisher (that knockdown is the cover), and only with time left in the
  down.
- **Placement.** He steps onto a mark 0.45 m from the point as it starts.
  The man on the mat stays down while he is worked, and flinches in the
  zone that was hit.
- **Tuning.** At 3 momentum a hit, ground attacks were a shortcut to the
  finish: two seeded matches ran in half the time. They now earn 1, and do
  3–4 damage.

**Result** (seeds 2–5): 6–11 ground attacks a match, across all three
zones, and every match ends by pinfall. Matches averaged 4,210 ticks
(about 70 s), against 6,330 before. The added damage brings knockdowns
sooner. There is no match-length target in MATCH_FLOW.md; this is noted as
a pacing call.

**Caught on the way.**
- **PoseLint** failed the first `Ground_Fist`: the right foot slid along
  the mat into the kneel and its ball went 7 cm into the canvas. It is now
  a lifted step in and out (re-rendered and checked).
- **The pair-clearance grip ratchet** failed once in a full-suite run
  (backstabber's hands 0.201 m against 0.18). The same test passed alone
  with no change, and again in the next full run. The grip is read from
  the drawn frame, so how often it samples depends on how many frames the
  machine draws per tick. It is noted here as timing-sensitive, not
  skipped or loosened.

## Round: Phase 4 — the corner and the ropes

The second half of "position" (gauntlet/refs/animation_gap.md). Where the
two men are in the ring now changes what happens.

- **Trapped in the corner.** A blow that drives a man back into a corner
  (both |x| and |z| past 1.85 m, and the blow's line within ~80° of the
  diagonal into it) no longer staggers him free. He is driven back into the
  buckle over 8 ticks and hangs there: `Corner_Slump`, 1.5 s, with his arms
  on the ropes behind him and his chin on his chest.
- **Worked over there.** Each blow landed on a trapped man is taken in the
  corner (`Corner_Hit`, 1.0 s, which restarts the hang), up to 3. The next
  blow gets him out the usual way. The AI throws a quicker flurry at a
  trapped man (every 18 ticks, against 40) and stays square in front of him.
  A running attack into him is the corner charge.
- **Rope breaks.** A man pinned or held within reach of the ropes (a hand
  past his head, a hand to either side, or a foot, reaching 2.98 m or
  further out) gets there. In a pin he starts reaching as the second count
  lands and has the bottom rope 24 ticks later, which is after two and
  before three. In a hold he fights for 60 ticks first. The referee breaks
  it, and a rope break does not fire him up the way a kickout can. Never
  under a finisher. `RopeReach`, a new skeleton modifier, draws the reach:
  the limb whose shoulder or hip is nearest the rope goes out to the bottom
  rope, with the same two-bone solve FootPlant uses.

Deterministic throughout: the trap and the reach are decided from the two
bodies' origins, never the skeleton.

**Caught on the way.**
- **Re-trapping loop.** Out of a trap he was still standing in the corner
  with the other man in front of him, so the next blow trapped him straight
  back. Seed 1 looped 62 traps and never finished. He now can't be trapped
  again for 4 s after he gets out.
- **A man who could not be knocked down.** Seed 1 still ran its full
  budget, and the trace showed why. The limbs cap at 100 damage, so once
  the limbs a man's strikes land on were full, `total_damage()` stopped
  growing and knockdowns (measured on it) could never happen again. This is
  a latent bug that predates this round; the corner flurries only made the
  match long enough to reach it. `CombatSystem.wear` now keeps the uncapped
  sum, and knockdowns and the AI's "ripe for the finish" check use it.
  There is a new test for it.
- **The AI ready to finish** waits for a trapped man to come out and locks
  up then, rather than striking him.

**Result** (reversal_tally, seeds 1–4): every match ends by pinfall. There
were 3 corner traps with 6 blows taken in the corner, and 1 pin broken at
the ropes. These are occasional moments, not the shape of every match.

## Round: Phase 4 — chain wrestling

Out of a lock-up the two men now trade holds before anyone throws anything,
the way a match opens on TV and 2K26's chain wrestling plays it.

- **Three holds**, each an authored two-man link, 1.8 s long: into the
  hold, cranked twice, the man in it fights free, and both square up about
  0.9 m apart. Because every link ends squared up, any link can follow any
  other.
  - `chain_headlock`: the holder pivots in beside him and turns to face his
    way, with the man bent double under his right arm, pushing at his hip.
  - `chain_wristlock`: both hands on the right wrist, turning it over. The
    man turns away from his own straight arm.
  - `chain_waistlock`: the holder ducks round his left side to his back and
    locks his hands at the hip bones.
- **Steering.** Between links there is an 18-tick "read" back in the
  collar-and-elbow. The holder picks the next hold with the stick, relative
  to his facing: forward is the headlock, back is the go-behind, either side
  is the wristlock. With no pick, he throws his grapple move as before. At
  most 3 links per lock-up.
- **Counters.** In the read, the man about to be held can press Reversal
  between ticks 4 and 14 to take it over. He then goes straight into the
  counter: out of a headlock, a go-behind; out of a wristlock, his own
  wristlock; out of a waistlock, a switch behind. A press outside the window
  spends his chance for that read.
- **Wear.** A hold does 2–3 damage to the part held, gives the holder 2
  momentum, and costs both some stamina. They are the opening of a match,
  not a way through it.
- **AI.** In the opening lock-up it plans 1–3 links (seeded). The man in a
  hold reverses at 30% scaled by stamina, as a strike reversal is. Later
  lock-ups (power, signature) go straight to the move.
- **Grips.** The headlock uses the existing `neck` grip. The wristlock uses
  a new `wringer` grip (both hands on the wrist and forearm). The waistlock
  uses a new `waist_behind` grip (hands at the hip bones), because the
  front-of-hips `waist` grip is 20 cm out of reach from behind.

**Checked.** All three pass the pair clearance and grip check (worst body
overlap 3.5 cm against the 5 cm limit; grips within 2.5 cm), and they are
rendered from two angles. Two fixes came out of the renders:
- the headlocked man's grip was hauling his arm up over the holder's
  shoulder; he now pushes at the hip;
- the go-behind's path cut through the other man's leg at 16 cm; the circle
  is wider now.

**Result** (reversal_tally, seeds 1–4): every match opened with two holds,
three of the four included a reversal, and all ended by pinfall. The first
run's reversals all became wristlocks, so out of a headlock the counter is
now a go-behind.

## Round: Phase 4 — in-between behaviour

What a man does between moves, on top of what BodyLife already gave him
(breathing, the tired slump, eyes on his man, fidgets). This finishes
Phase 4.

- **Playing to the crowd.** A new `TAUNT` state, last in the FSM enum so no
  state is renumbered. Each man uses his own entrance gesture:
  - Roman: `finger_raise` (1.8 s);
  - Cody: `whoa_low` (2.3 s);
  - anyone else: `air_punch` (1.5 s).

  The AI throws it over a man who has just gone down, decided in the first
  12 ticks: once to set up the finisher (it is ready and he wants them to
  know), and once after his power move lands. The crowd pops for it
  (`CrowdReaction.POP_TAUNT`).
- **Selling.** `SellClutch` is a new skeleton modifier. His left hand goes to
  the part that has taken the most, and he leans into it:
  - head: a hand to the forehead;
  - torso: to the ribs, hunched;
  - legs: to the knee, bent down;
  - arms: to the other shoulder.

  He sells coming up off the mat (anything past 20 damage) and every 5–9 s
  standing (past 45), timed off seeded ticks.
- **Pacing.** A worn man walks up to 30% slower and waits up to 50% longer
  between strikes, on BodyLife's damage scale.

**Result** (seeds 1–4): every match ends by pinfall, with 1–3 taunts and
6–16 sells a match.

## Round: two ringside fans with signs

The owner asked for two fans in the second or third row, facing the camera,
holding up signs the way the reference photos of a WWE crowd do it.

- **The fan** (`tools/blender/sign_fan.py` → `sign_fan.glb`).
  - The crowd's own box figure, on a 13-bone armature, with every box
    weighted to one bone. The board is its own bone. Its path is keyed:
    off the lap, past the chest, over the head, pumped and rocked.
  - The arms are solved to its two side edges every frame, and the legs to
    planted feet, so the hands are on the sign by construction.
  - Four clips: `Fan_Seated` (a loop), `Fan_Rise`, `Fan_Hold` (a loop) and
    `Fan_Lower`.
- **The signs.** The owner's two: ENDA FEARS OMAR and CODY SUCKS, in
  `assets/environment/signs/`.
- **Where.** `SignFans` takes two real ringside chairs, in rows two and three
  on the +X side. That is the side the hard camera and the stare-down shot
  both look across the ring at. The chairs sit about 3 m either side of the
  centre line, so the two wrestlers don't hide them. Their seats are left
  out of the crowd.
- **When** (full match with entrances, seed 2):
  - both rise as the stare-down shot comes up (a new
    `EntranceDirector.beat_started` signal), the second a beat behind;
  - they sit about a second after the bell;
  - they stand only twice more in the match, on a signature or a near-fall,
    at least 25 s apart, for about 4.5 s each.

## Round: Roman's hair, phase 0 of the character plan

Phase 0 of `gauntlet/refs/character_aaa_plan.md`, rendered under the 2K26
lighting round's rig with `hair_shot.tscn` (which now takes `--only roman
--modes on`, so a material pass costs two frames, not twelve). Before, three
defects: pale blue-white streaks across the crown, tan skin between the cards
at the temples and behind the ear, and a flat blue-grey beard.

- **A scalp cap.** A game head of hair is cards over a painted scalp, so a
  parting shows more hair, not skin; Roman had none. `paint_scalp_cap` in
  `build_roman_hair_alpha.py` paints it into the head albedo where the two
  visible hair meshes lie, by distance from each head vertex to the nearest
  card -- tight at the hairline (the cards sit 3 mm off the forehead), wide
  over the crown and back (12 mm), off the face and the ears, with the
  islands padded before the blur so no UV seam draws a line. Checked first
  on bare-head Cycles renders of the .glb through `bpy`, then in game.
- **The cap's surface.** Where the hairline cards thin the cap shows through,
  and as skin it threw the cool key back as a grey-blue band across the
  forehead. Roughness alone did not remove it; the dielectric's 4%
  reflectance did. `roman_reigns_head_rm.png` carries roughness (R) and
  metallic (G): skin roughness and no metal on the face, matte and "metallic"
  under the cap -- a metal reflects its albedo, and there that is near-black.
- **Hair reflectance** `HAIR_SPECULAR` 0.5 -> 0.2: the rim at 5.0 and the
  cooler key had turned the crown silver. Roughness stays 0.42, so the glint
  stays narrow -- a wet streak on jet black.
- **The beard** gets its own `BEARD_COLOR`, warm brown-black off the head
  reference, and `BEARD_SPECULAR` 0.25.

Cody's collar from the same WIP commit was checked on Cycles renders of
`cody_coat.glb`: a clean flared stand collar, seated on the shoulders. Not yet
seen textured in game -- the entrance it appears in is too slow to render
under a software rasteriser.

Still open on the hair: R1's wave in the normal map and a flyaway card layer;
the beard's soft cheek edge (card geometry); a stipple of side-strand cards
over the skin below the ear. And not hair: the eye reads as a blue-grey slab,
which is phase 1's eye kit.

### Checks
597 tests pass (`test_roman_hair`: the surface map's skin value against
`SKIN_ROUGHNESS`, no metal on the face, the hair, beard and head materials).
The texture build is byte-identical across runs.

## Round: Roman's hair and beard, R1 complete

The rest of R1 in `gauntlet/refs/character_aaa_plan.md`, checked on
`hair_shot.tscn` (back, three-quarter, and a new `roman_face` front shot) and
against the owner's photos of him, which arrived mid-round and moved three
decisions.

- **A wave.** Painted into the hair atlas it would ripple the slicked crown:
  measured, 30% of M_Hair's atlas is shared by crown and hanging cards. So
  `_volumize_hair` writes a UV2 from where each vertex sits (angle round the
  head, height), and the hair materials carry a detail normal on it
  (`roman_reigns_hair_wave_nrm.png`) that is a function of exactly that: full
  wave below y 1.60, none above 1.68. The same phase formula bends the hanging
  geometry 11 mm sideways, so the light bands sit on the bends. 5.2 cm: his
  hair hangs in ringlets, tighter than the 6.5 cm first tried. A test holds
  the map and the geometry to one wave.
- **Strands.** Base normal maps per atlas (`hair_strands_nrm`,
  `hair_4_strands_nrm`) tilt the surface strand to strand so the highlight
  breaks up; both are flagged as normal maps on import.
- **Flyaways** at the nape: one in three nape triangles copied 3-8 mm off,
  slid along its atlas strip, at 45% alpha -- copies of his own cards, so they
  ride the hair springs. Not at the temples: wet and slicked, his are tight.
- **Thinner.** The owner's photos show the crown flat to the scalp and the
  lengths separating. The earlier volume lift (1.3 crown / 1.6 hang) is down
  to 1.0 / 1.15, and one card in two loses its tail below its own cutoff, so
  the ends stagger and fray.
- **The beard.** Groomed and boxed, as in the photos: `paint_beard_strands`
  grows ~22,000 short strokes over the head mesh's own triangles under a
  cheek line that drops from the moustache to the jaw and climbs only at the
  ear into a narrow sideburn; the cards' side fade is now by angle round the
  face and only above the jaw, so the moustache is no longer at half opacity.
  The first pass painted the whole cheek -- "way too much" -- and the line was
  lowered and the fill thinned.
- **The ear.** The cap's ear mask is bounded in depth by the ear, so the skin
  behind it is capped and the side strands no longer stipple over tan skin.

Still open: from behind, the hair still reads as one sheet rather than
separate wet ringlets. That is the supplied cards (overlapping layers); it
needs new ringlet cards built in Blender and skinned to his hair chains. The
eyes are phase 1.

### Checks
599 tests pass (`test_roman_hair`: the wave map against the geometry's
wave, the flyaway and thinning proportions, the materials). The texture build
is byte-identical across runs.

## Round: Roman's ringlets, R1b

From behind his hair read as one sheet, where the owner's photos show it
slicked flat on top and falling as separate wet ringlets. The supplied cards
are overlapping layers, so no edit of them could separate it; the hanging
lengths are new geometry now.

- **`tools/blender/roman_ringlets.py`** (headless `bpy`) builds 30 ringlets:
  each a clump of two crossed strand cards whose centre coils on a helix
  (radius 6-10 mm, pitch 5-7 cm, easing in from straight under the slick),
  tapering to a point, with its own painted strand texture. Where they hang
  comes from his body: rays against the head and body meshes put each one on
  his neck and upper back at a standoff of its own, and the line may come
  back toward the body only 0.35 m per metre of fall, so it drapes from the
  skull's bulge over the hollow of the nape. They fan out over the
  trapezius. How they move comes from the rig: each is weighted to the hair
  chain nearest it, by height, with J_Chest taking up to 60% lower down so
  the lengths on his back follow his torso. ~6,400 triangles. Deterministic.
- Two wrong turns on the way, both visible on Blender renders before
  anything reached the game: hung along the hair chains themselves (which
  sit ~17 cm behind his head) they plumed out behind him; and the armature
  carries a 1.035 scale that parenting applied twice.
- **In game** (`RomanModel._add_ringlets`) they hang on his worn skeleton
  beside his own hair, skinned by bone name -- their binds are his hair's
  own, which a test checks bone by bone -- so the hair springs swing them.
  His hair material, a scissor with alpha-to-coverage (thirty crossing
  clumps must not sort against each other).
- The supplied scalp and side cards are cut below y 1.58 behind the ears;
  the ringlets start at 1.64 under the slick, so they overlap. The stretch
  and the tail-thinning that tried to fake this are gone.
- The crown, to the photos: pulled in to 0.75 of the supplied cards'
  standoff, so it lies wet and flat on the skull.

`hair_shot.tscn` gains a `roman_wide` shot, head to mid-back from behind.

### Checks
600 tests pass (`test_roman_hair`: the ringlets ride the hair skeleton with
his hair's own binds; the sheet cut and the flyaways add up; the existing
walk test still has the hair swinging and off his back). Both generators
are byte-identical across runs.

## Round: Roman's eyes

The "blue-grey smear" was three things, seen in a new `roman_eyes` close-up
on `hair_shot.tscn`:

- **M_EYE shipped untextured.** Each eyeball is a front cap and an outer band
  on one 13.2 mm sphere, skinned to the J_Eye bones, with a flat
  front-projected UV (31 mm per unit, line of sight at (0.501, 0.455)) that
  was waiting for an eye texture. Flat white, its band -- nearly edge-on in
  the lid opening -- mirrored the cool key as chrome strips above and below
  each eye. The iris was two 12-sided spheres stuck on the front.
- **The lash cards had no texture** and drew as a solid black bar.

`tools/assets/build_roman_eyes.py` paints, at real sizes off that projection:
a dark brown iris (radial fibres, a warmer collarette, a near-black limbal
ring, 11.8 mm), a 3.8 mm pupil, a warm off-white sclera with faint veins;
an occlusion/roughness map that shades the band where the lids meet the eye
and leaves the cornea glass-smooth; a height map that sets the iris behind
the cornea; and lash strands for the cards' layout (upper dense, lower short
and sparse). `RomanModel._fix_eyes` gives the eye that texture, occlusion
(also on direct light), parallax, and a wet clearcoat, and the lashes a
scissored, barely-reflective strand material. The spheres are gone; the
painted iris is on the eyeball, so it turns with EyeAim.

Tuned against the owner's photos: the first iris read amber and doll-like
(darkened, collarette softened); the corners read paper-white (occlusion
starts nearer the iris); the lashes caught the rig as a silver fringe
(specular cut); parallax at 8 dragged a dark keyhole down the iris, so it is
4, a hint of depth.

### Checks
600 tests pass (`test_eyes_and_lashes_are_textured` replaces the sphere
test). The texture build is byte-identical across runs.

## Round: Aubrey AAA rebuild, stages 1-2 (body, uniform, hair)

Work in progress in `tools/blender/aubrey_aaa.py`, writing
`game/assets/characters/aubrey_aaa.glb`; the game still loads
`aubrey_edwards.glb` until stage 5.

- **Stage 1, body.** An MPFB (MakeHuman, CC0) body -- female, ~40, lean --
  fitted to her existing skeleton: bones disconnected so Copy Location holds,
  each pinned and aimed at her bone of the same name, the pose baked in and
  MPFB's weights renamed onto her bones. The head stays on MPFB's neck; her
  kit skeleton's head joint sits 8 cm low.
- **Stage 2, uniform and hair.** Shirt, trousers and shoes conformed to the
  new body within a standoff band, smoothed, re-weighted from the body, and
  the skin they cover deleted. A polo collar (stand hugging the neck, flap
  resting on the shirt) and placket replace the kit's neckline. The ponytail
  and its bones move with the new head. A new hair cap follows a measured
  hairline with a vertex-alpha feather and clears the ears; strand texture
  `aubrey_hair_strands.png` is painted from code.
- **Determinism.** The eyeballs are written vertex by vertex: as two objects
  the exporter shared their index buffer some runs and not others, and
  bmesh's `create_uvsphere` ordered its faces differently each run. The .glb
  is now byte-identical across builds.

Known blemishes for stage 4: white specks on the collar flap, a sliver of
neck inside the back fold. Next: likeness (stage 3), skin and make-up
(stage 4), wiring and gates (stage 5).

### Checks
600 tests pass. `aubrey_aaa.glb` and `aubrey_hair_strands.png` are
byte-identical across runs.

## Round: Aubrey AAA rebuild, stage 3 (likeness)

Her face is shaped with 33 MPFB face targets (`FACE` in
`tools/blender/aubrey_aaa.py`), applied over the macro sliders before the
body is fitted, so the hair cap, collar and ponytail all re-derive from the
new head. Tuned in six rounds on clay renders beside the owner's character
sheet (front, 3/4, profile): a long face; high cheekbones over slightly
hollow cheeks; a slim jaw tapering to a narrow, defined chin with a clean
line into the neck; a long straight nose with a softly rounded tip; a wide
mouth with a full lower lip carried forward; large open almond eyes under a
raised brow; a slim neck. The first passes were too subtle, then too tall at
the crown and too pinched at the nose tip; the profile needed the chin, jaw
and nose pushed furthest.

Her colouring -- skin, make-up (smoky eyes, red lips), brows, lashes, eye
texture -- is stage 4, and carries much of the likeness the clay cannot.

### Checks
600 tests pass. `aubrey_aaa.glb` is byte-identical across builds.

### Aubrey AAA rebuild, stage 4 (colour)

Her face had likeness on clay; this gives her colour. `aubrey_aaa.py` now:

- **Skin.** The CC0 MakeHuman skin "toigo light skin female, bronze" (no
  painted make-up), regraded from orange toward the sheet's rosier beige.
- **Make-up, painted from 3D position.** The head's triangles are rasterised
  into a map of where each texel sits on her, so the make-up is a function of
  position and lands on her lids and lips whatever the face targets did:
  a smoky plum-brown shadow in an ellipse round each eye (winged outward,
  lighter below), a liner along the lid margin (where the lids touch the
  eyeball), and crimson lips off MPFB's own `lips` group with the texture's
  shading kept.
- **Brows and lashes.** MakeHuman's CC0 `eyebrow010` and `eyelashes02`
  cards, fitted by MPFB, recoloured brown and near-black.
- **Eyes.** True 11.8 mm eyeballs with a grey-green, hazel-centred iris
  (`build_eyes.py` AUBREY_AAA; the other characters' eye maps are unchanged).
- **Stud earrings**, a small brilliant in each lobe.
- In colour the mouth read too wide and the eyes too wide open: mouth width
  0.56 -> 0.3, lower lip 0.75 -> 0.55, eye height 0.5 -> 0.2, brow lift
  0.3 -> 0.1.

Checks: 600 tests pass; the build is byte-identical run to run. Still not in
the game; the collar specks and back-neck sliver are open.

### Aubrey AAA rebuild, stage 4b (body and uniform against the sheet)

The owner asked whether her body and clothes had been checked against the
sheet. They had not -- stage 2 refitted the kit's cartoon uniform and only
checked the fit. Side by side with the sheet they missed badly: shoes shaped
like bare feet, leggings for trousers, no belt buckle or radio pack, a boxy
untucked shirt, a short curled ponytail standing off her head, a cap that
stopped above her ears at the back. Rebuilt in `aubrey_aaa.py`:

- **Uniform from MakeHuman's CC0 clothes**, fitted by MPFB:
  `female_casualsuit01` (tee and jeans, split) and `shoes06`.
  - The shirt's **stripes are painted from 3D position** onto the tee's own
    UVs, per pattern piece: front and back each striped by angle round an
    axis behind (or in front of) her, so the bands run straight down the
    middle, wrap the sides and meet at the tee's real side seams; the
    sleeves striped down the arm with a black cuff. (By x alone the sides
    were one solid band; by |x| the shoulders took the sleeve pattern in
    blotches.)
  - **Tucked** under a **belt** built round the trousers from rays, with a
    square silver buckle and a radio pack at the back right.
  - **Trousers**: the jeans' low waist raised to the belt, the legs let out
    to a straight 6.4 cm radius below the thigh and lengthened to break on
    the shoe; near-black, keeping the jeans' wrinkle normal map.
  - **Trainers** in black. The feet inside are deleted below the collar:
    the heel cup sits 2 mm off her heel and the skin showed through.
- **Collar**: the flap is now pushed onto the shirt's surface and smoothed
  (placed by radius it was a bib, and the tee came through it in shards);
  the tee is cut inside it; a small V at the zip.
- **Patch** projected straight back onto the shirt, flat like a sewn patch.
- **Ponytail** rebuilt: a 47 cm tube of strands from the tie down her back
  to mid-back, its head-side pressed onto her (no daylight between tail and
  head), in the cap's strand texture; the five spring bones re-laid along it.
- **Hairline** retuned: on the new head the ear sits nearly beside the
  skull's centre, so the hairline now drops straight down behind it to the
  nape (the strip behind her ears was bare), and the scalp takes the nape.
- **Neck** slimmed 12% by neck weight.

Checks: 600 tests pass; the build is byte-identical run to run.

### Aubrey AAA rebuild: torso, jaw, patch and pocket to the sheet

- **Torso measured off the sheet** (front and side views, scaled to her
  height) and matched: shirt across the chest at the armpits 30.2 cm
  (sheet ~31), bust depth 25.5 (~25), waist at the belt 29.5 (~29), hips
  37.1 (~37). Before: a narrow, shallow chest (24.4 x 19.0) over a wider
  waist (32.6). MPFB macros `cupsize` 0.75 / `firmness` 0.6 and a BODY
  table (bust, torso width/depth, V-shape, waist); MPFB's waist acts above
  her belt line, so the body is also narrowed side to side in a smooth band
  at the belt (`taper_waist`). Clothes are fitted after, so they follow.
- **Jaw** retuned from four variants against the sheet's front, 3/4 and
  profile: leaner face, no widening at the jaw's angle, slimmer lower
  cheeks, slightly tapered face, narrower chin.
- **Patch** on her right chest as the sheet's pictures show (its caption
  says left), the artwork mirrored back so it reads, 1.2x larger.
  **Pocket** on her left chest: a narrow pen pocket with a flap, cut from
  the shirt's own striped cloth, sampled to the side by whichever shift
  makes it whitest (on the sheet it is white over a black stripe). Both are
  placed by landmarks on the sheet -- fractions of the way from the collar
  points down to the belt, and of the chest's width out from the zip --
  since absolute heights put them low: her collar and shoulders do not sit
  where the photo's do. (The first pocket was twice the sheet's width, too
  near the zip and 7 cm high; its UV lookup also fell back to an
  extrapolated triangle on bent quads, now proper barycentrics.)
- The wider chest raised the tee's cut edge inside the collar: the cut is
  widened to 3.2 cm off the neck, still under the flap.

Checks: 600 tests pass; byte-identical. Open: a sliver of neck under the
collar at the back-left.

### Aubrey AAA: her shape, second pass

The owner: still chest-heavy, waist too thin. The first pass matched the
sheet at the chest and the belt and nowhere between: on the sheet the shirt
is as wide just above the belt (~31 cm) as across the chest -- it hangs
from the bust -- where ours clung to a pinched waist (22.7 cm at 1.18 m).
Now the bust and V-shape are moderate (cup 0.6, bust +0.2, waist -0.3,
V 0.2, the belt-line taper 6%), and the shirt is let out below the bust to
97% of its reach there at each angle round her, easing back in over the
last 5 cm into the belt (`drape_shirt`): 30.9 cm across the chest, 30.9 at
1.18 and 1.10, 29.2 at 1.06. The patch is placed after the drape (before
it, the shirt came out through it), subdivided to follow her curve, and
takes its weights where it now sits. Its outer edge had been dragged round
the side of her chest in a smear (pressed straight back, the last strip
met the shirt where it turns away): it is now wrapped in toward an axis
14 cm behind her, like the stripes, and kept on the front (1.1x, centred
9.4 cm out).

### Aubrey AAA rebuild, stage 5: in the game

`scenes/aubrey_model.tscn` now loads `aubrey_aaa.glb`. AubreyModel dresses it:

- **Skin** (`M_AubreySkin`): SkinLook's scattering and the shared pore tile
  (48 across the body's UV square, ~2.5 cm a tile), but no transmittance --
  her lids' edges are thin enough to pass red light, and under the overhead
  key they glowed as pink rims round her eyes.
- **Eyes** (`MI_AubreyEyes`): EyeKit with `aubrey_aaa`, Roman's parallax (4.0,
  the same 30 mm/UV projection). The eye texture lost its veins and darkened
  its shadowed band (pink corners), and the skin texture now paints the
  socket and the recessed eye corners in shadow -- the base skin's own
  painted corner pink showed past the eyeball's sphere.
- **Brow and lash cards**: EyeKit's lash material on their own textures;
  brows cut at 0.12 (at the lashes' 0.3 the brows thinned to a black line).
- **Hair** (`M_AubreyHair`, cap and ponytail now one material -- the build
  had left the ponytail on the kit's): vertex alpha for the cap's feather,
  alpha-to-coverage at the hairline, roughness 0.7 and specular 0.15 (at the
  source's 0.5 the arena came back off it as a grey sheen), a darker base
  brown in the strand texture.
- **Height**: KIT_HEIGHT 1.744, the new body's crown.
- **Ponytail springs**: colliders resized to the new head and back (head and
  upper back were 10 cm spheres for the cartoon head, 3 cm proud of her).
- The build renames the kit's replaced materials out of the way, so the new
  ones keep their names (`M_Belt.001` etc. before).

In-ring frames: `tools/probe/referee_shot.tscn` (full length front, side,
back, 3/4; watching, the count's slap, the hand raise; `--face` for face,
3/4 and eyes). Its first frames showed the ponytail standing out sideways --
a probe artefact: it moved her and froze her, and the springs kept pointing
where she had stood; it now resets them. Her model alone (no arena) and the
bones in the match both hang the tail down her back. Clips: every referee
clip plays on her (test_referee_actor).

The owner: her collar did not match the sheet. Side by side with the sheet's
shirt front, side and back: the sheet's is a referee's polo collar hugging
the neck -- a stand ~3.5 cm all round, the flap folded close over it, the
points meeting under the throat, a zip down the shirt's black centre stripe.
Ours lay out over her shoulders like a cape (its flap reached 4 cm off the
neck onto the tee's wide neckline), and its 3.2 cm placket started at the
collar's top, where the shirt is cut away, so its rays missed and its top
hung in front of her throat as a dark block. Now: a taller stand, the flap
ending above her shoulder line and no more than 2.4 cm off the neck, the
tee cut within 1.6 cm of the neck, the points 5 degrees apart and dropping
3.6 cm; the placket a 1.4 cm tape laid on shirt and skin from under the
points, with a metal zip track and pull (`M_Zip`).

The owner's character sheets are now kept in `gauntlet/refs/characters/`
(Aubrey Edwards, Kenny Omega) as the standing reference for both models.

Checks: 600 tests pass; the build is byte-identical.

Then, from the owner's side-by-side of the sheet's shirt front: the collar
is OPEN at the neck in a V. Its ends sit ~35 degrees either side of straight
ahead, the shirt is cut in a V from those ends down 4.5 cm to the zip, the
V's edges bound in the trim (11 mm bands laid over the cut, which steps
along the tee's faces), and the zip starts at the V's point. The bust came
down a notch (cup 0.5, no bust target): owner, "a little too big" -- bust
depth 21.4 -> 20.1 cm, the chest still ~30 cm across.

The owner: a crease and a change in the stripes near the top of her back.
The drape let the shirt out at full strength right up to the shoulder
blades, so the cloth stepped out there and the stripes jogged; it now eases
in over 10 cm below them. And skin showed at the top of each shoulder, where
the tee creases at its sleeve seam and a ray out along the skin's normal
slips past it: skin within 1.5 cm of cloth and more than 4 cm from any of
the cloth's openings now goes too.
### Lighting 2K26 items 5-12, verified on pixels

Items 5-12 of `gauntlet/refs/lighting_2k26.md` went in with 3009a41,
968a53f and 80a46b8 and were never checked on a frame. Checked now on Vulkan
Forward+ (lavapipe, `software_rasterised`), with two new probes:
`tools/probe/lighting_2k26_shot.tscn` (A/B toggles in one scene: ribbon
spill, glints, beams, match vs entrance look) and
`tools/probe/lighting_2k26_entrance.tscn` (an entrance from a beat INDEX with
the skipped beats' cues replayed, plus `--no-posetop` / `--old-bloom`
switches). Numbers are `measure_look.py`. Stills, each a before|after pair,
in `tools/capture/fixtures/lighting_2k26/`.

| # | Implemented | What the frames show | Verdict |
| --- | --- | --- | --- |
| 5 Sweat sheen | `materials/sweat.gd:19-25` (BASE 0.22, full in 100 s, + damage), `skin_look.gd:113` (clearcoat 0.7) | Roman's face at 0.22 (the bell) has a soft sheen; at 1.0 a sharp wet highlight on cheek, nose and shoulder. The ramp itself is `Sweat.target`, unit-tested, not filmed over a match. | verified (close-up) |
| 6 LED boards as light | `arena_lighting.gd:864-890` (24 omnis, 1.4, range 6.5, under the suite ribbon) | Spill on/off: only the suite fascia directly under the ribbon changes (band mean +1/+1/+4 of 255 RGB); the rows below and the front rows: 0 change. No light from the barricade LEDs; the apron is untouched. | partly |
| 7 Concert-dark house | `arena_lighting.gd:426-427` (crowd_light 0.3), `:431` ring keys/top at 40%; `entrance_director.gd` `_dim_house` | Same wide, match vs entrance look: dark<0.01 30% -> 70%, p50 0.019 -> 0.004. Cody's blackout wides: 64-92% dark, p50 0.003-0.006 (past the target). Median over 74 entrance frames: p50 0.031, dark 20% against 0.015 / 40%; stage close-ups run p50 0.05-0.08, dark 6-13%, filled by portal rings and the tron. | partly: house met, close-ups 2x too bright |
| 8 Star glints | `lighting/star_glints.gd` (six points), `arena_lighting.gd:434,440,553` | Six-point stars on the five rig lenses facing the camera, none on the two facing away; gone at strength 0. At the match's 0.3 the stars still render at ~44% of the entrance's energy (5.4k px vs 9.4k px over +20/255): clear stars, not the "trace" the comment intends. | verified (entrance); match level higher than intended |
| 9 Moving beams on the music | `arena_lighting.gd:444-448, 495-514`; beat sync `entrance_director.gd:1204,1226` (Cody 0.743 s, Roman 0.836 s) | Beam aims change frame to frame in the entrance look (Beam03 z 0.59 -> 0.69 -> 0.78 over 2.5 s), the shafts visibly move; static in the match look. Energy logged 30-33 against the match's 60: the pulse sits near its 0.5 floor most of a beat, so the entrance beams read fainter than the match's. | partly: moves and pulses, shafts faint |
| 10 No in-ring bloom wash | `arena_lighting.gd:438-439` (glow threshold 1.9), `:431`; follow spot at 35% in the ring `entrance_director.gd:1678` | `--old-bloom` vs shipped, same frames. Roman's in-ring close-up: halo round shoulders and a blown chest before, skin texture after; frame >0.5 16.9% -> 12.2%, p99 0.85 -> 0.69. Cody on the corner: glow round his head gone, >0.5 10.2% -> 6.3%. (Coat not in these frames: the jump skips its cue; in the earlier full storyboard frames the coat on the corner keeps its stripes.) | verified |
| 11 Tron/portal light the man | `stage_video.gd:66` (0.55 -> 0.32), `arena_builder.gd:279,288` (portal 1.12 -> 0.7, fans 0.26 -> 0.18) | Old constants vs new, same frames: >0.5 11.4/8.7/9.9% -> 9.9/6.9/7.6%; the tron keeps its picture (OTC readable, <5% clipped, median 0.52-0.60) but is still a pale band over a fifth of the ramp wide. The coloured backlight from the tron that edge-lights him is **not implemented** (the only backlight is Cody's cool-white smoke light, f291ddb). | partly |
| 12 Hard top light on the pose | `entrance_director.gd:193-196, 718, 1638-1657` (PoseTop, 9, 13 deg, 7 m up) | Fires on Roman's in-ring `pose` beats (not Cody's corner pose: those are `clip` beats). Hidden vs shown: +6-19% luminance on head, shoulders and raised arm, 1-8% of the frame; side by side it is hard to see. Tried 30: still only x1.2-1.35 on the lit area, reverted. The follow spot and ring keys outweigh it; a hard top light needs them cut on the pose beats, not a constant. | not met |

Match frame, for the record (gameplay camera, match look): p50 0.055-0.070,
>0.5 7.2-7.5%, dark 0.3% (2K26 match 0.078 / 7.2% / 1.7%).

Found on the way, not fixed: `skin_shot.tscn`'s `torsos` framing puts the
camera inside Cody's neck; `entrance_shots --from-shot ring_low` lands on
Cody's coat-off, not Roman's ring entry (hence the index probe); the
worktree has no `game/addons/gdUnit4` (gitignored) and needs a copy to run
the tests. A full sparse entrance storyboard takes over an hour on lavapipe
and needs 6-7 GB, so it shares badly with a second render.

Checks: 600 tests pass. No lighting constants changed.

### Aubrey: face-shape pass

`tools/blender/aubrey_aaa.py` FACE retuned against the sheet's front, 3/4
and profile crops (clay renders beside them, eight variants). Before, her
chin was long and pointed and the lower face tapered; now the chin is short
and rounded (`chin-height-decr`, `chin-prominent-incr` down to 0.5), the
cheekbones high and full, the nose longer with a fuller tip, the forehead
set back and the jaw slim (`head-fat-decr` 0.5, `chin-width-decr` 0.6). A
first textured look had the mouth too wide and puffy; it came back in (a
firm lower lip, mouth ≈0.45 of the face's width at mouth level, as on the
sheet). The lip paint's mask was tried tighter (lo 0.4) and left a pale band
between the lips in game, so it sits at lo 0.25 / hi 0.6.

Still off, not face shape: in game the lips read pinkish and glossy under
the ring key (same as the rest of her skin -- the lighting gaps), and the
slicked hair cap leaves her head looking wider than the sheet's, where the
hair has volume at the sides.

Checks: build deterministic (two runs byte-identical), 600 tests pass,
`referee_shot.tscn --face` frames reviewed.

### Lighting 2K26: closing the gaps (items 12, 11, 6, 9, 7)

The verification table above left five items short. All measured on Vulkan
Forward+ (lavapipe) with `lighting_2k26_entrance.tscn` and
`lighting_2k26_shot.tscn`, numbers from `tools/refs/measure_look.py`;
before|after stills are the `*b_*.jpg` files in
`tools/capture/fixtures/lighting_2k26/`.

| # | Change | Frames | Verdict |
| --- | --- | --- | --- |
| 12 Hard top light on the pose | `entrance_director.gd` `_pose_dim`: on an in-ring pose the follow spot and walk lights go out and the ring keys/top fill drop to `POSE_RING_DIM` 0.35; `PoseTop` 9 -> 110, and 7 -> 5 m up (at 7 m over the 1.2 m deck it hung above the truss and the truss shadowed it) | Roman's title raise (beat 67): lit area x8.2-9.3 against the same frame with PoseTop hidden (was x1.2-1.35); head and shoulders blaze, face in shadow, the cone in the haze. Whole frame p50 0.017 -> 0.014, black 30% -> 42% (2K26 entrance: 0.013 / 44%). | met |
| 11 Tron backlight | New `TronRim` spot (`_aim_tron_rim`): while his video is on the wall and he is out of the ring, 2.6 m toward the wall and 3 m up, in the wall's colour (`StageVideo.glow_color`, the still's mean pushed to its hue), 14, no shadow | Roman on the stage and ramp (beats 39, 46): a blue edge on his hair, crown and shoulders; 1-3% of the frame changes, all on him. | met |
| 6 LED boards as light | Barricade LED band under every panel's cap rail (the ribbon's two hues) and one low omni in front of each (0.7, range 3.0), `_build_barricade_leds` | Ringside: purple/blue on the barricade faces, desk and floor (37-49% of those frames change). Match camera: a thin LED line along the far barricade; share of frame >0.5 unchanged (7.49 -> 7.55%), p50 +8-12%, saturation +0.01-0.04. The front rows behind the barricade still get only the ribbon's spill. | met (floor and barricade); front rows partly |
| 9 Beams faint | Entrance beams no longer take the walk's house dim (a blackout still puts them out), `ENTRANCE_BEAM_GAIN` 1.6 | Logged level 48-86 per beat against the match's 60 (was 30-33). | met |
| 7 Close-ups too bright | The stage set's house emission (backdrop, deck, portal recess) to 25% and the stage wash to 35% in the entrance look | Roman's stage close-up: p50 0.068 -> 0.061, black 10% -> 17%. What is left of the grey round him is the follow spot's beam in the haze, which is how a concert close-up looks; not cut further. | partly |

Checks: 602 tests pass (new: the barricade spill stops half a metre short
of the mat; the tron rim hangs between him and the wall, above him).

Note: `referee_shot.tscn` frames taken with `--rendering-driver opengl3` (the
Aubrey face pass above) are the compatibility renderer, which this file
already rules out for judging light; her washed-out lips there want a Vulkan
frame before they are blamed on the rig.

### Owner's notes: apron, star glints, the desk, Aubrey's hair

- **Apron "ALL ELITE" twice.** The rolled top edge sampled the banner's top
  15%, which takes in the "ALL ELITE" over the centre logo, so it printed on
  the roll and again on the skirt. `RingBuilder.APRON_ROLL_V` 0.15 -> 0.04
  (plain field and the corner chevrons). Frame:
  `fixtures/lighting_2k26/apron_all_elite_old_new.jpg`.
- **Lights like "a hub with spokes".** The item-8 star glints: spokes cut in
  angle widened into bars, ran to the quad's edge and clipped white round a
  pin-dot. `star_glints.gd` now draws fixed-width streaks tapering to points
  (six long, six short) out of a soft core and halo. Frame:
  `08b_glints_rods_vs_star.jpg`.
- **The commentary desk, its own area.** It stood 0.84 m off the apron. Per
  the Grand Slam frame (back from the ring, toward a corner, barricade behind
  the team) and WWE 2K's announce-table placement, the +Z barricade steps
  back to 9 m from x -1.2 to the +X corner and the desk stands in that bay,
  4.0 m off the apron, on a riser. Remodelled: LED face with the ribbon art
  (2K26's table covers), end panels and kick plate, padded worktop edge,
  tilted monitors, headsets, laptops and three high-backed chairs.
  `ArenaBuilder.barricade_panels()` is now the one panel layout (model runs
  and LED bands); floor seats keep out of the bay. Frames:
  `fixtures/venue/desk_old_new.jpg`, `desk_bay_high.jpg`.
- **Aubrey's hair volume.** The cap stood a flat 4 mm off the skull. It now
  ramps in from the hairline to 17 mm of body over the crown and temples,
  flat at the nape and round the tie (`HAIR_VOLUME` and friends in
  `aubrey_aaa.py`); the ponytail re-seats on it by its own ray cast. Build
  byte-identical. Frames: `fixtures/aubrey_hair_volume_old_new.jpg` (clay
  of the textured build, old over new, the sheet under) and
  `aubrey_hair_ingame_vulkan.jpg` -- on Vulkan her lips are the sheet's red,
  so the pink in the face-pass frames was the OpenGL fallback, as suspected.

Still open: the hairline at the temples reads stepped at close range (the
feathered edge is alpha-clipped on the scalp's own triangles), and there is a
dark smudge on her left cheek in the in-game 3/4.

Checks: 605 tests pass.
- **LED wall facing the hard camera** (owner's artwork, image cropped of its
  white rows: `materials/barricade_led_dynamite.png`, CREDITS updated). As on
  the far barricade of an AEW broadcast and WWE 2K's Dynamite arena, the +X
  run behind the ring is full-height LED panels: the banner across the middle
  three, its AEW ends on the outer two, so the hard camera reads AEW |
  AEW-DYNAMITE-AEW | AEW. The +X run is now split at the ring's corner so its
  five panels sit symmetric about the ring (`barricade_panels()`,
  `ringside.py`; rebuilt byte-identical). Frame:
  `fixtures/venue/led_wall_hardcam_ringside.jpg` (hard camera, then ringside).

### Kenny AAA rebuild (stages 1-4: body, gear, head and hair, in the game)

`tools/blender/kenny_aaa.py` replaces the action-figure scan with a model built
to the owner's sheet (`gauntlet/refs/characters/kenny_omega_sheet.png`), on the
scan's own 65-bone base-rig skeleton, so every clip and paired move is
untouched. `scenes/kenny_model.tscn` now loads `kenny_aaa.glb`; `KennyModel`
dresses its skin (SkinLook), eyes (EyeKit, build_eyes KENNY), brow and lash
cards, hair (scissor + alpha-to-coverage) and gear (roughness/metal map).

- **Body**: MPFB CC0 male, ~40, built out by targets to measured girths. Limbs
  pinned to his joints; spine, clavicles and head keep MPFB's anatomy (pinned
  to the base rig's, the upper chest folded into a hump with the arms down).
  Weights from the base rig's mannequin, as the scan's were.
- **Gear**: white tights with gold flecks and an ornate thigh panel, the gold
  "2" on the right thigh and kneepad, black-and-gold waistband, kneepads, and
  knee boots (gold front panel, two back stripes, white piping) with modelled
  feet; white wrist tape. Painted in UV space from 3D position.
- **Head**: face targets against the sheet's head crops; jartur69's CC0
  bearded skin graded ruddy, with a painted ginger-brown beard and moustache.
- **Hair**: a cap combed back off a high forehead and 190 curl clumps (two
  crossed strand cards on a helix), dark roots to blond ends, draped over his
  head, neck and shoulders; Head-weighted, handing to spine_03 low down.
- Roster model height 1.737 (Kenny_Body crown); billed 1.829 unchanged.

Open: the face reads narrower and longer than the sheet's; the curls hang
closer to the face than his volume; the hair has no springs yet; the boot
feet are plain. Fixtures in `tools/capture/fixtures/kenny/`. Build
byte-identical; 605 tests pass.

### Owner's notes: steps, turnbuckles, stage, entrances, music, the count

- **Aubrey's count** (`referee_actor.gd`): her cover spot was a fixed 0.62 m
  past the pinned man's neck, ignoring the coverer, and clamped in at the ropes
  it put her hands on his head. Now a search round his head and shoulders,
  her kneeling footprint measured against both men's bone segments; she routes
  round the pair on the way in and re-checks while counting. Probe
  `tools/probe/ref_count_shot.tscn`.
- **Music** (`stage_video.gd`, `tools/audio/build_entrance_music.py`): each
  track is cut out of its titantron video and loops back inside the song
  (crossfaded seam) until the man is on his mark, posed and with his props
  handed off; a handover beat lets the first man's music fade before the
  next starts. Cody's 80 s track ran under an 86 s entrance, Roman's 115 s
  under 154 s.
- **Entrance cameras**: chest-high steadicam and a barricade track replace
  most of the low ultra-wide on the walks (under 25% low, tested); the waits
  are on the crowd and the house, with the camera on the empty portals for
  2.5 s at most before a man walks out (tested).
- **Steel steps**: four tiers, the top block notched 90 degrees to sit snug in
  the corner with the post in the notch; cast-grey sides, darker treads, a
  flank seam and hand slots. **Turnbuckles**: pads and rope ends 0.08 m
  further in, doubling the hardware run to the post to 0.23 m.
- **Stage**: the backdrop runs 1.9 m past each end of the video wall with the
  LED columns spread across it; chevron LED wings at both ends of the screen.
- **Instant replay** (`instant_replay.gd`): REPLAYS: FREQUENT now replays a
  signature move mid-match at half speed from mat level, the match paused so
  no tick runs. The menu offered FREQUENT before and nothing read it.

The 2K26 camera plan's status is in `gauntlet/refs/camera_aaa_plan.md`
("Status"). Fixtures in `tools/capture/fixtures/venue/`.

### Android build, watch mode, touch controls

> The Android build has since been removed at the owner's request (the Mac
> build, `.github/workflows/mac.yml`, `mac-latest` release, replaces it as the
> playable desktop build). Touch controls (`--touch`) and watch mode remain
> available in the desktop build.

- **WATCH** on the title menu: the same select screen, both picks marked
  CPU, and the match runs AI against AI (`configure_match(..., both_ai)`).
- **Touch controls** (`core/ui/touch_controls.gd`): a thumbstick and STRIKE /
  GRAPPLE / REVERSE / RUN / HOLD buttons, plus SKIP, pressing the same
  InputMap actions as the keyboard and pad. Shown only on a touchscreen with
  a human in the match (or `--touch` on a desktop); menus take taps as clicks.
- **Android**: an "Android" export preset (arm64, landscape, immersive),
  ETC2/ASTC textures imported, the Mobile renderer on phones, and
  `.github/workflows/android.yml`, which on every push to main exports a
  debug-signed APK and publishes it as the `android-latest` release.
- 620 tests pass.

### Entrance music at full length; no empty-tunnel shots

- The owner's entrance videos are 3:38 each; they had been committed as the
  first 80 s (Cody) and 115 s (Roman), faded, which is why the music ran out
  -- not the videos. `tools/audio/build_entrance_music.py --source DIR` now
  cuts the full song from the owner's mp4s (same t = 0 as the wall clips,
  checked by cross-correlation), so it plays straight through: no loop.
  Tested against the built timeline: each song outlasts its entrance by
  over a minute.
- Zero shots of an empty tunnel (the owner's note): Roman's intro loses the
  long lens into the portals and frames his video wall from level with it;
  Cody's smoke builds on the far wide of the dark house. The portal shots
  start with the man in them. `test_entrance_cameras` checks every tick of
  both entrances for a portal in a 16:9 frame from closer than 25 m while
  nobody is in it: zero.

### Lighting re-check against 2K26; pyro to each man's real entrance

- The web build's match was blown out: `ArenaLighting.set_look()` discarded
  the compatibility renderer's light gain, so the ring lights ran ~6.7x too
  hot on the web. Fixed (`renderer_gain`), plus more fill and crowd light on
  that renderer. The Vulkan match was already on 2K26's numbers.
- Entrances: `ENTRANCE_EXPOSURE` 0.55 and the house kept at half through
  Cody's walk -- median brightness from 0.08-0.26 down to ~0.02, against
  2K26's 0.013 (`gauntlet/refs/lighting_2k26.md`, "Re-check").
- Pyro, measured off the broadcasts 2K26 recreates: Roman gets flame bursts
  both sides of the set on the slam; Cody gets gold firework shells over the
  set on the WHOA and the fists, and red-white-blue shells over the ring. No
  gerbs, no waterfall (`test_no_sparkler_or_waterfall_pyro`). Probe:
  `tools/probe/pyro_shot.tscn`.

### The owner's play-test: Cody's walk, the ropes on the way in, finisher-only wins

- **Cody's walk.** Walk_Crowd had a right-fist pump baked into its 3.5 s
  loop, so the owner saw the same arm go up about ten times on the ramp. The
  walk is now plain (he looks about, arms swinging), and four gestures are
  authored over the same gait and played once each, one per shot of the walk
  cut: yell at the left crowd, point a fan out, yell at the right, one fist
  to the roof. Each goes in and out on a cycle boundary, so the legs never
  jump. `test_codys_walk_gestures_are_each_seen_once`.
- **The ropes on the ring entry.** Measured with the new
  `tools/probe/rope_entry_shot.tscn`: the top rope was shoved 0.35-0.64 m and
  parts of it moved at 66-110 m/s, a twang that read as a flicker. The step
  through is re-authored (hips back, lead leg over the middle rope, squat and
  duck under the top rope, trail leg, up); the left hand now holds and lifts
  the top rope and the thigh presses the middle one (`RingRopes.hold`), both
  eased back; and contacts move a rope at body speed, with friction and
  speed drag, instead of in one jump. Now 0.19-0.24 m at the peak, and
  6-11 m/s at the fastest on screen. Details in `gauntlet/refs/ropes.md`.
- **Only a finisher wins.** The rule existed but keyed on the last move to
  *land*; a dive, a chain hold or a submission's damage lands no move, so a
  kicked-out Cross Rhodes followed by a tope could still be pinned for three.
  Any damage by any path now shuts the window (`CombatSystem.damaged`), as do
  getting up and kicking out, and a hold that isn't a man's finisher can no
  longer make him tap. `test_finisher_only`.
- The plan for the rest of the gap to 2K26 is in
  `gauntlet/refs/animation_gap.md`, Phase 5.

### Stage 2a: the title theme and a layered in-match crowd

- **Title theme.** `title_theme.ogg` now plays under the title and select
  screens (`MenuMusic`), looping with its seam ducked to a breath (the track
  runs to full level at its last sample), and is handed to the tree root and
  faded out under the match stinger instead of being cut.
- **Crowd beds.** Three beds of 52 / 23 / 41 s (pairwise co-prime) plus a boo
  loop and a cheer loop, from CC0 Red Library recordings on archive.org
  (`tools/audio/build_sfx.py`; licence checked at download). Resampled and
  band-limited so no word is intelligible (4-8 Hz envelope modulation index
  0.02-0.03 against speech's ~0.2+). `MatchAudio` rides them on one slewed
  intensity (excitement over a five-minute warm-up floor, so the match starts
  quiet and builds) and never steps a gain; Roman's blows and taunts feed the
  boos, Cody's and his fire-up feed the cheer.

### Stage 2b: a crowd of people, and camera flashes that are flashes

- **People, not boxes.** `tools/blender/crowd.py` builds rounded heads (an
  ellipsoid) with six cuts (crop, bald, long, bun, beard, ball cap) in an
  eight-colour hair palette, a neck, a torso tapered shoulder to waist, and a
  +-22 degree yaw so nobody stares at the ring's centre. The ringside floor has
  sixteen distinct fans (was six), three of them standing. `arena_bowl.glb`
  is 26 MB (was 20).
- **Roles and sections, not one global jump.** Each person carries a role in
  UV.y (sit, clap, arms-up wave, stand and jump). The crowd shader gives the
  excitement to each section in drifting bands round the bowl, so one stand is
  up before the next, and each role responds its own way.
- **Camera flashes.** The old flash lit a whole figure. Now `CrowdFlashes` is
  1,400 additive billboards at head height, each on its own clock (golden-ratio
  seed, so no two share a frame), a few frames long, in busier and darker
  stands. A match has a low rest rate (0.07 Hz per active emitter), an
  entrance 0.26; bursts ride on pyro, finishers, near-falls and each count of a
  pin. Works on gl_compatibility (checked with `arena_shot.tscn --flashes`).

### Stage 3: Cody's dry ice, and props that are handed on, never hidden

- **Dry ice that works on the web.** `DryIce` (CPU particles, billboard
  quads with a soft radial sprite) pours knee-high out of Cody's portal on the
  `fog_on` cue, rolls down the ramp and, on `fog_off`, stops pouring and
  thins out over its 9 s lifetime instead of vanishing. The FogVolume stays as
  a Forward+ extra; gl_compatibility has none, so the browser had no smoke at
  all before. (First version pre-ran its particles at the world origin, i.e.
  over the ring; it is placed before it enters the tree now.)
- **Props handed on.** `PropHandoff` replaces hiding the belt and the ula
  fala. For Roman: Aubrey walks to him (placed so her hand and his meet,
  `PropHandoff.stand_for`), he holds the prop out (`Prop_Hand_Out_L/R`), she
  takes it (`Ref_Reach`) and shoulders it, carries it to the ropes, hands it
  through between the bottom and middle rope (`Ref_Hand_Over`) to the new
  `Timekeeper` on the ringside floor (`Timekeeper_Take`: he reaches up, the mat
  is 1.1 m above the floor), who sets it on his table (`Ref_Place`). One prop
  at a time; the second waits for the first to be on the table. A prop lives on
  a pivot and a "holder" (a bone plus an offset, or a place on the table) says
  where the pivot is; changing holder eases from where it is now, so the swap on
  a contact frame cannot pop. The director's `wait_idle` beat holds the
  timeline until the last prop is down. Not done: Cody's coat is still hidden
  on `coat_off`.
- **Crowd cutaways.** The entrance beams sweep 3.2x faster and 1.7x wider
  while the camera is on the crowd (`ArenaLighting.crowd_sweep`).
- Probes: `tools/probe/handoff_shots.tscn` (fixed cameras on the pass, the
  hands and the table), `arena_shot.tscn --ice`.

### Stages 4, 6 and 7: a match with a shape, legal covers, and a camera that cuts

- **Why the match was ~75 s.** There was no pacing at all: damage was flat,
  nothing ever healed, momentum sat at 100 and the AI threw its finisher
  whenever the man was ripe (measured, `gauntlet/refs/aaa_master_plan.md`).
- **`MatchFlow`** (`core/match/match_flow.gd`, `Persona`: Roman the heel, Cody
  the face) walks the match through feeling-out, heat, hope, cut-off, comeback
  and finish on the match clock, and per phase sets what each man *takes*
  (`CombatSystem.damage_taken_scale`), how fast he acts (`tempo_scale`, read by
  `WrestlerAI`), how often he reads a blow (`reverse_scale`), whether he plays
  to the crowd (the heel stalls with a taunt), and which move rung the AI may
  reach for (`rung`: none / signature / finisher -- a human is never held
  back). A finisher cannot end the match before `FINISH_FROM` (420 s): until
  then it is a near-fall; once it may, the man pinned has one kickout in him
  (`FINISHER_KICKOUTS_MAX`) and the next finisher is the finish. A finisher
  spends the man's meter and rests 60 s (`CombatSystem.FINISHER_REST`).
- **Vitality, two layers.** `CombatSystem.wear` is 60% green (heals at
  0.012/tick once nobody has hit him for 4 s, down to the wear he had at his
  last knockdown) and 40% red (stays); the limbs heal in proportion, so the
  HUD bar, fatigue and kickouts follow.
- **Legal covers.** `MatchReferee.cover_is_legal`: hips, torso, shoulders and
  head of the pinned man and the man covering must be inside the ropes (2.98 m)
  and on the mat; otherwise the man covering drags him toward the middle
  (`DRAG_SPEED`) and the cover starts when it is legal. A man who can reach the
  ropes gets them before the first slap (`ROPE_REACH_START_TICK` 36), not after
  a two-count.
- **Roman's own moveset** (`Roster.Entry.moveset`): jab, cross, heavy kick;
  clinch knee, vertical suplex; bodyslam, powerslam; Superman Punch and a
  backbreaker; lariats and a knee on the run -- no borrowed Claymore or
  Hoedown. New paired moves (Samoan Drop, Guillotine, Drive-By, Pedigree) and
  AI Irish whips are not done.
- **Camera.** The gameplay handheld no longer orbits with the pair: its bearing
  is held and it CUTS (instantly, no more than once per 3 s) when the pair have
  turned past 57 degrees or a post gets in the way; handheld holds 6 s, the
  master 4-5.5 s. `tests/test_camera_no_orbit.gd`.
- **Measured** (Roman v Cody, AI v AI, seeds 1-7, `pace_probe`): 480, 488, 520,
  597, 610, 722 and 760 s -- mean ~10 min, was 63-85 s; 8-16 knockdowns, 1-7
  near-falls, 1-2 comebacks, 2-5 finishers thrown of which one is kicked out;
  every match ends in a pinfall, won by the man the seed picks (Cody on 1, 4,
  7; Roman on 2, 3, 5, 6).
- **Measuring it.** `tools/probe/pace_probe.tscn` (run with `--fixed-fps 60`,
  not 6000; `--wrestlers roman,cody`; `--trace` prints every signature,
  finisher and knockdown with the phase).

### The crowd is real people: Microsoft Rocketbox in the bowl and at ringside

The procedural tube-and-ellipsoid figures are gone. Every spectator is one of
twenty Microsoft Rocketbox adults (MIT, `game/assets/environment/CREDITS.md`,
`LICENSE-Rocketbox.md`), posed from Rocketbox's own mocap clips.

- **Pipeline.** `tools/blender/fetch_rocketbox.sh` pulls the 20 avatars' FBX and
  colour TGAs plus 7 clips (x m/f) at a pinned commit into a scratch dir, never
  into git. `rocketbox_crowd.py` bakes texture colour into vertex colour at full
  resolution, finds the upper garment from the skin weights, decimates (collapse,
  rest pose) and poses it: seated idles, and seated/standing clap, cheer, phone
  and sign by grafting a clip's upper body onto a seated pelvis. `crowd.py`
  places people seat by seat and re-dresses the tee (mostly black, ~half the
  dark ones with a chest print); 1.3% hold a sign, 8% a phone. The library is
  cached (`ROCKETBOX_CACHE`); a clean-cache build is byte-identical.
- **Budget.** Bowl crowd 1.18M triangles (near rows ~520 a person, rest of the
  lower tier ~190, upper ~130). `crowd.pack_attributes` stores COLOR_0 and the
  (phase, role) UV as normalized ushorts (core glTF), so `arena_bowl.glb` is
  42.0 MB (was 34.4). Ringside: 24 people at ~1,100 triangles for the front
  five floor rows (`Fan##`), the same 24 at ~190 behind them (`FanFar##`);
  `floor_crowd.glb` 0.95 MB.
- **Shader contract.** The bowl's is unchanged (COLOR, UV.x phase, UV.y role).
  The ringside branch now keeps each fan's baked colours and re-dresses only the
  garment UV.x marks, with the tee in INSTANCE_CUSTOM.rgb and a print's ink in
  its alpha.
- **Measured.** Gameplay cam top-200-rows linear Y 0.036 (procedural crowd
  0.034, 2K26 0.024-0.034). Gaps: the far bowl's 130-triangle figures are
  coarse up close in the hard cam; still no per-person animation beyond the
  shader's bob/bounce.

### The crowd, round two: dark tees, upper-deck detail, arms that move, signs

- **Palette.** Gold and green merch gone; 20 of 26 tee entries are black or
  charcoal (60% of the dark ones printed), a few white, grey, red and navy, in
  step with `CROWD_SHIRTS`. The warm crowd wash was tuned for the old box
  palette and now stacked on real skin: `CROWD_WASH` (1.02, 0.97, 1.12),
  muting 0.45. Crowd area chroma/luma 0.83 -> 0.60 (2K26 0.50); gameplay top
  200 rows linear Y 0.037.
- **Detail.** Bowl LODs 480 / 250 / 230 triangles (was 520 / 190 / 130): 1.54M
  crowd triangles. `crowd.optimise_glb` now writes colour as unsigned bytes and
  splits each crowd mesh into primitives of under 65,536 vertices with 16-bit
  indices (Godot: several surfaces, one material): `arena_bowl.glb` 44.0 MB.
- **Arms.** UV2 = (forearm/hand reach from the skin weights, side). The crowd
  shader parts and closes clappers' hands and pumps the arms-up roles' fists
  (and their boards) by local excitement and per-figure phase; sitters and
  phone holders are still. `tools/probe/crowd_arms.tscn` renders a fixed close
  view for checking it.
- **Signs.** `crowd_signs.py` paints 16 original slogans into an atlas; the
  bowl's boards are their own `CrowdSigns` mesh (phase/role in COLOR so they
  move with their holder), four times as common in the front four rows. Two
  more ringside sign fans (`SignFans`) show atlas cells.
- **Web.** `COMPAT_CROWD_GAIN` 6 -> 12: opengl3 top 200 rows 0.034 against
  Vulkan's 0.037 (was 0.016).

## Round: Samoan Drop and Pedigree

Two more paired moves, authored on the base rig (`wrestling_clips.py`,
recipes and root paths in `paired_recipes.gd`), fitted with `fit_paired`
(now takes `FIT_ONLY=move_a,move_b` so a new move can be fitted without
touching the rest), and wired through the rosters:

- **Samoan Drop** (`power_samoan_drop`) -- Roman's power rung: the man is
  hoisted across both shoulders, then dropped flat on his back in front.
- **Pedigree** (`signature_pedigree`) -- Cody's signature tier: a double
  underhook, down onto the knees, the man face first and then rolled over.

Checked on side and end-on `paired_shot` frames, `test_pair_clearance`
(no body through the other, hands hold) and the full suite.


## Round: body fixes, three more moves, smoke, HUD

- **Shoulders.** `RigPoser` now lifts the clavicle as an arm goes overhead
  (`_follow_with_clavicle`, 0.3 deg per degree past 60, capped at 30; opt out
  per key with `clav_follow=False`). All clips re-baked.
- **Roman's corrective bones.** The 24 `H_*` helper bones (thigh volume, knee
  overshoot, forearm twist, foot/toe, elbow) are driven from the joint they
  belong to in `RomanModel._add_helper_tracks`.
- **Cody's hips.** Smoothing his weights offline did almost nothing for a
  71 MB binary rewrite, so `HipHelpers` builds corrective hip bones at load
  instead (a bone per hip, 55% of the hip band's thigh weight moved onto it,
  turning half as far as the thigh). Squat, get-up and backbreaker frames are
  tidier; the squat's big thighs are the clip's own pose.
- **Gate:** `test_body_deformation_gate.gd` pins the clavicle lift and ratchets
  the single-key limb flips (92 remain: Rope_Step_Through, Roll_Out_Ropes,
  Springboard_DK, where the authored foot passes beside the hip).
- **Smoke.** The black disc under Cody's smoke was the dry-ice puffs
  alpha-blending; they now blend additively (`DryIce._material`). Found by
  hiding nodes one at a time with `entrance_shots --kill` / `--from-event`.
- **Moves.** Roman gets the Guillotine (`grapple_guillotine`), the Drive-By
  (`running_drive_by`) and a corner Spear (`running_corner_spear`, its own
  `corner` roster tier, thrown by `WrestlerController.try_corner_spear()` only
  at a man trapped in a corner; the AI reaches for it 35% of the time it would
  strike him there).
- **HUD.** Match clock and title banner, signature/finisher ready pips on each
  plate, a move-name pop-up for big moves, and a crowd meter off MatchAudio's
  heats. Probe: `tools/probe/hud_shot.tscn`.
- **Ring.** Reviewed against `gauntlet/refs/ring.md`: the ring already has
  branded pads, rope clamps, the padded apron roll, printed skirt, mat wear and
  rope shadows, and the reference has plain ropes, so no rope tape was added.
- **Ring-entry leg snaps.** `Rope_Step_Through` and `Rope_Step_Through_Apron`
  had the lead foot above the hip and knee poles parallel to the leg, so the
  thigh flipped up to 170 degrees in one frame. The lead foot now clears the
  middle rope at hip height, the trail foot passes between the ropes, and the
  knee poles are not parallel to the leg. Single-key limb flips 92 -> 73
  (ratchet in `test_body_deformation_gate.gd`); arms in the duck, the Springboard
  DK and Roll_Out_Ropes are what remain.
- **Checked on frames:** Roman's first-pyro walkout (he steps out as the burst
  fires, on the very wide) and Aubrey stepping clear after the stare-down.
- **Springboard Disaster Kick and rope clips (leftovers).** The spin is now
  keyed every frame (it was every 2 frames and 60 degrees, so arm and leg
  targets cut across the body), and the landing key carries the spin's -360
  yaw instead of unwinding it in six frames. Roll_Out_Ropes' hands now reach
  the rope. Limb flips 73 -> 40. Left: straight-snapping kicks, the Tope
  launch, and the arms in the rope duck. The squat's wide thighs on Cody are
  the clip's own pose, not the skin.
- **Skip Entrance button.** Bottom-right, small, shown only while an entrance
  runs: `EntranceDirector.skip_entrance()` skips just that man's entrance
  (props to the table, his lights, smoke and music off, him on his mark) and
  the show carries on with the next man or the introductions. Enter/Space still
  skips everything to the bell.

## Round: Roman's entrance to the 2K26 bar (gauntlet/refs/roman_entrance_aaa_plan.md)

- **Smooth motion.** Physics interpolation is on for the wrestlers and the
  match camera (`MatchSmoothing`: everything else opts out, cuts reset it), and
  during the entrances the pose is evaluated every drawn frame
  (`WrestlerController.set_presentation_rate`). `tools/probe/motion_cadence`
  at 120 fps: 119 of 240 frames held the same pose before, 0 after.
- **Roman's walk re-authored** (`_heavy_gait`): heel strike to toe-off roll
  the right way round, heel rise, eased Hermite swing, 3 cm hip drop and
  2.5 cm sway, shoulders turning against the hips, head stabilised with slow
  looks (the 28-degree snap at the loop seam is gone), chest over the hips
  and arms hanging just in front of the thighs. Gate: `test_romans_walk_has_no_jerks`.
- **Lighting.** A camera key that rides each shot, a stronger and wider walk
  key and back light, a ramp wash while he walks it, and the house dimmed to
  65% (was 50%).
- **Camera.** Walk cut on 2K26's grammar: waist-up backing ahead of him with
  the set behind, the telephoto face, the low track, over the shoulder; the
  high side and arena-high wides are gone. The ramp card is up at most 4 s.

## Round: Cody's entrance to the 2K26 bar (gauntlet/refs/cody_entrance_aaa_plan.md)

- **Review.** The same review as Roman's, against 2K26's Cody (0-145 s of the
  owner's video): lighting already reads (his white gear, plus the camera key
  and ramp wash from Roman's round); smoothness was already fixed for both
  men (`motion_cadence -- --who cody`: 119 -> 0 held frames at 120 fps); the
  walk and one camera shot were the gaps.
- **Cody's walk re-authored on `_heavy_gait`.** Same 1.2 m/s and 26-frame
  cycle (the director's hand-offs are unchanged); upright, open chest (the old
  gait leaned him back 7 degrees); hips drop at double support (`low_at`),
  which keeps the long stride within the legs' reach -- the old knees locked
  straight at heel strike and snapped; foot roll the right way round; arms in
  reach with a slight bend. Gestures rise and fall over 20 frames, in front of
  him, with the elbow pole blended in; the point is within reach. Knees
  18 -> 6, gesture arms 33 -> 7.5 (`test_codys_walk_has_no_jerks`, bar 8 at his
  tempo).
- **Shoulder follow (RigPoser `clav_carry`).** The clavicle follow aims from
  the armature's rest, not the chest, so a raised arm on a turned chest jumps
  as it comes down past 60 degrees (Cody's point kicked 30 degrees in a frame).
  `clav_carry` composes it onto the chest instead; Cody's walk uses it. It is
  opt-in: made the default it moved the grapples' hands 1-6 cm off their
  fitted holds, and a re-fit made the spears worse, so every other clip keeps
  the shoulders it was fitted on (the paired bakes are byte-identical).
- **Roman's arms.** His walk hands were just out of reach, so the arms were
  locked straight most of the cycle; 5 cm higher, they keep a natural bend.
  His walk, forearms included, is 3.9 (bar 4.5).
- **Camera.** Cody's walk cut: waist-up at the lens (8 beats), over the
  shoulder, the face, the barricade; `arena_high` (a dot on a dark ramp) is gone.
- **Tests.** The framing tests and the pair-clearance measure read the camera
  and the men uninterpolated: they check projection and authored geometry,
  and in play both are physics-interpolated since Roman's round, which put
  Stun Dog's measured grip 5 mm over its limit (render timing, not the move).
- **Ring announcer (Justin Roberts, owner-supplied calls).** `RingAnnouncer`
  plays "Ladies and gentlemen, your main event..." on its own beat on the wide
  of the building before the first entrance, then each man's call. Each call
  is started early enough (counted back through the beats) that the name --
  found with an offline speech recogniser, Roman 16.98 s, Cody 7.26 s into the
  call -- is said on the card's moment, and the card goes up on that tick. Cody's lands on the low WHOA's arms going wide
  (2K26 puts his card up after the arms-wide pose), Roman's half way down the
  ramp. The calls are normalised to -12 LUFS; the entrance music and the
  crowd beds go through an `UnderVoice` bus that dips 9 dB while he speaks.
  `test_ring_announcer.gd` pins the name to the card within a tick.

## Round: the stage tunnels, to the Dynamite photographs (gauntlet/refs/stage/)

- **Why the inside was a void.** Each tunnel was bored 3.2 m back, through the
  backdrop that stands 1.3 m behind the rings, so its far end was hidden behind
  the backdrop. `PORTAL_RECESS_DEPTH` is now 1.26: the tunnel ends just in
  front of it.
- **The lattice.** A lit, pale lavender perforated sheet closes each tunnel
  (`entrance_set.paint_tunnel_lattice`, `tunnel_lattice.png`), seen through
  the ring as in `dynamite_portals_close.jpg`.
- **LED bars with depth.** The flat fan painted in the ring's plane is now 11
  bars per tunnel from the outboard wall at the ring, back and in toward the
  lattice: a fan head-on, receding at three-quarter.
- **Two-tone rings.** Each ring carries a gradient along the tube (west blue →
  violet → magenta, east orange → amber → magenta) on authored UVs, 16-sided.
  The emission colour is black: Godot ADDS the texture to it, and white had
  rendered both rings plain white.
- **Spill.** A shadowless, haze-free light inside each tunnel in its ring's
  colour, and a row of four blue LED pods on the deck outboard of each ring's
  foot (out of the walking line).
- Tests: the tunnels end in front of the backdrop, the rings carry their
  gradient UVs and textures, and both tunnel lights exist.
  Before/after: `gauntlet/refs/stage/review/tunnels_before_after.jpg`.

## Round: the match against 2K26 (gauntlet/refs/match_aaa_plan.md)

- **Stop motion, found and fixed.** At the bell the mixer goes back to the
  60 Hz physics tick, because gameplay reads bones there. On a 120 Hz display
  every match pose was therefore held for two frames: one man's hand held on
  111-118 of 240 frames (`tools/probe/motion_cadence -- --match`).
  - The Inertializer now draws the animation layer between the last two tick
    poses by the interpolation fraction (`interpolate_pose`), and the grip IK
    targets are drawn the same way. The tick pose under it, and with it the
    replay, is unchanged.
  - Held frames: 0/14. The 14 are a hold whose hands really are still.
  - The probe also had a bug: it read the bone mid-frame. It now keeps each
    frame's last drawn value.
  - Hit-stop now fires only at the top of the scale (2 ticks); it had frozen
    the picture on every cross.
- **Wrestling strikes, not boxing.** Every strike starts and ends on READY
  (open hands), not a fists-up guard. Contact frames are unchanged and the
  contact points were re-measured.
  - The worked right hand (`Strike_Forearm`): load, step, turn, round to the
    jaw, across the body.
  - A worked left (`Strike_Jab`).
  - A kick to the gut with the kicker over it (`Strike_Kick`).
  - A big boot that steps through (`Strike_Kick_Heavy`).
  - Roman's new gut punch (`strike_gut_punch`).
- **Selling.** The hit reactions end hurt (`HEAD_HURT`, `GUT_HURT`).
  - Left alone, he sells for `SELL_TICKS` more (`Sell_Head`, `Sell_Gut`). HIT_REACT
    keeps its 20 ticks, so the frame data is unchanged.
  - An AI man waits out his sell; a player's input cuts it.
  - The third blow inside a sell rocks him (STUNNED).
- **Strings.** Within `STRING_WINDOW_TICKS` of a landed strike the next is light
  again, and the third is his heaviest.
- **Camera:** shakes only on big blows.
- Tests: `test_selling.gd`, `test_inertializer` (between-tick drawing), and
  `test_hit_flinch_and_life` (only the biggest blows stop the picture).

## Round: the five 2K26 moves, the face-off camera, the pause menu

- **Superman Punch into the Spear** (`finisher_superman_spear`, beside Roman's
  Spear).
  - It is stitched from the two authored moves: the punch lands, the man
    staggers, Roman backs into his crouch, and then the Spear.
  - The root fit is composed from the two moves' own fits. The fit tool's
    refit of the combo drifted by up to 61 cm, and it refits every move, so
    only the new moves' entries were merged in.
- **Cross Rhodes from behind** (`finisher_cross_rhodes_behind`, beside the
  Cross Rhodes): Cody circles round the rocked man, hooks the head from
  behind, and the drop follows. Both finishers pass PairClearance.
- **Roman's corner clotheslines** (`strike_corner_clothesline`,
  `WrestlerController.corner_strike_move`): this is his strike at a man
  trapped in the corner.
- **Cody's top-rope moonsault** (`TopRopeSpot`). He climbs (Corner_Climb), steps
  onto the top rope with his arms out for balance (Top_Rope_Step), flips onto
  the man (Moonsault), and the referee's cover follows. It plays once a match,
  on a man down where a corner suits the dive.
- **The possum attack** (`PossumSpot`): Roman, down, sweeps the legs of the man
  standing over him, and both go down. Once a match, AI only.
- **Springboard Cody Cutter**: DiveSpot's other ending, on odd seeds.
- **Face-off camera** (2K26 270-306 s):
  - Two held shots in place of the 135 mm eye cuts and the 24 mm hero shot.
  - The corner intros are now held waist-up mediums.
  - A camera key lights the man in his corner.
  - `motion_cadence -- --faceoff`: heads drawn on every frame.
- **Pause.** Escape during a match pauses it: Resume, Restart Match (from the
  bell), Title Screen (Quit on desktop). The post-match menu already offered
  Rematch, Change Wrestlers, Title Screen and Quit.
- Tests: `test_2k26_moves.gd`, `test_pause_menu.gd`, and the face-off shot
  lengths in `test_entrance_cameras.gd`.

## Round: Roman's face to 2K26 (gauntlet/refs/characters/review/roman_face_before_after.jpg)

The owner's ask: Roman's brows, eyes and features against the 2K26 model.
His head albedo is a reconstruction (only the source's green channel
survived), so it was one flat orange tint with every baked crease at full
depth and a pale peach mouth.

- **`paint_skin`** (`tools/assets/build_roman_hair_alpha.py`), run right after the rebuild:
  - **Wrinkles:** the crease band is softened to 45%; pores are kept at 90%.
  - **Skin zones:** warm cheeks and nose, deeper eye sockets. Each zone is placed in the head's 3D space and carried to texture space through the UVs.
- **Lips:**
  - Deeper and browner in the albedo.
  - Matte in `head_rm` (roughness 0.80): under the overhead key the lower lip read pale peach.
  - Measured on the face_shot render, the lower lip's brightest band went from 223 to 158.
- **Brows:** a fifth heavier, darker and denser.
- **Gates:**
  - New test `test_lips_are_deeper_than_the_skin`.
  - The build is deterministic: re-running it leaves git clean.

## Round: the owner's Mac playtest (coat, face-off, announcer)

- **Cody's coat flashed on and off through his entrance.** It had two causes, both new with the last build.
  - **Cause one: the bulk.** BodyBulk built his arms and shoulders out by 1-1.6 cm, and the coat, built on the old body, no longer covered them. Rendered, the bulked arms came straight through the sleeves (`gauntlet/refs/characters/review/cody_coat_before_after.jpg`).
  - **Cause two: lag.** The coat was a top-level copy that followed him in `_process`. It read his physics-tick transform and his poses from before the modifiers. His body is now drawn between ticks, so the coat sat up to about 2 cm off it, by a different amount every frame.
  - **Fix:** the coat now hangs under his skeleton and is posed on `skeleton_updated`, like Roman's ula fala. It is bulked with the same table, and its lining is pushed outward with the cloth.
  - **Test:** `test_entrance_coat.gd`.
- **The face-off still felt like quick cuts.** The stare was two shots, but the run-up to the bell was seven shots in 24 s, none longer than 4 s. Measured with the new `tools/probe/cut_log.tscn`.
  - Every hold is now 5-6 s: card, referee check, both corners, profile into the stare, then the over-the-shoulder.
  - That makes about 36 s to the bell, the length of 2K26's.
- **The music dropped too low under Justin Roberts.**
  - The music is no longer ducked. Justin is lifted 7 dB on his own bus into a hard limiter, so he can't clip.
  - The crowd dips only 4 dB, and Master has a limiter for the sum.

## Round: Roman's face shape to 2K26 (gauntlet/refs/characters/review/roman_face_shape_2k26.jpg)

The 2K26 close-ups (`cody_roman_2k26.mp4`, 214-218 s) show a long, lean face: a heavy low brow, hooded deep-set eyes, high cheekbones with hollows, a long straight nose and a long chin. Ours was wide and round.

- **`RomanFaceShape`:** a load-time sculpt. Smooth bumps in his rest space, applied to every mesh at once, so the beard, lashes and teeth stay on the skin they belong to. Normals and tangents are carried through the field's Jacobian.
  - **What moves:** brow ridge forward and down; cheekbones up; hollows in; the side of the face and the jaw narrower; nose bridge higher, nose narrower and longer; chin about 1 cm longer.
  - **Limits:** nothing below y 1.55 moves. The eyeballs stay on their bones, because the lids are placed off those bones.
- **Hooded lids:** they rest at -20° instead of -35° (`RomanModel.LID_OPEN`, `EyeLids.open_angle`).
- **Head width:** `RomanHeadShape`'s head width goes 1.05 → 1.0. It had been set against a broadcast still, and it read round beside 2K26.
- **Test:** `test_roman_face_shape.gd`.

## Round: no title bar or match clock

The owner: "Remove the Dynamite and timer bar from the top of the match screen. I don't want a timer."

- **Removed:** `MatchHUD`'s top-centre broadcast bar, which held the "DYNAMITE · WORLD TITLE MATCH" title, the match clock and the thin crowd meter under it.
- **Kept:** `crowd_lean()` for its tests. The arena's own LED ribbon board is part of the venue and stays.
- **Test:** the clock test is replaced by `test_there_is_no_title_bar_or_match_clock`.

## Round: match flow to 2K26 (gauntlet/refs/match_engine_2k26.md)

Measured with `tools/probe/flow_probe.tscn` on three Roman vs Cody matches: the length was right (7.9 min), but a man was back up in 2.9 s against 2K26's 5-27 s.

- **Down time by what put him there:** 5 s after strikes, 9 s after a power move or signature, 13 s after a finisher (`WrestlerController.DOWN_TICKS_*`). A slam that leaves him lying: 4 s (was 0.75 s).
- **Cover gate:** `MatchReferee.wants_cover` covers after a power move, signature or finisher, or in MatchFlow's finish. Not after every knockdown. The man in control works him instead: up to 4 ground attacks (was 2), and struts more often (0.5 / heel 0.8).
- **Strikes** space out: the AI's strike cooldown goes 40 → 70 ticks.
- **Result (flow_probe, 3 seeds):**
  - median down spell 2.9 s → 6.1 s, longest 13 s;
  - length unchanged (476 s mean);
  - moves per minute stay about 33, because strikes land in strings of three (realistic);
  - one man's control run 2.8 s → 3.8 s.
- **Not yet done:** the staged getup (knees, then feet), picking a man up, and the double-down after a finisher kickout.
- **Test:** `test_match_flow_2k26.gd`. `test_post_match.gd` now sets the knockdown tier (it forces a man down without a real knockdown).

## Round: staged getup, the pick-up, the double-down (match flow, part 2)
- **Getup in stages.** A man who rises on his own now rolls over, gets his wind on
  hands and knees (a breath in, a breath out, a shake of the head), then pushes up:
  `Getup_Staged`, 93 frames / 3.1 s (`GETUP_STAGED_TICKS` 186). It is `Getup_Rise`
  with the hold spliced in at the all-fours key; `Getup_Rise` itself and the fast,
  input-driven rise are untouched.
- **The pick-up.** After two ground blows, if the knockdown does not call for a cover,
  the man in control kneels at the downed man's head and hauls him to his feet
  (`Pickup_Haul` / `Getup_Hauled`, 1.2 s each, `ground_pickup.tres`, no damage). Once
  per knockdown (`picked_up`); the hauled man is left on his feet and hurt, an arm's
  length off. `WrestlerController.can_pickup` / `begin_pickup`, called from
  `MatchReferee._check_for_downed_opponent_action`.
- **The double-down.** When a finisher is kicked out of (not a rope break) the man who
  threw it goes to the mat in the staged getup too (`PIN_ATTACKER -> GETUP` is legal now)
  and the man under it stirs `DOUBLE_DOWN_STIR_TICKS` (1 s) before his own staged rise.
- `flow_probe` seeds 1-2: both matches still end in a pinfall (7.2 and 10.0 min); down
  spells median 7.1 s; pick-ups now part of the control runs. One `GrappleRig.begin`
  assert showed in seed 2 (a grapple started while one was active) -- not seen on seed 2
  before this change, cause not yet traced.

## Round: AAA audit -- animation, lighting, AI, the finish

The owner asked for a full audit to a 2K26 standard: nothing janky or "stop
motion", moves that flow, AI that makes sense, and wins only by a finisher.
Plan: `/root/.claude/plans/quiet-wobbling-alpaca.md`. Everything below is
measured, before and after, on the same seeds.

### The finish (already right; now watched)
- A cover counts only straight after the pinning man's own finisher
  (`MatchReferee._finished`); a tap is always survived. Unchanged.
- `flow_probe` now prints `FINISH ... -> OK/BAD` (the winner's last landed
  move is his finisher) and the move mix. Seeds 1-4: all `OK`.

### No snaps (Phase 1)
- `Inertializer` placement glide: once a tick, at draw time, the drawn hips
  are checked against last tick's (run on at its speed); a jump past 0.15 m or
  0.4 rad -- a thrown man's body turned and moved under him at the hand-off, a
  ground strike whose clip faces the other way -- is carried out of the whole
  body as one rigid glide over 6-18 ticks. `snap()` placements still cut.
- Grip hands travel between holds over 8 ticks (`_hand_grip_over`).
- `transition_pops --abs` (new: true world positions, body included), seeds
  1-2, worst kick per edge: GRAPPLE_HOLD>DOWN 1.28 -> 0.31 m, ground strike
  start 1.13 -> 0.32, GRAPPLE_HOLD>STRIKE 0.50 -> 0.32, grip 0.64 -> 0.43.

### No stop motion (Phase 2)
- `wrestling_clips.py`: AUTO handles (pelvis and legs stay clamped), overlap
  (spine/neck/head trail the pelvis 1-2.5 frames, arms 1-1.5, at most a third
  of a key gap), and `AS_AUTHORED` for the 13 clips whose hands pass close to
  the body or meet another man's wrist.
- Whole-body speed scan of the 192 clips: stop-and-go dips 152 -> 117, dead
  holds 45 -> 8, one-frame snaps 105 -> 24. New gate `test_clip_cadence.gd`.

### Through the mat (Phase 3)
- `MatGuard` (new modifier, after RopeReach): any hand, foot, finger, toe,
  elbow or knee more than 2 cm into the deck (canvas and apron, 3.2 m) is
  swung up about the shoulder or hip -- bisected, so a limb hanging straight
  down is handled -- then bent at the elbow or knee if that is not enough.
- `move_qa` now reads the pose as drawn (it used to read the clip's raw
  output, before every modifier) and skips Roman's `*_stub` tip markers and
  points off the deck. Moves with a joint more than 3 cm into the deck:
  29 (up to 29 cm, Cody's thumb on landings) -> 1 (Cody's elbow on the
  Dragon Twist Cutter, 4 cm). The guard watches every bone under the shoulder
  and hip: Roman's H_Toe_* helpers are not under his foot bone. The audit's
  original "38 of 47" was partly the probe: stub markers, and hands hanging
  off the apron over the floor.

### The AI (Phase 4)
- Working lock-ups: every 5-9 blows the AI locks up to work a grapple or (half
  the time) a power move, capped there (`tie_up_rung_cap`) -- never a signature
  mid-match.
- The charge after a knockdown is rolled (45%, never twice running).
- Signature loop fixed: ripeness now counts the story's damage scale, and a
  signature waits 45 s after the last one (seed 3 threw 15 Superman Punches).
- Finish loop fixed: in the finish, lock-ups go to the man the finish is for,
  and a man with no big move left (`rung` "none") throws no signature or
  finisher off one (seed 4 ran 16+ minutes with 42 power moves and no finish).
- `ACTION_GAP_SCALE` 2.2 -> 3.2, `GROUND_GAP_TICKS` 90 -> 150.
- flow_probe seeds 1-4: all pinfalls off a finisher, 7.3-11.3 min, beat gap
  3.7-4.0 s (was 2.8), grapple+power moves 10-18 a match (baseline seed 1:
  9; seed 3: 1).

### Lighting (Phase 5)
- The pose top light irises in and out over 0.3 s instead of switching.
- The key colour stays: it was cooled as far as the measured mat level allows
  in an earlier round. Most of the 2K26 lighting plan was already built.

### Corrections to the audit
- Strikes can be parried: a seeded, persona-scaled parry exists; the referee's
  "no reversals" note is about the old counter clips.
- move_qa's "every paired move pops" was read before the smoothing ran; as
  drawn, the hand-off pops are the ones Phase 1 fixed.

## Round: the audit's loose ends -- shipped, the last elbow, the beat gap

- **Shipped to main** (ef87a2e); the Mac build (mac.yml run 28) is green and
  on the `mac-latest` release.
- **Cody's elbow on Dragon Twist Cutter (4 cm under -> 0).** He lands with the
  shoulder on the mat and the forearm folded back under him; the least
  shoulder turn that lifted the hand drove the elbow down, and the elbow pass
  cannot lift its own joint. MatGuard's swing now searches both ways for the
  least turn that clears every point it moves (5 degree steps to a quarter
  turn, then bisection), or the turn that leaves the limb highest. move_qa
  --roster: 47 moves, none under the 2 cm give; pops unchanged (mean 0.526,
  max 1.05). New test reproduces the fold and fails on the old guard.
- **Beat gap into the middle of 2K26's 4-6 s.** `ACTION_GAP_SCALE` 3.2 -> 4.0.
  flow_probe seeds 1-4: beat gap 4.4-4.8 s (was 3.7-4.0), 7.7-9.6 min, every
  win a pinfall off the winner's finisher (two each).
- **Mac lighting not measured.** mac.yml exports on an Ubuntu runner; no CI
  machine renders on Metal, so a capture there would only repeat the Vulkan
  numbers. It needs two screenshots from a real Mac (entrance, match), which
  `measure_look.py` can read.

## Round: stage 8 -- the whole show, recorded and reviewed

The master plan's last stage: record the show as a player sees it and review
every section. `tools/capture/show_reel.sh` (above) on seed 7, Roman v Cody
through WATCH: 16:43, 840 frames drawn on Vulkan (llvmpipe), 85 stills in
seven sections and two clips with sound. Fixes first, then what is open.

- **Every match from the menu was cut short.** MatchFlow -- the story clock:
  feeling-out, heat, hope, cut-off, comeback, finish -- counted from when the
  match scene was built, and the entrance director's freeze list predated
  it. The ~5 minutes of entrances spent the first five phases, the bell rang
  in the comeback, and the match was over in 3.6-4.5 min (seeds 1, 2, 3, 7).
  Probes skip the entrances, which is why flow_probe read 7.7-9.6. MatchFlow
  is frozen with the rest: seed 7 4.5 -> 10.9 min, seeds 1-3 7.9-8.6 min.
  Two tests; both fail on the old freeze list.
- **The three-count was filmed from inside a turnbuckle.** The pin camera
  clamped x and z to the ropes separately, so a pin near a corner put it at
  (2.95, 0.8, 2.95), inside the pad: the shot the match ends on was the pad's
  logo from inside. `pin_camera_spot()` also keeps 1 m from every post.
- **The "3" stayed up for the rest of the show** -- replay, celebration,
  rating card, menu (~30 s). It now clears 2.5 s after the decision
  (`MatchHUD.FINISH_COUNT_HOLD`).
- **The gameplay camera stood beside the ring posts.** Its post check only
  asked whether a post was between it and the pair; pushed to the ropes near
  a corner it parked 0.9 m from one with the cap filling the bottom of the
  frame (10:34). `post_beside()` and a finer bearing search
  (`clear_bearing()`) stop it settling there. Measured over the whole match
  with `title_video --positions`: within 0.9 m of a post 11.4% -> 7.7% of
  the time. What is left is transit -- the pair moves, the camera passes a
  post while it pans away (~1 s spells); a wider clearance (1.75 m) only made
  7.0%, so that needs a pan that anticipates, not a bigger number.
- **Rendering undrawn frames was the cost, not the drawing.** With
  `render_loop_enabled` off the RenderingDevice never ends a frame and every
  upload stalls on a flush: 2.7 s an undrawn frame, the same as a drawn one.
  `title_video` switches the 3D off instead (0.03 s), which is what makes a
  sparse render possible at all.
- `mix_sound_log.py`: a stream with no file path wrote an empty field and
  broke the parse.

Checked and not defects: two stills that looked like the referee inside a
wrestler measured 0.92 m and 1.6 m apart (`--positions`); Cody's four straight
wins are the seeds -- `pick_winner` gives him 5007 of 10000 random seeds.

Open:
- **White gear clips under the entrance light.** Roman's wrist tape is 37-39%
  pure white on the stage close-up, Cody's coat trim 13-18% (the opening wide:
  0%). The tape's albedo is a sensible 0.82, so it is the stage exposure,
  which earlier rounds calibrated; not retuned blind.
- **A slow render drifts from its simulation.** The entrance cues follow the
  audio clock and the title waits on threaded loads, so the drawn run landed
  the bell 42 frames later and the finish 74 later -- the match itself ran
  32 frames longer. The match after the bell does not depend on entrance
  length alone (checked on 5 vs 95 entrance ticks, 15 s of match); the rest
  is not yet traced. show_reel.sh cuts from the drawn run's own timeline and
  writes `timeline_drift.txt`.
- The pin and finisher cuts (0.8 m and 0.35-0.4 m, fixed bearings) still
  pass near posts (136 frames); Roman stands and poses beside Cody's
  celebration ~20 s after losing; Roman's eyes read pale in the stage
  close-ups; the known hair and face items stand.
- Mac lighting still needs two screenshots from a real Mac.


## Round: the owner's stage 8 review -- bodies, feet, finishers, Roman

The owner watched the stage 8 clips and flagged what follows; each was traced,
fixed and checked on rendered frames.

- **Cody lay bent into an arch after the Guillotine.** Three causes. The move
  was keyed with Roman sitting back *into* the man, whose prone body lay
  through his lap by ~0.6 m, so the separation hoisted him to waist height;
  the contact pull kept drawing a man on the mat up toward Roman's arm; and
  the grip IK held the head after the clip let go. Roman now sits back away
  from him, lets go as he lands (`attacker_grips_until`), and the pull leaves
  a man lying on the canvas alone (`PULL_MIN_PELVIS`). `test_guillotine_drop`
  fails on the old code (pelvis 0.59 m off the mat, grip held).
- **Every knockdown lay with both knees drawn up** -- on Cody's loose
  trousers a body bent into an arch. SUPINE is legs out, heels down and toes
  up (an explicit ankle: the leg solve's shortest-arc aim leaves a leg lying
  along the mat rolled half a turn, kneecap down; facing the knees to their
  poles in `rig_pose` was tried and doubled the library's limb flips). The
  face-first roll lands the boots and arms on the mat instead of holding them
  tucked. The Drive-By, which only passes through his back on the way up,
  keeps the knees-up pose (`SUPINE_KNEES_UP`). The longer body needed the
  referee's route round it to step clear before going round
  (`ROUTE_STEP`); the whole paired library was refitted.
- **Feet walked on the spot when the men walked into each other.** A blocked
  walker's legs show the stance after 6 stalled ticks, presentation only
  (`test_blocked_feet`).
- **Aubrey stood beside Cody's corner poses.** Her waiting spot is on the
  other side of the ring from the entry corner.
- **The Cross Rhodes did not read.** From behind, the hook went to face-down
  in four drawn frames. Re-timed against 2K26 (raw footage 494-500 s): the
  hook held, the leap and drop over ~0.4 s, the man landed beside Cody rather
  than across his lap. The finisher camera cuts on each move's own impact
  (the Spear's used to land inside the close-up) and opens on a two-shot,
  over Cody's shoulder for the from-behind version. `paired_shot --bare`
  shows any paired move on two mannequins on a gridded floor; it found
  that the probe needs `--fixed-fps 60` to be on time at all.
- **The Spear** leaves the mat at the drive, the man reacts (rocked, finds
  him, braces too late), and the back-off is quicker with the crouch held.
- **Through the ropes** is on a wide, locked-off shot (`rope_wide`), on the
  same side of the line as the ringside shots either side of it.
- **Roman, toward 2K26** (`gauntlet/refs/raw` 190-218 s):
  - the tribal ink rebuilt near-black and crisp
    (`tools/assets/build_roman_tattoo.py`), and black fingerless gloves with
    a white print painted over the hands in the same pass;
  - a muscle normal map, which the body never had
    (`tools/assets/build_roman_muscle.py`, laid out from landmarks);
  - the face sculpt pushed further and contour shading painted on as vertex
    colour off the same landmarks; a little more wet in the hair and sheen
    on the body.

## Round: No Holds Barred, phase 0 -- the floor, and the first weapons

- **Pair clearance after the longer downed legs.** Three targeted refit
  passes (never the whole library): the Spear, the corner Spear and the
  Tilt-a-Whirl DDT now clear, and Clothesline From Hell measured clean and
  left the baseline. The Samoan Drop's landing (2.2 cm thigh through hip)
  is baselined -- the root fit cannot move a leg; a knees-up landing key
  will. `test_grapple_rig_placement` now allows for the fitted first key.
- **Fighting outside (NHB only).** Hold into the ropes for a third of a
  second and you roll out to the floor (`ROPE_CROSS`, DiveSpot's clips and
  path); hold into the apron to roll back in. The arena floor and the ring
  base collide; a man outside is held inside the barricade and out from
  under the apron. Nobody reaches across the ropes. Moves on the floor play
  at floor height, along the ring side in the lane between deck and
  barricade. Pins count anywhere; no rope breaks. The AI follows its
  opponent through the ropes (round the corner when it has to) and only
  crosses when it means to. `test_nhb_outside`, `tools/probe/nhb_outside_shot`.
- **Camera on the floor.** Shot from the crowd side looking back at the
  ring, raised over the barricade, and never from the hard camera across the
  ring.
- **Not yet:** the referee still counts from inside the ring (her climb
  through needs her own clips); the AI does not take the fight outside on
  its own.
- **Weapons, first batch** (`tools/blender/weapons/`, shared
  `weapon_kit.py`; every .glb rebuilds byte-identical):
  steel chair (Folded / Open / Bent, the bend in the mesh) and barbed-wire
  chair; baseball bat, barbed-wire bat, inflatable banana (and deflated);
  folding table (Up / Folded / Broken in pieces); trash can with lid (Clean
  / Dented); fire extinguisher and its powder cloud. Procedural PBR
  throughout -- chipped enamel, ash grain and grip tape, galvanised zinc,
  vinyl seams, two-strand twisted barbed wire. Built directly rather than by
  sub-agents: six parallel agents each re-read the repo and rendered every
  pass, and the first six died at the session limit with nothing saved.

### Weapons, the rest of wave 1

Every weapon on the No Holds Barred list is now modelled: 32 new .glb files (33 weapons with Roman's belt)
in `game/assets/weapons/`, one script per family under
`tools/blender/weapons/`, all rebuilding byte-identical, each reviewed in
`tools/probe/weapon_shot` beside the mannequin.

- **Swung** (`swung.py`): baseball bat, barbed-wire bat, inflatable banana,
  sledgehammer, lead pipe, 2x4 with nails, shovel, kendo stick, hockey
  stick, crutch, stop sign, acoustic guitar. Broken / dented states where
  they break: 2x4, kendo stick, banana, stop sign, guitar.
- **Carried** (`carried.py`): trash can and lid, steel steps (and the top
  unit alone), ring bell, cookie sheet, frying pan, briefcase. The belt is
  Roman's existing title.
- **Set pieces** (`set_pieces.py`): table, ladder, thumbtacks (bag and
  scattered), bed of nails, light-tube bundle, barbed-wire board.
- **Sprays and firearms** (`sprays.py`): fire extinguisher and its cloud,
  handgun and its flash, rocket launcher, its rocket and its blast.
- **Whips and fists** (`whips.py`): chain (hanging and wrapped round the
  fist), weight belt, brass knuckles.
- **The review probe** now has a studio sky: without anything to reflect,
  every metal rendered black there, which said nothing about the arena.
  `--yaw` turns a weapon to the camera.

Next: the weapon runtime (pick up, carry, hit, throw, break, from under the
ring; the weapon wheel) and the animations for each family.

### Weapons, steps 1-3: in his hands, under the ring, and swung

- **Step 1, the weapon in the world** (`game/core/weapons/`): `WeaponDef`
  and `WeaponCatalog` (all 33 as code, so it diffs), `WeaponActor` (held,
  thrown on a deterministic 60 Hz arc, on the floor, set up, dented,
  broken into seeded pieces, firing its effects), `WeaponStock` (each
  apron's stock, restocked after 45 s). `WeaponGrip` is a skeleton
  modifier: his right hand onto the weapon's grip with the fist turned to
  it, the left onto `grip_l` for two-handed weapons, and a carry pose per
  weapon (bat on the shoulder, gun at low ready, chair in front).
- **Step 2, getting one** (NHB only): hold WEAPON (U / pad 9 / touch) by
  an apron outside and he kneels and rummages while the match runs on.
  The wheel is two rings, the six families then that family's weapons
  fanned round its slice, with a rendered icon each
  (`game/assets/weapons/icons/`). Let go on one and he pulls it out. THROW
  (I / pad 10) throws it at the other man, grapple drops it or sets a set
  piece up, and he loses it when he is put down.
- **Step 3, the animations.** Eleven body clips in `wrestling_clips.py`
  ("No Holds Barred weapons"): overhead, side, thrust, whip, chop, aim,
  throw, rummage, retrieve, pick up, set up, retimed in `strike_recipes.gd`
  to each swing's timing. The weapon's own path through each swing (load,
  contact, follow-through) is keyed in `WeaponCatalog.SWING_PATHS` off his
  chest and set by `WeaponGrip`, which puts both hands on it, so a chair
  shot lands the chair's flat on him whichever chair it is. The gun aims
  and kicks, the extinguisher is pointed and sprays where he faces, the
  rocket flies nose-first and blows up on the man. The tacks and the bed
  of nails are laid down rather than swung; the sledgehammer is now an
  overhead.
- Reviewed on the bare floor (`tools/probe/weapon_hold_shot --bare
  --swing`: three frames of each of the 33). Known: the chain and the belt
  swing rigid.

Next: the set-piece spots (through a table, onto tacks), the AI reaching
for weapons by personality, camera cuts and the hit sounds.

## Round: the crowd -- a wrestling crowd at broadcast level

The owner: the crowd "sounds very quiet and doesn't sound like a wrestling
crowd", before the match and during it; wanted AAA loudness; and nothing paid
for.

- **Measured first.** The bed was an NHL game cut to -18.4 LUFS and played
  at -9 dB: about -27 LUFS, where a game mix sits near -18 -- half as loud as
  it should be, before the outdoor walla made it sound like a car park.
- **Indoor crowds, all CC0** (`tools/audio/build_sfx.py`, CREDITS): TD
  Garden between plays as the bed, a dense arena hall mirrored across it, a
  real lucha libre crowd in Mexico City (its long swells levelled out, its
  yells kept) as the layer the excitement rides, and indoor sports boos and
  cheers. Every loop is cut to one loudness (`CROWD_LUFS`, -16) so the
  numbers in `MatchAudio` are the mix: about -21 LUFS in a quiet minute,
  -15 at full cry. Loops 52 / 41 / 47 s, co-prime. A gentle 3:1 glue
  compressor sits ahead of the master limiter.
- **No generated chant audio.** Synthetic chant and referee-count voice files
  were removed. Match excitement still uses the crowd beds, nonverbal pops and
  gasps, with the referee's count conveyed by the hand slaps.
- **Entrances.** The crowd beds rise with the music; the WHOAs in Cody's
  owner-supplied entrance music remain part of that track. Under the winner's
  music the crowd dips 4 dB, not 10.

### Weapons in his hands (animation plan, phases 1 and 2)

The owner: how would a person actually pick this up, hold it and use it --
no floating, two hands where it takes two. The plan's order: grips, then
pickups, then a swing per real motion (phase 3, next). The chain is wrapped
round the fist; the hockey stick is a slapshot.

- **Grips.** `WeaponGrip` solved the arm for the wrist, so every handle sat
  a hand's length (13 cm) short of the fist. It now solves for the palm.
  Steps and table are carried square in front with a hand each side;
  briefcase, extinguisher, ladder and belt one-handed (both hands to swing);
  the pan hangs at his side; the ladder clear of his body; the belt has
  handles. `test_weapon_grip_contact`: palm to grip for all 33, carried and
  through the swing -- every carry within 3 cm but the table's far corner
  (4); the swings' slips are listed for phase 3 and may not grow.
- **Pickups.** Three lifts by what it is -- one hand bent at the hips, both
  hands, and a squat lift with the feet square -- each deep enough to reach
  the floor. He steps to it (a heavy thing from outside it, on its handles'
  side), his hands reach its grips where it lies, and it eases from where
  it lay into the fist; a heavy one comes up level. It used to jump 30 cm
  to a metre into his hand on one tick; now under 2 cm a tick
  (`test_weapon_pickup`).
- **On the floor.** A dropped or thrown weapon rests on its stable side with
  its lowest point on the floor; the folded table had stood on its edge
  half through the mat.


## Round: blood, Holy shit!, and selling to the size of the hit

The owner: bleed from "the most dangerous weapons", the amount set by the
damage, the canvas stained too, AAA; Holy shit! in place of Holy cow; and
every hit sold to its size and to what the man has left. Blood is on, with
an Off switch ("BLOOD" in the title screen's OPTIONS, or `--blood off`),
at broadcast-heavy intensity.

- **How wrestling and 2K do it, and what we copied.** Blood comes from the
  hardway shots -- chairs, the steps, barbed wire, glass, nails -- and from
  damage piled on a man, never from an ordinary strike. It starts as a cut
  at the hairline, runs in rivulets over the brow, becomes a crimson mask,
  then streaks the neck and chest. It keeps running once open, and it dries
  dark. So does ours (`core/materials/blood.gd`).
- **Damage sets the amount.** Each weapon has a cut weight (barbed wire and
  glass 1.0, nails 0.9, steps 0.7, chair and pipe 0.6, bat 0.45, kendo
  0.2, the banana and the extinguisher 0). Below 0.35 a weapon cannot open
  a man up, only make an open cut run harder. A shot adds its head damage
  x cut x 0.02, doubled as his health runs out: a chair at the bell is a
  cut at the hairline; the same chair late in a war is blood to the chin.
  Landing on the tacks, the nails or the wire board opens his back instead.
- **On him, not floating over him.** A reveal map is baked per skin
  surface from where each texel sits on his body
  (`game/tools/blood/bake_blood_masks.gd`, deterministic), and drawn as a
  pass over the skin (`blood_overlay.gdshader`). The level shown eases up
  over 2.5 s, so it runs rather than pops. The wound is found on the mesh
  at the hairline, not off the head bone (Cody's face sits 9 cm off his
  rig's bone), and the field is evaluated per texel (per vertex, it came
  out in blocks on Cody's low-poly chest).
- **The canvas.** One 1024² stain map over the mat, painted as he bleeds:
  drips while he stands, a pool where he lies, spatter thrown off a shot,
  drag smears. Fresh blood is wet and red; it dries dark over three minutes
  (`core/materials/canvas_blood.gd`). One texture and one pass however
  much a match bleeds, and no decals, so it works on the web build too.
- **Tests:** `tests/test_blood.gd` (8): which weapons cut, barbed wire
  deeper than a chair, a beaten man bleeds more, the tacks open his back,
  it runs and keeps running, Off bleeds nothing, the canvas stays one map.
- **Review:** `game/tools/probe/blood_shot.tscn` renders the faces at each
  level, wet and dried, the backs, and the canvas.


## Round: commentary pipeline, AI footwork, and official gait rates

- **Commentary.** `MatchAudio` now supports match-seeded alternate takes for
  each event and repeatable cues with per-event cooldowns, while keeping
  story calls one-per-match and leaving a short breath between queued lines.
  `assets/audio/commentary/README.md` records how to add uploaded MP3 takes,
  wire event tags and test their triggers. The existing four Tony calls keep
  their current cues; future lines can be added to the arrays without
  changing playback code.
- **AI neutral.** The match AI already gates moves by range, reads strikes,
  chooses tie-ups and signatures by state, covers a downed opponent, and has
  separate weapon logic. Its close-range neutral could still freeze after
  the continuous orbit was removed. A seeded 45% roll now schedules a short
  8–15 tick lateral step during a strike cooldown, after a 42–76 tick pause.
  It keeps the opponent in front and does not add a persistent orbit.
- **Animation measurements.** `motion_cadence` at 120 Hz recorded Roman's
  and Cody's entrance hand and root moving on all 240 sample frames; a
  separate match sample recorded moving head poses on all 240 frames (hands
  held for 1 and 22 frames in the two actors). `gait_audit` measures wrestler
  walking at
  3.13/3.46 m/s against the 3.5 m/s controller speed, and running at
  6.86/6.87 against 7.0 m/s; idle feet remain planted and loop seams are
  closed. This does not support changing the wrestlers' cycle rate.
- **Referee and timekeeper.** On Aubrey's retargeted rig, the generic `Walk`
  clip's planted feet travel at 0.78 m/s and `Jog_Fwd` at 6.04 m/s. Their
  previous playback assumptions (1.3 and 3.0 m/s) made the feet slide against
  the node movement. Both actors now use the measured clip rates, and the
  animation-speed clamp accommodates their 1.4 m/s walk. `ref_stand` and
  `ref_watch` have stationary feet and clean seams. The audit now checks all
  of these cycles and poses.
- **Checks.** The full gdUnit suite passed: 873 cases across 114 suites,
  zero failures. `tools/anim/gait_audit.gd` passes, as do 120 Hz Roman and
  Cody cadence probes. The probes are code-side measurements; a Mac build is
  still required to inspect that machine's actual frame pacing.


## Round: AI set-piece spots beyond the table

- **The gap.** The weapon director already had a table setup/suplex spot, but
  its spot scan required a breakable weapon. That excluded the thumbtacks,
  bed of nails, and barbed-wire board even though their landing damage and
  collision behavior were already implemented.
- **AI and broadcast.** Those three pieces now count as common wild-match
  picks and the AI can line up its paired suplex over them. Their nonbreaking
  landings get a short hard-camera insert in broadcast coverage and play the
  weapon's impact family; the table still gets its break shot and crack.
- **Checks.** Focused gdUnit suites passed: weapon AI (13 cases), set-piece
  landing (8), match audio (33), and set-piece camera (1). The full suite was
  started but stopped in the unrelated referee-actor suite after repeated
  skin-bind diagnostics made that run exceptionally slow; it did not produce
  a final all-suite summary.
- **Next.** The remaining set-piece slice is a deliberate ladder spot with
  paired choreography and its own sell, followed by a rendered review of the
  full weapon sequence.

## Round: owner's New.png visual target, first environment slice

- **Art direction.** The owner's native Mac `Current.png` and enhanced
  `New.png` are stored under `gauntlet/refs/visual_target_2026_10_15/` with a
  measured brief. Framing and canvas brightness are already close. The first
  pass targets textured nearby fans, local light separation, material response
  and aisle depth. Global exposure and ring key energies were retained.
- **Near crowd.** `tools/blender/textured_crowd.py` preserves original Rocketbox
  photographic UVs in five shared 2K atlases, plus UV-following shirt graphics.
  The same 24 seeded floor variants now receive real light through a PBR
  shader. Six-metre MultiMesh sections allow local frustum culling. Far proxies
  retain their existing pipeline. The library totals 144,069 triangles, with
  no variant above 6,024; a second export has an identical SHA-256.
- **Environment.** Added outward audience washes, fixed blue aisle fixtures
  and visible long-side stairs; entrance sweeps remain separate. Ringside pads
  have satin faces, rougher seams and restrained self-light. LED spill varies
  with the artwork, and the steps use neutral metallic diamond plate.
- **Capture and performance.** `tools/probe/reference_look.tscn` records master,
  corner, crowd and body views with actual renderer/adapter metadata.
  `tools/capture/native_reference.sh` runs those views on a Mac and records
  real-time match frame intervals without screenshot writes during the sample.
  Software rendering and fixed-time captures cannot establish native speed.
- **Checks.** 46 crowd/bowl/lighting cases passed. A subsequent 11-case run
  passed the strengthened visual export checks and seven replay round-trip
  checks. Python compilation, shell syntax and `git diff --check` passed.
- **Rendered asset review.** A Forward+ studio sheet verified photographic
  face/clothing UVs and exposed mirrored shirt lettering, which was corrected
  and re-rendered. The actual arena fixtures also light a bounded crowd
  section correctly with screen effects disabled for diagnosis. The cloud's
  complete post-processing result was invalid, so it was not used to tune
  shipping effects. The capture helper forces explicit pixel dimensions and
  distinguishes fixed-time launches using verified process flags.
- **Acceptance remains open.** Full-scene cloud Forward+ captures exceeded
  the host's 8 GB limit; asset diagnostics do not establish a full-scene match.
  No native Mac frame-pacing measurement or AAA-match verdict is claimed.
  `gauntlet/refs/visual_target_2026_10_15/review.md` tracks evidence and remaining
  wrestler/cloth polish. The pre-existing ladder-aerial clearance failure is
  still recorded; the limits were not relaxed.
- **Mac review candidate.** Exported `build/mac/Aegis-reference-candidate.zip`
  separately from the existing Mac build. Its universal executable contains
  both Apple Silicon and Intel architectures. ZIP integrity passed, and an
  actual load from its packed resources found all 24 near-crowd variants and
  five colour/print atlas sets. The archive includes the owner references,
  asset-review evidence and an executable `Review Reference.command` launcher
  for native captures. Export/packaging verification is not a native Mac run
  or a release-ready verdict; the sidecar verification JSON records that.

## 19 Oct — No Holds Barred: ramp, stage weapons, the fight in the ring

- **LED side walls** dimmed again, 0.4 → 0.28 of the video wall's level.
- **Gun and rocket launcher** can come out at any time (the 5-minute lock is
  gone), and there are as many of every weapon under the ring as anyone wants.
- **The ramp works.** `ArenaBuilder.is_match_ramp` had its range back to
  front, so no point was ever "on the ramp" and the barricade stopped every
  walk up it. Men now walk through the barricade gap, up the ramp and round
  the whole deck (its curved flare, `stage_half_width`); thrown weapons,
  set pieces, cover spots and paired moves all stay on the ramp and deck, and
  the AI routes through the gap instead of into the barricade.
- **Stage weapons.** Two new models (`tools/blender/weapons/blades.py`): a
  fighting knife and a sword. The deck carries 16 props laid flat: three
  handguns, two rocket launchers, five knives, three swords, the barbed-wire
  chair and bat, the sledgehammer and the light tubes. They had been seeded
  into a second `WeaponStock` that no wrestler ever searched, so none could be
  picked up; `match_setup` now seeds the wrestlers' own.
- **More of the match in the ring.** A weapon fetched outside is taken back
  in 65% of the time (carried through the ropes or slid under the bottom one
  first), and two men brawling on the floor take it back in after 10–18 s.
  `nhb_weapon_probe` seed 1, 5 minutes: ring 4% → 76%, floor 91% → 7%,
  ramp 4% → 11%, stage 0% → 6%.
- Review: `gauntlet/refs/nhb/review/step1_stage_weapons_ramp_ring.png`.
  Full suite 991 cases green.

## 19 Oct — Rocket pyro ×5, wide on every cue, rocket-launcher damage

- **Pyro is rockets.** Every shell now launches from a mortar (the deck, the
  ramp's edges, the ring posts) on a visible rising trail and opens as a round
  starburst that hangs and fades, not a shower of falling sparks. Flown in
  `EntrancePyro._physics_process`, so a cue replays frame for frame.
- **Five times the pyro.** Every volley is a five-wave barrage; the Dynamite
  open fires 25 rockets; Roman's slam has ten flame units over five pulses
  plus a red-and-white barrage; Cody's WHOA is a ten-wave barrage over the set
  with pairs of rockets down both sides of the ramp. Only a few shells per
  wave carry a light.
- **The camera goes wide for it.** Any pyro cue cuts the entrance camera to a
  wide that frames every burst (`EntranceDirector.PYRO_SET_WIDE_*`, or
  `PYRO_RING_WIDE_*` over the ring) for the barrage's length, then cuts back.
- **Rocket launcher damage** (`core/arena/venue_damage.gd`). 40% of rockets
  go wide (rolled from the match seed) and fly on until they hit something.
  A hit wrecks the piece for the rest of the match: barricade panels, the
  announce desk, the ring posts and steps are cut out of the venue mesh and
  replaced by damaged models (`tools/blender/venue_damage.py` →
  `assets/environment/venue_damage.glb`); the apron skirt and the LED walls
  get a blown hole / smashed patch over them. Rockets into the crowd or a
  screen start fires that burn until the match ends. Every blast leaves a
  scorch mark, and rubble at floor level.
- Review: `gauntlet/refs/nhb/review/step2_rocket_pyro_and_damage.png`.

## 19 Oct — Fires spread; real people holding the signs

- **Fires spread.** A rocket fire no longer stays on its hot spot: every 14 s
  each hit's fire catches the next patch beside it, out to ten patches --
  across the LED wall it hit (smashing and burning that part of the wall as it
  goes) or along the row and up the rows of seats (`VenueDamage._spread`).
  Only one spread fire in three carries a light.
- **Sign fans are real people.** The four sign fans were box figures; each is
  now a textured Microsoft Rocketbox avatar (MIT, as the crowd) on its own
  80-bone skeleton, a different man per seat (`sign_fan_0..3.glb`), posed by
  the same board-lifting IK as before: hands solved onto the board's edges
  every frame, feet planted, spine and head following.
  `tools/blender/sign_fan.py` needs the Rocketbox checkout from
  `fetch_rocketbox.sh`.
- **Fire spreads as one fire.** Each hit's fire is a single sheet of flame and
  smoke (a growing box emitter) whose edges creep across the LED wall or along
  and up the seats, denser and brighter as it widens -- not a row of separate
  fires.
- **Lights Out.** The anything-goes match is billed as a LIGHTS OUT match on
  the select screen and VS card (`MatchRules.LABELS`).
- **Louder crowd.** The crowd layers are +4 dB (`CROWD_MIX_GAIN_DB` 7), the
  recorded chants +7 dB (`CODY_CHANT_LEVEL_DB` +3) and come round about once a
  minute, up to five times a match.
- Weapon review and plan: `gauntlet/refs/nhb/weapon_review.md`.
  Review: `gauntlet/refs/nhb/review/step3_fans_fire_spread.png`.

## 19 Oct — Weapons in proportion, smoother swings, realistic blood

- **Each weapon lands as hard as it is** (`WeaponCatalog.Impact`). A kendo
  stick, pan or belt rocks him -- a heavy stagger, a knee when he is hurt --
  chairs, pipes and wire drop him, the sledgehammer, steps and a rocket wipe
  him out further back and longer, and a blade takes him to a knee, bleeding.
  Swings run at Fight Forever pace (0.78 of their old length, contact kept).
- **Smoother swings.** Measured frame by frame, the swings snapped onto
  contact in one frame and froze in the stance at the end. Re-keyed where
  they lurched (`SWING_INBETWEENS`): 8% smoother overall, the chair 36%, the
  thrust 25%. `tools/probe/weapon_jerk.gd` measures it; the cadence test
  holds the line.
- **Blood looks like blood.** Darker, satin rather than glassy, thin enough
  for the skin to show through, with broken edges; on the canvas a dark pool
  with a lighter soaked halo, and drags that read as a smeared band.
- **The canvas stains where a bloodied man lies**, from any open cut and the
  moment he lands.
- Review: `gauntlet/refs/nhb/review/step4_weapon_review.png`.

## 19 Oct — Shake on big moves, the meter, the belt on the table

- **Camera shake on big moves.** A signature or finisher shakes the camera a
  little on its contact frame (`MatchCamera._arm_impact_shake`), as Fight
  Forever does; the broadcast finisher keeps its own shake.
- **Momentum meter as Fight Forever has it.** The plate's meter colours run
  blue, green, yellow, orange, red and it names the state when it's full:
  SIGNATURE at the signature state, FINISHER! once he has fired up. A taunt
  in the signature state lights the finisher (`CombatSystem.taunted`), a hit
  costs a little momentum, and the same move twice running earns half
  (`CombatSystem.apply_momentum`). Finishers still come from a full meter
  without a taunt.
- **The AEW title waits on the timekeeper's table.** Roman no longer carries
  it to the ring. After the match the timekeeper lifts it, passes it through
  the ropes to Aubrey, and she hands it to the winner, who raises it
  (`TitlePresentation`, run after the replay and celebration).
- **Still to do:** the AI-match finish check is not conclusive (the mannequin
  probe ends on the time cap with no winner, on the committed code as well);
  fire and extinguisher, sound, Cody's face and neck, select-screen portraits,
  ladder dives, the table powerbomb, and the full Fight Forever move library.

## 19 Oct — The LED walls are widescreen

- **The two side LED walls are 16:9** (`SIDE_SCREEN_TOP` 3.05, was 5.65): the
  square 0.92 walls cropped every widescreen clip to a strip. Their width and
  splay are unchanged, so only the top edge moves. `entrance_set.glb` is
  rebuilt from the same constants. The fire spread steps up a wall by a
  fraction of its height (`SPREAD_TALL_HALF`), so a short wall keeps its fire
  inside its edges.

## 19 Oct — Hits that sound like what they are; men who feel them

- **Every strike in two layers** (`tools/audio/build_sfx.py`): the hand or
  boot on skin over a short body thump, each peak-matched before mixing so the
  slap leads. New families: `hit_chop` (open hand), `hit_forearm` (forearms,
  elbows, clotheslines, lariats), and rebuilt `hit_punch` and `hit_kick`.
  `MatchAudio.hit_sound` picks by what lands.
- **Weapons by what they are.** A chair clangs hollow (`hit_chair`), a kendo
  or hockey stick cracks (`hit_kendo`), a trash can or cookie sheet is tin
  (`hit_can`), a sledgehammer lands dead (`hit_sledge`), a ladder rings
  (`hit_ladder`). Tables now crack and splinter from real table-break
  recordings over a body landing on boards (`table_crack`). Six more bumps
  from a wooden-floor body-slam recording. `desk_crash_0` is built for the
  announce desk, ready for the table powerbomb.
- **Pain voices** (`WrestlerVoice`, one per man, at his head). A light blow
  is grunted half the time, a hard one always; a chair or stick draws a hard
  grunt; a blade, a wipeout, a signature or a finisher draws a yell; he groans
  as he lands from a knockdown. Never more than once in 0.6 s, never the same
  take twice running, seeded from the match seed. Roman's voice is pitched a
  little lower than Cody's.
- **A man on fire screams** take after take, a breath between, until Aubrey
  puts him out; the scream fades and he ends on a groan.
- **All CC0**, every recording credited in `game/assets/audio/CREDITS.md`.
  The build is byte-for-byte repeatable. `tools/audio/listening_reel.py`
  renders a listening reel over the crowd bed (−18 LUFS, peaks −2.6 dBTP)
  and the review sheet `gauntlet/refs/nhb/review/step5_sound.png`.
- **Still to judge by ear:** the punches and forearms measure bass-heavy
  (centroid 100–230 Hz), which is in range for game punches.

## 19 Oct — Fight Forever moves, batch 1 (Roman and Cody first)

- **Five new paired moves**, authored on the base rig (`wrestling_clips.py`),
  root paths in `paired_recipes.gd`, fitted (`fit_paired`) and through every
  move gate (pair clearance, pose lint, cadence):
  - **Powerbomb 1** (Roman): head between the thighs, up on the shoulders, a
    beat, thrown down in front. The carry sits a thigh either side of his
    head; the man still sits a little forward of the shoulders, as the Liger
    Bomb's does.
  - **Spinebuster 5** (Roman): lifted chest to chest, a half-turn, driven
    down. Roman crouches over him rather than lying on top — lying on top put
    the bodies through each other and the fit threw the man a metre clear.
  - **Sit-Out Powerbomb 2** (Cody): the same lift, a sit-out under the throw.
  - **Brainbuster 1** (Cody): the suplex lift, a beat, and straight down on
    his head beyond Cody's. No stored fit: the fit pulled him back onto
    Cody's face, so the root path itself carries him over.
  - **Chokeslam 1**: up by the throat and slammed; in the shared big-man pool
    (Kenny and anyone without a moveset), not Roman's or Cody's.
- **Three of ours under their FF names** (`FFMoveLibrary.EXISTING`): Spear 2
  is Roman's spear, Cody Cutter 5 is Cody's standing cutter, Scoop Slam 2 is
  the body slam.
- **Cody and Roman fits** (`FFMoveLibrary.FITS`, `fits_of()`): the library
  moves that suit each man, built or not — what the next batches animate.
- **In their hands:** Roman's power tier gains Powerbomb 1 and Spinebuster 5;
  Cody's gains the Sit-Out Powerbomb, his grapple tier the Brainbuster.
- The heaviest throws let go as they throw (`attacker_grips_until`).
- **13 of 146** library moves built. Review sheet:
  `gauntlet/refs/ff_review/batch1.png`.

## 19 Oct — AI matches told as a story

The owner: "lots of repetition of moves between Roman and Cody, it needs to
apply the expanded moveset ... the flow of the match has to make logical
sense". Researched and measured in `gauntlet/refs/ff_ai_flow.md`.

- **Each move has a place in the story** (`MovePlaybook`). Opening moves
  (strikes, grapples, the body slam) come first; the slams of the middle
  (powerslam, Samoan Drop, Alabama Slam, Powerbomb, Spinebuster) come from the
  heat. The Fight Forever specials (Tiger Driver, Brainbuster, Sit-Out
  Powerbomb) are held for the comeback and the finish.
  - Each move also has a per-match allowance: a special once, a slam twice,
    a grapple three times.
  - Picks are weighted towards what he has used least, and a used-up tier
    falls back to the most ordinary moves, never a second special.
- **The man the phase is for leads** (`MatchFlow.initiative`). Roman leads
  the heat and cut-off; Cody leads his hope spot and the comeback.
  - The other man mostly squares up rather than starting exchanges.
  - Lock-ups lean the same way: the leader mashes faster.
- **Rest holds.** The heel in control turns some lock-ups into a headlock
  held for two or three links. Cody's escape is his hope spot.
- **Strings and resets.** Three strikes, then a 1–2 s reset with footwork.
- **Cody's standard moves.** The body slam and swinging neckbreaker join his
  suplex and the Brainbuster. In measured matches the suplex fell from 15–24
  to 3–6.
- **Finishes that finish.**
  - A man put down by a signature or finisher no longer rises 0.8 s later.
  - A landed finisher always puts him down. Before, one that came soon
    after another knockdown only left him lying for a moment, which could
    not be covered: Roman landed four Spears in seed 2 and never pinned.
  - The AI covers straight off its finisher, with no taunt or strut first.
  - The finish phase starts when a finisher may end the match (420 s).
  - Before this, Roman's Spears were covered after Cody was already up, and
    two seeds in three ran out with no winner.
- **Measured** (`flow_probe --moves 1`, Roman v Cody, seeds 1–3):
  - Every seed has a winner, the one the story picked (Cody, Roman, Roman),
    at 7.1 minutes, each off a finisher.
  - Pace is 26–29 moves a minute, down from 38. That is still above the
    15–20 target, and strikes are still 77–79% of moves.
  - Each Fight Forever move is thrown once.
  - Roman throws 55–63% of the moves in the heat (was 47–53%).
- `flow_probe --moves 1` now also lists covers and rope breaks.

## 19 Oct — The match-up screen: the arena, the names, a loading bar, the music on

The owner: the black card with just the names "stays on the screen for a
while and the music stops. I want the music to continue playing whilst on
that screen ... a slick designed screen ... with their names ... and also a
loading bar". The background is the owner's own Dynamite arena image
(`assets/ui/matchup_arena.jpg`). A generated wide was tried first and then
replaced on request.

- **Why it stuck, measured** (`tools/probe/launch_timing.tscn`):
  - The black card was the stinger's cover, held while the match was built
    underneath in one call: load, make, enter the tree.
  - Then come the arena's first frames, which are the long ones (shader
    compiles).
  - The theme was faded the moment the scene entered the tree, so the card
    then sat there in silence through those first frames.
- **The screen** (`MatchStinger`).
  - The covering band now carries the arena photo, pushing in slowly, graded
    dark toward the foot.
  - The match type sits under a gold rule. Each man's title or nickname sits
    over his name, with VS in gold between them.
  - The loading bar runs along the foot, reading LOADING n% and then READY.
  - Review: `gauntlet/refs/hud/matchup_screen.png`.
- **A bar that moves.** `TitleScreen` builds the match one step a frame under
  that screen: the background loads, then the scene made and dressed, then
  into the tree. The bar fills between the stalls instead of the screen
  freezing on one.
  - The VS card is now a 1.5 s beat. The waiting happens on the match-up
    screen, so its own bar is gone.
- **The music plays on** through the whole load and fades only as the arena
  is revealed (`MatchStinger.revealing`).
  - Measured end to end: the theme stays at its full -9 dB through every
    build stall while the bar climbs 70, 78, 86, 94, 100%. It starts its fade
    on the reveal.

## 19 Oct — Carnage 1: the flaming table

The owner: "build the flaming table, ladder bridge, pane of glass, through
LED wall, and fire breathing". First, the table.

- **Lighting it.** In No Holds Barred, a taunt beside a table standing up,
  empty-handed, sets it alight (`WrestlerController.begin_light`).
  - He holds a lighter flame to the edge of the top. On the action's tick the
    top goes up (`WeaponActor.set_ablaze`), with a whoosh and the crowd
    reacting (`MatchAudio` "ignite").
  - One fire per table.
- **Through it.** A man who comes down through a burning table catches fire
  (`ManFire.ignite`), and the referee's extinguisher run starts as usual. The
  burning top's flames carry onto every broken piece and go when the pieces
  do. A cold table still does not set anyone alight.
- **The AI.** A heel with a table up and the other man down sometimes lights
  it first: rolled once per table, a 60% chance (`WrestlerAI._wants_to_light`).
  He then goes on to line the man up for the suplex through it as before.
- **Flames that read as flames.** The table and the man burning are drawn
  with a flame-tongue sprite (`WeaponActor.flame_tongue`): tall, tapering and
  broken at the tip. Before this, the round dots piled into one white glare
  along a table top, and into a ball over a man's chest.
  - A man's flames now follow his chest bone, so they stay on him when he is
    down instead of hanging in the air where his chest would be standing.
- Review: `gauntlet/refs/nhb/review/carnage_1_flaming_table.png`, made with
  `tools/probe/carnage_shot.tscn --spot table`. Tests:
  `tests/test_carnage_spots.gd`.

## 19 Oct — More crowd chants: O-T-C, the crowd on Roman, This is awesome

The owner sent three chant recordings: "Add OTC! crowd chants during the
match for Roman Reigns, similar to the Cody Rhodes ones, same volume ... fade
in and fade out", then "This is awesome!", then the crowd turning on Roman.

- `tools/audio/build_owner_chants.py` loudness-matches each recording to
  -20 LUFS, the Cody chant's level: they measure -20.2 to -20.3 against
  Cody's -20.6. An offline speech recogniser found no talking in any of
  them, so they are used whole.
- `CrowdChants` now holds several chants and plays one at a time.
  - It has six slots, one about every minute from 20–28 s after the bell.
  - Each slot picks, on the match's seed, a chant whose time has come, and
    never the same one twice running.
  - Roman's two play only with Roman in the match, Cody's only with Cody.
    "This is awesome!" plays anywhere, but not before 150 s.
  - Every chant plays at the Cody chant's +3 dB with the same fade in and
    out, shortened to a share of a short chant. O-T-C is 7 s, so it is heard
    at full for a few seconds instead of fading the whole way.

## 20 Oct — Kenny Omega's entrance video and music

The owner: "Add Kenny Omega entrance video from here" (a Google Drive link).

- **The wall.** `video/kenny_entrance.ogv` is the first 80 s of the owner's
  3:24 video, encoded the way Cody's was. `StageVideo.ENTRANCES["kenny"]`
  crops it to the walls with a 70% band that holds the KENNY OMEGA lockup.
- **The music.** `kenny_entrance.ogg` is the full song cut from the same
  video by `tools/audio/build_entrance_music.py`. It is brought down 1.7 dB
  to Cody's level (-12.0 LUFS).
  - His winner's theme starts at 37 s, where the track lifts after its one
    dip.
- **When it plays.** Kenny walks the generic entrance, which now turns the
  wall over to a man's own titantron when he walks out (`tron_on`) and back
  once he is on his mark in the ring (`tron_off`), as Roman's and Cody's
  entrances do. A man with no titantron is unchanged.
- `tools/probe/entrance_shots.tscn` takes `--wrestlers a,b`. Review:
  `gauntlet/refs/stage/review/kenny_entrance_video.png`.
- The same rights caveats as Roman's and Cody's videos apply
  (`assets/environment/CREDITS.md`).

## 20 Oct — Carnage 2: the pane of glass

- **The piece.** A 1.6 x 0.9 m sheet of 6 mm glass in a steel channel,
  resting across two steel A-trestles with its top at 0.82 m
  (`tools/blender/weapons/set_pieces.py` -> `glass_pane.glb`, deterministic
  across runs). It comes out of the stock carried flat like the folded table
  and is set up the same way, so every table spot works with it.
  - In the hall the glass is mostly clear with a green edge tint
  (`WeaponActor.GLASS_TINT`). The exported 28% opacity read as a milky white
  board under the ring's key light.
- **The break.** It shatters radially from where he lands: 33 shards, small at
  the centre and long daggers out to the frame, plus the four frame bars and
  the two trestles, each its own piece thrown out from the break. Swung, the
  pane goes on the first hit.
- **The blood.** Glass cuts the deepest of anything (Blood `CUT` 1.0,
  `BACK_CUT` 1.0), and going through it is the one landing that also opens
  his face (`Blood.LANDING_HEAD_CUT`). Measured off the review run: head 0.61,
  back 0.66. That is blood down the face and chest, his back cut, and spatter
  on the canvas.
- **Sound and selling.** Two layers of breaking glass over a low crack, and
  the crowd. He sells it with the table's collapsing rebound. The heel AI can
  fetch it (one of the wild picks).
- Review: `gauntlet/refs/nhb/review/carnage_2_glass_pane.png`
  (`carnage_shot --spot glass`).

## 20 Oct — Carnage 3: the ladder bridge

- **Making it.** In No Holds Barred, a ladder set down outside on the floor
  between the apron and the barricade goes across from one to the other at
  his side (`WrestlerController.bridge_span`, `WeaponActor.set_bridge`).
  - It rests 12 cm onto each end, its rails level with the apron and the top
    of the wall.
  - It is not made in the ring, at a corner (no straight run to the wall), or
    at the ramp's gap, where there is no barricade to reach.
  - The AI makes one whenever it sets a ladder down outside. Ringside is only
    2.8 m deep, so that is most of the time.
- **Through it.** A man put down on the bridge folds it under him and goes on
  through to the floor (`WeaponActor.fold_bridge`). The laid-out ladder is
  swapped for a bent one hanging in a V into the gap, its ends still on the
  apron and the wall. He stays down as long as after a table, and sells it
  as the ladder crash. Folded, it is not a set piece any more.
- **The model.** The bent ladder is its own file
  (`tools/blender/weapons/ladder_bent.py` -> `ladder_bent.glb`). It is the
  set pieces' own closed ladder, laid flat and folded 40 degrees each side of
  the middle, so `ladder.glb` is not rebuilt. (Rebuilding it with this
  container's `bpy` does not reproduce the committed bytes; it is
  pre-existing and untouched here.)
- Review: `gauntlet/refs/nhb/review/carnage_3_ladder_bridge.png`
  (`carnage_shot --spot bridge`).

## 20 Oct — Carnage 4: through the LED wall

- **The spot.** In No Holds Barred on the stage, a man Irish-whipped into one
  of the side LED walls goes through its face (`_whipped_into_screen`). The
  stage keeps him out of the walls' toed-back outer ends, so the reach is from
  his chest and up to 0.8 m ahead of it.
  - `VenueDamage.smash_screen` smashes the cabinets in where he hit (the
    rocket's smashed-tile patch), with a shower of sparks and a flash of the
    short.
  - The wall goes dead: black glass over its face, six cabinets left
    flickering at random rates (`_kill_screen`). It stays that way for the
    match.
  - No fire: that is the rocket's.
  - He takes 7 to the head and 13 to the body, goes down, and is cut: the
    cabinets' edges open him up like glass (Blood, `led_wall_crash`).
  - Glass, cabinet metal, the bang of the short and the crowd
    (`MatchAudio`).
- **The AI.** With the better of a tie-up on the stage and the other man's
  back to a side wall, it whips him into it. Rolled once per tie-up on the
  match's seed: 80% for the heel, 55% for the face
  (`WrestlerController.wants_screen_whip`).
- Review: `gauntlet/refs/nhb/review/carnage_4_led_wall.png`
  (`carnage_shot --spot wall`).

## 20 Oct — Carnage 5: fire breathing

- **The torch.** A new weapon, the Fire Torch: a turned hardwood handle with a
  rag wired round its head, charred (`tools/blender/weapons/fire_torch.py` ->
  `fire_torch.glb`, 628 triangles, deterministic). Its own flame burns on the
  head the whole time it is out (`WeaponActor._light_torch`).
- **The spit.** It is a spray (`Swing.SPRAY`, 2.4 m reach in the spray's
  cone), so it is picked up, carried and used the way the extinguisher is.
  - On the swing he breathes the fire: a fireball out of his mouth, over the
    torch and on along where he faces, growing as it goes, with its flash of
    light (`WeaponActor._breathe_fire`) and a roar of flame and the crowd
    (`MatchAudio` "breath").
  - If it reaches the man in front of him, that man goes up (`ManFire.ignite`)
    and the referee's extinguisher run starts as usual.
- **The AI.** It is one of the heel's wild picks, so it comes out of the stock
  in No Holds Barred.
- Fixed on the way: `WeaponActor.fire()` returned early for any weapon with
  no effect state, which would have made the torch a dud.
- Review: `gauntlet/refs/nhb/review/carnage_5_fire_breathing.png`
  (`carnage_shot --spot breath`).

## 20 Oct — One fire style: flame tongues everywhere

The owner: "ensure all the other fire in the game follows this same style, and
not the round balls".

- `ManFire.tongue_pass` is now the one way fire is drawn: a billboard of the
  flame-tongue sprite (`WeaponActor.flame_tongue`), additive and tinted by
  each fire's own colour ramp, with a little lean either way
  (`ManFire.flicker`).
- **Already tongues:** a man burning, the burning table and its wreck, the
  torch's flame.
- **Changed from round puffs or dots:**
  - every rocket fire in the building, on the LED walls, the video wall and in
    the crowd, including the spreading sheets of flame (`VenueDamage._flames`)
  - the entrance flame units (`EntrancePyro._flame`)
  - the lighter flame
  - the fire-breathing fireball
- Smoke keeps its soft round puffs, and the sparks and the extinguisher's
  foam keep their dots: none of them is fire.
- Guarded by `test_every_fire_is_drawn_with_flame_tongues`. Review:
  `gauntlet/refs/nhb/review/fire_style_all.png` (entrance pyro, a screen fire,
  a crowd fire, the fireball).

## 20 Oct — Cody into the ring without the float, his eyes, his neck, and the gun

The owner: "I need Cody's face improved, check his neck, and also review his
entrance animation as it doesn't look smooth. He also glitches from outside the
ring during the entrance to inside the ring." Then: "The gun should only be
available at the end of a match."

**The way into the ring.** Four separate faults, each measured with the new
`tools/probe/entry_contact.tscn`, which logs the lower boot's height over
whatever it stands on and the root's turn rate, tick by tick (run it with
`--fixed-fps 60`).

1. **The steps clip was for a different flight.** `Climb_Steps` had been
   keyed for three 0.36 m treads. The ring's flight is now four tiers with a
   notched platform, and the route had moved with them: 1.54 m along and
   0.95 m up, against the clip's 1.26 m and 0.86 m. His boots missed every
   tread. The clip is re-authored as one boot per tread, 55 frames, from
   `ring_builder.gd`'s own constants (`_entry_geometry` reads them).
2. **The bake squeezed every entry clip back to its old length.**
   `strike_recipes.gd` retimed `climb_steps` to 1.2 s and `apron_step` to
   1.0 s, whatever their authored length. The animation ran ahead of the
   root, so the planted boot drifted 10 cm and then popped. They now play at
   their authored length.
3. **The apron step lifted him onto a box that isn't there.** `Apron_Step`
   stepped 0.24 m up onto an apron that is 0.04 m above the platform. It is
   now three near-level paces. The feet go in close on the apron (±0.07),
   which is only a 0.2 m strip, and he keeps that stance as he turns to the
   ropes instead of the staggered wait stance. The rope step now accounts for
   the 0.10 m rise from the apron to the mat.
4. **The ghost.** At ringside, the stage's follow spot was still at full
   strength and the tron's rim light was still on him from 20 m behind. Up the
   steps that burned his white coat into a glowing figure. Inside the
   barricade (`EntranceDirector._at_ring`), both now behave as they do in the
   ring.
- Clip beats now ease his facing at the walk's turn rate instead of snapping
  (it was a 59° snap at the apron step).
- The travel numbers live once, in `EntranceDirector.CLIMB_FWD` and the rest.
  `wrestling_clips.py` checks them against the ring and stops if they
  disagree, and `test_both_entrances_climb_from_the_stair_foot_to_the_apron`
  checks the route against them.
- Measured result for Cody: the lower boot stays within 2 cm of the tread,
  apron or mat through the whole climb, step and rope.
- Roman shares the route. His rig's wider stance still leaves up to 9 cm at
  moments on the apron, down from 20–30 cm.

**His eyes.** Each eye threw two hard white glints with a bloom halo, which
gave him a glassy stare. The wet film is now thinner and rougher, and the
eyes' reflectance is lower (`CodyModel.EYE_COAT`, `EYE_SPECULAR`), so there
is one small catchlight per eye.

**His neck.** In the WHOA poses, the spine's lean, his arms above his
shoulders and a 22–30° head tilt folded his head down into his traps. The
head tilt in `Whoa_Arms` and `Whoa_Low` is now 60% of what it was.

**The gun waits for the finish.** `WeaponStock.LATE_ONLY` holds the handgun
back until `MatchFlow.finish_allowed()` (seven minutes in): not under the
ring, not off the stage, not off the floor. The wheel greys it out until
then. The launcher is still open from the bell. Guarded by
`test_the_gun_is_only_there_for_the_finish` and
`test_the_launcher_is_open_from_the_bell_and_the_gun_from_the_finish`.

## 20 Oct — Cody's shoulders and back, weapon knockdowns, the ramp spot, the sign, the weapon key

The owner raised six things:

1. "When Cody wins the match and is celebrating, one of his shoulders and arm gets deformed … review this and any other body deformities."
2. Weapon victims "already back up" while the attacker poses.
3. Roman floating into the ring as well.
4. The ramp staying dark mid-match.
5. "How do I trigger" the weapon wheel?
6. The ENDA FEARS OMAR fan holding his sign behind his head.

**Cody's body.** Rendered in his win clips from four sides (`face_shot --body --clips ...`), two faults showed:

- **A caved shoulder.** With his arm raised overhead (`win_arm_raised`, `win_celebrate`, `title_raise`), the deltoid ballooned into a ball and the top of the shoulder caved in. His shoulder is two bones (clavicle and upper arm), carrying a weight transfer from the base mannequin.
  - Fix: `ShoulderHelpers` does for the shoulder what `HipHelpers` does for the hip. It adds a bone per side under the clavicle that turns half the upper arm's swing (through `HipHelpers.scaled_turn`), carrying half the upper-arm weight round the joint. That weight fades out 16 cm down the arm and 8 cm onto the body.
- **A split down his back.** The statue was modelled as a half and mirrored, so its centre line is two copies of every vertex. Each copy had taken its bone weights from its own side of the mannequin, so when his shoulders moved the two halves pulled apart and the crowd showed through his spine. Some copies' normals also faced in, which drew a bright line from neck to belt.
  - Fix: `BodyBulk.mend_flipped_seams` runs first and gives every copy on the centre line one blended skin and one outward normal (745 vertices). The split is closed on the render, and a second pass changes nothing.
- Guarded by `tests/test_shoulder_helpers.gd`: helper bones, weights summing to one, helpers keyed at half the arm and never past it, and the seam mended once with its copies sharing one skin.
- Review: `gauntlet/refs/characters/review/cody_win_body.png`.

**Weapon knockdowns.** A weapon knockdown counted as a plain strike, so after 0.8 s the automatic quick rise stood the man up, mid-pose for the man who hit him.
- `WrestlerController.WEAPON_DOWN_HOLD` now blocks any quick rise after a weapon knockdown: automatic, mashed or fired up. The hold is 200 ticks (3.3 s) for chairs, pipes, tables and glass, and 360 ticks (6 s) for the sledgehammer, the steps and a rocket. Both are longer than any taunt.
- Guarded by `test_a_weapon_victim_stays_down_through_the_attackers_taunt`.

**Roman's way in.** The fix to the entry clips (the steps, the apron, the bake timing, the ringside lighting) is shared, so it is his too. The contact probe has his boots within 2 cm on the steps. On the 0.2 m apron his wider stance still leaves a boot a few centimetres over the canvas edge for a moment.

**The ramp at night.** `RampFollowSpot` puts the entrance's long-throw spot, plus a soft front key, on whoever goes past the ramp's foot mid-match, faded in and out over half a second. It is off during the entrances, which have their own. Guarded by `tests/test_ramp_follow_spot.gd`.

**The weapon key.** In No Holds Barred the controls strip now lists it: `U WEAPON (BY THE APRON)` and `SLIDE / THROW`. "HOLD U · WEAPONS" comes up whenever you stand where the wheel will open: outside, by an apron, empty-handed. On a pad it is LB.

**The sign.** `sign_fan.py` now takes the board low on its side edges (`GRIP_DOWN`) and lifts it 0.24 m higher, so the board's bottom edge clears the fan's crown. Held by the middle of its edges, it could not clear his head with 0.56 m arms from a 1.43 m shoulder. Review: `gauntlet/refs/stage/review/sign_fan_overhead.png`.

## 20 Oct — The three stage screens the same height, a banner across the gap

The owner's call: keep the LED walls 16:9, shorten the centre screen to match them, and close the gap with a banner strip.

- **Centre screen.** It now spans the walls' own height (`SIDE_SCREEN_BOTTOM` to `SIDE_SCREEN_TOP`, read in `entrance_set.py`). It was 0.4 to 5.2 m.
- **Banner.** `build_banner` closes the gap from the screens' tops to just under the video wall's bezel.
  - It is three LED panels on the three screens' own planes (the centre one flat, the side ones splayed with their walls), so it reads as one wall, with a black cabinet behind.
  - Its picture is `stage_banner.png`, painted by `paint_banner`: a dark LED field with the house ribbon art (AEW / DYNAMITE) along a 1 m band at its foot, directly on top of the three screens (the owner: "just above them", not up in the gap), and the set's pink and blue rules either side.
  - It is lit at `STAGE_BANNER_LEVEL` 0.45.
- **The side screens show the whole picture.** They are 16:9, as the clips are, but they used to take the big wall's own vertical crop (66-72% of the frame) and then trim the width to match, so the logo ran off both edges. `StageVideo.mirror_crop` now fits the whole frame to each screen's shape, so a 16:9 clip plays on them uncropped. Guarded by `test_the_led_walls_show_the_whole_frame`.
- The rebuild is byte-identical run to run.
- Guarded by `test_the_three_screens_match_and_the_banner_closes_the_gap`. Review: `gauntlet/refs/stage/review/stage_banner.png`.

## 20 Oct — No banner: the video wall sits right on the three screens

The owner: "I don't want the ribbon LED in the stage area at all, it should just be the large screen and the three LED screens directly below it."

- **Banner out.** `build_banner`, `paint_banner`, the `StageBanner` part, `stage_banner.png` and `ArenaBuilder`'s banner dressing are gone. Everything is recoverable from git history.
- **Video wall down.** `SCREEN_CENTER_RISE` goes from 9.0 to 6.4. The wall's bezel now sits 0.07 m over the LED screens' lip, so there is no gap. The truss, wings and spots follow it, because they all read `SCREEN_CENTER_Y`.
- **Video-intro camera.** `TRON_SHOT_AT` moves back over the barricade to (0, 5.4, -8.0), with FOV 30. Framing the lower wall from the old crane spot put the empty stage centre in a close-up. This angle frames the whole set and keeps the stage centre far off, all through the push-in.
- **Truss check.** `test_stage_wide_clears_the_ring_truss…` passes outright when the camera is past the ring truss and looking away from it. In that case the truss cannot cross the wall, which the render confirms.
- **Unchanged.** The side screens still show the full, uncropped frame (`StageVideo.mirror_crop`).
- **Guard.** `test_the_three_screens_match_and_the_video_wall_sits_right_on_them`.
- **Determinism.** `entrance_set.glb` rebuilt byte-identical on two runs.
- **Review.** `gauntlet/refs/stage/review/stage_screens_no_banner.png`.

## 20 Oct — Roof lamps: a can round each lens, hot only down the beam

The owner: the lights near the top "look a bit 2 dimensional, unrealistic".

- **`LensLook` (new).** A lens shader replaces the flat emissive disc. Brightness follows how squarely the lens faces the camera: `FLOOR` 0.12 edge-on, rising as cos³ to full on the beam axis. The moving head's lens (`LENS_RADIUS` 0.11) also gets a hot white core, a reflector ring and a dark bezel lip.
- **The PAR rows.** They use the same shader with the falloff only, because their lenses are one merged mesh. Before, they were unshaded albedo: identical white ovals from every angle.
- **Housings.** Each roof lamp keeps its can. `FixtureHead` is drawn on every fixture, with yokes and bases still deck-only. `ParCans` comes off `RIG_HIDDEN`. The truss, roof steel and speakers stay hidden, per the 18 Oct call.
- **Stars.** `StarGlints.SIZE` goes from 0.09 to 0.05 and `POWER` from 10 to 30. A star is now the moment a beam looks down the lens, not a sticker on every lamp.
- **Open.** Four large soft glows over the stage end are still there. They are not the beams' haze, the house fixtures or the roof washes: hiding each group left them in place. Still being traced.
- **Guard.** `test_roof_lenses_fall_off_the_beam_and_stars_stay_small`, plus `test_only_the_lamps_show_overhead`, updated for the cans.
- **Review.** `gauntlet/refs/stage/review/roof_lamps.png`.

## 20 Oct — Kenny pass 1: hair over the crown

This is the first step of `gauntlet/refs/kenny_aaa_plan.md`. Gap 1 was the hair: the top of his head was the hair cap alone, a slicked painted helmet, with curls only from the ears back. The sheet shows curly volume over the whole crown, off a part a little to his left.

- **Crown curls.** `kenny_aaa.py` adds `_crown_curls`: 140 clumps, 114 of which land. They grow either side of `PART_X` (0.016, to his left), so the side and back curls stay as they were.
  - Near the part a clump heads back over the crown; further out it turns to the side.
  - Each one turns down under `CROWN_GRAVITY` and stands 30–48 mm off the scalp, clear of the cap.
  - It slides along the scalp only above `CROWN_SLIDE_Z`. Below that, on the shoulders, it drapes the way the old curls do. The first build let strands slide out sideways along his shoulders.
- **Face strands.** `_face_strands` adds 5 loose wet strands a side at the temples, falling in front of the ears to the jaw and clear of the eyes.
- **Refactor.** The card builder is split out (`_curl_cards`) with its random draws in the same order, so the original curls are byte-for-byte the same lines.
- **Budget.** Hair goes from 31.6k to 60.4k triangles, and Kenny from 58.2k to 87.0k: inside the 50–100k hero budget (`references/polycount-budgets.md`).
- **Determinism.** `kenny_aaa.glb` rebuilt byte-identical on a second run.
- **Guard.** `test_curls_cover_the_crown`: curl vertices at the cap's top on both sides of the part. That is 0 and 0 on the old model, about 4k and 4.8k now.
- **Review.** `gauntlet/refs/characters/review/kenny_hair_pass1.png`.
- **Next.** The face shape, the beard (a flat brown block on the jaw today), the skin and the eyes, per the plan.

## 20 Oct — Kenny pass 2: the jaw, the eyes, the brows

This is the second step of `kenny_aaa_plan.md` (gaps 3, 5 and 7).

- **The brown block on his jaw.** The source skin (jartur69's, CC0) has a dark beard painted in, and ours went over it in a darker brown still.
  - `paint_skin` now lifts the source's beard 80% of the way back toward his own cheek tone first. The tone is the median of a band just above the beard line.
  - It then lays fine-grained stubble over it: `BEARD` colour (116, 76, 44), strength 0.8, grain blur 0.45 px.
  - An intermediate (150, 100, 58) at 0.62 sat so close to his skin that the beard vanished.
- **Eyes.** `eye-scale-decr` 0.35 is gone and `eye-height2-decr` drops from 0.4 to 0.1. They were slits; the hood stays in the eyefold.
- **Brows.** (132, 98, 62) at ×1.15, where (104, 78, 50) at ×1.6 made two dark painted slabs.
- **Still open.** The beard is still fainter than the sheet's. The face shape (brow ridge, cheekbones, jaw), skin detail and the cap's slick front are next.
- **Determinism.** Byte-identical on a second run.
- **Review.** `gauntlet/refs/characters/review/kenny_face_pass2.png`.

## 20 Oct — Kenny pass 3: a beard you can see, a heavier face

- **Beard.** `BEARD` goes to (98, 62, 36) at 0.92. Pass 2's beard was still fainter than the sheet's; the lift onto his cheek tone stays, so this is stubble over skin, not the old block.
- **Face shape.**
  - `eyebrows-trans-forward` 0.6 → 1.0, for the brow ridge.
  - `chin-width-incr` and `chin-bones-incr` → 1.0, and new `chin-jaw-drop-incr` 0.25, for the square jaw.
  - `cheek-bones-incr` 0.6 → 0.9.
  - `head-fat-incr` 0.35 → 0.2. The face read soft and smooth.
- **Determinism.** Byte-identical on a second run.
- **Review.** `gauntlet/refs/characters/review/kenny_face_pass3.png`.

## 25 Oct — Kenny pass 4: the hairline

- **What it was.** The pale band over his hairline read as slicked-back hair. It was the shine, not the paint. `KennyModel` gave the cap the curls' stretched hair highlight (`HairLook`), and on a smooth skull-shaped surface under an overhead key that draws one broad pale sheen.
- **The fix.** The cap is now matte roots: `CAP_ROUGHNESS` 0.9, `CAP_SPECULAR` 0.05, no anisotropy. The curls keep theirs.
- **The cap texture.** It is tight dark-rooted coils (`CAP_COILS` 5200) instead of combed-back strands. That alone changed nothing visible until the shine came off.
- **Crown curls.** They now start right at the hairline (`CROWN_SPAN` -0.115).
- **Determinism.** Byte-identical on a second run.
- **Guard.** `test_the_hair_cap_is_matte_roots`.
- **Review.** `gauntlet/refs/characters/review/kenny_hairline_pass4.png`.

## 25 Oct — Kenny pass 5: skin tone and flush

- **Tone.** `SKIN_GRADE` goes from (0.94, 0.64, 0.50) to (0.95, 0.65, 0.57). Blue comes up, so his warmth reads ruddy rather than orange. The sheet is ruddy pink; in game he read orange and waxy.
- **Flush.** `FLUSH` adds Gaussian spots on his nose, the apples of his cheeks and his ears, multiplied toward `FLUSH_TINT` (1.05, 0.84, 0.82). They are placed from 3D position relative to his eyes, as the beard is.
- **Pores.** He already had them (`SkinLook.add_pores` in `KennyModel`).
- **Determinism.** Byte-identical on a second run.
- **Review.** `gauntlet/refs/characters/review/kenny_skin_pass5.png`.

## 25 Oct — Kenny pass 6: hair sized to the reference

The owner: "His hair looks too big. Research Kenny Omega hair and face images for references."

**Reference.** His AEW headshot on Wikimedia Commons ("All Elite Wrestling Executive Vice President - Kenny Omega (headshot)"), with Forbidden Door 2023 ringside photos from the same category. The headshot is not committed; it is reference only. What it shows:
- the hair sits close to his head, about 1.4× his face's width at the ears
- it ends near the jaw at the sides and the collar at the back
- loose wet curls, with dark roots and lengths and blond in the ends and streaks

Ours stood out as a round mass and hung past his shoulders.

**Changes in `kenny_aaa.py`:**

| Setting | Was | Now |
| --- | --- | --- |
| `CURL_END` | 1.36–1.50 | 1.45–1.54 |
| `CURL_STANDOFF` | 22–55 mm | 6–16 mm |
| `CURL_FLARE` | 0.42 | 0.12 |
| `CURL_RADIUS` | 5–11 mm | 4–8 mm |
| `CURL_WIDTH` | 28–44 mm | 22–34 mm |
| `CROWN_SWEEP` | — | more back, less out |
| `CROWN_STANDOFF` | 30–48 mm | 21–27 mm |
| `CROWN_LENGTH` | 0.46 | 0.34 |
| `CAP_OFF` volume | 28 mm | 16 mm |
| `HAIR_ROOT` | — | darker |
| `HAIR_MID` | — | darker |

**Measured on the curl cards** (2nd to 98th percentile):

| | Was | Now |
| --- | --- | --- |
| Width at ear height | 0.42 m | 0.31 m |
| Lowest point | 1.35 m (past the shoulders) | 1.45 m |
| Hair triangles | 59k | 46.5k |

- **Determinism.** Byte-identical on a second run.
- **Guard.** `test_the_hair_sits_close_to_his_head`.
- **Review.** `gauntlet/refs/characters/review/kenny_hair_pass6.png`.

## 25 Oct — Kenny pass 7: hair matched to the reference

The owner: "His hair is far too big. Match it to the reference you found."

**Method.** Pass 6 shortened the hair but left it about 25% wider than his AEW headshot at every height. This pass measured first: hair width as a multiple of head width at three heights, the photo in pixels and the model off `Kenny_Curls` against the body (2nd–98th percentile). The constants were set to the photo's ratios before any render.

| Height | Photo | Pass 6 | Pass 7 |
| --- | --- | --- | --- |
| Forehead | ~1.5 | 1.87 | 1.52 |
| Eye line | ~1.3 | 1.62 | 1.30 (0.249 m) |
| Jaw | ~1.75 | 2.0 | 1.63 |

The top of the hair stays about 3.5 cm over the skull. It still ends at the jaw at the sides and the collar at the back.

**Changes in `kenny_aaa.py`:**

| Setting | Was | Now |
| --- | --- | --- |
| `CURL_STANDOFF` | 6–16 mm | 3–8 mm |
| `CURL_FLARE` | 0.12 | 0 |
| `CURL_RADIUS` | 4–8 mm | 3–6 mm |
| `CURL_WIDTH` top | 22–34 mm | 16–26 mm |
| `CROWN_WIDTH` | 20–32 mm | 16–26 mm |
| `CROWN_SWEEP` sideways | 0.45 | 0.25 |
| `CROWN_OFF` max | 0.08 | 0.06 |

**Colour.** The photo is dark wet lengths with blond through them:
- `HAIR_TIP` goes from (214, 182, 124) to (196, 164, 112)
- the strand-to-strand spread widens to 0.62–1.22 from 0.8–1.2

**Also:**
- **Guard.** `test_the_hair_sits_close_to_his_head` is now under 0.27 m at ear height.
- **Budget.** Hair is 47.9k triangles.
- **Review.** `gauntlet/refs/characters/review/kenny_hair_pass7.png`.

## 25 Oct — Out of the ring over the ropes; whips, the corner and Roman's Spear build

The owner: "Wrestlers climbing out of the ring properly, not teleporting to the floor" and "AI staples: Irish whips, corner and top-rope spots, Roman's Spear build-up, knees, chops."

**Out of the ring.** Going out was `Roll_Out_Ropes`, a hurt man's tumble that slid 1.55 m out and 1.09 m down in 1.5 s, and it played in half that, which read as a teleport.
- **The cause of the speed.** `WrestlerFSM` is a child of the controller (so Godot ticks it) and the controller ticks it as well, so `fsm.ticks_in_state` counts two per physics tick. Every state timed on it runs at half length. The rope cross now keeps its own counter. The global fix needs a retune of everything timed on it, so it is a separate item.
- **The new clip, `Ring_Exit`** (80 frames, 2.67 s, `wrestling_clips.py`): two steps to the ropes, both hands on the top rope; the left hand lifts it as the right leg goes over the middle rope onto the apron; he folds out under the top rope, brings the trail leg over, crouches on the apron and hops down, landing knees bent 0.5 m clear of it.
- **The root follows the clip's own path** (`WrestlerController.RING_EXIT_PATH`, the same table as the clip's), so the body and the root never disagree. He may set off up to 0.25 m short of the keep-in line; the walk to the ropes takes that up, so the climb always lands where the clip keys it.
- **The ropes move.** The top rope is lifted by his left hand and the middle rope pressed under his hips while he goes through (`RingRopes.hold`, as the entrance's step-through does).
- **Guard.** `test_he_climbs_out_without_a_jump`: no root step over 5 cm in any tick, never below the apron while over it, on the floor and clear of the apron at the end.

**Irish whips.** The man whipped into the ropes used to be the one who attacked: his autopilot back off the ropes ran into his own running attack, on the man who had whipped him. Now the whipper meets him, as on television and in Fight Forever.
- **Rebound moves**, a new roster tier (`"rebound"`). Roman: spinebuster, Samoan drop, powerslam. Cody: the dropdown uppercut (his "drops under a charging man") and the powerslam.
- **A paired move** is caught once he is in range. **A strike** is thrown while he is still coming, and he is paced to arrive on its contact frame: the uppercut's 22-tick startup is longer than the run back, and he used to stand in front of it for 12 ticks waiting to be hit.
- **The runner has no say.** The AI does nothing while it is coming back off the ropes; the whipper's AI stands its ground and throws the rebound move.

**The corner.** A whip can go into a corner (`CORNER_WHIP_SHARE`, 40% of whips, for a man with something to do there). He is trapped against the turnbuckle on arrival, the same trap a blow into the corner gives, so Roman's corner clotheslines and corner Spear follow. Cody's corner strike is a new knife-edge chop (`Strike_Chop`, Flair-style).

**Roman's build to the Spear.** With the finish his and the man down, he no longer locks him up for it:
- he backs off 3 m;
- drops into the set-up (`Spear_Setup`, 2.4 s): the canvas pounded twice, the roar, the coil;
- holds the coil until the man is up;
- and runs the Spear into him (`finisher_running_spear`: `running_spear`'s clips with the finisher's damage, counted as his finisher for the pin).

**Checks.**
- **Tests.** `test_irish_whip_rebound.gd` (rebound tiers, the catch, the paced strike, the corner trap), `test_spear_setup.gd` (the hold, the run-in, the AI's stalk), and the ring-exit guard above.
- **The chop's reach** is measured off the clip (`measure_contact_offsets.gd`): the hand 0.595 m out at 1.37 m, on its contact tick (18 of 48).
- **Clip gate.** `wrestling_clips.py` re-pinned after the renders below were looked at.
- **Body-deformation gate.** The first cut of `Ring_Exit` added 7 single-frame limb flips (the gate allows 40 across every clip): the stepping knee was aimed almost exactly where the foot travels over the middle rope, and the rope hand passed just over the shoulder, folding the arm shut. The knee now aims out to his right, as a man hurdles a rope, and the rope hand is held higher and wider. One flip is left, at the first lift of the knee; the library is at 39.
- **Review sheets.** `gauntlet/refs/nhb/review/ring_exit.png` (the exit in the match, every 0.2 s, before the knee re-aim), `ring_exit_keys.png` (the re-keyed step-through, front and side) and `gauntlet/refs/ff_review/staples_chop_spear_setup.png`.

## 25 Oct — Cody's crossbody off the top; a faster opening lock-up

The owner's AI staples list asked for top-rope spots; Cody had only the moonsault, onto a man already down.

**The crossbody** (`TopRopeSpot`, crossbody mode; roster tier `"top_rope_standing"`, `dive_crossbody.tres`):
- **When.** Once a match, as the man Cody put down starts to get up below a corner 1.6–3.0 m away (`MatchReferee._check_for_crossbody`).
- **The climb** is the moonsault's: the walk to the corner, the climb, the step up to the top rope. The man rises meanwhile and is turned to face the corner.
- **The dive** is two new clips, so the spot can carry the root at its own speed in each:
  - `Crossbody_Leap` (16 frames): off the top and twisting, to fly at him sideways, chest first.
  - `Crossbody_Land` (14 frames): rolling onto his chest as they go down.
  - Every flight key is a sample of the one shortest turn from the top-rope stance to the sideways body. Each was solved with `mathutils`, then measured on the posed rig in Blender (head to his left, chest to the man, right side down) rather than guessed.
- **The man** goes over backward in his own `Bump_Back`. The knockdown counts as a power move's, and Cody is face down across him when the referee covers (`MatchReferee.cover_now`).
- **Pose lint** caught the trail boot's toes and the right fingertips going through the mat on the landing; feet and hands now sit higher.
- **Bug found in the render.** Cody lands on top of him, so their two capsules overlapped from the impact on, and the man's own physics pushed him a metre clear before the cover. They now ignore each other's collision from the hit until the spot ends.
- **Guard.** `test_crossbody.gd` covers the roster tier, the corner reach and the whole spot end to end: the man hurt, down and covered, with Cody on him, lying within 0.3 m of where he stood.
- **In a match.** `tools/probe/moveset_tally.tscn` now counts the top-rope spots and, each time the man starts to rise, which gate stops the crossbody. Seed 2: twice Cody was mid-strike as the man rose; the third rise was the crossbody (28 s in), and the match went on to its pinfall.
- **Review sheet.** `gauntlet/refs/ff_review/crossbody.png` (`tools/probe/crossbody_shot.tscn`). The spot's own camera shots run dark in this probe (the moonsault's are the same), so the flight reads in silhouette; the cover is the match camera.

**The opening lock-up, to Fight Forever's tempo.** Fight Forever has no chain wrestling; its tie-up reads in about 0.3 s. Ours opened with one to three 1.8 s chain holds, 3.2 s on average. It is now one hold four times in five and never three (`CHAIN_LINK_WEIGHTS`). The working lock-ups after the opening were already Fight Forever-fast: the 0.4 s tie-up and a 0.3 s read before the move.

## 26 Oct — Cody's running knee into the corner

The owner's staples list asked for knees, and the plan's corner staple offers "corner chops or a running knee". Cody already chopped; he now has both.

**The move** (`running_corner_knee`; roster tier `"corner"`, `running_corner_knee.tres`):
- **The Bicycle Knee's own clips**, played against a man hanging in the buckle, exactly as Roman's corner Spear reuses the Spear's. Its trajectory drives the man back into the pad on the knee (0.60 m), and Cody lands to one side. The man's head snaps back, then he pitches out of the corner onto his face.
- **No reversal window.** A man trapped in a corner cannot counter, as with the corner Spear.
- **The fit** (`tools/anim/fit_paired.tscn`, `FIT_ONLY=running_corner_knee`, two passes) needed no correction: the two bodies never pass through each other. Pair clearance passes.
- **Guard.** `test_corner_spear.gd` now holds both men's corner moves, and a new test plays Cody's knee through to Roman down, hurt and still inside the ropes.
- **Review sheet.** `gauntlet/refs/ff_review/corner_knee.png`, from `tools/probe/paired_shot.tscn`'s new `--corner` option, which stands the defender in the buckle. The knee lands chest-high on Roman, the tallest man; on the reference mannequin it is at the jaw.

**The flurry before the run-in.** The first tally showed the knee pre-empting the chops: Cody was trapped in a corner twice and ran in both times before a single chop. The AI rolled for the corner move on its very first decision. It now needs the man to have taken at least one blow in the buckle (`target._corner_hits >= 1`), which is what its comment already promised: the flurry gives way to the run-in. That holds Roman's lariats-then-Spear too. With three blows allowed before the man escapes, the run-in still comes about 73% of the time.

**In a match** (`moveset_tally`, seeds 2 and 3, both won by pinfall): Roman was trapped in a corner twice; Cody chopped him twice and ran in with the knee once (after his running dropkick into the buckle, which counts as the blow). Cody was trapped four times; Roman threw five lariats and one corner Spear. Cody hit the top-rope crossbody in both matches.

## 26 Oct — Fight Forever library, batch 2: Roman's Oklahoma Stampede and Fireman Carry Bomb; travelling moves stay inside the ropes

The owner asked for authentic movesets and the Fight Forever library tagged to each man. Batch 2 builds three of Roman's tagged fits (`FFMoveLibrary.FITS`). **16 of 146 library moves are now built** (13 before).

**The moves** (clips in `wrestling_clips.py`'s FF section, each built from the nearest lift we already animate, as batch 1 was):
- **Oklahoma Stampede** (`ff_oklahoma_stampede`, 1.9 s). The powerslam's scoop, two running strides with the man across the chest, then the powerslam's fall. It is on Roman's `"rebound"` tier: he catches a man whipped into the ropes coming back, as Hobbs does.
- **Fireman Carry Bomb 2** (`ff_fireman_carry_bomb_2`, 2.0 s). The Samoan Drop's fireman's carry, then the One Winged Angel's swing over the head (the same body keys). Roman stays on his feet and bends with the throw, as in his powerbomb, instead of sitting out. It is on his `"power"` draw.
- **Squatting Samoan Drop** is our Samoan Drop (`FFMoveLibrary.EXISTING`); the library's unbuilt copy is deleted, as batch 1 did for its reused moves.

**The Stampede's trajectory is the powerslam as fitted**, not as authored: its authored keys plus the measured corrections in `PairedFit`. Built from the authored keys alone, the man landed under Roman. Through the run he is carried a little lower and further out than the powerslam's lift, which held him at Roman's head height.

**Three bugs found on the way:**
- **The fitter was fitting the wrong move** (`tools/anim/fit_paired.gd`). Nothing in it resolves the move, so after the clip ends the rig stays active, and the two men, still in a grapple hold, start a move of their own (`grapple_clinch_knee`). The fitter kept sampling through it and filed those separations by clip time into this move's keys. On the Stampede that slid the man 0.8 m along his own length, so Roman ended up holding him by the legs. Measured alone, the carry has no overlap at all. It now records only the move's own clip and stops when it ends. Stored fits are unchanged; any move refitted from now on gets the clean measurement.
- **A move that travels could be played out over the ropes** (`GrappleRig.inside_ropes_shift()`). The rig keeps a move's midpoint 2.0 m from centre, which suits a throw, but the Stampede carries the man 1.5 m. When any root key of a move would cross 2.8 m (the rope line, 3.1 m, less half a body), the frame now slides back in before the move starts. Moves that stay put are untouched. It also fixed the rolling codebreaker in the clearance test: from where that test starts it, the roll took the attacker's root to 3.25 m, the ring keep-in held his body back, and his hands measured 0.54 m off their hold. That is now 0.011 m, and the move leaves `PairClearanceBaseline.GRIP`.
- **The authored bake rejects root keys below the mat.** Copying the powerslam's fitted keys brought in a few negative centimetres for the attacker, every rebake failed, and three fits ran on a stale bake before that was noticed. The attacker's authored heights are zero; the fit adds them back.

**In a match** (`moveset_tally`, seeds 1 and 4, both won by pinfall): Roman threw the fireman's carry bomb once in each match and caught Cody off a whip with the Stampede once. The first tally threw the bomb in neither match (15 power moves, none of them it): unlisted library moves default to stretch-run specials, once a match, and Roman's late power picks fell elsewhere. In Fight Forever it is Luchasaurus's signature as well as his special, so `MovePlaybook` now places it in the middle of the match, once, beside Roman's powerbomb. Cody chopped five times, ran in with the knee once, and hit the crossbody in both matches.

**Review sheet.** `gauntlet/refs/ff_review/ff_batch2_roman.png` (`paired_shot`, Roman on Cody, from inside the ring; from outside, at rope height, a rope crossed every frame). The Stampede scoops Cody, carries him across the chest in stride and drives him down with Roman on top. The bomb takes him up in the fireman's carry, swings him legs-over in front and drives him down as Roman bends with it.

**Gates.** Pose lint, clip authoring (re-pinned), pair clearance, paired poses and moveset, and the body-deformation gate all pass. The Stampede first copied the powerslam's three single-frame limb flips (the kneel's knees aimed straight down sit on the IK's singularity). Its copy now aims the knees forward and takes four frames to stand, not two: flips are back to 39 of the 40 budget. `test_ff_library.gd` holds batch 2's moves built and in Roman's hands; `test_grapple_rig_placement.gd` holds the inside-the-ropes shift.

## 26 Oct — Fight Forever library, batch 3: Cody's Code Breaker and Inverted DDT

Two more of Cody's tagged fits (`FFMoveLibrary.FITS`). **18 of 146 library moves are now built.**

- **Code Breaker 1** (`ff_code_breaker_1`, 1.2 s; Jericho's signature). Out of the lock-up Cody shoves the man off a step, loads, and springs: both knees into the jaw, then down onto his seat as the man goes straight over backward. The spring, knees and seat are the Rolling Codebreaker's own keys, from a standing start instead of the roll. It is in his signature draw.
- **Inverted DDT 1** (`ff_inverted_ddt_1`, 1.6 s; Christian Cage's signature). Cody ducks round the man's left side to his back (the chain waistlock's go-behind, the same root path) and hooks the head under his right arm from behind. Then he falls back: the man is pulled over backward and the back of his head driven into the mat. Cody lands on his back half a body (0.45 m) to the man's side, so the two land side by side rather than one on the other. It is in his grapple draw.
- Both are signatures in Fight Forever, not specials, so `MovePlaybook` places them in the middle of the match, once each.
- **Fitted with the fixed fitter** (batch 2): three clean passes, the leftover correction down to 7 mm and 28 mm. Pose lint, limb flips, pair clearance and the moveset pins all pass. The knees land chest-high on Roman, the tallest man, as the corner knee does.
- **Review sheet.** `gauntlet/refs/ff_review/ff_batch3_cody.png`.
- **In a match** (`moveset_tally`, seeds 1 and 4, both won by pinfall): Cody threw the Inverted DDT twice in the first match. The second came after his other grapples had reached their per-match limits, which is the playbook's least-used fallback. The Code Breaker was not thrown. Cody reached his signature rung once in the two matches, and his first signature is always his own Cody Cutter; his Disaster Kick and Pedigree were not seen either. That is the existing pacing of the signature rung, not the new move. Its mechanics are covered by the gates and the review sheet above.

## 26 Oct — Fight Forever library, batch 4: Roman's Buckle Bomb in the corner

**19 of 146 library moves built.**

- **Buckle Bomb** (`ff_buckle_bomb`, 2.2 s; Brian Cage's signature). It is thrown only at a man hanging in a corner. It uses the powerbomb's lift, shared with Powerbomb 1, but where Powerbomb 1 throws the man down in front, Roman heaves him back the way he came, into the turnbuckles. His back hits the pads with his arms flung over the ropes. He drops onto his feet, knees going, and pitches forward out of the corner onto his face, while Roman backs off a metre to give him room.
- **A corner pool.** Roman's corner tier was one move, `corner_move`. It is now drawn like every other tier (`corner_move_pool`, `_pick_tier_move`), so Roman runs in with either the Spear or the Buckle Bomb. The bomb is a middle-of-the-match move, once (`MovePlaybook`).
- **Fitted clean** in four passes (0.45 m to 24 mm). The fit runs mid-ring and does not model the turnbuckle, so the impact was checked on a render from behind the post: his back meets the pads at about 1.4 s, 62% of the move.
- **Limb flips.** At 2.0 s the face-first fall's roll onto his back had 12 frames instead of its 19, and both upper arms flipped about 128 degrees on the last frame (41 flips against the budget of 40). The clip is now 2.2 s and the count is back to 39.
- **Guard.** `test_corner_spear.gd` holds the bomb in Roman's corner draw and plays it through on Cody in the corner: hurt, down, inside the ropes. `test_ff_library.gd` holds it built.
- **Review sheet.** `gauntlet/refs/ff_review/ff_batch4_buckle_bomb.png`, from the side and from behind the post.
- **In a match** (`moveset_tally`, seeds 2 and 3, both won by pinfall): Roman ran in from the corner once in the two matches, and the draw picked the Spear. One run-in is too few to show the bomb; it is proven by the corner test and the renders. Corner run-ins are rare because they need the man trapped and a blow landed first.

## 26 Oct — Fight Forever library, batches 5 and 6: Roman's Casualty of War; Cody's springboard moonsault

**21 of 146 library moves built.** These are the last two unbuilt fits tagged to Roman and Cody (`FFMoveLibrary.FITS`).

**Casualty of War** (`ff_casualty_of_war`, 1.2 s; on Roman's `"running"` draw, a stretch-run special, once a match):
- **What it is.** Wardlow's special. The library classifies it as a running lariat; a web search found nothing to confirm or describe it, so that classification is the only source. It is built as a *leaping* lariat so it reads unlike Roman's other two: the plain running clothesline, and the Clothesline From Hell, which turns the man over.
- **The move.** Roman runs in with the right arm cocked and leaves his feet a stride out. The arm goes through the neck in the air, he lands crouched over the man, and the man goes straight over backward.
- **The strike is the Clothesline From Hell's.** The first cut keyed the lariat from higher in the air and 0.85 m out. That was beyond the arm's reach, so the solve folded the arm and the fist stayed at Roman's belt; the review sheet showed it. The strike now uses CFH's geometry: 0.75 m from the man, hips and chest turned into the arm, hand at neck height, off a smaller hop.
- **No grip.** The man waiting for it no longer reaches for the runner (`defender_grips_until` 0), and his hands hang at his belt instead of the guard's 0.3 m out in front, where Roman's arm met them before it met his neck.
- **Fitted clean** from scratch in four passes (0.30 m to 9 mm).

**Springboard Moonsault** (`dive_springboard_moonsault`; FF's Springboard Moonsault 3, tagged a fit for Cody):
- **Where it goes.** It is the third ending of Cody's dive spot (`DiveSpot`), off the same spring as the Disaster Kick and the springboard Cutter.
- **The spot.** On the apron Cody turns his back to the ring, hops up backward onto the middle rope, springs off it and backflips in over the top rope. His chest lands on the man standing 1.3 m in (the man's head goes past Cody's hip) and takes him straight over backward. Both are down. Cody pushes back off him onto his knees and stands past the man's head, looking down at him. The cover follows as before.
- **The ending is the seed's.** `DiveSpot.ending_of()` replaces `uses_cutter()`: of the springboard endings a man's dives carry, the match seed picks one, so each comes round in turn (seed mod 3: Disaster Kick, Cutter, moonsault). The library's `EXISTING` maps the FF move to ours, and its unbuilt copy is deleted.
- **The root turns round with him.** For the first time in this spot, the root faces *out*. The flip is about his own right-left axis only, as the top-rope moonsault's is, and he gets up facing the way he came down, so nothing has to unwind. The root is turned half round on the clip's first tick, and the clip's first frame is the apron pose turned half round: the same pixels. The inertializer is told not to turn it out, and the model is held facing the old way until the new clip is on him, as for a man turned round on the mat.
- **Limb flips.** The first build added eight single-frame forearm flips (47 against the budget of 40). They came from elbow poles swung out and back during the turn and on the rope, and from the arms thrown from behind the hips to overhead in two frames at the spring. The elbows now keep the rig's own hanging pole there, and the swing takes six frames. The count is back to 39.
- **Guard.** `test_2k26_moves.gd` holds each seed's ending and plays the moonsault ending through: Roman down, hurt and inside the ropes, with Cody standing clear of him. `test_ff_library.gd` holds it built and in Cody's dive tier.

**No Fight Forever move had ever found its contact family** (`PairedContacts.family()`):
- **The bug.** The table lists library moves by animation id (`ff_oklahoma_stampede`), but the lookup used the file name, and the library files them as `ff/oklahoma_stampede.tres`. So all 13 FF entries were missed. Every hold fell back to the default grip, and every strike drew the attacker's hands onto the man.
- **How it was found.** The Casualty of War's sheet showed the lariat arm held at Roman's belt with its fist in Cody's hand.
- **Why the gates missed it.** The clearance gate resolves families the same way, so it skipped the library's contact checks.
- **The fix.** Library moves now find their family: the lariat's hands are his own, the Stampede holds the legs, and the Inverted DDT holds the neck. Pair clearance now checks their hands against their holds, and passes. `test_ff_library.gd` holds the lookup.
- **The contact pull stays off for library moves** (`PairedContacts.pulls()`), as it has effectively always been. Every library fit was measured without it. Switched on, it dragged the man up to 0.45 m off the fitted path on five holds (the Stampede, the fireman's carry bomb, the Inverted DDT, the One Winged Angel and the Tiger Driver). With it off, all twelve fits measure as before (2 mm to 5.6 cm).
- **Backlog.** Turning the pull on means refitting those holds with it. Separately, the Brainbuster's stored fit is 0.45 m off a clean measurement under either lookup. It was fitted in batch 1, before the fitter was fixed, and needs a refit.

**The review probes were showing the wrong ticks.** Found while reading the first Casualty of War sheet:
- `paired_shot` counted from `GrappleRig.begin()`, which first walks both men onto their marks. For a running move that starts 1.4 m out, that walk takes over half a second.
- Under the software rasteriser a frame takes longer than a tick, so the engine ran up to eight catch-up ticks while each grab was drawn.
- Each frame was therefore some way off its label.
- Both probes (`paired_shot`, `dive_shot`) now count from the clip's first frame. They run one physics tick per frame and draw nothing but the grabs, so a frame shows exactly the tick it is named for. Drawing every tick (`--fixed-fps`) also works, but took over a quarter of an hour without finishing one move.
- Earlier sheets show their frames in the right order, but their time labels are approximate, including the Buckle Bomb's "1.4 s" pad impact.
- `dive_shot` also takes `--seed` (which picks the ending) and `--from`.

**Review sheets.** `gauntlet/refs/ff_review/ff_batch5_casualty_of_war.png` and `ff_batch6_springboard_moonsault.png`.

**Gates.** Pose lint, clip authoring (re-pinned), the body-deformation gate (39 of 40), pair clearance, paired poses and moveset, strike clips, and the dive, corner, rebound, roster and match-story pins all pass.

**In a match** (`moveset_tally`, seeds 2 and 5, both won by pinfall; both seeds pick the moonsault ending): Roman threw the Casualty of War twice in the two matches. Cody reached the dive spot once, and it ended on the springboard moonsault. The Code Breaker was again not thrown. That is the signature pacing problem, which is the next step.

## 26 Oct — Signature pacing: Roman's came off Cody's lock-ups; Cody's waited on the Code Breaker

Measured, not guessed. `moveset_tally` now logs, per man, how long his signature rung is affordable, what holds it back (the man not ripe, the retry wait, or nothing), each signature lock-up he wants, and each signature that lands.

**Before** (seeds 1 and 4):

| | Signature rung affordable | Held by "not ripe" | Free | Signature lock-ups wanted | Landed |
|---|---|---|---|---|---|
| Roman | 649 s | 612 s | 22 s | 6 | **8** |
| Cody | 262 s | 237 s | 21 s | 4 | **1** |

Both men had about the same free time, yet Roman landed eight signatures from six lock-ups, two backbreakers nine seconds apart (inside the 45-second retry wait). Something other than his own signature lock-up was throwing them.

**Cause 1: winning someone else's lock-up threw your signature.** There is exactly one place a signature is drawn: `WrestlerController._pick_hold_move()`, when a man wins a lock-up. It draws the highest tier his meter affords unless the lock-up was capped. The AI caps only its working lock-ups, and copies that cap onto the other man. So when Cody locked up for his power move or his own signature (uncapped), and Roman won it, Roman threw his signature whether Cody was ready to go down or not.
- **Fix** (`WrestlerAI.lock_up_cap()`): an AI that wins an uncapped lock-up draws its signature or finisher only when it would have locked up for one itself (the man ripe and the retry spent, or the finish his). Otherwise it goes no higher than the power move.
- **Scope.** A man on the controller is unaffected.
- **Guard.** `test_grapple_move_selection.gd` holds it: fresh man, power move; beaten-down man, signature; human, signature.

**Cause 2: the Code Breaker's damage held Cody's whole draw back.** The AI only reaches for a signature when the *weakest* one he could draw would put the man down (`_opponent_is_ripe()`).
- **The mismatch.** The library gave the Code Breaker its generic signature damage, 20, beside Cody's own Disaster Kick (26), Pedigree and Cody Cutter (28). So Cody's ripeness was set by a move he rarely throws.
- **Fix** (`build_ff_library.py`, `DRAW_DAMAGE`): a library move placed in one of our signature draws takes that draw's damage. The Code Breaker is now 26, laid out like the Disaster Kick.

**After** (five seeds, all won by pinfall in 7.2 to 8.5 minutes, inside the 8 to 12 minute design):

| Signatures landed | Seed 1 | Seed 2 | Seed 3 | Seed 4 | Seed 6 | Per match |
|---|---|---|---|---|---|---|
| Roman | 2 | 1 | 3 | 3 | 2 | **2.2** (was 4) |
| Cody | 2 | 1 | 0 | 1 | 1 | **1.0** (was 0.5) |

- **Roman** is inside the 2K26 range (one to three a match) in every match.
- **Cody** is inside it in four of five. Seed 3 had none.

**Not met: the Code Breaker was not seen in any of the five.** Cody's first signature in a match is always his own Cody Cutter, by design (`own_signature`), and he rarely gets a second. When he did (seed 1), the draw picked the Pedigree. Jericho hits the Code Breaker as a counter as often as a set-piece. Putting it on Cody's rebound tier (a man coming off the ropes) would show it in most matches, but it needs a running variant of the clip. That is a follow-up, not done here.

**Gates.** Match flow, match flow 2K26, AI match shape, match-loop reachability, grapple move selection, weapon AI, finisher-only wins, match story, FF library and paired moveset all pass.

## 26 Oct — Kenny's Fight Forever set, batch 1: the V-Triggers, and a moveset of his own

**24 of 146 library moves built.** Kenny had no moveset tiers, only his One Winged Angel finisher; he fought with the shared draw. He now has his own (`Roster`, `kenny`): chops, jabs, kicks and the cross; the suplex and body slam; the powerslam and the Tiger Driver '98 (he hits it in his real matches, though it is Cody's in the game); the V-Trigger as his signature; and two V-Triggers and the clothesline on the run. `FFMoveLibrary.FITS` gains `kenny`: his seven FF moves and the Tiger Driver.

**The moves** (`wrestling_clips.py`, Kenny batch 1; each 1.2 s, the knee home at 0.30 s):
- **Running V-Trigger 1** (`ff_running_v_trigger_1`, his special): the Knee Lift's run and plant, then a hop with the knee driven up into the face of a man leaning in, both arms flung back behind him (where Roman's knee lift throws them up). The man goes straight over backward and Kenny stays over him.
- **Running V-Trigger 3** (`ff_running_v_trigger_3`, a signature): the same knee into a man doubled over in front of him. His head is snapped up by it and he goes over backward. `MovePlaybook` makes it a move of the middle, twice a match: it is Kenny's staple, not a stretch-run special.
- **V-Trigger 1** (`ff_v_trigger_1`, his special; Kenny's signature draw): standing. His left hand takes the man's right wrist and yanks him in, bent over his own arm, onto the knee coming up into his face.

**Two fixes, both found on the review sheets:**
- **The knee met the belt.** Keyed with the foot level with the hip, the leg folded flat, and a knee there sits at hip height. The thigh is now driven *up*, with the shin hanging under it and the knee pointed forward-up: the knee is about 0.3 m higher.
- **The man was upright when it landed.** His fall started on the contact frame, so the knee always took him in the chest. Each man now stays bent into the knee through frame 9 and goes over from frame 10. For the doubled-over version Kenny also plants upright: leaning in, his head met the man's a frame before the knee did.
- **Spacing.** The runs are spaced so the knee meets the face: 0.52 m between them for the man leaning in, 0.77 m for the one doubled over.

**Fitted clean** from scratch, three passes each (to 3 mm, 0 and 0). Limb flips stay at 39 of 40.

**Review sheet.** `gauntlet/refs/ff_review/ff_kenny_batch1_v_triggers.png`: Kenny on Cody, one row per move.

**In a match** (`moveset_tally --wrestlers kenny,cody`, seeds 1 and 2, both won by pinfall in about 7.2 minutes): Kenny threw the running V-Trigger 3 four times, the running V-Trigger 1 twice, the V-Trigger as his signature six times (three a match, the top of the 2K26 range), the Tiger Driver twice and the One Winged Angel once, around his chops and kicks.

**Gates.** Clip authoring (re-pinned), pose lint, the body-deformation gate, pair clearance, paired poses and moveset, roster, match story and FF library all pass. `test_ff_library.gd` holds the three built and in Kenny's tiers.

## 27 Oct — Kenny's Fight Forever set, batch 2: the snap dragons and the Powerbomb/V-Trigger combo; Justin, Tony and Excalibur for his entrance

**27 of 146 library moves built: Kenny's Fight Forever set is complete.** Kenny's draws gain:
- the snap Snap Dragon in `"grapple"`;
- the bridging one in `"power"`;
- the combo in `"signature"`, beside the V-Trigger.

**The snap dragons** (`ff_snap_dragon_suplex_2` and `_3`; `wrestling_clips.py`, Kenny batch 2):
- **The setup.** Nothing in this game starts from behind: every paired move comes out of the lock-up, face to face. So both go behind first, by the Inverted DDT's go-behind (the chain waistlock's path round the man's left side).
- **The nelson.** From behind, a full nelson: Kenny's forearms up under the man's armpits, hands locked behind his neck, the man's arms forced up. Kenny's head is beside the man's, 0.18 m to his left, so the man's head goes over beside Kenny's and not into it.
- **The throw.** Kenny falls back with him. The man rides over on Kenny's chest, legs whipped up and over, and is driven down on the back of his neck beyond Kenny's head. He goes on over onto his front and rolls onto his back, head toward Kenny.
- **His turn.** One direction, backward, 0 to 268 degrees in steps of at most 55 in his body's frame: the vertical suplex's turn, reversed.
- **What the 2 and the 3 are in Fight Forever could not be found.** They are built as the two ways Kenny throws it:
  - **2 is the snap** (1.8 s): he lets go at the top, is up first, and turns round to the man.
  - **3 holds on** (2.0 s): he goes up into a bridge as the man lands, keeps him spiked on his neck for a quarter of a second, then drops out of it and gets up.

**The Powerbomb/V-Trigger combo** (`ff_powerbomb_v_trigger_combo`, 3.1 s):
- **Which two moves FF strings together here could not be found.** It is built as the two Kenny strings together in the ring.
- **The powerbomb.** Powerbomb 1 unchanged, started from Powerbomb 1's *fitted* path rather than its unfitted one.
- **The knee.** Kenny slaps his knee while the man gets up doubled over, then runs in with Running V-Trigger 3, both halves at its own spacing.
- **The first cut** brought the man up to one knee. He came up crouched with his head at Kenny's height, and the knee took him in the stomach.
- **Damage and wiring.** It does 18/14/4: at the library's 10/8/2 it would be the weakest signature in Kenny's draw and hold back every signature he has, as the Code Breaker did Cody's. Its hands are Powerbomb 1's, round the waist until the throw.

**A trap in the build.** On the first run `build_paired_poses` wrote nothing, and nothing said so. `paired_poses.tres` lacked the new clips, so the moves played the borrowed fallback: Kenny never left his feet. The fitter fitted that, and returned 0.45 m of corrections. The bare render caught it. Since then, the build log is checked for the line "Wrote … paired_poses" before any fit.

**Fitted clean** from scratch: the snap dragons to 0 and the combo to 3 mm. Limb flips stay at 39 of 40. Two gates caught the combo:
- **Pose lint:** the run's right hand passed through Kenny's side coming out of the knee slap's lean.
- **Clip cadence:** the man sat up in four frames out of a still bump, a snap.

**Review sheet.** `gauntlet/refs/ff_review/ff_kenny_batch2_snap_dragons_combo.png`: Kenny on Cody, one row per move.

**In a match** (`moveset_tally --wrestlers kenny,cody`, seeds 1 and 2, both won by pinfall in about 7.2 minutes, one each):
- Kenny threw Snap Dragon 2 four times and Snap Dragon 3 twice, the combo twice and the V-Trigger four times. That is three signatures a match, the top of the 2K26 range.
- Around them came the running V-Triggers six times, the Tiger Driver once and the One Winged Angel three times.
- The first tally left the snap dragons on the library's default place in the match (the stretch run, once), and the bridging one never came up. `MovePlaybook` now puts both in the middle: the snap twice a match, the bridge once.

**Kenny's voices** (owner-supplied, 26 Oct):
- **Justin's call.** `RingAnnouncer` gains Justin Roberts' call for Kenny ("Making his way to the ring … he is the best bout machine …"). His name is 18.87 s in, timed by the speech recogniser and checked against the loudness, because the recogniser mishears the name itself.
- **Tony and Excalibur.** Tony Schiavone ("Look at him. Just look at the focus in the eyes of Kenny Omega …") follows straight after Justin, then Excalibur ("Indeed, Tony. A man whose big-match resume speaks entirely for itself …").
  - The director names whose call it was (the cue `called_kenny`), and `MatchAudio` queues both lines.
  - They wait in Justin's voice lane, so neither talks over him.
- **Measured at real time** (`tools/probe/voice_lane_log.tscn`):
  - **Kenny walking second:** his call starts as he walks out, his card goes up on his name at 130.1 s, Tony starts at 134.3 s and Excalibur at 149.9 s.
  - **Kenny walking first:** Justin's intro and his 22.7 s call fill the lane past the end of his entrance. Tony and Excalibur are dropped when the next man walks out (`MatchAudio.ENTRANCE_LINES`) rather than played over him. Before that fix they pushed Cody's own lines and call about 10 s late.
- **Kenny never had a name card.** A plain entrance's tracking shot stops at z −21, short of the halfway mark (−19.5) where the card goes up, so the card never came up for him. It now goes up on his name if the name is said in his own entrance, and otherwise on the walk after the cut (`EntranceDirector._card_at`). Walking first, it goes up at 23.5 s, during his walk.
- **Tests.** `test_ring_announcer.gd` and `test_match_audio.gd` hold all of it.

## 27 Oct — Kenny rebuilt on Cody's model; his face, hair and gear to the sheet; an entrance of his own (unverified)

The owner: "Kenny's body isn't good … use Cody's body for Kenny and adjust it to Kenny, eg, skin shade, no Cody tattoos"; "Inspect our Kenny face vs the reference image … much closer … in terms of detail and texture. Also his hair still doesn't match"; "Research Kenny's typical entrance movements and … match our animation of his entrance to that."

**Kenny is Cody's model now.** `KennyModel extends CodyModel` and `kenny_model.tscn` instances `cody_rhodes.glb`:
- **Same rig and clips.** Cody's mesh, rig, animations, eyes and adapter, all already gated against every clip. Kenny is billed at 1.829 m on the 1.837 m mesh. His build is leaner (`BodyBulk.KENNY`).
- **Kenny's look swaps in at load,** through hooks on `CodyModel`: `_body_gains`, `_skin_texture`, `_skin_tint`, `_fix_gear`, `_eye_tone`, `_eye_prefix`, `_add_hair`.
- **Retired:** `kenny_aaa.glb` and its textures, and `tools/blender/kenny_aaa.py`. They are in git history.

**Skin and face** (`tools/assets/build_kenny_textures.py`, deterministic):
- **Tattoos gone.** Cody's three are cloned out: the skull and flag on his neck, "Dream" on his chest, and the ring-finger mark.
- **The face is the sheet's.** Its front head shot is warped onto Cody's head UVs over 34 landmarks (`tools/blender/kenny_face_projection.py`).
  - The photo supplies the colour, flush, brows and beard. Cody's 2048 texture keeps the pores, under a 24-texel feather.
  - On top: procedural ginger-blond stubble, and Kenny's dark roots on the scalp.
  - Cody's painted fringe was showing as a pale band across his forehead below the hair. It is now filled with the forehead skin from just below it.
- **Skin tone took four passes against renders.**
  - **Pass 1:** matched the sheet's photo medians and rendered a brick-red face. The forehead came out (170,65,52) against the sheet's (199,106,92): the arena's warm keys and tonemap push red further.
  - **Pass 2:** went cool and lilac, (156,101,97).
  - **Pass 3:** warm and natural under match light, but much brighter than Cody. On the stage lip his bare chest clipped to white, (254,253,228).
  - **Shipped** (`KENNY_SKIN_TINT` 0.80/0.72/0.66): fairer than Cody in hue (less red over green), close to him in level.
- **Eyes.** Cody's eyeballs, re-coloured (`build_eyes.py`). The first pass's periwinkle iris glowed under match light; see the judge loop below for the fix.

**Hair** (`tools/blender/kenny_curls.py`, deterministic):
- **Built on Cody's scalp:**
  - an opaque matte cap;
  - 520 slicked cards running back off a part left of centre, over the crown and down the back of the skull;
  - 140 curly ringlets falling from behind the ears and round the back, 24 of them framing his face.
- **How the ringlets hang.** Each one falls under gravity and is pushed off his head, neck and shoulders. It never draws in toward the neck faster than 0.3 m per metre of fall, so it hangs from the skull's bulge.
- **Rigging.** All skinned to Cody's bones by height (Head, neck_01, spine_03, and a clavicle share on the shoulders), so the lengths ride the body.
- **Colour.** Dark dirty blond at the root to gold at the tips, varying by ringlet. The first pass went ginger: its tips were too saturated, and the cap's strand ground was near black.
- **Size and budget.** Measured to the owner's earlier "too big": 0.235 m wide at ear height (the guard is 0.27), nothing below 1.43 m. 25.5k triangles.

**Gear** (same script, procedural, onto Cody's gear UVs). Each texel is painted from where it sits on the body, measured off the mesh:
- white marbled tights with scalloped gold-and-black panels down the outer thighs and a gold stripe behind;
- black kneepads with gold scrollwork and rims;
- tall black boots with gold panels. Their tops are painted onto the tights' shins, because Cody's boots stop at 0.36 m.
- a black-and-gold belt;
- Cody's wrist tape cleaned to white.

**Kenny's entrance** (`EntranceDirector._add_kenny_entrance`). **Best knowledge, NOT checked against footage:** nothing of his entrance could be downloaded to measure, and the owner said to go ahead.
- **Timed to "Battle Cry" itself,** measured off the track: about 83 bpm, an onset at 20.8 s, one dip at 35–36 s and the lift at 37.0 s.
- **The opening:**
  - the house dims and his video plays;
  - the cameras cut from the wall to the crowd to the building to the empty stage;
  - he walks out on the 20.8 s onset at his own loose pace;
  - on the lip he takes the building in until the lift.
- **On the lift:** arms thrown wide and head back, with the stage pyro, then a point out to the crowd.
- **The ramp:** down it on the broadcast cut, slapping hands on one side of the aisle, then the other.
- **The ring:** in by the steps, up onto the second rope in the corner with his arms spread over the crowd and the ring pyro, then to his mark.
- **The voice lane now fits inside his entrance** (`voice_lane_log.tscn`, at real time). Justin's call starts so the name lands on his ramp card, and Tony and Excalibur follow in both walk orders:
  - **walking first:** the call at 44.7 s, his card at 64.2 s, Tony at 68.4 s, Excalibur at 84.1 s, all before Cody appears at 123.3 s. Before this, Tony's and Excalibur's lines were dropped;
  - **walking second:** the call at 143.6 s, his card at 163.0 s, Tony at 167.2 s, Excalibur at 182.9 s, all clear of the face-off at 206.3 s.
- **Left out on purpose:** the "Terminator" kneel the crowd claps along to. He does it in the ring before a dive, not in his entrance (Wrestling Inc, 2017).
- **Lighting:**
  - **The house** comes up to Cody's walk level on the stage pyro (`house_walk`). The crowd cutaways went near-black under the dimmed house, so they are now the lit wide and the long lens.
  - **The walk lights are halved for him** (`EntranceDirector.WALK_LIGHT_GAIN`). The follow spot, walk key and camera key were tuned on Cody in his coat and Roman in his vest, and they burn a bare chest white: Cody's measures (254,232,191) where his coat shows it. Kenny, bare the whole way, now shows skin and shading on the lip.
  - **Still to do:** the over-the-shoulder and close shots on the lower ramp leave him dark. They were dark before this change too.

**New clips** (`wrestling_clips.py`):
- **`Kenny_Walk`.** Built on Cody's gait engine, slower (1.1 m/s) and bouncier: a deeper drop, more sway, looser rolling shoulders and wider, later arms.
- **Also:** `Kenny_Walk_Slap_L`/`_R`, `Kenny_Stand`, `Kenny_Stage_Pose` and `Kenny_Corner_Wings`.
- **Cut:** a pointing variant. It added the same two snaps Cody's has and went over the cadence budget.
- **Paired moves untouched** (134 clips).

**Gates:**
- **Tests:**
  - `test_kenny_model.gd` is rewritten for the new build: base-rig bones, skinned meshes, his skin, gear and eyes, the tattoo texels, Cody's groom gone, the slick over the crown, a matte cap, and the hair's size.
  - `test_entrance_director` gains his routine: his walk-out and the pyro land within two ticks of 20.8 s and 37.0 s, and his music outlasts his entrance in either order.
  - In `test_ring_announcer`, Justin's call now lands on his ramp card like anyone's.
- **Blood masks.** Kenny's are re-baked. The baker also moved Cody's by one level and Roman's further; both were left as committed.
- **Probe.** New `tools/probe/model_turnaround.tscn` renders a model alone in 30 s instead of 10 minutes a frame for the match probe, so a texture or groom can be iterated. Close a look on `face_shot`, not on this.
- **Review sheets:**
  - `gauntlet/refs/characters/review/kenny_on_cody_pass1.png`: the sheet against our turnaround, his face under match light, and him in the entrance;
  - `gauntlet/refs/kenny_entrance_review.png`: 18 frames of the entrance on music time.
- **Known gaps for the next pass:**
  - the hair reads darker than the sheet when he is backlit in the ring;
  - the face is still Cody's bone structure under Kenny's skin;
  - only his left wrist is taped (Cody's model has the one wrist piece).

## 27 Oct — Kenny's face, judged in four runs: eyes that don't glow, a beard to the ears, ginger brows, a receding hairline

The owner: "Add an art director judge to critically review Kenny's reference facial details vs ours … score likeness out of 10 … Run this in a loop to a max of four runs." And on the screenshots so far: "The beard on the side of his face doesn't look right … his eyes don't match with the reference. Ours looks glowing and slightly wrong color."

**How it was judged.** Inline, against a fixed rubric (no sub-agent, per the owner's rule): shape 25%, eyes 15%, beard 15%, brows, nose, mouth and skin 10% each, hair framing 5%. Each run rebuilt the textures and curls, rendered `model_turnaround`, and was set against the sheet. The record is `gauntlet/refs/characters/review/kenny_face_judge.md`; the sheet is `kenny_face_judge.png` (reference, runs 1–4, and the eyes under match light before and after).

**Scores:** run 1 **5.7**, run 2 **6.2**, run 3 **5.8** (an overshoot, reverted), run 4 **6.5** out of 10.

**The eyes** (`tools/assets/build_eyes.py`, `KennyModel.KENNY_EYE_TONE`):
- **Measured cause.** Under match light the old iris rendered (73,85,125), 1.7× his sclera (49,39,46) and as bright as his forehead. The sheet's iris sits darker than the white of his eye. The cause was a periwinkle tint on Cody's iris plus a bluer, brighter material tone.
- **Now:**
  - a grey iris with a trace of blue-green;
  - drawn in to 0.9 of its radius by a radial warp. A flat white ring painted over the old rim glowed as a halo;
  - a 1.6 mm pupil;
  - a lighter, warmer sclera with less of the lids' shade;
  - Cody's material tone, a shade warm.
- **Level set under match light** (`face_shot`), not the turnaround's stand-in light. At Cody's iris level the eye, in the brow's shade, fell into the tonemap's toe and rendered black (0,0,5). The shipped tint gives (29,27,37) against a (50,30,31) white: about 0.6, close to the sheet's arena photo.

**The beard** (`build_kenny_textures.beard_masks`):
- **The defect.** It was a polygon drawn on the head atlas. It stopped in a straight edge mid-cheek, short of the ear, and changed character where the photo projection faded out.
- **Now placed in 3D:** each texel's bind-pose point on the head against measured landmarks.
  - A cheek line rises from under the nose to the sideburns, and a neckline runs low under the chin and up to the jaw at the sides.
  - It reaches round to the ear above the jaw's corner and under it below.
- **Drawn evenly** over the photo and Cody's skin, so there is no seam.
- **Short auburn strokes,** about a fifth ginger-blond, over skin shaded by the sheet's chin-to-cheek ratio (0.74, 0.65, 0.66).

**Brows.** Cody's dark-brown brows are taken to the sheet's sandy ginger, each hair by how dark it is against the skin round it. A lash-line pass was tried and dropped: it caught the whole lid and read as more eyeliner, not less.

**Hairline.** Cody's scalp ran flat across the forehead and dropped square at the temples, a helmet. One table (`build_kenny_textures.HAIRLINE`) now gives his soft M, read by both the head texture (bared temples) and `tools/blender/kenny_curls.py` (no cap or slick below it), so they cannot disagree.
- **Run 3:** the line read off the sheet came out at +1 cm at the centre and +2.5 cm at the temples, and bared him nearly to the crown. Near the top of the skull a centimetre of height is a lot of scalp.
- **Run 4 ships half that**, with the bared skin's tone taken from round about so the forehead's creases do not show twice.

**What holds the score at 6.5:**
- **The bones are Cody's.** At matched pupil distance the nose, mouth, chin and face width land close; the longer nose and narrower cheekbones need a mesh change.
- **The skin** is peach where the sheet's face is flushed red, and the stage spots limit how far it can go.
- **The slick over the crown** reads as brushed streaks, not wet curls.

**Gates:** `test_kenny_model` is 16 tests, three of them new or rewritten:
- the eye map is grey, no brighter than the white beside it, and not under 0.6 of it;
- the beard darkens the jaw by the ear on both sides: 0.82–0.84 of the bare cheek, against 1.09–1.10 with no beard;
- no hair cap over the temple corners below 1.79 m.

The tattoo check now samples the lower neck, because a beard hair is as dark as ink. Every Kenny asset rebuilds byte-identical from its script.

**The crowd stripes:** investigated, then cancelled at the owner's word. Nothing of it ships.

## 27 Oct — Kenny's face, loop 2: his face sculpted from Cody's (runs 5–8, 6.5 → 6.9); a shared-Skin fix for Kenny-Cody matches

The owner asked again for the judge loop, to match exactly, so a second loop of four ran on what loop 1 left. Record: `gauntlet/refs/characters/review/kenny_face_judge.md` (loop 2). Sheet: `kenny_face_judge_loop2.png`.

**What loop 1 left is form, not texture.** At matched pupil distance Cody's head already lands Kenny's eye line, nose base, mouth, chin and face width. It misses his hooded eyes under a level brow, full cheeks, hanging nose tip, narrow mouth and flushed colour.

**`KennyFaceShape`** (`game/core/match/kenny_face_shape.gd`) sculpts Cody's head-skin surface at load through the same machinery as Roman's face. `RomanFaceShape.offset`/`sculpt` now take a table of moves, Roman's by default, so Roman is unchanged. It runs from a new `CodyModel._shape_face()` hook, a no-op for Cody.
- **The moves:**
  - upper lids down 2.8 mm and forward onto the eyeball's curve;
  - the brow lower at its outer end, the inner brows up 1.2 mm, out of Cody's resting frown;
  - fuller cheeks and cheek hollows (2.5–3.5 mm);
  - a broader bridge;
  - the nose tip down 1.5 mm;
  - the mouth corners in about 6 mm, by two graded pulls so no vertex crosses another;
  - the mouth-corner crease filled.
- **Mirrored about Cody's real midline,** x 0.004.
- **Left untouched:** the eyeballs, the curls, and everything below y 1.62.

**Texture** (`build_kenny_textures.py`):
- a flush on the cheeks and nose, placed in 3D;
- the nostrils lifted from painted black (luminance 16) to a shadowed brown;
- the face a shade redder, by green only.

**Scores:** run 5 **6.5** (the first moves too small to read), run 6 **6.7**, run 7 **6.8**, run 8 **6.9**.

**Fixed on the way: a shared Skin in Kenny-Cody matches.**
- **The bug.** `HipHelpers` and `ShoulderHelpers` added their bone binds to the model's Skin in place, and the Skin is shared by every instance of a .glb. Kenny is built on Cody's, so in a Kenny-Cody match the second man loaded with binds for bones he did not yet have, and Godot logged "named bind … but Skeleton3D has no bone by that name". The shared skin then collected the binds twice.
- **The fix.** Each model now duplicates its Skin before adding binds.

**Gates:** `test_kenny_model` gains `test_his_face_is_shaped_and_the_neck_is_not`. It checks that the upper lids come down by more than a millimetre against Cody's, and that every move is clear of the neck. The helper, deformation, blood and roster gates are green.

**What is left before "exact":** the mouth is still a little wide, the jaw and chin are Cody's, the flush stops short of the sheet's under the stage spots, and the crown reads as streaks. Past about 7 out of 10 it needs Kenny's own head mesh.


## 28 Oct–1 Nov — Kenny's head, loop 3: his head shape photo-fitted from the character sheet (runs 9–12, 6.9 → 7.3)

Loop 2 ended on "past about 7 it needs Kenny's own head mesh". The owner chose the source: the character sheet. So Cody's head is reshaped to Kenny's by a **photo-fit**, the way face-builder tools work. There is no AI generation and no new asset. Cody's mesh, rig, UVs and every texture stay valid, because only vertex positions move. Record: `gauntlet/refs/characters/review/kenny_face_judge.md` (loop 3). Sheet: `kenny_face_judge_loop3.png`.

**`tools/assets/build_kenny_head.py`** (numpy only; the game never runs it):
- **Landmarks.**
  - 33 front points on the sheet's head shot. They are the face projection's marks plus the nose's wings, each with its matching pixel on a render of Cody's head through a known camera, cast onto his mesh.
  - 12 profile points on the sheet's true profile, matched to Cody's own centre-line profile.
- **The fit.** A camera per photo and a displacement per landmark, solved jointly by regularised least squares:
  - the front shot's perspective is undone (a pinhole 0.75 m off fits it at 2.9 px against 4.4 px for a distant camera);
  - a front landmark and its profile twin share one displacement;
  - the beard comes off each outline as that photo sees it;
  - the face is solved symmetric;
  - the eyes are held where Cody's are; ears, temples and brows only place the cameras.
- **The warp.** A thin-plate spline carries the moves to the face and the mouth's inside. It is held at zero over the scalp (under the curls), round the back and down the neck, and damped round the eyeballs.
- **The bake.** `game/resources/characters/kenny_head_shape.tres` (`KennyHeadShapeData`): rest position, offset and normal change per moved vertex. Byte-identical on rebuild.

**In the game:** `KennyFaceShape.apply` matches vertices to the bake by rest position (within 0.2 mm, since the import compresses positions). It moves them, normals and tangents with them, then applies the hand moves the photos cannot give:
- the hooded upper lids;
- the lower lids, new, up 1.2 mm over the iris;
- under-eye and cheek fullness;
- the mouth-corner crease fill.

Loop 2's brow, nose and mouth bumps are retired; the fit does those.

**What the fit changed:**
- the mouth 3.6 mm narrower a side;
- the nose's wings 2 mm in a side (his nose is about 0.55 of his eye spacing, Cody's 0.65);
- the jaw about 3 mm in at the mouth;
- the subnasale deeper, so the nose projects as his does.

**Texture:** a full auburn moustache (`build_kenny_textures.MOUSTACHE`). The sheet's is the darkest of his face, at 0.59 of the cheek; ours read 0.80 (stubble), now 0.70.

**Fixed: the fit never reached the game.** `KennyFaceShape._index` appended to a packed array read out of a Dictionary. In Godot that is a copy, so every cell of the lookup grid stayed empty and no vertex matched the bake.
- **What runs 9–12 showed.** Loop 2's bumps removed, plus run 12's moustache and lower lids; never the fit.
- **What was misjudged.** Runs 9, 10 and 11 rendered the same head, so the gains scored between them were misjudged.
- **What was true all along.** The fit's own figures are properties of the bake.
- **The fix.** Each cell is stored back after appending: 18,954 head vertices now move, against about 6,500 from the hand moves alone.
- **How it was caught.** The rewritten face test, below.

This work was also restored after the session's container was reclaimed before it was committed. The working tree was rebuilt from the session transcript by replaying its recorded edits. The fit then reprinted its recorded report number for number and rebuilt a byte-identical bake.

**Scores,** as recorded at the time, with the fit missing: run 9 6.8, run 10 6.9, run 11 7.0, run 12 7.2. **With the fit applied, run 12 is 7.3.** On screen at last:
- the mouth 3.5 mm in at each corner;
- a narrower nose with smaller nostrils;
- in profile, the nose projecting over a deeper upper lip;
- no folds or gaps.

The narrower jaw lengthens the face a little, where his reads broad.

**Gates:** `test_kenny_model`'s face test is rewritten for the bake. It checks that:
- the bake loads;
- the neck below 1.575 m is held;
- the eyes are Cody's;
- on the runtime mesh, the mouth corners come in by more than 2 mm and the nose's wings by more than 1 mm. This failed on the unfixed lookup;
- the upper lids still come down.

The helper, deformation, blood and roster gates and the full suite are green.

**What holds it at about 7:** Cody's brow ridge stands out more than Kenny's in profile, and Kenny's chin is carried further forward. A dozen profile points cannot reshape what lies between them. The crown still reads as streaks.


## 1 Nov — Hardcore: powerbombed through a table, through the announce desk, and laid on a table for the dive off the top

The owner asked for every Hardcore item on the backlog. This step closes three:
- **#89, tables.** A powerbomb through a table.
- **#89, the announce desk.** "Lay him on it, powerbomb through, smash and flatten."
- **The table dive.** "Lay him on the table, then dive off the top rope through him." This is a new keyed Blender move.

Review sheet: `gauntlet/refs/nhb/review/hardcore_1_tables_desk_dive.png`.

**Powerbombed through a table** (`WrestlerAI._line_up_input`):
- **Which move.** With a table stood up and the other man nearer it than the suplex spot (1.3 m), the thrower goes past him: the table is ahead, the man between, `POWERBOMB_DROP` (1.48 m) out. That is where a powerbomb's hips cross the table's top, measured with `tools/probe/drop_probe.tscn`.
- **Whose powerbomb.** His own if it is one measured onto a table (Roman's Powerbomb 1, Cody's Sit-Out Powerbomb 2). Otherwise the plain one: Kenny's comes with the V-Trigger knee after it, which a man through a table is past taking.
- **Broke too early: fixed.** A thrown man now comes down on a set piece only once his hips have been lifted 0.5 m above it (`LIFTED_ABOVE`). Bent over for the lift with the table at his back, his hips dipped over its edge at speed, and it broke before he left the ground.
- **Walked away: fixed.** The thrower gives the spot `LINE_UP_PATIENCE` (20 s) before he goes for another weapon. He used to walk away from the table he had just set up.
- **In a match.** `nhb_weapon_probe` seed 8: Cody sit-out powerbombs Roman through the table.

**Through the announce desk:**
- **When.** Both men outside within 4 m of the desk, the desk still standing. It is rolled once a match: 0.8 for a heel, 0.45 otherwise. The landing is along the desk's front, x clamped to ±0.8 m. The powerbomb or the suplex is picked as for a table.
- **The break.** `WeaponStock.desk_under`, then `WrestlerController._land_on_desk`:
  - 6 head and 16 torso damage;
  - he is held down (below);
  - `VenueDamage.break_desk` cuts the desk out and stands the damaged desk under him, shifted along it by where he landed (capped at 0.5 m);
  - the crash sound (`desk_crash`) and the camera's set-piece reaction.
- **For the rest of the match.** The desk stays wrecked, and its bay becomes floor a man can walk into.
- **Throws at the desk.** `GrappleRig` plays a throw in the desk's bay where they stand, square to the desk. It used to slide every outside move into the lane and turn it along the ring side, which threw him away from the desk.
- **The wreck's finish.** The wreck wears the standing desk's materials. Its LED panels are unwrapped mirror-image to the standing desk's: 30 of the 40 faces toward the ring run backwards (measured off `venue_damage.glb`). So the wreck gets its own copy of the print, flipped, and DYNAMITE no longer reads backwards.

**The whole desk collapses** (the owner: "the whole announce table should collapse, not just the middle part"):
- **What it was.** The wreck (`venue_damage.py`, `CommentaryDesk_Damaged`) caved in only round its break. Both ends stood at full height, with the worktop hinged off them.
- **What it is now.** Caved in end to end:
  - each half's body crushed to 16% of its height at the break and 38% at the ends, buckled;
  - both halves of the worktop down on the wreck in a shallow V, its top at 0.43 m (it stood at 0.95);
  - every LED tile fallen forward toward the ring onto what is left of the front;
  - all three monitors off.
- **The shift.** The wreck now slides at most 0.2 m toward where he went through (`DESK_BREAK_SHIFT`, was 0.5). With the whole desk down, a longer slide put its ends out past where the desk stood.
- **Rebuilt with the bpy 4.2 module.** The committed `venue_damage.glb` was first rebuilt from the unchanged script, byte-identical.

**Tony and Excalibur face the ring** (the owner: "facing the wrong way"):
- **The fault.** `CommentatorActor` left them unturned, on a note that their models face −Z. Measured on the export, they face +Z: `commentators.py` builds the front at Blender's −Y. So they sat with their backs to the ring, facing their own chair backs.
- **The fix.** They are turned half round and reseated 0.18 m nearer the desk (`ArenaBuilder.COMMENTATOR_SEAT_Z`), so each torso sits in front of the chair back and the forearms are over the worktop.
- **The test.** `test_commentator_actor` used to pin the wrong rotation. It now checks that each man's head is on the ring side of his torso.

**The timekeeper's table, off to the side** (the owner: "too close to the announce table ... off to the side, not in front of it ... make more room"):
- **Where it stood.** At x 1.0, z 6.4, square in front of the desk.
- **Where it stands now.** Off the desk's +X end with a 0.22 m gap, level with its front, turned so its front faces the ring. He sits behind it, facing the ring.
- **More room.** The desk's bay is wider (`DESK_BAY_FRONT` / `_BACK` 4.6 / 4.0, were 3.6 / 2.4). The sides keep an angle: at 4.6 / 4.2 they ran so near the ring's own sides that `ArenaLighting` gave them LED faces. The riser stays the desk's width (`ringside.py`).
- **No walking through it.** The table now stands between his chair and the ring, so `Timekeeper.go` takes him round its outer end on any walk across it. A test follows him through the entrances' errands and back, and he never crosses it.
- **Props.** The prop slots on the table turn with it.

**Down in the wreck.** Through a table, the desk, a pane of glass or the ladder bridge, a man is now held down 4 s (`THROUGH_DOWN_HOLD`), like a big weapon shot. The quick rise used to stand him up 0.4 s after the desk. Measured: down 4.0 s.

**Laid on a table, then the dive off the top.** This is a new two-man move, keyed in Blender, and a new ending for Cody's moonsault.

**The move** (`table_lay`; `Table_Lay_Attacker` and `_Defender` in `wrestling_clips.py`, 54 frames, 1.8 s):
- **The lift.** The body slam's first 24 frames, shared as the backbreaker shares them. A fix to that lift is a fix to all three.
- **The lay.** The man is carried out over a table in front of the attacker and set down on his back on its top. He ends exactly as `Down_Supine` lies, raised by the table's 0.741 m (`TABLE_SUPINE`), so the knockdown that follows is a settle, not a drop.
- **Built with the bpy 4.2 module.** The committed `.glb` was first rebuilt from the unchanged script and came out byte-identical.

**Three findings on the way:**
- **The grip.** A grip held to the end let the hold's pull (`GrappleRig._pull_into_reach`) hoist him 0.34 m off the table toward the attacker's hands. The grip now ends as his hands come out from under the man (`attacker_grips_until` 0.62).
- **The hands.** Hands authored pressing on his chest sat inside it. The separation pushed him up 0.2 m every tick, to the end of the move. They now come up open over him.
- **The cadence gate.** Lowered in four frames, he turned at 330° a frame against 60° around him: three snaps. He is now lowered over twelve frames, blended from the cradle pose to the table pose.

**Fitted** in two passes, from scratch: the largest correction is 0.15 m, and he ends 3.7 cm up.

**On the table, wherever it stands:**
- **The rig's frame.** `GrappleRig` stands the move on the table: its length along the man, its middle under his body. Of the two ways round, it takes the one nearer where the two of them stand, and the lead-in slides them there.
- **The hand-off.** The tick the move ends, he is DOWN with his root on the table's top, held there.
- **No early break.** The lay never breaks the table: the man is set down, not thrown.

**The dive** (`TopRopeSpot`, the table): Cody's walk, climb and moonsault, with three changes:
- **The flight.** It is lifted as it goes, so it lands across the man up on the table at the moonsault's contact (frame 25).
- **The break.** The table is broken under him on that tick (`_land_on`), the same as being thrown through one.
- **The fall.** The two of them fall through it together to the mat under gravity (0.39 s), and the match covers him there. The diver takes half what the man does.

**In a match:**
- **The plan.** `WrestlerAI` lines the lay up for a man with a dive off the top, when the table is stood up in the ring where a corner suits the dive. It is rolled once a table, at 0.7. That means Cody: Roman and Kenny have no top-rope move.
- **Where.** He walks to where the move starts, beside the table's long side, and locks up there.
- **Once.** It spends his moonsault for the match.

**Probes:**
- **`drop_probe`:**
  - where a paired move puts the man it throws;
  - `--desk`: the desk crash, with how long he stays down;
  - `--sep`: the runtime separation and the deepest touching segments, every 6 ticks. This is what found the lay's lifted man.
- **`carnage_shot`:** gains `--spot desk`, `desk_suplex` and `table_dive`.
- **`down_feet_shot` (new):** close on a downed man's feet. It is ready for the owner's next report, Cody's boots looking warped lying on his back; that report is not yet fixed.

**Gates:**
- **New: `test_table_dive`.**
  - The lay is the body slam's lift.
  - Laid on it, he stays on the table's top for a second: never a frame dropped to the mat or floating over it.
  - Off the top, he goes through it with Cody: once, both to the mat, and covered.
  - The AI lines the lay up only for a man with a dive off the top.
- **Updated: `test_weapon_ai`.** The table powerbomb, the plain powerbomb for a man without a table one, and the desk spot.
- **Updated: `test_carnage_spots`.**
  - Through the desk, and it stays wrecked.
  - Only a man thrown up over it comes down on it.
  - The bay's floor opens once it is down.
  - The wreck's print is flipped.
- **Updated: `test_prop_handoff`.**
  - The timekeeper's table is beside the desk, facing the ring, with room in the bay.
  - He walks round it through every errand.
- **Updated: `test_commentator_actor`.** Both men face the ring.
- **Updated: `test_paired_moveset`.** The lay is a family of its own, reached by the AI's table spot.
- **The clip gates pass.** Pair clearance, pose lint and cadence (the lay's snaps fixed, not budgeted). The authoring digest is re-pinned after the review.
- **The full suite is green.** 1,122 cases, 0 failures. Its last chunk still logs one `Illegal FSM transition: IDLE -> FINISHER` assertion, as it did before this step: it fails no test, and it is on the backlog.


## 2 Nov — Ringside surfaces: padded black vinyl barricades, leather chairs, black plastic monitors

The owner: "Why are those non-LED barriers and the commentators' chairs both a steel texture? ... plain, almost leather-looking barrier, and the chairs should be leather. Also the monitors ... should be black plastic."

**The fault.** All three wore `DiamondPlate009`, a steel tread-plate scan:
- the plain barricade panels (`arena_barricade`);
- the whole desk kit, chairs and monitors alike (`arena_tunnel`).

**What they are now:**
- **New scans.** CC0 `Leather026` and `Plastic011`, from ambientCG through `tools/assets/fetch_cc0.py`. Each comes with a banded roughness map, credited in the materials' `CREDITS.md`.
- **Three new materials:**
  - `arena_barricade_pad`: padded black vinyl;
  - `arena_desk_chair`: black leather;
  - `arena_desk_plastic`: matte black plastic.
- **The chairs are their own part.** Their seats and backs moved into a new `CommentaryChairs` part (`ringside.py`; `ringside.glb` rebuilt with the bpy 4.2 module). They can be leather while the monitors, headsets, laptops and chair bases round them are plastic. A rocket still cuts them (`VenueDamage.RINGSIDE_CUT`).

**Found on the way: speckle.**
- **What it looked like.** The first pass rendered the barricades light grey and speckled, like granite.
- **Why.** A house-lit material carries its colour map in its emission, divided by the map's mean. The leather scan is very dark (linear mean 0.0097), so every bright speck of grain came up about a hundredfold.
- **The fix.** The leathers are now normal and roughness only, near-black, as the turnbuckle pads' vinyl already is. The barricade's self-light comes down to the dark ringside parts' level (reach 0.4, was 1.5, which is what had held the old plate at mid-grey).

**Review sheet:** `gauntlet/refs/arena/ringside_surfaces_review.png`, before, first pass and after.

**Probe:** `carnage_shot --spot bay`, the bay's surfaces close.

**Gates:**
- `test_ringside_desk` gains two tests:
  - the chairs are their own part, in the bay;
  - the barricade, chairs and kit are Leather026, Leather026 and Plastic011, with no tread plate left and the leathers' colour maps off.
- The focused ringside, venue-damage, carnage, stage, ramp-barricade and commentator files pass.
- The full suite is green.


## 2 Nov — AI vs AI: the desk spot, fewer suplexes, wilder weapons, the ladder; the match starts in the corners; a louder crowd; the desk off diamond plate

The owner played AI vs AI on their Mac and listed what was wrong. This step covers six of those items:
- 1, the announce desk spot never happened;
- 2, too many repeated suplexes;
- 3, tables pulled too often;
- 5, a walk, not a run, down the ramp;
- 9, the ladder never climbed;
- 10, the start before the lock-up.

It also covers the crowd audio, and the desk's diamond-plate body and worktop.

Review sheet: `gauntlet/refs/nhb/review/ai_start_crowd_review.png`.

**Measured** with `nhb_weapon_probe` on four seeded No Holds Barred matches (seeds 1–4, Roman v Cody), before and after:

| | before | after |
| --- | --- | --- |
| through the announce desk | 0 | 2 |
| tables pulled from under the ring | 9 | 0 |
| Roman's vertical suplex / Cody's | 10 / 7 | 5 / 3 |
| wild weapons pulled by the AI (wire, nails, glass, fire, sledgehammer) | few | most of the pulls |

The knife, handgun and sword counts are the stock laid out on the stage at tick 0, not the AI's picks.

**The desk spot** (`WrestlerAI`). It needed both men within 4 m of the desk, and the floor fight rarely went there.
- **The lead.** With the desk rolled and both men outside, the man in control now leads the fight there. He walks or runs to the desk's landing, `DESK_LEAD_OUT` (2 m) off its front. He keeps at it for `DESK_LEAD_TICKS` (15 s) before giving up.
- **No weapon first.** He doesn't go for a weapon while he's leading.

**Weapons** (`WrestlerAI.choose_weapon`).
- **The dangerous ones.** The wild weapons (firearms, the RPG, wire, nails, tacks, glass, fire, the sledgehammer, the ladder) carry ×4.
- **The table.** ×3, and its owners' bonus is capped at ×2. It was ×10, and ×7 again for Roman and Kenny.
- **No repeats.** Each pick divides that weapon's weight by 4 for the rest of the match.

**Fewer suplexes** (`MovePlaybook`). Every grapple, and the body slam, is now allowed twice a match. It was three times.

**Running outside** (`WrestlerAI._run_far_outside`). Outside the ring, a free man more than 4 m from the other runs on the ramp, on the stage and fetching from the stage. He doesn't run while carrying a set piece.

**The ladder** (`WrestlerAI`).
- **Into the ring.** A ladder pulled outside is always taken into the ring.
- **Swung first.** With the other man standing, it is now swung at him first. Set down beside a standing man, it used to lie flat like a table, and a flat ladder is never climbed.
- **Stood up, then climbed.** With him down it is stood up beside him. A man near a climbable ladder with the other man down in reach of its landing side goes up it for the dive. A climb in a full AI match is not yet measured: the four-seed run before this change pulled the ladder once and never stood it up.
- **Picked more.** ×2.5 on top of the wild weight.

**The start of the match** (`EntranceDirector._add_faceoff`). The owner: "start off in each corner, walk slowly towards each other, camera slowly zooms into their faces for a staredown, bell rings and they immediately grapple".
- **The old start.** They walked up, stared, turned, walked back to their marks, and after the bell walked into each other to lock up.
- **The corners.** From his mark, each man goes to his own corner, the two diagonally opposite, 0.95 m in from the turnbuckle pad. He turns in there.
- **The intro.** The match card, the referee's check and each man in his corner.
- **The walk out.** Slowly, at 0.6 m/s, to `FACEOFF_GAP`. The camera stands on the hard camera's side, as far back as holds both men (`walk_in_distance`), and closes in as they come.
- **The stare-down.** One continuous push from the profile two-shot into both faces, 3.4 m to 1.3 m off them, 34° to 30° (`staredown_push`). It replaces the cut from the profile to an over-the-shoulder. The camera key light is on both faces through the walk and the stare.
- **The bell.** It rings where they stand. `_mark` becomes the end of the stare, so the first thing either man does is lock up. Skipping a single entrance still puts that man where his entrance ends (`_entrance_mark`).
- **The referee.** Through the walk out and the stare she waits in a neutral corner (`RefereeActor.neutral_corner`). Her spot by the ropes is on the diagonal the man in that corner walks, and `test_nobody_walks_through_anybody` caught him passing 0.41 m from her.
- **Lit, not silhouettes** (the owner: "I don't want the wrestlers to be lit dark when standing in the corners or during the faceoff"). The camera key, the soft front light that rides the lens, never stayed on for a two-man beat. With nobody walking, `_aim_follow_spot` ran after every shot and switched it off. That covered the corner intros, the walk out and the stare, including the old over-the-shoulder that aimed it. It now stays on when the frame's shot has it on the men in the ring (`_ring_key_on`), on both faces at once (`_key_on_pair`), at 2.0× in the ring (`CAM_KEY_RING_GAIN`, was 0.5).
- **Not closed on pixels.** This machine's software renderer (OpenGL compatibility; no Vulkan here) still draws them dark before the bell, though the ring keys and top fills read as on at full match level. It draws them lit after it. Whether that gap is the renderer or the game is the next thing to settle.

**The crowd** (`MatchAudio`, `CrowdChants`). The owner: "some random crowd sound where it sounds like someone on a megaphone in the distance ... way too quiet ... including the crowd noises I provided".
- **The megaphone.** It was `crowd_walla_b`, a lucha libre field recording with a man on a horn over the crowd. Its spectrogram shows sustained narrow-band tones at 1–8 s and 44–47 s, riding up with the excitement. It is deleted. In its place, `crowd_swell` is the clean arena walla, pitched down 6 %, with a presence lift at 2.5 kHz, cut to 43 s (co-prime with the other loops). It is built deterministically by `tools/audio/build_crowd_swell.py`.
- **Reactions over the bed.** The pops, the oohs and the finish never had the loops' mix gain, so a big pop played about 3 dB under the bed. They now carry `CROWD_REACTION_GAIN_DB` (+7).
- **Louder throughout.** The loops are +2 dB (`CROWD_MIX_GAIN_DB` 9), and the walla sits higher at rest. The house is already warm at the bell (`PHASE_START` 0.22) and warmer by four minutes (0.55, was 0.32 at five).
- **The owner's chants.** They were cut to −20 LUFS and played at +3 dB, about 5 dB under the bed. Now +9 dB, about 2 dB over it. They come every 40–50 s (was 62–76 s), up to ten a match.
- **Free sounds.** Freesound refuses downloads from the build machine. The CC0 candidates found there are listed for the owner to fetch: hockey and basketball arena crowds, cheering sections, boo loops.

**The announce desk's body and worktop.** They wore the tunnel's diamond plate.
- **The body.** The barricade's padded black vinyl (`arena_barricade_pad`).
- **The worktop.** A smooth grey-black plastic (`arena_desk_top`, Plastic011).


## 2 Nov — Realism: haze over the crowd, the pre-bell house down, a handheld that breathes, a focus pull, shading baked into the seats, rounded edges on the weapons

The owner asked for the five realism recommendations, and added: "I don't want the wrestlers to be lit dark when standing in the corners or during the faceoff". Review sheet: `gauntlet/refs/realism/realism_five_review.png`.

**The real renderer, at last.**
- **What changed.** Mesa's software Vulkan driver (lavapipe) now runs in the build container. So `--rendering-driver vulkan` renders **Forward+**, the pipeline the Mac build ships. Every probe frame before this was the OpenGL compatibility renderer.
- **What it settled.** The men are lit in their corners and at the stare on Forward+. The silhouettes of the last round were the compatibility renderer, plus the camera-key bug fixed and shipped in the previous commit.
- **The catch.** A Forward+ frame of the full arena takes minutes, so shots are few.

**1. Haze over the crowd, not the ring** (`ArenaLighting._apply_bowl_haze`). A real arena runs haze machines, and the upper bowl reads bluer and softer than the ring: the strongest depth cue a wide has. The volumetric rig only made the shafts; at `HallHaze`'s 0.0006 it never reached the back rows.
- **What it is.** Forward+ now gets the camera-following depth fog the compatibility renderer always had, on its own copy of the Environment. It begins past the ring from whatever camera is on (`haze_begin`: camera distance + `RING_REACH`, never under 13 m).
- **Its look.** Cool (0.60, 0.67, 0.86) and dark (`BOWL_HAZE_ENERGY` 0.06), so far rows fade into the dark rather than glow.
- **Measured on Forward+** (`ref_view`, before → after):
  - the mat +0.1 % (unchanged);
  - the lower bowl unchanged;
  - upper-bowl contrast −15 %.
  - At the first energy (0.10) the upper bowl lifted +20 % and the roof went blue-grey. 0.06 is the second pass.

**2. The pre-bell look** (`EntranceDirector`, `ArenaLighting.set_house_level`):
- **The house down.** From the walk out of the corners to the bell, the crowd's light, the audience washes and the aisle heads drop to 55 % (`PREBELL_HOUSE_LEVEL`). The ring keys and top fills stay at full. `_dim_house` takes the keys down with the house, which is why it is not used here.
- **Back up.** The bell puts it back.
- **Flashes.** A burst of camera flashes as the stare starts and at the bell (`flash_burst` → `CrowdReaction.burst`).
- **Evidence.** The sheet's pre-bell frames were rendered before the house-down went in. The level is covered by `test_realism_pass` (ring keys unchanged, washes at 55 %, back to 1.0 at the bell), not by those frames.

**3. Camera feel** (`MatchCamera`):
- **Breathing.** Every camera but the hard camera's tripod now wanders a little: a film-back offset of at most 3 cm under half a hertz (`breathing`, `BREATH_MAX`). It sits on top of the entrance shots' drift and under the impact shake, scaled by the shake setting.
- **Presentation only.** Time-driven, no RNG.
- **Focus pull.** A cut to a long-lens close-up lands with the focus 1.6× long and racks onto the subject over 0.35 s (`focus_pull_distance`), on the camera's own frame clock, so captures stay frame-stable.

**4. Shading baked into the seats** (`tools/blender/arena_bowl.py bake_occlusion`, `MaterialLibrary.with_occlusion`, `bowl_occlusion.gdshader`). The contact darkening under each row and at the backs of the seats is what makes a bowl read as built. Godot's SSAO only reaches it near the lens, not from the hard camera's 30 m.
- **The bake.** 32 fixed Fibonacci-hemisphere rays per corner, 1.0 m reach, against the bowl's own solids. Deterministic: no sampler noise, and the bowl rebuilds byte-identical. Mean 0.684.
- **The material.** The seats' look is their house emission, which a `StandardMaterial3D` never multiplies by vertex colour. So the plain seat spec moves to a small shader that puts the occlusion on colour and emission alike. Both are divided by the bake's mean, so the bowl keeps its measured average and gains only the contrast.
- **Measured.** Lower bowl unchanged. The steps are textured and keep their material.
- **On the way.** Godot exposes no material's generated shader to scripts, so the first approach, rewriting the StandardMaterial's own code, could not work.

**5. Rounded edges on the weapons** (`weapon_kit.add_mesh`). A real chair, ladder or set of steps has no knife edge. Every sharp corner is rounded a couple of millimetres, and that strip is what catches the light and says solid metal or wood.
- **The finish.** The hard-surface weapons now get a 2.5 mm, two-segment bevel on edges sharper than 40°, then weighted normals so the faces stay flat between.
- **Never on** decals, wire, tape, glass or nails.
- **Which weapons.** Steel chair, ladder (and bent), steel steps, table, sledgehammer, trash can, briefcase, cookie sheet, extinguisher, frying pan, shovel, stop sign, ring bell, handgun, RPG, knuckles, crutch and the boards.
- **First pass, too heavy.** At 30° and three segments, the 10-sided tubes counted as edges: the ladder went ×8 and the handgun ×14.
- **Within budget.** Every state of every weapon is now under its budget (`test_weapon_catalog`). The barbed-wire chair is left out: its wire is its look, and bevelled it went to 18.4k against 15k.
- **Determinism.** The other weapons rebuild byte-identical.

## 2 Nov — 60 fps animation: the authored clips sampled at 60, the paired and strike bakes with them, the motion capture cubic

The owner: "I want the gameplay and animations all to be at 60fps. Inspect what they are now, and if they are below this, improve them." Review sheet: `gauntlet/refs/animation/sixty_fps_review.png`.

**What they were** (measured off the files):
- **Gameplay: already 60.** 60 physics ticks a second, physics interpolation on, the `AnimationTree` on the physics tick.
- **Animation: 30.** All 275 authored clips (`wrestling_clips.glb`) carried a key per 30 fps frame. The 42 CC0 base clips (`wrestler_base.glb`) are 30 fps motion capture. Godot plays both LINEAR between keys, so a fast arm changed speed abruptly 30 times a second.
- **What did not count.** The glb's STEP channels are all constant (scale, translation and still bones), not stepped motion.

**What changed:**
- **The authored clips are sampled at 60** (`wrestling_clips.py EXPORT_FPS`). They are still authored on 30 fps frames, so every key and every contact frame lands on a whole 60 Hz tick. Just before export every action is stretched ×2 in frame number, Bezier handles and all, so the exporter samples the same eased curves twice as often.
  - Every clip's length in seconds is unchanged: checked for all 275.
  - The rebuild is byte-identical.
- **Imported at 60.** `wrestling_clips.glb.import` had `animation/fps=30`, and Godot resamples on import. The first re-bake came out the same size for that reason.
- **The paired moves and the strikes re-baked from it** (`build_paired_poses.gd`, `build_strike_clips.gd`): 17.7 → 31.4 MB and 19.4 → 28.7 MB of 60 Hz keys. These are what the suplexes, powerbombs and the Samoan drop play.
- **The motion capture plays cubic** (`WrestlerController.smooth_between_keys`, at load). There is no more data in it to resample. Cubic passes through every key exactly, so poses and contacts on a key are unchanged, and it eases between them. Idempotent on the library the two men share.

**Gates:** pose lint, cadence, readability, downed-body clearance, strike timings and strike contact all pass on the new clips.
- **Pair clearance moved, the right way.** `power_samoan_drop`'s 7.2 cm, the victim's thigh through the attacker's pelvis at the sit-out that three refit passes had not cleared, measured 3.5 cm. It is off `PairClearanceBaseline.OVER`, which is now empty.
- **The authoring gate re-pinned** after the review it asks for: the `blender-animation` skill, the landing looked at on `clip_shot`, the rebuild, the import and both bakes.
- **Pinned.** `test_sixty_fps`.

## 2 Nov — The owner's list: longer recovery, a jog outside, softer blur, no talking crowd, a blood level, Aubrey keeps after the fire, extinguisher smoke

Review sheet: `gauntlet/refs/match/owner_list_2nov_review.png`.

**Recovery (#32).** The owner: "recovery time was far too quick ... it should take a lot longer to recover, enabling time for finishers, and setup moves ... and also they should be groggy getting up."
- **Measured cause.** Both controllers took the automatic quick rise 0.8 s after nearly every knockdown, at any health. The spear needs a man standing up after a long sell; the ladder needs one lying within reach.
- **Now** (`WrestlerController.quick_rise_delay`, `_process_down`): 0.8 s at full health, up to 4.0 s at 45 % health, and below `QUICK_RISE_MIN_HEALTH` no quick rise at all, only the staged rise.
- **Hard knockdowns.** Through a table, a weapon impact at DROP or more, a signature or a finisher: no quick rise, and down ×1.4 (`HARD_DOWN_SCALE`).
- **Groggy** (`groggy_for`): after the slow rise, or whenever hurt, he is up selling his worst-hurt part for 1.5 s, plus up to 3.5 s by damage, plus 1.5 s after a hard knockdown. At 55 % speed and no running. None after a fresh quick rise. `test_recovery_time`.

**A jog outside (#33).** `Run_Jog`, authored in `wrestling_clips.py` (22 frames, 4.2 m/s), replaces the 7 m/s sprint whenever he runs outside the ring (`JOG_SPEED`, `JOG_CLIP`). The mocap `Jog_Fwd` measures 6 m/s, too fast.
- `gait_audit`: planted feet 4.15 and 4.51 m/s against the engine's 4.2.
- On `clip_shot` the first cut's planted knee bent so deep it read as creeping, so the hips went up from 0.89 to 0.915 m (rest 0.917).
- Clip gate re-pinned after that review, the rebuild, import and strike bake.

**Motion blur (#34).** Camera base 0.35 → 0.18, action 0.6 → 0.3, per-pixel cap 2 % → 1.2 % of the frame.

**Crowd audio (#35).** "Remove that completely and just use wrestling crowd audio."
- **Found.** The bed, the walla layer over it and the swell were all cut from one recording, a hall walla (freesound 635492). Walla is a crowd talking.
- **Removed.** `crowd_walla_a` and its layer are deleted, and `build_crowd_swell.py` with them. `crowd_bed` (53 s) and `crowd_swell` (43 s) are rebuilt by `tools/audio/build_crowd_beds.py` from the cheer, roar and pops only. The bed takes the walla's level at rest.
- **The music under the crowd, measured.** The crowd loops played 6–9 dB over the entrance songs (−12.0, −12.5 and −16.6 LUFS masters).
- **Now.** The songs are up 4 dB, Roman's 4 dB more (`StageVideo.music_db`, `music_trim_db`). The crowd loops dip 8 dB under an entrance song or the winner's theme, the reactions 4 dB.

**Blood level (#36).** OPTIONS → BLOOD is OFF or 1–10, default 4; 10 is the blood as it was. `--blood off|1..10`.
- The cut is worked out the same at every level. The level scales what is shown: the skin reveal, drips, pools and spatter (`Blood.amount`).
- Not yet seen on a rendered match frame at 4.

**Aubrey and the fire (#38).**
- **Measured causes.**
  - She cannot leave the ring (`KEEP_IN`), and her spray spot was beside him, so with him outside she never arrived and the errand hung for the rest of the match.
  - The flames went out on a timer whether the foam reached him or not.
  - A man who caught again while she was on the job was ignored.
- **Now.**
  - Her spot is inside the ropes and follows him as she walks.
  - The fire goes out only within 4 m (`SPRAY_REACH`).
  - Out of reach, she holds at the ropes, extinguisher up, and goes the moment he is in reach.
  - She ends each spray by checking he is out, and when she is free she looks for anyone burning.
- **Reach.** Everywhere on the floor is within 4 m of the ropes. Only the aisle is out of reach.
- **Tested.** `test_aubrey_keeps_after_him_until_the_fire_is_out` holds him up the aisle, brings him back, then relights him.

**Extinguisher smoke (#39).** The faceted `FireExtinguisher_Cloud` mesh, scaled 0.2 → 1, is hidden. In its place is `WeaponActor.spray_cloud`: 240 soft lit billboard puffs along the horn, slowed by the air, swelling and fading. `test_extinguisher_spray`.

## 2 Nov — The start in the real game: the corners lit, a walk-in that does not skate, Aubrey out of the way

The owner: "the new corner and staredown didn't work. The camera pan to the corners but the wrestlers were not there. Also they looked glitchy walking to their staredown. Ensure Aubrey is out of their way during all that." Review sheet: `gauntlet/refs/match/staredown_fix_review.png`.

**Reproduced on the full flow**, entrances on: a headless run logging both men, the referee and the camera on every beat from the walk to the corners to the bell. The `--faceoff` probe jumps past what matters here.

**"Not there": they were, in the dark.**
- **Where they were.** The men reach their corners and hold them through the introductions, exactly on the lines the director gives them.
- **The light.** `lights_up` fired on the match card and faded in. So the walk to the corners, on the hard camera, and the card's high wide of the corners both ran in the entrance dark: an empty-looking ring with a referee.
- **Fixed.** It now fires on the first tick of the walk to the corners.
- **Checked on Forward+.** Both men and Aubrey are lit and in frame walking out, in the corners and on the card.

**"Glitchy walking": the feet slid back a metre a second.**
- **The cause.** The walk-in played `Entrance_Walk`, which is authored for 1.6 m/s, at 0.6 m/s. The walk to the corners played the same clip at 1.1 m/s.
- **Now.**
  - The walk-in plays a new `Walk_Staredown`, authored at 0.6 m/s (`wrestling_clips.py`): a short stride, the head level and still, the arms hanging.
  - The walk to the corners plays `Walk_Slow` at 1.0 m/s (`FACEOFF_*_CLIP`, `FACEOFF_CORNER_SPEED`).
- **Measured.** `gait_audit`: planted feet at 0.53 / 0.54 and 0.90 / 0.93 m/s.
- **Gate.** Reviewed on `clip_shot`, and the clip gate re-pinned.

**Aubrey.**
- **Before.**
  - She set off for her neutral corner only as the walk-in began, so she crossed the back of the shot between them.
  - She stood 0.8 m off the checked man's shoulder through his close-up.
- **Now** (`RefereeActor.FACEOFF_WAIT_SHOTS`). She goes straight from her check, during the first corner close-up while the camera faces away from her. She stands still at (2.17, −1.88) from the second close-up through the walk-in and the stare.
- **Still open.** The stare's push looks down the line to that corner, so she is in the background between their heads: still, and soft at that lens. Moving her off that line would put her in front of the walk-in's camera, so it is left for the owner's call.

**Tests.** `test_entrance_director`: the walks play clips made for their speed; Aubrey waits from the close-ups; lights up on the walk to the corners.

**Renders.** The "before" frames are the OpenGL preview; the "after" frames of the corners are Forward+.

## 2 Nov — Roman's entrance: the steps, less waiting, the OTC wall, 2K26 shots. Aubrey's own walk, side-step and jog

The owner: "fix Roman's entrance on the steps … improve his entrance overall … too much time spent on crowd shots, and the camera on the video wall goes a bit too far up over the OTC video … WWE 2K standard camera angles throughout". Then: "a proper referee walk; a side-step shuffle for following the action …; a jog matched to the speed she actually moves at". Review sheet: `gauntlet/refs/entrances/roman_entrance_review.png`.

**The steps** (shared by every man's way in; measured tick by tick on a headless run of the route).
- **"Turns the wrong way."** The floor walk went 0.8 m past the foot of the steps and swung 130° to come back. It is now a curve (`approach_curve`) that arrives on the stairs' own line.
- **The apron spin.** A separate 76° turn on the spot on the 0.2 m apron, boots sliding through the canvas. He now squares up to the ropes over the apron step's last paces, eased (`face_to`, `APRON_TURN_FROM`).
- **Boots planted.** Through the entry clips the root's height is corrected each tick by the boot he stands on, against the surface under it (`_plant_offset`, `entry_surface_y`; eased, clamped to ±15 cm, eased back afterwards). It works for any rig's legs.
- **A measuring fault, found on the way.** `entry_contact` took `find_child("Skeleton3D")`, which for Roman is the hidden base rig, not the skeleton his mesh is skinned to. The "16 cm float" quoted before was that. It now reads the visible feet (`_bone_world`).
- **Measured** (`entry_contact`):
  - Roman's climb and apron step are within 1.6 cm every tick; Cody's whole way in is within 1.1 cm.
  - Left: Roman's long stance on a 0.2 m apron puts a heel past its outer edge for 15 ticks (0.25 s) as he ducks through the ropes.

**Less waiting, the whole song kept** (the owner's choice).
- **Before.** Roman's entrance opened with 26.4 s of building, his wall and a dark crowd pan. Cody's ring shells were still bursting over the first shot.
- **Now.**
  - The building gets 7 s, the OTC wall 6 s (`ROMAN_INTRO_SECONDS` 13), no crowd pan.
  - Then he stands in his portal, head bowed, on the long lens while the music builds (`ROMAN_PORTAL_HOLD` 7 s).
  - Then the walk out (long lens, chest-up backing ahead of him, his face), and the lip (push in, the telephoto face, a low three-quarter `lip_hero`). The lip shares out whatever is left.
- **The finger still goes up on the slam**, within a few ticks.
- **The second entrance opens clean** (`pyro_clear`).

**The OTC wall.** The shot aimed at the wall's old centre (9.2 m). The wall now sits on the three screens below it (`SCREEN_CENTER_Y` 6.75), so the push rode up into the truss. It is now derived from the wall's constants and holds the whole wall top to bottom, its portals out of frame (`test_the_otc_wall_shot_holds_the_whole_wall`).

**2K26's grammar** (the `entrances.md` table).
- **Two new shots on the way in, for every man:**
  - a low rear three-quarter tracking him onto and up the steps (`steps_rear`);
  - from inside the ring, low, up at him on the apron and through the ropes (`apron_low`).
- **Shot lengths.** The 11.6 s floor shot is split into two. No shot of his entrance runs over 9 s except the finger held on the slam.

**Aubrey's own feet** (60 fps, `wrestling_clips.py`).
- **The old clips.** She had walked on the CC0 mocap `Walk` (0.78 m/s) at 1.8× and jogged on `Jog_Fwd` (6.0 m/s) at 0.6×.
- **The new clips:**
  - `Ref_Walk`: 1.4 m/s, upright.
  - `Ref_Jog`: 3.6 m/s, a moment in the air.
  - `Ref_Shuffle_R`/`_L`: a step-together side-step from a new `_side_step` generator; the feet never cross.
- **On her retargeted legs** (`gait_audit`, which now measures sideways too): walk 1.23, jog 3.6, side-step 0.83 m/s. She plays each at those rates.
- **Following the action** she faces the two men and side-steps across (`RefereeActor.shuffle_side`, at most 1.2 m/s). When her way is mostly toward or away from them, she walks.
- **The timekeeper** walks on the same clip. His sitting clips are still the mocap.

**60 fps is a standing rule** (CLAUDE.md). `test_sixty_fps` now fails on any authored clip below 60.

**Tests.**
- `test_entrance_director`: on screen by 13 s, finger on the slam, the whole wall in frame, no shot over 9 s.
- `test_referee_locomotion`; `test_sixty_fps`; `gait_audit` PASS; clip gate re-pinned after the `clip_shot` review.

## 2 Nov — Cheering, not clapping; the intro check shot; crane moves for the intros and the face-off

The owner: "The base crowd noise has a lot of clapping, instead I want it to be primarily cheering." "The wrestlers still are not standing in each corner when the camera cuts to them during the intros. It actually fits to Aubrey." And: "Would some smooth crane shots add more realism during wrestlers intros and also during the face off sequence?"

**Cheering.**
- **Measured.** Sharp transients in the 1.5–6 kHz clap band (a 5 ms envelope over twice its 150 ms one): `crowd_roar`, FoolBoyMedia's "Crowd Cheer", read 22.9 per mille. It is applause. The bed that had it under the cheer read 9.0, and every other crowd recording 0.
- **Out.** That recording is out of the game.
- **Rebuilt** (`tools/audio/build_crowd_beds.py`) from the cheering and screaming recordings only, all three at 0: `crowd_bed` (cheer plus the pops and the finish), `crowd_swell`, and the roar layer `crowd_roar` (the pops and the finish, 29 s).

**The intro check shot.**
- **The fault.** The referee's check looked at the man from 2.9 m in front of his corner. Aubrey stands 1 m in front of him checking him, on that line of sight, so the shot was her back.
- **Now.** A three-quarter two-shot from inside the ring, off to the side (`ref_check_shot`), with the two of them about 20° apart in frame.
- **Tested.** `test_the_referee_check_shows_him_not_just_her`.

**Cranes.**
- **The corner close-ups are a jib** (`intro_crane`): from low in front of him, about a metre off the canvas, rising past his chest to just over his eye line as it pushes in.
- **The walk out of the corners is a crane** (`faceoff_crane`): it starts 3.8 m up and 26° round, and sweeps down and round to eye level, square to them, as they close. The stare's push picks it up from there.
- **Tested.** `test_the_intros_and_the_walk_in_are_crane_moves`.

## 2 Nov — Roman's Spear in every match; Lights Out on the floor with the ladder; the light rig raised and out of the intro wides

The owner: "roman didn't land his spear. find out why, and fix." "During the lights out match the wrestlers are coming back into the ring a little too much ... Ensure there is at least one ladder climb and jump. Also ensure they don't overuse one weapon ... when wrestlers are healthy I want them to have a little more defense against being hit by a weapon, either blocking or grabbing the weapon ... less so when their health depleted." And: "I can still see the light rigging during the intros ... the wide shots. 1. Check if the rigging position is correct and two, adjust the camera position so it doesn't show."

**The Spear (#26).** The cause was the story, not the move. In a match the seed gives to Cody, Roman (the heel) had rung "signature" in the comeback and "none" in the finish, so `finisher_blocked` was true all match and the stalk never began. Now both men have the finisher in the comeback (a cover off it before `FINISH_FROM` is a near fall — `MatchReferee` will not let the story's loser win with it), the loser keeps it in the finish until he has landed it once (`LOSER_NEAR_FALL_ROW`), a man who has not landed his by 345 s has it lit once, and Roman can run the Spear "out of nowhere" at a standing man 2.5–7 m away (once per 10 s). `flow_probe` seeds 1–4, Roman v Cody: a Spear in every match (1, 2, 3, 2), near falls before 420 s, Roman winning seeds 2 and 3 with it; never closer than ~60 s apart.

**Lights Out (#31).** Measured with `nhb_weapon_probe` seeds 1–4 (6 min each), before → after:

| | before | after |
| --- | --- | --- |
| time out of the ring | 13–54 % | 37–61 % |
| ladder climbed and dived off | 0 of 4 | 4 of 4 |
| most hits with one weapon by one man | 8–12 | 4–9 |
| weapons pulled per match | 3–7 | 9–13 |
| swings blocked / stolen | — | 0–2 / 0–1 per man |

- More floor: `OUTSIDE_SPELL` 20–30 s (was 10–18), `IN_RING_USE` 0.35 / 0.1 from the stage (were 0.65 / 0.3).
- No overuse: three swings a weapon (was four); a weapon he has had twice is left lying (`REUSE_MAX`, `_spent_weapons`) and weighted down in the pick.
- The ladder, guaranteed: from 150 s, until somebody has been up one, his next run is for a ladder (under the ring, past the loose chairs, twice each at most). It took five fixes, each found on a probe trace: stood up in the ring it is kept on the mat its dive is made from (`upright_ladder_spot`) and faced with its foot to the middle of the ring (`upright_ladder_yaw`); a ladder ready for its dive beats a weapon run; he walks round it to its foot and climbs from the climb's own reach; the man under it sells — the referee's auto stomp/haul-up skips him and his get-up waits — while it is stood up and climbed; and only a player's weapon button climbs a ladder (the AI went up and down one every few seconds). Two dives at most per man.
- Defence: an AI man on his feet, facing a melee swing, hands free, defends `0.35 × smoothstep(0.35, 1, health)` of the time — 35 % at full health, nothing under 35 % — and 40 % of those he rips the weapon away. Never a gun, launcher, spray, the torch or a set piece. Seeded, so a replay defends the same swings.
- A throw, slide-in or set-up is no longer started off a run (`RUN -> WEAPON_ACTION` was an illegal transition the probe hit).

**The rig (#44).** It hung 7.6 m over the mat — 8.7 m (28 ft) over the arena floor, the low end of a TV ring truss (9–11 m). Every high wide sat at `RIG_CLEAR_Y` 6.3, just under it, and a lens just under a ceiling of lamps sees the ceiling: Roman's building wide, Cody's dark wide, the opening crane, both pyro wides, the end wide and the post-match wide all had the grid across the top of frame (hundreds of rig points in shot, `rig_in_frame`). And at 7.6 a stage-facing wide could not be framed clean at all — the grid's far lines sat level with the top of the video wall.

- Raised to 9.2 m over the mat (10.3 m, ~34 ft, over the floor). The light on the mat is kept: keys 6.8 → 8.7 and 40° → 36°, tops 18.5 → 26.5 and 52° → 46.5°, rim and audience by their distance (spot falloff is distance^1.6 inside the range window; each cone narrowed so its pool keeps its size). Forward+ (Vulkan) `match_look` frames 60 and 120, before → after: skin mean 0.187/0.198 → 0.187/0.202, skin p95 0.538/0.551 → 0.542/0.562, frame p90 0.491/0.484 → 0.509/0.496 — the same ring.
- `overhead_rig.glb` rebuilt (deterministic: two builds, one hash). The script had stopped building — it read `ACCENT_Y` and the long-gone uplights — so the accents' boom now reads `ACCENT_DECK_RISE` and the uplight stands are gone; the grid's size is `ArenaLighting.RIG_GRID_OUTER` / `RIG_GRID_REACH`, read by both the Blender script and the cameras.
- The wides re-aimed: toward the stage from behind the ring, low (`STAGE_WIDE_LOW_Y` 4 m) and tipped down so the top of frame passes between the wall's top and the grid's far lines; the opening crane and the set-pyro wide moved to the stage side of the grid; the ring-pyro wide lower with the corner shells at 5.7 m; the shots that follow a man tip down until clear (`rig_clear_look`). `test_no_wide_shot_has_the_rig_in_frame` checks every fixed wide against the rig with a degree to spare.
- Measured over the whole entrance flow (a temporary probe projecting every rig vertex through the live camera, deleted after): no ring-rig point in the opening, Cody's dark wide, Roman's building wide, the match card, the ref check, the corner intros, the face-off or the end wide. Left on purpose: a corner of the grid at the very top of a few low hero angles looking up (`steps_rear`, `apron_low`, `corner_low`), as on television. Left for the next job: the roof's perimeter lamp rows (17 m) behind the opening rockets, which burst at 18 m — the owner's AEW opening reference is the brief for that pyro, and it sits lower.
Review sheet: `gauntlet/refs/entrances/rig_clear_review.png`.

## 3 Nov — Nothing over the video wall

The owner: "What's that black and purple screen up above the wide video screen? This should not be there, there should be nothing above the wider video screen." It was the set's backdrop and its pleated drape, which `tools/blender/entrance_set.py` ran from the floor to the hall's `WALL_TOP` — 25 m, a black wall 15 m tall over the video wall that the stage washes lit purple. Both now stop at the top chord of the truss frame the wall hangs in (`set_top`), so above the wall is the dark hall. `entrance_set.glb` rebuilt (two builds, one hash); `test_nothing_of_the_set_stands_over_the_video_wall` pins it. Review sheet: `gauntlet/refs/entrances/stage_top_review.png`.

## 3 Nov — The ladder climb, the corners lit, the six sells, rope runs and the floor chase

The owner: "The ladder climbing animation doesn't work." "The wrestlers are still not standing in their corners during the corner camera pan in the intro." Six sells: the powerbomb ("the victim should be cradled up on the attacker's shoulders"), face punches, weapons "appropriate for the force of each weapon", Cody's figure four ("both lying down ... their legs entwined and Cody sitting up a little"), tables ("writhe in agony whilst on the floor ... a very loud thunderous smash"), and lariats ("knocked down with force to the mat"). And from AI vs AI: no rope runs, whips or lariats; and outside, "more like a synchronized dance".

**The ladder.** He never climbed it. The climb was measured from `FLOOR_LEVEL`, the arena floor 1.1 m under the canvas, and a ladder is only climbed in the ring. On top of that, `_apply_gravity` zeroes `velocity.y` on a ladder, which was the only thing moving him. So he stood on the mat with his hands and boots stretched up the rungs, progress ran to the top, and he dived off the canvas. The dive then landed 1.5 m under the mat, so nobody saw it.

- The climb is now measured from where he stands, and he is placed at the rung height each tick. `carnage_shot --spot ladder`: root 0 → 2.47 m.
- Rung over rung: each hand and boot holds its rung and then goes up two, right hand with left boot, then left hand with right boot. They used to slide up with him. `ladder_limb_rung`.
- The climb clip loops. Its recipe had no `loop`, so it played once and froze.
- The dive's start height is faded out by the landing (`GrappleRig.ladder_dive_lift`). Off the real top he landed 0.9 m above the mat.
- The man under it is re-keyed. He had a standing man's numbers in a supine clip, jack-knifed in mid-air. Now he lies still, folds up round the impact, rolls half over clutching his back, and settles.

**The corners.** The men were in their corners, but in the dark. The `lights_up` cue put the MATCH look up, then `_dim_house(false)` put back the levels saved in the last entrance's dark, ring keys included. So the match card and both corner close-ups showed two silhouettes against a lit crowd, until `house_down` re-applied the look at the walk-in. `lights_up` now re-applies the look after the restore. `test_the_ring_is_lit_for_the_match_card_and_the_corner_intros`.

**Sells.**

- **Lariat.** The plain running clothesline (all three rosters) was a flinch. It now puts him down with `Bump_Lariat`, a new 1.2 s clip:
  - his head and chest whipped back;
  - turned inside out, legs up past level;
  - flat on frame 10;
  - carried back as he goes over (`LARIAT_SHOVE`).
- **Weapons by force.** The heaviest (sledgehammer, steel steps, RPG) take him off his feet the same way. Barbed wire, nails, light tubes and tacks leave him writhing once he is down (`WeaponCatalog.CUTS`). The stick, chair and bat tiers are as they were (ROCK, DROP).
- **Tables.** Through a table, the desk, the bridge, or onto wire or tacks: he lies stunned 0.75 s, then writhes for the rest of his time down (`Down_Writhe`, 3.2 s loop, rolling side to side, a hand under his back). The break is louder:
  - `table_crack` +3 dB;
  - the desk crash under it;
  - a low boom pitched to 0.55;
  - a crowd "ooh".
- **Powerbomb.** At the top he sat 1.64 m up with his thighs through Roman's head, so the clearance fit carried him 0.46 m out in front. Now his knees are spread either side of the head, thighs on the shoulders at 1.52 m, calves down Roman's back, and Roman's hands on his thighs. The fit is redone for the four moves sharing the pose (powerbomb, sit-out, buckle bomb, the combo): 0.26–0.33 m left.
- **Figure four.** Cody lay flat (hips 84°). He is now propped on his hands, chest about 50° off the mat, and each bridge is a lean back with his hips up into the hook.
- Face punches and the rest: `gauntlet/refs/selling_plan.md`.

**Selling research (`gauntlet/refs/selling_plan.md`).** There was nothing in the backlog. The document lists what we have, what real selling and 2K do, and eight gaps in order. The biggest:
- one down loop for every knockdown (it should be chosen by zone);
- no strike side or uppercut reaction;
- no limp on damaged legs;
- no pain audio.

**Rope runs and the chase** (measured in the next pass).
- The AI now runs the ropes on 55 % of its rises off the mat (`ROPE_RUN_SHARE`). He comes back off them into a running strike, and 30 % of the time the other man counters.
- On the floor, the worse-off man breaks away and runs: 35 % at 3.2 m, for 1.5–3 s, then an 8 s cooldown. The other chases him down and hits him from behind.
- A man jogging outside faces where he runs, not the other man. That was the synchronised dance.

Review sheet: `gauntlet/refs/ladder_corners_sells_review.jpg` (before and after: the card wide, the ref check, the ladder halfway and at the top, the powerbomb's top, and the figure four).

**Still open.** The AEW opening storyboard (committed, not yet reviewed on frames), Cody's rockets and camera review, and probe numbers for the rope runs and chase.

## 3 Nov — Cody's pyro as comet jets; his entrance cameras reviewed; the walk's crane

The owner: "change Cody's pyro to rockets and review his entrance cameras". Asked what rockets should look like, he chose the gold comet jets of his AEW Dynamite clip. Then, mid-review: the half-body walking shot "looks too stiff ... act as our director and find a better shot ... maybe something with the crane?"

**Comet jets** (`EntrancePyro._comet`, `cody_whoa_plan`, `cody_punch_plan`, `cody_ring_plan`). Every shell already flew up on a short trail, but each ended in a firework chrysanthemum, and the WHOA fired about 150 of them: glitter. Now a jet is:
- a bright head on a flame tail (the fire ramp, `ManFire` tongues);
- going straight up 10–12 m;
- flaring out at the top into a smoke puff, with no burst.

The cues:
- **WHOA:** five waves chased across the set on his half beat (0.37 s): left to right, right to left, out from the middle. Plus jets from the stage half of the ramp, about 40 jets in all, all up inside the 2.7 s stage wide.
- **Fists:** all seven at once, the tallest.
- **His corner:** three waves off the post tops.
- **Sound:** a launch whoosh per wave (`MatchAudio.comet_sounds`).

**Camera review.** I rendered his entrance end to end on OpenGL, then checked the shots it flagged on Vulkan:
- **The pyro wide took the entrance over.** `pyro_cody_hit` held the far pyro wide for 6.5 s and the fists added 4.5 more, so one distant frame ran from 26 s to 33.5 s. The fists' hero shot was never seen, and half the walk to the lip went with it. His beats now keep their own shots: the stage wide (the comets are framed in it, `test_the_stage_wide_frames_codys_comets`) and the low hero on the fists.
- **The crowd cutaway in his blackout was black.** The stands are emissive (`crowd_light` 0.3 in the entrance look), so dimming the washes did nothing. His blackout now lifts them to 1.5, already washed blue: "a dark, blue-lit house", as the reference has it. Restored after.
- **The dark high wide** was tipped down at black floor, the stage jammed into a corner. It now looks across the ring at the far stand, tipped under the rig by `rig_clear_look`.
- **The coat carry:** the far end wide held empty for 10.5 s while his coat went to the timekeeper's table. The camera stays on him; the end wide is the handover's alone.
- **Ring entry:** contact is clean. Float at most 1.4 cm, sink 0.7 cm, no snap turns (`entry_contact --who cody`).
- **Not faults:**
  - the black walk frames are OpenGL only, and Vulkan has him lit;
  - the flames on the wall shots are his entrance video, not pyro.

**The walk's crane** (`crane_front`, every man's walk, in place of `steadicam_front`). A jib on a dolly backing down ahead of him:
- it opens 4.2 m up off his right shoulder on the whole man and the building;
- it booms down and in, eased, to just under his chest looking up at him, the low-angle look of the tracking shot the owner likes;
- the lens goes from 42° to 34°.

Tests check the move and that the rig is never in its frame on the real walks.

Review sheet: `gauntlet/refs/entrances/cody_comets_review.jpg`.

## 6 Nov — Selling backlog closed

Damaged legs now add a limp to the walk and run; a damaged right arm eases down
beside the body. The additive modifier reads the match's existing limb damage
and changes only the skeleton. The sell clutch keeps a small trunk lean during
taunts, pin counts, ladder climbs and the scripted climb to the top rope while
the authored hands keep their grips. A wrestler also starts a sell while the
other man taunts.

Two more solo falls complete the knockdown force classes. Guitar hits and
chairs from behind cause a face-first collapse, then the face-down sell;
superkicks turn the victim out of the kick before a back bump. The new
`Bump_Face` and `Bump_Spin` clips were authored at 30 fps and exported at the
game's 60 fps. Their two-clip preview passed PoseLint with no below-mat or
body-break findings after the hand and boot contacts were tuned. The visual
frames were checked from the side; the full-library bake and tests are the
release gate.

Roman, Cody and Kenny now each have two runtime facial shape controls:
parted mouth and clenched brow/lips. The controls ease with acute hits and
accumulated wear. The morph data uses vertex offsets and full normal/tangent
directions; the initial version exposed facial meshes, which a rendered
close-up caught before it shipped. The corrected close-ups keep the face
intact. The pain voice already covered hit grunts, mat groans and severe-hit
yells; it now gives a spaced yell during a locked submission. The earlier
powerbomb shoulder carry, Samoan drop, Cross Rhodes and figure-four clips
were already authored, so their stale backlog entries are closed. See
`gauntlet/refs/selling_plan.md` for the full status.

## 3 Nov — A ladder climbed hand over hand; holding 60 fps on the Mac

The owner: "Ensure the ladder climbing animation is natural, ie holding the sides during a climb, step by step climb." And: on his MacBook M1 "at times the gameplay can become a bit janky and animations can get a bit like stop motion ... What can you do to improve ours?"

**The climb.**
- **Hands:** on the side rails (±0.295 m, `LADDER_RAIL_HALF`, measured off `ladder.glb`), palms on the near face. They hold from two rungs under shoulder height up to it, hand over hand: each holds while he rises, then reaches two rungs up, off the ladder toward him and back on.
- **Boots:** on the rungs a hip-width apart (`LADDER_FOOT_HALF`). The right hand moves with the left boot, then the left hand with the right. One boot starts on the floor and one on the first rung.
- **Fists:** closed round the rails (`Ladder_Climb`, fist 0.7).
- **What it replaces:** every limb was on the middle of the rungs, both boots on the same spot and the hands at his waist.
- **Measured from the ladder:** heights come from the ladder's own rung markers, with the rung line carried on to the floor and up the rails to the cap.

**The stop motion.** It is not the animation. Every bone is already drawn between physics ticks at the render fraction (`Inertializer.draw_between`, done under task 17), and the heavy hit-stop is two ticks.

What is not steady is the frame rate. The Mac renders the 3D at the panel's full Retina size, about four million pixels, with:
- MSAA 4x and TAA;
- volumetric fog and shadowed truss lights;
- a 6,000-figure crowd.

A frame that misses its 16.7 ms slot waits for the next v-sync, so the picture drops to 30 for a moment.

**The fix: `GraphicsSettings` and `FramePacer`.**
- **AUTO, the new default:** renders the 3D below the panel's size and upscales it, with MetalFX on a Mac's Metal renderer and FSR elsewhere. The HUD stays at full size. Every half second the 3D resolution moves between 60 and 100% to hold 60 fps: down a step over 17.4 ms a frame, up under 13.
- **HIGH:** the full look, as before.
- **BALANCED and PERFORMANCE:** 77% and 60% of the resolution.
- **Where to set it:** OPTIONS > GRAPHICS, or `--graphics` on the command line.
- **F3:** shows fps, frame time, the worst frame and a count of hitches, plus the 3D scale and renderer. That tells a slow frame rate apart from a one-off hitch on the owner's machine.
- **Only in the game itself:** the title screen installs the pacer, so probes and captures still render at full size, as every measured number in `gauntlet/` was taken.

## 5 Nov — Downed sells by body part

Knockdowns now carry the move that caused them into the DOWN state. The strongest damage zone picks a back, neck, or knee sell; face-first moves use a landing flag; finishers, sledgehammers, and fatal shots leave the wrestler out cold. Existing table and cut writhing still takes over when it is due. The face-first sell rolls onto the front and returns to the shared supine pose before get-up.

The five new clips are authored in Blender and baked into `strike_clips.tres`: `Down_Back`, `Down_Neck`, `Down_Knee`, `Down_Face_First`, and `Down_Out`. Each starts at the old supine handoff pose, so the preceding throw or bump meets it cleanly. The three body-part sells loop; the face-first and out-cold sells hold their final pose.

## 6 Nov — Strike reactions by side and type

Head shots now use the striking hand carried on the move: the left jab turns the defender opposite the right cross, elbow, and parry counter. The dropdown uppercut gets its own chin-up, toe-lift reaction, with a longer version for heavy sells. Left-hand reactions continue into a mirrored jaw-clutch sell before the wrestler squares up again. Body shots keep their folded-over reaction.

The hit check begins on the move's authored first active tick. The defender enters the reaction only when that hit is resolved after contact; the new strike test checks the ordering through the jab's startup, contact, and reaction state.

`strike_connect_probe` over seeds 1–3 and 4,000 ticks each recorded 122 landed of 156 thrown strikes (78.2%), with 27 contact-volume misses, 7 unhittable targets, and no interrupted strikes. All three samples ended at the tick limit before a match finish. The longer 20,000-tick run crashed in Godot's notification threading after about 34 minutes without a report; the shorter run completed and provided the connection sample.


## 7 Nov — Mac lighting release and presentation batch

Crowd indirect fill now fades with seating distance and height independently
of ring exposure. The Mac release was verified at `d59d830` with a matching
tag and app asset. The owner will review its arena appearance on their Mac;
native M1 frame pacing remains unverified.

The next batch removes central move-name flashes and gives readiness/Fired Up
their own rows above wrestler names. The finish goes straight to winner
presentation, with the loser held down and queued replays cancelled. Frequent
in-match replays remain available; the obsolete Finish-only menu choice is
removed while its stored enum value stays compatible. 35 distinct focused
checks pass, and HUD renders were inspected at 1280×720 and 640×360. See
[`presentation validation`](gauntlet/refs/presentation_2026_11_07/validation.md).

The owner approved focused commits with one validation/deployment per related
batch. Next is priorities 4–6: move variety, Roman's Spear and rope-running.


## 7 Nov — AI and running-offence batch

Accepted attempts now drive move/family repetition history and working-tier
fallbacks. Roman can take earned close standing Spear opportunities, with legal
state checks and interruption cleanup. Rope returns allow travel to attack range
and decelerate when the opportunity disappears; running attacks select legal
paired roles and spend cooldown on acceptance.

99 focused checks pass; baseline and final seeded comparisons each completed
12 matches. The owner requested immediate Mac publication while the full CI
run continues. Native appearance and M1 frame timing await owner review. See
[validation](gauntlet/refs/ai_running_offence_2026_11_07/validation.md).

## 8 Nov — Kenny: the owner's face atlas, one skin tone, height checked

The owner asked for Kenny to match his reference sheet, starting with height and skin. Review: `gauntlet/refs/kenny_lifelike_review.md`. Sheet: `gauntlet/refs/characters/review/kenny_skin_pass6.jpg`.

- **Height was already right.** `Roster` stands him at 1.829 m (6'0") and Cody at 1.880 m, and the title screen applies it in every mode.
- **The owner's face atlas.** The owner generated a realistic face atlas for Kenny in GPT Image (hairline, face, beard and ears) and asked for it to be used. `build_kenny_textures.owner_face` paints it over the head atlas from `tools/assets/sources/kenny_face_owner.png`. Its nostrils were drawn about 18 px high, so the rows are re-spaced onto the mesh's (`FACE_ROWS`). Its colour is levelled onto the skin round it and its edge feathered over 80 px. Provenance is in `CREDITS.md`.
- **One skin.** Measured on `face_shot` under match light, the chest rendered pale peach (G/R 0.84) under a redder face (0.73); the sheet's chest is flushed at 0.55. `SKIN_GAIN` now takes green and blue down (1.20/1.08/1.03, every atlas). `KENNY_SKIN_TINT` drops to 0.72/0.62/0.56, because the chest was near white and the tonemap washed the hue out. Now: face 0.64 (the sheet's forehead is 0.65), chest 0.74.
- **The cheek squares are gone.** The procedural beard's cheek line (`BEARD_TOP`) came down about 7 mm and its edge softened. Under the owner's atlas the cheeks are its own beard.

**Gates.** `test_kenny_model` (17) passes, and every asset rebuilds byte-identically from the script.

**Left:** the pale blond curl cap reads as a helmet, and the eyes still glow (steps 5 and 7 of the review).


**Hair, the same day.** His crown rendered (197,170,138), a pale helmet, against the sheet's wet crown at (104,70,58). `kenny_curls.py` now gives the cap and the slicked strands their own darker, warmer colours (`CAP` 88/64/46, `SLICK_ROOT`/`SLICK_TIP`), and the crown renders at (140,98,67). The ringlets already measured right and are unchanged. The rebuild is byte-identical.

**Eyes, the same day.** Under match light the whites rendered near white, a glow, and a band of white under each iris read as a stare. `KENNY_EYE_TONE` comes down a fifth (0.66/0.61/0.59), and `KennyFaceShape`'s lower lid lifts 2.2 mm (it was 1.2), so the lid now meets the iris: his squint.

**Body skin, the same day.** The sheet's body is flushed red over the upper chest, shoulders and upper back, and freckled across the shoulders. `build_kenny_textures.body_detail` places both by where each texel sits on the body (`gear_points`). The flush rises from 1.18 m and fades out into the neck (`BODY_FLUSH_*`). Freckles thin out below the shoulders (`BODY_FRECKLE_*`), each from a seeded field. Under match light the chest goes from G/R 0.74 to 0.71. The rebuild is byte-identical, and `test_kenny_model`, `test_skin_look` and `test_blood` pass.

**Gear, the same day.** Against the sheet's pants and boot panels, `build_kenny_textures`:
- runs thin gold veins through the white tights' marble (`TIGHTS_VEIN*`);
- doubles the black scrollwork over the gold thigh panels (`PANEL_SCROLL_WIDTH`, plus a finer second layer);
- widens the boots' front panel (`BOOT_PANELS`), fills it with denser scrollwork, and edges every panel in the sheet's white piping (`boot_piping`).

Sheet: `gauntlet/refs/characters/review/kenny_gear_pass7.jpg`. The rebuild is byte-identical.

**His "2", the same day.** The sheet's big gold "2" scroll is now on his right thigh (gold with the panels' scrollwork, black-edged) and on the kneepad (`GLYPH_*`, `glyph`). It is drawn as a distance field over the leg's surface coordinates, so it reads the right way round from the front. Sheet: `kenny_gear_pass8.jpg`.

**Head, the same day (run 13).** His face reads broad on the sheet, but the fit left it long and narrow. `KennyFaceShape` gains three moves:
- the jaw and lower cheeks out 6.5 mm a side;
- the cheekbones out 4 mm;
- the chin forward 3 mm.

`test_kenny_model`'s bound on how low a move may reach comes down from 1.62 m (the cheeks' foot, which kept the jaw and chin out of reach) to 1.585 m: a centimetre clear of the neck seam, which the same test still holds at 1.575 with the bake's offsets at zero. Sheet: `kenny_head_pass13.jpg` (before front and three-quarter, after, the sheet).

**Brow, the same day (run 14).** Cody's brow ridge stands 3–5 mm proud over the inner brows at 1.74 m; the sheet's profile runs smooth from forehead to bridge. A `KennyFaceShape` move sets it back 2.5 mm, clear of the lids. Sheet: `kenny_head_pass14.jpg` (profile before and after, the front, the sheet's profile).

**The owner's body skins, the same day.** The owner made GPT Image versions of the chest, abdomen and one arm atlas. They are the atlases' own sizes, so they drop in as they are.
- **One arm serves both.** The two arm atlases share one UV layout (they correlate 0.74 as they are, 0.40 mirrored), so no mirror is needed.
- **The shades differed** (abdomen brown, chest pink). So `owner_body` lays each in by detail transfer: Kenny's own tone (blurred over 24 texels), the one his face is matched to, times the owner's image over its own blur, clamped 0.4–1.8. This keeps the pores, chest hair, nipples, navel, freckles, knuckles and veins, and every seam agrees.
- **The chest is re-spaced** so its nipples land on the mesh's.
- **The edges fade.** The abdomen's left and right edges meet down his back and drew a dark line there, so the detail fades out over 48 texels at every border.
- **No procedural freckles** go on these atlases: his images carry their own.

Sheet: `kenny_body_pass9.jpg`.

**Finger guns.** His signature walk-out pose is the "gun point" (TV Tropes), so `Kenny_Stage_Pose`'s point at the crowd is now both hands (`point_l`). The clips were rebuilt (295) and the strike and paired libraries re-baked. The clip gates pass: `test_sixty_fps`, `test_clip_cadence`, `test_pose_lint`, `test_clip_authoring_gate` (sha re-pinned) and `test_entrance_director`.

**Eyes: dark brown.** The owner: "Kenny's eyes should be dark brown". `build_eyes.KENNY_IRIS_TINT` is now (1.02, 0.66, 0.42): warm and dark, and still brown rather than black in the brow's shade under match light.

**The owner's studio three-view** (`gauntlet/refs/characters/kenny_3view.jpg`) was tried as the photo-fit's profile, its 12 outline points read off the silhouette. It would move his chin back 19 mm and his lower lip 11 mm. Its profile has the chin 21 px behind the brow; the sheet's has it ahead. That is a receding chin, the opposite of his, so it was not taken (no tilt or mirroring of the marks changes the solve). It stays as a hair and colour reference.

## 8 Nov — Kenny's hair: four art-director loops against the owner's five-view references

The owner supplied studio references of Kenny's hair from the front, three-quarter, side, back and above (`gauntlet/refs/characters/kenny_3view.jpg`, `kenny_hair_back.png`, `kenny_hair_top.png`) and asked for four improvement loops, each reviewed by an art-director subagent. `model_turnaround` gains a top-down head view so all five angles compare. Each loop was a five-view sheet, then the review, then its changes in `tools/blender/kenny_curls.py`. The scores ran 3 → 3.5 → 4.5 → 5 out of 10.

- **Loop 1.**
  - The ringlet cards get custom normals: double-sided cards had drawn black streaks.
  - Broad S-curls replace the fine frizz.
  - The colour goes warm gold over brown roots, and the earmuff silhouette tightens to a column behind the ears.
- **Loop 2.**
  - The cards turn with the helix, a corkscrew rather than a zig-zag ribbon.
  - The crown is denser, with each strand S-waving sideways as it goes back.
  - The atlas strands double, and the curl specular comes down.
- **Loop 3.**
  - One coiling card per ringlet instead of two crossed: the groom had reached 70.8k triangles.
  - Looser S-waves (pitch 0.06–0.08).
  - A wider value range, brown showing under the gold to mid-length.
  - Softer swept-back crown waves, and a ragged hem.
- **Loop 4.**
  - The cap now covers the back of the skull to the nape, where skin showed through.
  - Each coil is shaded dark on its back turn and bright on its front.
  - More, wider ringlets, closer in.
  - A brighter gold tip, and the crown strands leave the hairline straight.
  - The review's "stop an end once it meets the shoulders" was tried and dropped: the push fires on the skull, so every length ended at the neck.

The result is 39,884 triangles, against a budget of about 45k for two wrestlers at 60 fps on an M1. Sheet: `gauntlet/refs/characters/review/kenny_hair_loops.jpg` (loop 0 against references, loop 4, and under match light). `test_kenny_model`, `test_hair_shadow_pyro` and `test_cody_model` pass.

**The ceiling.** At 5/10 the remaining gap is method, not tuning. Procedural card ribbons over one shared atlas read as thatch from behind. Reference-quality curls need authored hair-card textures: strand-rendered clumps baked from a curve groom into an atlas, with depth and alpha. That is the next step if the owner wants hair past 5.

**Blender review renders.** `tools/blender/kenny_review_render.py` assembles Kenny in Blender the way the game does. It takes Cody's mesh and adds:
- the photo-fit head bake, matched by rest position;
- `KennyFaceShape`'s hand moves, parsed from the .gd with the same smoothstep-ellipsoid falloff (22,259 head vertices moved, as in-game);
- his skin, gear and eye atlases with `KENNY_SKIN_TINT`;
- the curl groom, its vertex colour over the curl atlas, with the game's specular levels.

It renders the owner's four views (front, left three-quarter, exact left profile, both eyes) with Cycles on the CPU under a neutral key, fill and rim. The renders are in `gauntlet/refs/characters/review/blender/`; the sheet against the references is `kenny_blender_review.jpg`. Under the studio light his irises still read amber, so `KENNY_IRIS_TINT` came down again, to (0.80, 0.50, 0.31).

What the renders show, against the references:
- the head is still Cody's face reshaped (the likeness gap the judge put at about 7);
- the curls read as twisted ropes, not loose ringlets (the 5/10 hair);
- the skin is greyer and duller under a studio key than under the arena's warm light.

**Tear ducts.** The owner's atlas painted the inner corners of the eyes as plain lid skin. `build_kenny_textures.caruncles` lays a small, feathered pink-red caruncle at each inner canthus (`CARUNCLES`, 65%).

**Hair: a strand-rendered card atlas.** The owner's brief asked for "visible strand detail rather than solid plastic-looking clumps". The curl-card atlas was 2D strokes. `paint_atlas` now builds each column as a 3D clump of strands: a coil for the curls, a slow wave for the crown, with 12% thin flyaways. It projects the clump and shades every segment by Kajiya-Kay (lit where a strand runs across the light) and by depth (the clump's back strands in its own shade), drawing back to front so the front strands cross darker ones behind. Its level matches the old atlas, so the vertex colour still carries the gold. Under match light the curls now read as separate locks with shadow between the coils. Same triangles (39.9k); numpy and PIL only, and the rebuild is byte-identical. Before and after: `kenny_hair_strand_atlas.jpg`.

**Skin: less tanned.** The owner: "I think we made him too tanned ... more like the references". Under match light his forehead rendered G/R 0.63, B/R 0.56, against the studio three-view's 0.72 and 0.63: too orange rather than too dark. `KENNY_SKIN_TINT` 0.72/0.62/0.56 becomes 0.72/0.68/0.64, and the forehead now renders 0.68/0.62. Sheet: `kenny_skin_pass10.jpg` (before, after, the reference).

## 8 Nov — Kenny's entrance, matched to the owner's Dynamite clip

The owner shared his Dynamite entrance (113 s; breakdown in `gauntlet/refs/entrances/kenny_dynamite.md`, frames in `kenny_dynamite_a/b.jpg`). Against it:
- **Blue.** His stage beats are lit `KENNY_BLUE`, as the clip's blue light and blue-flame screens are. He walks out through blue smoke (`fog_on` at the portal), which clears on the pyro.
- **The pose.** Both arms straight up overhead with index fingers pointing to the roof (clip 0:42), where the first pass had the arms out wide. Then the finger guns at the crowd, as before. `Kenny_Stage_Pose` is re-keyed; the clips were rebuilt and the strike and paired libraries re-baked; the sha is re-pinned.
- **Fire, not shells.** A new `EntrancePyro` cue, `kenny`: flame pulses either side of the set and a white flash (clip 0:45–1:03). Its sound is the flame roar Roman's uses.
- **No chest-up handheld.** His last hold before the lift was still `face_walk`; it is now `hero_low`.

**Gates.** `test_entrance_director` (its Kenny tests now expect `pyro_kenny`, `fog_on` and `fog_off`), `test_entrance_cameras`, `test_match_audio` and the clip gates all pass: 136 cases.

## 8 Nov — Kenny's hair moves

The owner: "his hair should be able to move as it's long".
- **The shader.** The curls and the crown's lengths now wear `core/materials/hair_card.gdshader`, which draws them as the old material did: atlas times vertex colour, alpha to coverage at 0.2, and HairLook's anisotropic highlight. It adds a vertex sway weighted from none at the root to all of it at the tip (squared), so the lengths swing while the roots stay put. The cap keeps its StandardMaterial3D.
- **The spring.** `KennyModel` drives the sway from a damped spring on his head bone's acceleration: stiffness 55 (about 1.2 Hz), damping 4.2, gain 0.012, clamped to 9 cm. Lunge forward and the lengths are thrown back, swing past and settle. A teleport or a cut carries no motion. The crown's lengths take a quarter of it. There is a faint idle drift.
- **Gates.** The new `test_kenny_hair_sway`: the swing goes against the motion, is clamped, and comes back to rest within 5 s; the ringlets and slick wear the shader. `test_kenny_model` and `test_hair_shadow_pyro` pass. Under match light the look is unchanged.

**Kenny's entrance, second pass against the clip.** He now walks out filmed from behind, low, into the light through the smoke, with the clip's white strobe two and a half seconds out. After the pose he stands still in the spotlight for 4 s (`KENNY_SPOT_HOLD_TICKS`, on `ramp_long`) before he goes down the ramp. Notes: `gauntlet/refs/entrances/kenny_dynamite.md` (second pass).

**Skin.** The owner: "You made Kenny too pale now". `KENNY_SKIN_TINT` is now 0.73/0.65/0.59, halfway between the tanned 0.72/0.62/0.56 and the pale 0.72/0.68/0.64.

## 9 Nov — Kenny: cheeks, hair volume, nipples, arms-up pose

- **Cheeks.** The owner: "I don't think his cheeks were that dark in the head texture I supplied." They weren't. The atlas carries his photo's peach cheeks (G/R 0.60), but under match light they rendered brick red (0.38–0.46 against the forehead's 0.63). A/B renders ruled out the textures, import settings, roughness, subsurface, hair shadows and the head reshape: the cheek planes turn away from the truss key. `cheek_lift` in `build_kenny_textures.py` raises the cheeks in the albedo (green and blue most), now 0.50–0.57. A further lift on the side planes went blotchy and was dropped. What remains between the render and his texture is mostly shape: Cody's narrower face under Kenny's broad one.
- **Hair a little less big** ("like you had it previously"): front locks stand off 6–16 mm (was 12–30), ringlets 4–10 mm, curl swing and clump width narrower. 38.8k triangles.
- **Nipples** ("slightly too large"): `shrink_nipples` draws each areola in to 72% at its centre, easing out over 80 px of the chest atlas.
- **Arms distorted in his pose.** Arms straight up, the upper arm swung ~170° out to the side and the torso skin under it, which carries its weight transferred onto Cody's statue, pulled into two flaps (Cody's mesh does the same). Moving that weight onto the shoulder helper or the chest only moved the flaps. `Kenny_Stage_Pose` now takes the hands up a little wider and forward of the head: the same arms-up read, with much smaller flaps. Clips rebuilt, strike and paired libraries re-baked, sha re-pinned. `clip_shot` gains `--lift` to frame poses on the turnbuckles.

## 9 Nov (2) — Post-match turnbuckle celebration; Kenny's brows, crease and hair colour

- **Post-match.** The owner: "instead of Aubrey raising their hand, have them climb a turnbuckle and celebrate, basically like they do during their entrance." After the bell Aubrey steps back across the ring (`AFTER_BELL_STEP`). `PostMatch` walks the winner to the nearest corner clear of the loser, faces him out, and plays the entrance corner beats: climb, his own corner pose (`kenny_corner_wings` for Kenny, `corner_pose` otherwise), step down. A low shot from outside the post frames it. Then the celebration shots, and in a title match the belt. `test_post_match` now checks there is no raise and that he poses on the corner.
- **Kenny's "crease" and "missing" eyebrows were one thing.** Cody's brow ridge (peak y 1.730, the forehead 6–8 mm behind it by 1.750) throws its underside into shadow under the truss. The light, soft brows from the photo merged into that shadow as one dark band. It shows with no reshape at all, so it's Cody's geometry. `KennyFaceShape` now fills the step above the ridge and sets the ridge back along its width. `brow_hairs` darkens and sharpens the photo's brow hairs (hairs only, not the skin round them).
- **Hair colour.** "A bit less blonde, just some blonde highlights but generally a little more brown": the lengths are light brown (tip 184,134,82). 30% of clumps carry the blonde (`PLATINUM_TONE` 1.30–1.50).
- Backlog rows 11 and 12 (two-sided ladder, ladder-top pose close-up) are tagged with the owner's 9 Nov request.

## 9 Nov (3) — No stall before the face-off, poses at the face-off, no shots from behind, new pain voices

- **Straight to the corners.** The owner: "There's still stalling after they hand over their props ... They stand in front of each other staring, instead they should just each walk to their corner." Each entrance now ends in his start corner (`faceoff_corner`), facing the other man's. The mid-ring stand and the second walk are gone (`_add_faceoff` keeps a walk only if a man is short of his corner). His last walk is framed by `ring_high_corner`, not the entry crane, which swung into the rig as he crossed the ring.
- **Poses at the face-off, then a grapple.** Nose to nose they each hit their signature (`faceoff_pose_clip`): Roman's finger, Cody's arms out, Kenny's arms up and finger guns, 2.6 s on a wider two-shot (`_faceoff_pose_wide`). Then a 1.5 s stare on the push-in, and the bell. The AI opens with a grapple (`_opening_grapple_done`). Checked by tests. **Not yet seen on a render:** the probe's skip options don't reach the face-off.
- **No camera from behind.** "The camera angle behind the wrestlers during the entrances, get rid of it." `corner_low` was inside the ring behind him on the turnbuckles; it now shoots from outside the corner, low and in front (`corner_front_shot`). `over_shoulder` is out of every walk rotation (now `barricade_track`), Kenny's walk-out (now `steadicam_front`) and Cody's ramp stand (now `lip_hero`).
- **Pain voices.** "They sound like an elephant whaling." Measured: the light grunts and groans sat at 270–390 Hz, held and tonal for up to 0.6 s. `tools/audio/rework_pain_vox.py` (deterministic) remakes them:
  - light grunts: the 0.2 s onsets of the low, breathy heavy grunts (114–170 Hz);
  - groans: four low takes from OpenGameArt's CC0 "grunts of male death and pain", trimmed and down 12%;
  - yells: down 15% at the same tempo.
  Freesound is blocked from this environment, so it uses sources reachable here. Credits updated.

## 9 Nov (4) — Realistic fire; dangerous weapons under the apron

- **Fire.** "Make fire look more realistic." Every fire (a man alight, flaming tables, venue fires, pyro jets) drew one static procedural sprite, additive, and the venue's 64 overlapped ~35 deep into a white column. `core/materials/flame.gdshader` now draws each tongue with scrolling noise: edges that waver and licks that break off the tip. It's coloured by its own heat (pale core, orange body, deep red edges), soft against bodies and the floor, and fades before the card edge so no rectangles show. Fewer, larger tongues (venue 22, a man 16). A man's flames leave smoke puffs where they die (`smoke.gdshader`, a sub-emitter).
- **Under the apron.** "Add a few of the more dangerous weapons under the ring apron." In No Holds Barred, `WeaponStock.APRON_LAYOUT` lays six at ringside half under the skirt from the bell: barbed-wire bat, sledgehammer, light tubes, nail board, barbed-wire chair, knife. They're loose floor weapons either man can grab.

## 9 Nov (5) — Kenny's dark cheeks: Cody's face shape, softened

- The owner: "Same with that dark shadows. The cheeks, is this from Cody? I don't see it on our face texture image." Yes. Unshaded, the atlas's cheeks are his photo's even peach. Rendered with SSAO off, the dark under-eyes and side-of-cheek bands stayed, so it isn't occlusion: it's Cody's narrow, flat-fronted face turning sharply away from the overhead truss keys, plus his under-eye bags.
- `KennyFaceShape.relax` relaxes the under-eye and mid-cheek surface (welded Laplacian, 14 passes) and rebuilds its normals. `soften` bends the side-of-cheek and under-eye normals up and to the front, toward the keys (bent only frontward, nothing changed, since the keys are overhead). The silhouette is untouched.
- Under match light, mean brightness: under-eyes 93–96 → 133–137, outer cheeks 89–91 → 121–143, forehead 157 → 162. Some shade stays low on the side of the jaw where his photo's stubble is.

## 9 Nov (6) — Hitting a man who's down; Irish whips that happen

- **Ground attacks.** The owner: "Wrestlers should be able to hit the other wrestler who is down. They should be able to bend down to punch them, stand and kick them, and hit them with weapons. The victim should sell these blows." Stomps (legs, body) and the fist from one knee (head) already existed and land in AI matches (moveset_tally: `ground_stomp`, `ground_fist`). What was missing:
  - **Weapons:** a weapon swing at a man on the mat could never land (DOWN is unhittable for standing strikes). Now a swung or carried weapon (`ground_weapon_ok`: not a gun, launcher, spray or whip) comes down on him as a ground attack. It wears the weapon (dents, shatters) and keeps him down 1.5 s longer.
  - **The fist from beside him:** beside the body he alternates the stomp with dropping to a knee to punch the head, so the punches don't depend on him reaching the head.
  - **Sells:** a ground hit never emitted `hurt`, so the man down never made a sound. Now he grunts (heavy for a weapon or a punch), and the on-mat flinch is 1.6× a standing one (2.2× for a weapon).
- **Irish whips.** "Irish whips are not working, I never see them." The whip works end to end (`rope_return_probe`: whipped, off the ropes, met with the rebound move). It was just rare: 18% of the few holds after the opening, and a seeded match ran 70 s with none. Now `WHIP_CHANCE` is 0.45.

## 9 Nov (7) — Kenny's broader, rounder head

- The owner: "building him a broader, rounder head". Measured on the three-view's front in eye spacings: Cody's face ran 1.93 from the eyes to the chin (Kenny's ~1.75), and Cody's jaw at the mouth was ~0.80 of his cheekbones (Kenny's ~0.89). That's a long face tapering in, against Kenny's shorter, broad lower face.
- `KennyFaceShape.TABLE` adds:
  - the lower jaw out 7 mm a side and the jaw angle squared out 5 mm;
  - the lower cheeks out 3 mm and the cheekbones 4 mm;
  - the cheek's front-to-side turn carried forward 3.5 mm, so it rounds instead of cornering;
  - the chin up 3 mm.
- All moves stay clear of the neck seam (`test_kenny_model`). The cheek normal bend eases to 0.30/0.35, since the broader planes catch more light.

## 9 Nov (8) — Powerbomb, Cross Rhodes, knees and elbows

- **Powerbomb.** "cradle them on their shoulders and then powerbomb them with force." On the lift, he's now folded at the hips across the attacker's shoulders (pelvis 1.46 m, hands at the back of his thighs). The slam pitches him through 40° → 140° in seven frames, and he's driven down head and upper back first (impact at frame 37). He lands a little further out (0.55 m) and settles supine.
- **Cross Rhodes.** "hold him from behind, and do that twisting motion ... spikes the victim on his head, it's high force." The defender starts behind-on (rotated −90°) and is pulled round into the hold, then turned through the twist. The spike now accelerates into the mat (frames 21–26), instead of easing in.
- **Kick knees.** "during kicks, the wrestlers leg bends the wrong way sometimes." The leg IK's bend axis was taken from the pole alone. When a kicking foot is near hip height, the target's direction nearly lines up with the pole and the axis flips. A kick that names its knee now bends about the pelvis's own hinge axis once the foot is off the mat (blended in by foot height, so a planted foot or a kneel is unchanged). A pose that names a backward knee (a prone dive, a roll under the rope) is left as written.
- **Cody's kneel elbow.** "kneel down pose, one of his elbows bends the wrong way." The right elbow pole pointed forward-out, bending the arm the wrong way (+48°). The pole now points back-down, giving −60° (a natural bend).
- New `tools/probe/joint_audit.gd`: the signed knee and elbow bend per clip, against Idle_Ready's sign, to find backward joints.

## 9 Nov (9) — Black smoke off every wrestler

- The owner: "black plumes of smoke rising from the back of each wrestler from the start of every match". Root cause: the fire's new smoke (9 Nov (4)) is a sub-emitter of each wrestler's `ManFire` flames, meant to puff only where a flame dies, but it was created with `emitting = true`. So it ran on its own from the bell, off every man, at the flame's height on his back. Now it starts off and only the flames fire it. Pinned by `test_fire_smoke_only_puffs_off_a_dying_flame`.

## 9 Nov (10) — A wider cut through the ropes and for Cody's coat

- The owner: "When each wrestler is entering through the ropes during their entrance, I want the camera to cut to a different angle further zoomed out. Use that same angle when Cody is handing his coat to Aubrey. The animations for those isn't great so I want to hide them a bit."
- Every man's rope step, and Cody's coat-off, turn and hand-out, now cut from the ring arrival's crane to the rope wide (ringside on the hard-camera side, 3.1 m up), opened from 50° to 60°.
- The crane's clock keeps running under the wide, so cutting back picks it up where it would have been, instead of booming down again from the top (the camera judge's warning).

## 9 Nov (11) — Cody only goes up top for a man who's down

- The owner: "The top rope moonsault from Cody doesn't make sense. He should only do this when his opponent is down for enough seconds to land on them. He shouldn't do it when his opponent is standing and healthy."
- The climb onto a standing man was the crossbody: the referee sent him up as his opponent started to get up, and by the time he had walked, climbed and stepped up, the man was on his feet and fresh. The referee no longer starts it. Off the top is now only the moonsault, onto a man down in reach of a corner, who is held down while Cody climbs.
- Pinned by `test_the_referee_never_sends_him_up_for_a_man_on_his_feet`.

## 10 Nov (1) — Cody's stance on the top rope; sound round 4

- The owner: "his arms morph when he's standing on the ropes for that move", then on the first fix, "Arms and shoulders deformed". The stance (`TOP_ON` in `wrestling_clips.py`) held his hands straight out behind his shoulders at shoulder height while he hunched 38 degrees forward, which dragged the shoulder girdle up into his neck. He now stands fairly upright over bent knees, arms out and down with the elbows bent back, clavicles at rest. Checked on rendered frames (`face_shot --clips strikes/top_rope_step --body`).
- Sound round 4 merged (the reviewed revisions): ring bumps that land on their frame, steel that rings and glass with a top end, low groans, a real count slap, winded breaths, one-effort heavy grunts, breath-driven light sells, the bell at its own pitch, pyro and the finish roar on their frame. Sources and licences in `game/assets/audio/CREDITS.md`; rebuilt by `tools/audio/build_sfx_round4.py`.
- Open: `test_pair_clearance` reports Cross Rhodes' facelock hands 0.10 m off their hold (limit 0.05); not touched by this change. The owner also asked for a review of Cody's proportions around the arms, neck and shoulders.

## 10 Nov (2) — Cody's neck and shoulders

- The owner: "Review Cody's body shape around his arms neck and shoulders, still doesn't look like right proportions".
- Measured off the supplied mesh, the top of his shoulders was a shelf: from the side of the neck out past the shoulder joint the skin stayed at 1.55-1.59 m, 11-14 cm above the joint, and higher 10 cm out than on the centre line. `CodyBodyShape` (new, applied at load after the face) lowers that shelf with one broad smooth field so the trapezius slopes from neck to shoulder, and draws the sides of the neck in 7 mm. Rest geometry only; bones, weights and clips are untouched. Kenny, built on Cody's body, gets it too.
- `BodyBulk.CODY`: the clavicle gain, which thickened the neck and raised the same ramp, cut from 12 mm to 3 mm; the upper arm from 16 mm to 12 mm.
- Checked on `model_turnaround` front, three-quarter, side and back, before and after.

## 10 Nov (3) — Roman's entrance: one crane, the low angles kept, no zooming

- The owner: "There are a few too many crane shots ... Ensure to keep the angles below his waist which look up (eg the angle during his lower third display), I like those angles as they are realistic. Otherwise there's just a bit too much crane zooming." A camera-director pass proposed a new sequence. A judge reviewed it (7/10, 15 changes), and it was revised before it was built. The proposal and the review are kept outside the repo.
- **Crane moves: 7 → 2.** There were four walk cranes on the ramp, one on the stage walk-out, the ring arrival's crane, and that crane restarting from 5.2 m for the ula fala. Now there is one walk crane off the finger coming down, plus the ring arrival's crane, whose clock carries across the new rope wide (9 Nov (10)). The walk crane keeps a fixed 34° lens: it booms but no longer zooms. It lands exactly on the frame the owner liked under his lower third (`low_lead`, `EntranceDirector.low_lead_shot`), now 0.85 m over his feet, below his pelvis bone (0.90–0.96 m through his walk, measured), looking up into his chest.
- **The lower-third angle.** Under the old cut the card went up mid-boom. The lens was below his chest for only the last ~0.6 s of the card's 4 s; what the owner remembered was the crane's landing. That landing is now a held shot, and the card sits inside it with ~2 s to spare at each end. The card now comes off the director's own clock (`CARD_ON_SCHEDULE`, the ramp card at half way), not the announcer's audio. A commentary line on the shared voice lane could hold Justin's name back, and the card with it.
- **The walk** (R-41's grammar and the 2021 SmackDown gimbal, the Megalodon rig carried underslung ahead of the talent) is cut on the bar lines of his music. After the crane it alternates three framings, all below the waist and looking up:
  - `low_lead` (34°);
  - `low_wide_up`, the ultra-wide (0.85 m up, 50°);
  - `barricade_low`, the side track (0.85 m up), moved inside the ramp barricade's inner face rather than into the panel.

  A side shot always sits between the two fronts, so they never jump-cut into each other.
- **The stage and the lip.**
  - The portal long lens is held at 16° instead of creeping, and the stage pyro fires a tick earlier, so that lens no longer flashes for one frame before the pyro wide.
  - The lip's push-in is a locked, low, head-on full figure.
  - The face is a telephoto from his chest.
  - The finger now goes up on the low three-quarter (`lip_hero`, one arc across both beats). The old 0.47 s cut to `hero_low` straight into the pyro wide is gone.
  - The finger hold is the low ramp wide lowered to 0.8 m and locked.
  - `set_entrance_shot` gains `push`: a held shot can stay locked (no creep-in) and still breathe.
- **In the ring.** The finger had been on the finished arrival crane, which stood behind him (the owner, 9 Nov: no shots from behind). It is now low in front of him (`ring_low_up`: 0.85 m up, 3.5 m off, 34°), clear of the rig on its own aim; the judge's 1.0 m / 3.0 m / 40° had 30 rig points in frame when measured. Hands on hips and the ula fala off are one low three-quarter (`ring_hero_low`, 40→50°), inside the ropes, backlit by the rig as 2K26's is. The hand-off goes to the high corner.
- Cody and Kenny are unchanged, and so are the step through the ropes and Cody's coat (9 Nov (10)).
- **Tests** (`test_entrance_cameras.gd`). `_audit_roman` plays his whole entrance in both orders and checks, tick by tick:
  - at most two crane moves;
  - no zoom inside a shot;
  - every low framing's lens is under his `pelvis` bone and aimed at least 5° up;
  - the side of the line in his frame;
  - nobody (the other man, Aubrey, the timekeeper) between the lens and him;
  - no lens in the deck, a barricade panel or a post;
  - no shot on screen under 1.5 s, and the two fronts never adjacent;
  - the card only over `low_lead`, 1.5 s clear of both cuts.

  The walk test now pins his three kinds and the bar lines. The eye-level test says his low walk is the owner's choice.

## 10 Nov (4) — Match types: the Steel Cage

The owner: "new match types ... 1) Hell in a Cell 2) Ladder Match 3) TLC match 4) Casket Match 5) Ambulance Match 6) Steel Cage match", each researched against the real rules, AEW Fight Forever and WWE 2K. The Steel Cage comes first, because Hell in a Cell is built on its cage and its escape. Research and numbers: `gauntlet/refs/steel_cage.md`.

- **The rules.** STEEL CAGE on the select screen (`MatchRules.Mode.STEEL_CAGE`). It's won by pinfall, submission or **escape**: both feet on the floor, over the top or out the door (the WWE rule; `MatchReferee.declare_escape`, method `"escape"`). There's no DQ or count-out and no weapons, and nobody goes through the ropes. AEW Fight Forever has no cage match at all, so the 2K mechanics are the reference.
- **The cage** (`core/ring/cage_builder.gd`, original, modelled in code like the ring's posts and ropes). It stands on the apron edge, 4.1 m tall (5.1 m from the floor). It has a dark steel frame: corner posts, four rails a side, two posts per wall. Chain-link panels hang between them, a generated deterministic alpha texture with mipmaps, so it hazes at broadcast distance and reads as wire up close. The door is mid-wall on the hard-camera side and swings outward. Thin collision walls. `CageBuilder.Spec` takes the dimensions, door and roof, so Hell in a Cell is a second spec, not a second builder.
- **Getting out** (`core/match/cage_escape.gd`, one new FSM state, `CAGE_ESCAPE`). Push into the cage (the gesture No Holds Barred uses for the ropes) and he climbs: up the wall in 4.5 s, onto the top rail and straddling it for 4 s, down the outside, and a 1.4 m drop to the floor. At the door, the same push calls for it: an official outside unlocks it at 3 s and swings it open by 6 s, and then he steps through the ropes and out. Push away to climb back down. As in 2K, a climb can be stopped until he is two-thirds of the way over the top, and the door until the exit starts.
- **Being stopped.** Push into the wall beside a climber and you climb after him; when your hands reach his boots, he's pulled off. He falls back into the ring on a kinematic arc (the rope colliders stand where the fall starts), takes `cage_fall`, and the panel rattles. From the top it is a signature-tier knockdown. A blow on a low climber knocks him off the same way. At the door, a blow before the exit stops him and the door swings shut.
- **The rally.** A man down while the other escapes recovers at twice the rate, and off anything short of a finisher he has at most 5 s of it left (then the quick rise). So an escape straight after a signature is a near-escape, pulled off the top, and one after a finisher gets out. That's the strategy 2K's guides teach ("wait until he has taken significant damage").
- **The steel as a weapon.** A whip at a side can go into the cage instead of the ropes: he goes face first into the steel above the top rope, takes `cage_ram`, and goes down. The panel rattles and the steel rings (`hit_the_cage`, `MatchAudio`). The AI chooses it on a seeded roll in a cage match only; a player holds WEAPON as he whips.
- **The AI.** It goes for the cage only off a big knockdown: half its signature knockdowns before the finish (near-escapes, at most three a match), and in the finish when the story gives him the match and his seeded roll ends it by escape (40%). It takes the door when that's about as near as the wall. Against a man getting out, it climbs after him, or hits him at the door.
- **HUD.** An ESCAPE bar in the escaper's colour, centre bottom, with where he is (CLIMBING, OVER THE TOP, DOOR OPENING, THROUGH THE DOOR...), outlined while he can still be stopped. A prompt at the wall (PUSH INTO THE CAGE · CLIMB, PUSH TO THE DOOR · CALL FOR IT), and STOP HIM while the other man is going.
- **Tests.** `test_steel_cage` (20). The regression set for what it touches all passes: FSM, state animations, authored clips, IK, loop reachability, NHB outside, ladder climb, rope clamp, whip rebound, HUD, title screen, weapon AI, determinism. Probes: `cage_shot` (Forward+ frames of each beat), `cage_match_probe` (seeded AI-vs-AI cage matches: how each ends, attempts, pull-offs, rams, and each run twice to check the end state matches).
- **Not yet.** No new animation clips: the climb, the straddle and the descent reuse `ladder_climb`, and the drop `idle_ready`. `wrestling_clips.py` has work in progress on main, so a straddle-over clip and a drop-and-land are a follow-up, to be authored there.

## 10 Nov (5) — Tables that break like tables

- The owner: "table breaks - ensure carnage for both normal table breaks, glass table breaks and announce table breaks. The table should spectacularly break, look realistic and make a loud crash sound".
- Looks: `BreakDebris` (new) carries the loose wreckage. The wooden table snaps through the middle and throws board chips, long splinters and a puff of dust; the glass bursts into shards with a shower of glittering fragments that rain down and stay on the mat. Checked on `tools/probe/break_shot.tscn` (new: the set piece on a bare stage, grabbed at ticks after the break).
- Sound: three built families, `table_break_*`, `glass_break_*` and `desk_break_*`, each one loud file of the boards or sheet going, the pieces and the man landing in it (-8 to -11 LUFS against the old crack's -14). Cut from CC0 Red Library recordings by `tools/audio/build_break_sfx.py`; nothing synthesised. Sources in `game/assets/audio/CREDITS.md`.
- Pinned by `test_the_break_sounds_are_there_for_the_table_the_glass_and_the_desk`.
- Open: the announce desk's own debris has not been looked at on a rendered frame.

## 10 Nov (6) — The camera shakes on more moves

- The owner: "I want the camera shake effect more more moves, similar to aew fight forever".
- Before, only big strikes, signatures, finishers, knockdowns, table breaks and gunshots shook it. Now also: a solid strike short of a big one (damage 5 and up), every weapon shot (harder for a big one), every throw or slam that leaves him down (on its contact frame; holds do not), a man into the cage steel, through the announce desk or into the screen, and a dive or moonsault landing. Jabs still do not shake.
- The throw's shake and the slam cut's shake land on the same frame; they now take the larger of the two instead of summing to the ceiling.
- The setting (off / low / high) scales all of it as before. Pinned by `test_more_moves_shake_the_camera_as_fight_forever_does`.

## 11 Nov (1) — Each man throws the strikes of his own style

The owner: "Cody and Roman are doing the back spinning kicks, that shouldn't be
in their moveset. It makes more sense for Kenny. Review all the new moves we
created and assign them to the appropriate wrestlers based on their usual
styles."

The 9 Nov strike batch had gone into all three movesets. Now, in
`core/ui/roster.gd`:

- **Kenny** keeps every new strike: both turning back kicks, the side kick, the
  clinch knee and the flying knee. He also gains the cyclone kick and the
  spinning back elbow, which were sitting unused in the shared pool.
- **Roman** keeps his punches, the gut punch, the heavy kick (his big boot) and
  the front kick. The spinning, side and flying kicks and the clinch knee are
  gone.
- **Cody** is a boxer with the Bionic Elbow: jab, hook, cross and the dropdown
  uppercut. The new kicks and knees are all gone.

The hurricanrana counter off the ropes, which came in with the 10 Nov whip
batch, is Kenny's alone as well. Roman and Cody keep the rebound slam.

`test_movesets_fit_each_style` checks that only Kenny has these moves.

## 11 Nov (2) — The Irish whip and the rope run, smoothed

The owner: "the animation for the Irish whip and running the ropes looks very
clunky. Review these and fix them."

I rendered a whip and a rope run frame by frame with a new probe,
`tools/probe/whip_shot.gd`. It shows the ring and the two men every few ticks
and logs each man's state, speed and facing per tick. It found five problems,
all now fixed in `wrestler_controller.gd`:

- **The whipper froze.** After letting go, Roman stood in the pair's last pose,
  arm out, for over a second while Cody ran the ropes. The state machine was
  still on the hold's node. He now goes back to his stance as he lets go.
- **He spun on the spot coming off the ropes.** He hit the ropes chest first,
  then on the first tick of the return run the root turned 180°. The
  inertializer spread that turn over a quarter second of sprinting sideways.
  Now he turns in the ropes as they push him off (`_turn_off_the_ropes`, the
  last 16 ticks of the load), so he leaves them already facing the ring.
- **He popped 0.4 m.** The throw-back put him back where the rope collider had
  stopped him, in one tick. The push-off now eases him back there during the
  turn, so nothing snaps.
- **His speed stepped.** It went 9 → 7.65 → 7 m/s. He now comes off the ropes
  at the run's own speed.
- **Running attacks stopped dead.** The run-in went from 7 m/s to nothing in
  one tick, then the clothesline played its strides on the spot. It is now one
  motion: the strike is thrown from 1.8 m out (`RUN_IN_REACH`) and he brakes
  over its wind-up into contact. The two-man running moves are still picked as
  often, and still catch him close. This also covers backlog #57.

Tests: the whip, rope, running-attack, cage and Lights Out suites, 75 cases,
all pass. `test_a_real_rope_rebound_continues_into_an_attack` now detects the
attack by his state. The plain clothesline leaves no attempt record, so the old
check missed it.

## 11 Nov (3) — Hell in a Cell, the Ladder match, and steel-coloured cages

The owner asked for "Hell in a Cell, Ladder, TLC, Casket, Ambulance matches".
This entry covers the first two. The select screen's match-type bar is now two
rows, to fit eight types.

### Hell in a Cell

The spec is in `gauntlet/refs/hell_in_a_cell.md`.

- A roofed cell, 6.1 m tall, stands on the arena floor round the ring and the
  ringside mats, inside the barricade. It is
  `CageBuilder.Spec.hell_in_a_cell()`, built in code.
- Pinfall or submission only. Escaping does not win.
- Anything goes inside: no DQ, falls count anywhere, and the weapons under the
  ring are in play. The stage's weapons are not, because the stage is outside
  the walls.
- A man whipped on the floor goes into the cell wall: it rattles and he goes
  down. In the ring, a whip still goes to the ropes.

### The Ladder match

The belt hangs over the ring on a cable (`HangingPrize`), out of reach from the
mat.

- A ladder stood up near the belt goes under it.
- The man who climbs it stands on top, reaches up with both hands and tugs.
  After 2.5 s the belt comes down and the match is his (`declare_prize`).
- Any hit on him, or a shove at the ladder (`tip_ladder`, strike beside it),
  knocks him off, and the belt springs back.
- No pinfalls or submissions.
- The AI fetches a ladder from under the ring and stands it under the belt
  once the other man is down or away. It climbs when the way is clear. The man
  down gets up to tip him off, unless the match's story gives the climber the
  finish (`MatchFlow`).

A fix for every ladder climb came out of this. He was held at the ladder
foot's distance all the way up, so at the top he leaned out over the mat with
his boots stretched back to the rungs. He now comes in toward the apex as he
climbs and stands on top of it.

### Steel, not black

The owner: "The hell In a cell and the steel cage should not be black. They
should be a steel colour like the attached reference images."

The frame was near-black, highly metallic paint. In a dark arena, a metallic
surface shows what it reflects, which is black. Frame and wire are now light
galvanised steel, less metallic so the arena lights light them. Hell in a
Cell's frame members are 2.4× deeper, like the box truss in the references.

### TLC

TLC is the Ladder match plus tables and chairs. At the bell, two tables, two
ladders and four steel chairs are laid out on the ringside floor round all four
sides (`WeaponStock.seed_tlc`). The AI's weapon runs favour them four to one.
The table spots from Lights Out are all on.

The Ladder match's ladders no longer wear out. Every weapon used to expire
after 45 s, so a ladder stood under the belt would have vanished mid-match.

Tests: `test_hell_in_a_cell` and `test_ladder_match` are new. The cage,
ladder, whip, rope and Lights Out suites all pass. Probe:
`tools/probe/gimmick_shot.gd`.

## 11 Nov (4) — The Casket and Ambulance matches

The last two of the owner's five match types. Specs:
`gauntlet/refs/casket_match.md` and `ambulance_match.md`.

- **The props:** an original casket at ringside (black lacquer, brass bars,
  satin lining, on a draped bier), and an original unbranded ambulance backed
  down the ramp with its rear doors open. Both are built in code.
- **The shared finish (`ShutIn`):** whipped at the casket's open side or the
  ambulance's open back, he goes up over the side into it and lies there. The
  man who sent him shuts the lid or the doors, and that wins.
- **Near-misses:** before the match's story reaches its finish, he gets a hand
  to the lid, shoves it back into the other man and climbs out.
- **A new FSM state, `SHUT_IN`:** a scripted path with no gravity or
  collision, which no strike can interrupt.
- **AI:** on the floor near the container, it hauls the man down up, grabs him
  and sends him in.

Frames from `gimmick_shot.gd --only casket,ambulance` show the ambulance
sequence end to end: the tumble in, lying there, the doors swinging shut. The
casket's frames were blocked by the ring post at that camera angle; that gets
a better angle in the next pass. Tests: `test_shut_in` (6 cases) passes, with
the cage, whip and rope suites.

One earlier note: the "chain-link wire thicker" sentence in 11 Nov (3) did not
make it into that entry. The wire is half as thick again (`WIRE_WIDTH` 0.24),
so the cage panels read as the grey mesh in the references.

## 11 Nov (5) — Cage and cell panels to the references; the cage door by hand; the wire cutters

The owner sent reference photos (three of Hell in a Cell, one of a steel cage)
and said: "Match the amount of cell and cage panels from the reference images.
On the current cell, it looks like there's too many", "review the design of
the top of the steel cage", and "the door can open and close by the
wrestlers".

- **Hell in a Cell:** 4 panels across each wall (was 6) and 3 rows (was 5),
  and a 4×4 roof. The roof is now one panel and one collision box per bay, so
  the middle four can dent and give way. That roof play comes next.
- **Steel Cage:** 4 panels across and 2 rows. Round its top runs a lip of
  ladder truss 0.32 m deep, a second rail inside the first with rungs
  between, as the reference has it.
- **The Steel Cage door:** the wrestler works the latch and swings it open
  himself, in 1.3 s. It was six seconds of waiting for the official outside.
  It still swings shut behind a man who lets go, or is hit at it.
- **Wire cutters:** a new weapon, original bolt cutters with red-gripped
  handles and steel jaws (`tools/blender/weapons/wire_cutters.py` →
  `assets/weapons/wire_cutters.glb`). Hell in a Cell's padlocked door is cut
  open with them; that is wired in the next batch.

Rendered in the arena and compared with the references. Tests: the cage, cell
and weapon suites pass (78 cases).

## 11 Nov (6) — The Hell in a Cell roof, the cell lowering, and a camera for inside the cell

The owner asked for a fight on the roof, researched against the 2K games: "the
camera follows them up there ... they should be able to teeter off the edge
... fall off or be pushed or knocked off ... crashing to the ground or through
a table below like a ragdoll ... the panel opens and the victim falls through
the roof". Then: "Act as our camera director to come up with a hell in a cell
specific camera plan so the cell doesn't spoil the view", "the cell should
lower after the entrances", and "play the attached music when the cell is
lowering (no looping)".

- **The door and the roof:**
  - The referee padlocks the door. Wire cutters from under the ring cut it
    open in 1.5 s.
  - Men climb the front wall onto the roof and back down. A weapon in hand
    goes up with them.
  - At the edge they teeter. A spent man knocked down near it goes over, to
    the floor, through a table stood below, or onto the desk. A ragdoll
    (`FallRagdoll`) carries the limbs on the way down.
  - A man can dive off the roof's edge onto a man lying below.
  - The middle four roof panels dent under slams, sag, and on the fourth
    swing open, dropping the man into the ring.
- **AI:** late in the match, after a big knockdown, one man fetches the
  cutters, cuts the lock and goes up; the other follows. On the roof they
  strike and grapple. After a fall the man left up there climbs down, and the
  two find each other round the outside of the cell.
- **The cell came in from 5.0 m to 4.7 m** from the ring's centre. At 5.0 a
  man could not get round its corners past the barricade's chamfer, so after a
  fall both men stalled on opposite sides and the match never ended. The
  corners are now rounded in the keep-out too.
- **The cell lowers after the entrances:**
  - During the entrances it hangs on four chains above the lighting truss.
  - After the corner introductions it comes down over 9 s. The house goes
    dark and white strobes fire round the truss corners in turn.
  - It lands with a flash, a steel crash, the walls rattling and the crowd
    popping, and the padlock goes on.
  - Online sources describe the descent as a tension beat, with the men
    staring up at it, but give no lighting cue; the strobes are our design.
- **The owner's lowering music** ("Imminent Danger") plays once from the
  start of the descent, runs under the face-off and fades out at the bell.
  The crowd ducks under it. It is credited in `assets/audio/CREDITS.md` as
  owner-supplied.
- **The match camera inside the cell:**
  - Every coverage stood 6–9 m out, so it looked through the cell's walls,
    and the default camera's line crossed the upper rail.
  - Now, with both men inside, it comes in along its own line of sight to
    just inside the walls, at the same angle, with a wider lens so they stay
    the same size.
  - With both men outside the cell, it shoots from the crowd side of the wall
    they are at.
  - The plan is in `gauntlet/refs/hell_in_a_cell_camera.md`.

Tests: the cell, Hell in a Cell and steel cage suites pass (33 cases),
including new ones for the lowering and the music. AI-vs-AI Hell in a Cell
(seed 1) ends with a pinfall winner after the door cut and a roof fight.
Still to do: rendered review of the lowering and the inside camera; the fall
and panel-break camera cuts.

## 11 Nov (7) — The padlock, a real door, falls on camera, slammed into the steel

The owner: "do 1-7" from the Hell in a Cell backlog.

- **Renders reviewed:**
  - the in-cell match camera (before and after: the rails and posts no longer
    cross the action);
  - the lowering (hung among the rig lights, the camera tilting down with it,
    landing square round the ring).
  - A ring post filled the foreground of the corner shot, so the inside
    camera now stays above the post tops.
- **Camera cuts for the cell's falls:**
  - off the edge: from the floor along the wall, looking up the steel and
    panning down with him;
  - through a panel: from the mat, up through the hole.
  - Both cut under every camera setting.
- **The referee's padlock:**
  - As the cell comes down, Aubrey crosses to the ropes on the door's side.
  - When it lands she signals, the shot cuts to the latch, and the chain and
    padlock go on with a clank.
  - With the entrances skipped, it is locked at the bell.
- **A real door:** the door's wall has a true opening now, and the leaf has
  its own collision that swings with it. A man who walks through the open
  door is on the other side once he is clearly through it.
- **Slammed into the steel:** a power move or bigger landing within a metre
  of a cage or cell wall drives the man into it. The panel rattles, there is
  extra damage, and the crowd reacts.
- **Steel cage dive:** already wired in the controller and AI. The flow probe
  now counts dives and cage slams.
- **Two AI loops found and fixed** (flow_probe, Hell in a Cell):
  - a man in the open doorway flipped sides every frame, and the other man
    chased him back and forth through it;
  - the first man onto the roof climbed straight back down when the other had
    not followed yet, then went back up, 28 times. Now he waits up to 7 s,
    then comes down for good.
- **The "both standing idle" figure** counts walking and running too, so the
  trips round the cell inflate it; the singles baseline is still to compare.

Tests: steel cage 20/20, after updating two for the new door collision.
Deployed at the owner's request ("commit and deploy now so i can play it")
while the three-seed Hell in a Cell flow probe and the new cell tests were
still running. Results follow in the next entry.

## 12 Nov (1) — The Samoan drop, re-keyed

The owner: "Re-key the Samoan drop ... to look like the real moves."

- **What it was:** Roman lifted the man into a fireman's carry, crouched, and
  the man slid off his shoulders in front. That is a different move.
- **What it is now** (`Samoan_Drop_Attacker` / `_Defender`,
  `paired_recipes.gd power_samoan_drop`):
  - The carry is as before: the man across both shoulders, face up.
  - Roman goes over backwards and sits through it onto his own back, with the
    man still on his shoulders.
  - The man is driven back-first into the mat across Roman's line, just beyond
    his head: the two of them in a T.
  - Then the rebound, the sell, and Roman's get-up.
  - The defender's root turns a quarter as his body's yaw comes round, so the
    settle is the stock `SELL_AWAY` with no snap into the down state.
- Clips rebuilt (314); the paired and strike libraries re-baked; the authoring
  file's digest re-pinned. Rendered side-on through `paired_shot` and checked.
- Deployed at the owner's request ("commit and deploy the updated samoan
  drop"), with the animation suites still to report.

## 12 Nov (2) — The spear without the stop

The owner: "Running moves and the spear in one continuous motion, with no stop
before impact."

**Why it stopped.** A running two-man move (Roman's spear, the running
powerslams) was only triggered once the men were 1.15 m apart. But the spear's
clip starts them 1.6 m apart. So at the moment of impact the game first slid
Roman half a metre backwards onto his mark, at a walk, and then played the
spear. That backward slide was the stop.

- **Caught where the clip starts.** A running paired move is now caught at the
  distance its clip starts the pair (`GrappleRig.start_gap`), so nothing is
  backed up.
- **The run is carried in.** A man running into the move keeps his own speed
  into its first frame, at an even pace: no walk-in steps, no ease to a stop
  (`GrappleRig._lead_in`, `RUN_CARRY_MIN_SPEED`). Standing grapples are
  unchanged.
- Running strikes already brake into contact (11 Nov).

Tests: the running-attack, spear, corner-spear, grapple placement and paired
suites pass (61 cases).

## 12 Nov (3) — The cell comes down slower

The owner: "the cell gets lowered too quickly. I want it to come down much
slower." The descent is now 30 s (it was 9). Most of the owner's 44.7 s
lowering track now plays under the descent itself, and the rest under the
face-off. The strobes walk the truss corners every 0.75 s through it, and the
camera's tilt down with it is stretched to match.

## 12 Nov (4) — Rummaging is never cut off; the weapon shown

Backlog: "Rummaging under the ring / on the stage is not interrupted". The
owner: once he is reaching under, he finishes and comes out with a weapon.

- **Not hit out of it.** While he is reaching under the apron, or into the
  stage's pile, and pulling it out (`is_digging_for_weapon`), a blow aimed at
  him does not land. The AI does not swing; it closes in and waits for him to
  come up.
- **Not empty-handed.** A player who lets go of the button before choosing
  still comes out with something: a chair, else the first thing in stock
  (`RUMMAGE_FALLBACK`).
- **The weapon shown.** As he comes up with it, the camera cuts from the reach
  under the apron to a low close-up of him holding it (`Cut.WEAPON_SHOWN`,
  1.4 s).

Tests: `test_weapon_rules` and `test_weapon_ai` pass. One older test, which
pinned the empty-handed let-go, was rewritten to the new rule.

## 12 Nov (5) — Hell in a Cell: no stall at the open door

The owner: "commit and deploy the hell and cell fixes". The last one left was a
stall: in the AI's way through the open door, a man could stop dead in the
doorway and turn back and forth.

- **The door leaf.** The open door's own collision still stood across the
  lane. It is now switched off once the door is a third open
  (`CageBuilder._door_leaf_shape`).
- **Which side he is on.** In the door lane he only counts as having gone
  through once he is 0.25 m past the wall line (`CellRoof.DOOR_PASSED`). Right
  on the line, his side flipped from tick to tick and his route with it.

Measured: `flow_probe --mode 3`, seeds 1–3, all three matches run to a finish
with nobody held at the door. The roof plan (the AI deciding to climb and then
giving up before cutting the padlock) is still being traced.

## 12 Nov (6) — The Samoan drop lands where it should

The owner, on the review sheet: "it looks like the attacker goes behind the
victim ... I dont think thats supposed to be how that move works". Then:
"commit and deploy the samoan drop once it passes".

- **The move now.** Roman hoists the man across both shoulders, face up, holds
  him there a beat, then falls straight back onto his own back and takes him
  down with him. The man lands flat on his back across the mat just beyond
  Roman's head, the two of them in a T, and Roman gets up beside him.
- **What was wrong.** The landing spot was on the wrong side. Roman faces the
  man at the start, so he falls back toward +x; the man was being put at
  −0.85 m, which is at Roman's feet, so Roman sat up and stood inside him. He
  now lands at +1.70 m (`paired_recipes.gd`, `power_samoan_drop`). The old
  clearance fit for the move was cleared with it.
- **Checked.** Overhead and side renders frame by frame (`paired_shot`), and
  `test_pair_clearance`: the Samoan drop is clean. That suite still reports
  three moves this change does not touch (the Cross Rhodes hand gap, and
  `whip_setup` and `running_grapple_inverted_drop`, which fail the same on
  main); the Cross Rhodes is being re-keyed next.

## 12 Nov (7) — Parity with the reference: the whip and six strikes

The owner: "I want you to work on those 9 improvements. Please have a sub
agent reviewer review each one after each fix, and score it again ... Your
goal for each is to get each to 10/10, matching with the reference clips."
Then two more loops each, twice ("to get it as close as possible to 10/10,
then deploy all changes"). Every loop was a render of ours stacked on the
AEW Fight Forever tutorial at 60 fps (`tools/anim/parity_sheet.py`), scored
by a read-only reviewer on speed, cadence, smoothness, like-for-like and sell.

| Move | Before | After 7 loops |
| --- | ---: | ---: |
| Irish whip (throw, run, ropes, return) | 5.0 | **7.4** |
| High hook | 6.0 | **7.6** |
| Side kick knockdown | 6.0 | **7.6** |
| Front kick (body) | 5.0 | **7.4** |
| Clinch knee (body) | 6.0 | **7.4** |
| Running flying knee | 6.0 | **6.6** |
| Turning back kick (body) | 6.5 | **6.4** |

- **The whip** is now the tutorial's swing-through. The whipper keeps the
  wrist, pivots 180 degrees and slings the man past his own body. The man
  runs at about 5 m/s, sinks about 0.25 m into the ropes, sits, pushes off
  and comes back at 4.6 m/s. It ends with an eased stop at the far ropes.
  Before, the man spun on the spot and ran at 9 m/s.
- **Strikes:**
  - Wind-ups and recoveries are cut to the reference's frame counts.
  - Both men stand in a fists-up guard; the owner's call ("Guard, lock-up
    reach").
  - Kicks that knock a man down play their own slower fall and carry him
    back.
  - A move can now drive a standing man back (`MoveDef.shove_m`; the clinch
    knee pushes him 1 m).
  - Raised legs bend with the knee up. The old forward knee aim twisted the
    thighs into flat ribbons.
- **Kenny has his own body** (`kenny_body.glb`, a copy of Cody's). The owner:
  "I want Kenny to have his own model and not have a dependency on Cody's."
- **Review tooling:**
  - `strike_pair_shot` renders both men at the move's real spacing. The
    referee's opening lock-up had been pulling them together.
  - It keys the light from the camera side.
  - Knockdowns, run-ups and pushes play as the game plays them.
- **Still short of 10:**
  - **Whip:** one slow tick at the throw-to-run hand-off and one at the ropes.
  - **Back kick:** the spin starts late.
  - **Flying knee:** the landing overlaps the falling man.
  - **Hook:** the sell's hand to the jaw.
  - **Kenny's hips:** the trouser bulge at the hip on high kicks is a limit
    of the body's skinning, logged separately.
- **Not in this deploy:** the Hell in a Cell roof AI and the Cross Rhodes
  re-key, both still in progress.

## 13 Nov: parity loops 8–9, the whip's rope beat, and move 7 as the arm-hook takedown

The owner: "I want all the moves to get to 10/10. Run one more loop for each",
then "run 2 more loops on this move" for move 7. Each loop was scored by a
reviewer against the AEW Fight Forever controls tutorial.

- **Strikes** (loop 7 → 9): hook 7.6 → 8.0, front kick 7.4 → 7.8, clinch
  knee 7.4 → 7.8, side kick 7.6 → 7.6, back kick 6.4 → 7.2, flying knee
  6.6 → 7.0. Fixes include the hook's fist to the jaw, the front kick's
  hop, the back kick's earlier spin and knee chamber, the clinch's two-hand
  head lock, and the flying knee landing short of the man it hits.
- **Whip** 7.4 → 7.5: no one-tick stop as the runner reaches the ropes; the
  whipper tracks him slowly and eases his turn instead of snapping 126°.
- **Move 7** 3.5 → 6.4 (four loops): the tutorial's strike knockdown is an
  arm-hook takedown, not a spinning kick. It is a new two-man move,
  `strike_arm_hook_takedown`, thrown from the strike button
  (`WrestlerController._throw_paired_strike`); Kenny's pool swaps the turning
  back kick knockdown for it.
- A knockdown's `shove_m` now scales its carry, so a kicked man lands further
  away.

Not in this deploy: the Hell in a Cell roof AI and the Cross Rhodes re-key
(both in progress).

## 13 Nov (2): move 7, the arm-hook takedown, loops 5–6 (6.4 → 7.0)

The owner: "run 2 more loops on move 7, we need to get it closer to 10/10",
then "commit and deploy move 7 now". Scored by the parity reviewer against
the tutorial (79.70–81.00 s): 6.4 → 6.8 → 7.0.

- Kenny stays on his feet after the hook, bent at the hips over the man's
  legs, instead of folding into a near-kneel and snapping up.
- The defender is already going back on the hook and goes heels over head,
  feet whipping up over a head-down body, and lands in front of Kenny's feet;
  his legs come down in one slow arc.
- The wind-up swing comes in flat at shoulder height.

Still short of 10 (reviewer): the defender drops about 4 frames late, and his
legs come over through Kenny rather than past his side.

## 15 Nov: Kenny signature/finisher loops 2–3

The owner: "Automatically commit and deploy after each loop's improvement
changes", then "yes, push Kenny loops to main". Kenny's seven Fight Forever
moves are judged against the AEW Fight Forever finishers compilation, using
the loop kit in `gauntlet/refs/ff_review/sig_loops/`.

Independent reviewer, loop 1 → loop 3:

| Move | L1 | L3 |
|---|---|---|
| Snap Dragon 2 | 3.2 | 5.0 |
| Snap Dragon 3 | 3.0 | 4.6 |
| One-Winged Angel | 4.2 | 4.6 |
| Running V-Trigger 1 | 3.0 | 4.4 |
| Powerbomb/V-Trigger | 2.4 | 4.2 |
| V-Trigger | 3.4 | 4.0 |
| Running V-Trigger 3 | 2.2 | 3.8 |

Loop 2 had only the animator's own score, so it is not in the table.

What changed:
- The three V-Triggers are three different moves, not one shared clip.
- The Snap Dragons hold the full nelson about 90 frames.
- The One-Winged Angel is lengthened to about 243 frames to impact.
- The Powerbomb/V-Trigger is about 312 frames, with the sit-up and the knee.
- Every move is retimed to the reference's contact frame.
- `paired_shot` gained a run-in for running moves.

Still short of 10 (reviewer):
- The V-Trigger knee never leaves the ground.
- The One-Winged Angel has no sit-out.
- The Snap Dragon release goes vertical rather than in a back arc.
- Running V-Trigger 3 has no corner.
- The Powerbomb/V-Trigger has no visible run-in knee.

Loops 4–5 continue on `ccr-5f96c954-z0l7gs`.

## 16 Nov: Kenny signature/finisher loop 4

This continues the owner's "Automatically commit and deploy after each loop's
improvement changes".

Loop 4 was a knee-height pass on both V-Triggers. Independent reviewer, loop 3
→ loop 4:

| Move | L3 | L4 |
|---|---|---|
| One-Winged Angel | 4.6 | 4.8 |
| V-Trigger | 4.0 | 4.6 |
| Snap Dragon 2 | 5.0 | 4.6 |
| Running V-Trigger 1 | 4.4 | 4.6 |
| Snap Dragon 3 | 4.6 | 4.4 |
| Running V-Trigger 3 | 3.8 | 4.0 |
| Powerbomb/V-Trigger | 4.2 | 4.0 |

The knee overshot: Kenny's hips now pass over the defender's head. Loop 5
corrects this and takes the reviewer's larger fixes:
- a fireman's carry and sit-out for the One-Winged Angel;
- Kenny stays on his feet in the Snap Dragons;
- the corner staging for Running V-Trigger 3;
- Kenny drops with the Powerbomb, then a short run-in knee.

## 16 Nov: Kenny signature/finisher loop 5 (final Kenny loop)

This continues the owner's "Automatically commit and deploy after each loop's
improvement changes".

Loop 5 made these changes:
- an upright sprint;
- Running V-Trigger 1 gains a real rope run and rebound;
- `paired_shot --rope`;
- Running V-Trigger 3's man is on hands and knees;
- the Snap Dragons start from behind, with a backward arc and Kenny to one knee;
- Snap Dragon 3 gains a squat;
- a bent fireman's-carry pick-up and sit-out for the One-Winged Angel;
- the Powerbomb/V-Trigger knee lands at f278.

Independent reviewer, loop 1 → 3 → 4 → 5:

| Move | L1 | L3 | L4 | L5 |
|---|---|---|---|---|
| Running V-Trigger 1 | 3.0 | 4.4 | 4.6 | 5.4 |
| V-Trigger | 3.4 | 4.0 | 4.6 | 5.2 |
| Snap Dragon 2 | 3.2 | 5.0 | 4.6 | 5.2 |
| One-Winged Angel | 4.2 | 4.6 | 4.8 | 5.2 |
| Running V-Trigger 3 | 2.2 | 3.8 | 4.0 | 4.8 |
| Snap Dragon 3 | 3.0 | 4.6 | 4.4 | 4.6 |
| Powerbomb/V-Trigger | 2.4 | 4.2 | 4.0 | 4.4 |

The remaining gaps are listed in `gauntlet/refs/ff_review/sig_loops/scores.md`.

## 16 Nov: Kenny signature/finisher loop 6

The owner: "Run one more loop on Kenny, I want 10/10", then "Commit and deploy
for what we have, then move onto Romans loops".

The harness gained the following:
- `paired_shot --ring`: the ring and corner stay visible;
- `extra=` contact columns, here the PB/V-Trigger knee at f278;
- front-on sheets for both V-Triggers.

Loop 6 re-blocked every move.

Independent reviewer, loop 1 → loop 5 → loop 6:

| Move | L1 | L5 | L6 |
|---|---|---|---|
| Running V-Trigger 1 | 3.0 | 5.4 | 5.8 |
| V-Trigger | 3.4 | 5.2 | 5.4 |
| Running V-Trigger 3 | 2.2 | 4.8 | 5.2 |
| One-Winged Angel | 4.2 | 5.2 | 5.2 |
| Snap Dragon 2 | 3.2 | 5.2 | 5.0 |
| Powerbomb/V-Trigger | 2.4 | 4.4 | 4.6 |
| Snap Dragon 3 | 3.0 | 4.6 | 4.4 |

The remaining gaps are in `gauntlet/refs/ff_review/sig_loops/scores.md`.
Kenny's loops are paused here; Roman's spear loops are next.

## 16 Nov: the opening is a lock-up, and a shorter pre-match

The owner: "I also don't want them starting by doing chain wrestling, start
with a lock up grapple", and "change the sequence when the wrestlers are in
the corner ... They also have a glitch where they run to and from the corner.
Also don't want them posing. Make that whole sequence shorter, and improve the
cameras", then "commit and deploy all changes".

The 12 Nov versions of these changes had only ever been on the working branch,
not on main, so deployed builds still opened with chain links and the long
pre-match. This ports them to main:

- The opening lock-up goes straight to its grapple move. The AI no longer
  rolls 1-3 chain links, and a human holder can no longer start a link by
  pushing the stick before the first move has landed
  (`WrestlerController.opening_lock_up`). Chain holds remain for later
  lock-ups' rest holds. New tests in `test_wrestler_ai_match_shape.gd`.
- The pre-match drops the match card, the referee check and the signature
  poses. The walk-in is `entrance_walk` at 1.6 m/s (was 0.6 m/s
  `walk_staredown`) after a 72-tick hold in the corners, then the stare
  (96 ticks). The referee waits in her neutral corner from the hold.
- The unused card, check and crane camera code is removed.

Verified: the focused tests pass (entrance director and cameras, AI match
shape, chain wrestling, match loop, 2K26 flow, referee locomotion, and the
clip gates). Not verified by render: the cause of the run-to-and-from-the-corner
glitch (suspected: the men are 0.75 m apart at the bell but the AI keeps
1.1 m) and how the new cameras look. Those need a look on the Mac.

## 16 Nov: the camera shake is now visible

The owner: "I didn't see the camera shake animation during high impact moves",
then "Go ahead on camera shake fix".

Why it was not seen. The shake moved the camera by `trauma^2 * 0.09 m` and
spent itself at 3.5 trauma/s. A finisher (trauma 1.0) peaked at 0.09 m, about
1.7% of a ringside frame's height, and was gone in 0.29 s; a signature peaked
at 0.05 m for 0.21 s. A throw (0.5) was 2 cm for 0.14 s. The V-Trigger knees
and Running V-Trigger 1 have `leaves_defender_down = false`, so they armed no
shake at all.

What changed (`game/core/camera/match_camera.gd`):
- The peak is now `0.07` of the frame's height at the two men
  (`MatchCamera.shake_amplitude`), not a fixed 0.09 m. A close-up and the far
  hard camera read the same, and neither is thrown out of frame. The decay is
  1.9/s, so a finisher takes 0.53 s to settle.
- More moves arm it. A Fight Forever set-piece (anything in
  `resources/moves/ff/`) or a spear shakes on its contact even if it leaves the
  man standing (`TRAUMA_SET_PIECE` 0.6). That covers `ff/v_trigger_1`,
  `ff/running_v_trigger_*`, `ff/powerbomb_v_trigger_combo` and every spear. A
  strike at or above `MEDIUM_STRIKE_DAMAGE` gives a light thump, as before. Its
  trauma was always armed; it was just invisible at the old scale. Jabs and
  plain holds still do not shake.
- The aim is untouched: the shake is still only `h_offset`/`v_offset`, and it
  settles exactly where it was. OFF still cancels everything; LOW is 1.0x and
  HIGH 1.8x of the new size. I did not add a roll or an FOV punch: the finisher
  shots set `fov` themselves every tick, so a punch would be overwritten on
  exactly the biggest hits.

Before and after, at a ringside shot (41 degree lens, 7 m, a 5.4 m frame):

| Impact | Trauma | Peak before | Peak after | Lasts before | Lasts after |
|---|---|---|---|---|---|
| Finisher | 1.0 | 0.090 m | 0.376 m | 0.29 s | 0.53 s |
| Signature | 0.75 | 0.051 m | 0.212 m | 0.21 s | 0.39 s |
| V-Trigger knee (a plain spear) | 0.6 (0.5) | none (0.023 m) | 0.135 m | none (0.14 s) | 0.32 s |
| Throw or slam | 0.5 | 0.023 m | 0.094 m | 0.14 s | 0.26 s |
| Heavy strike | 0.4 | 0.014 m | 0.060 m | 0.11 s | 0.21 s |

Tests: `test_camera_impact_shake` (the old 0.2 m offset bound is now a bound on
the frame, and new tests for the V-Trigger knees, the spears, a jab, a heavy
strike, a plain hold, OFF and the 0.4-0.6 s duration) and
`test_camera_fight_forever` (its "spent in 0.3 s" and 0.2 m bound encoded the
old tuning, which the owner's request changes). The amplitudes come from the
offsets, not from a render: how it feels is for the owner to judge on the Mac.

## 17 Nov: no camera flashes in the crowd

The owner: "I don't want the flashlights going off in the crowd anymore,
remove them". The arena no longer builds the crowd's flash emitters
(`ArenaBuilder._build_bowl`), and every flash rate in `CrowdReaction` is zero,
so entrances, big moves and the bell set nothing off. `test_crowd_flashes`
now checks that the flashes are off. Tests: `test_crowd_flashes`,
`test_arena_bowl` and `test_entrance_director` pass (70 cases).

## 17 Nov: Roman spear loop 2

The owner: "Commit and deploy Roman's changes".

All four Spears are now keyed around one core in `wrestling_clips.py`
(`_spear_core_attacker` / `_spear_core_defender`, plus `Corner_Spear_*`):
- the gesture 15 frames before contact;
- a near-horizontal dive with the shoulder at the navel;
- both men down together, Roman on top and kneeling, the man grounded;
- the Corner Spear crushes an upright man into the buckle, and he slides
  down it to sitting.

The Spear, Running Spear and Superman Spear MoveDefs and recipes are
retimed to the new clips. The Superman Spear gets room between the punch
and the Spear: Roman back-pedals, sets and runs it in. A new recipe key,
`attacker_grips_from`, keeps Roman's hands his own through the run and the
gesture, read by `WrestlerController._paired_grip_delay_ticks` and
`GrappleRig._pull_into_reach`. The Spear's kneel-to-stand tail is eased.
Run_Spear_Attacker's jerk falls from 101.1 to 90.7, and the budget is
unchanged.

Independent reviewer, loop 1 → loop 2:

| Move | L1 | L2 |
|---|---|---|
| Running Spear | 2.2 | 6.0 |
| Corner Spear | 2.0 | 5.6 |
| Spear | 3.4 | 4.0 |
| Superman Spear | 2.4 | 4.0 |

The first bake on main failed the hand-hold gate:
- Spear: 0.078 m;
- Superman Spear: 0.068 m;
- Running Spear: 0.135 m;
- Roman's Spear on Cody: 0.098 m arm overlap.

The bake had refitted on top of main's loop-1 clearance fit
(`paired_fit.gd`). Those offsets and inserted keys belonged to the old
timing, and the retimed keys no longer lined up with them. The five spear
entries were cleared and refitted from zero over four passes. All four
failures are gone; no limit, baseline or budget changed. The sheets are in
`gauntlet/refs/ff_review/sig_loops/l7/`.

Tests: 97 of 98 cases pass across the 12 focused suites (clearance, poses,
moveset, 60 fps, cadence, pose lint, clip gate, FF library, corner spear,
spear setup, grapple height release, walk-in). The one failing case,
`test_pair_clearance`, reports two failures, and both are already on main:
- the known Cross Rhodes grip, 0.094 m;
- Kenny's Snap Dragon 3 at body 0.080. Its clip, fit and bake are
  byte-identical to main's.

## 16-17 Nov: a walk test for Roman, Cody and Kenny (part 1: the test)

The owner: "create a walk test for Roman, Cody and Kenny. Especially for their
walks to the ring, but also during gameplay. They should look natural with
their leg, body and arm movements during a walk, not robotic." Then: "work on
the walk test and fixes".

`tests/test_walks_look_natural.gd` measures every walk the three men play.
- To the ring: Roman's `Walk_Slow_Look`, Cody's `Walk_Crowd`, Kenny's
  `Kenny_Walk`, and the shared `Entrance_Walk` (also the face-off walk-in).
- In the match: `Walk_Stalk`, `Run_Jog` and `Run_Drive`.

It reads each baked clip on the rig (`tools/anim/walk_metrics.gd`) and checks:
- the planted sole against the engine's speed, and the loop seam in pose and
  in motion;
- the arm swing, and whether it opposes the legs;
- the pelvis turning with the stride and the shoulders against it;
- the pelvis's drop, sway and roll, and a steady head;
- the stride against the leg's length (for a walk) or a runner's cadence (for
  a run), with double support and no flight in a walk;
- robotic signs: frozen joints, a rigid spine, holds.

Per-man checks follow `refs/entrances.md`: Roman's arms barely swing and his
head stays still; Cody's and Kenny's arms swing. The thresholds come from the
walks that read well, the three entrance walks on `_heavy_gait`. Two control
tests make sure it fails a walk with frozen arms and spine, and that it
notices when the arms are moved half a stride. `KNOWN_FAILS` lists what each
walk gets wrong today, and the test fails if that list goes stale in either
direction. `tools/probe/walk_quality.gd` prints the numbers.
`tools/anim/gait_audit.gd` now covers the four entrance walks; its ankle
reading no longer counts a low foot that is still swinging forward as
planted.

**What it found:** all seven walks pace. The hands swing with the leg on their
own side, and the pelvis and shoulders turn the wrong way against the stride.
The cause is a sign error in the upper-body phase in `_heavy_gait` and
`_gait`. The `_gait` walks also:
- slide the sole, at 0.75-0.84 of the speed;
- carry the pelvis on a rail, with no sway or roll;
- Entrance_Walk has no double support;
- Walk_Stalk is a 16-frame cycle at 225 steps/min with 10 cm of arm swing.

Contact sheets for 3 men × entrance and gameplay walk, with the jog and run,
are in `gauntlet/refs/walks/before/`.

Independent reviewer (read-only), before any fix:

| Walk | Score /10 |
|---|---|
| Roman, Walk_Slow_Look | 4 |
| Cody, Walk_Crowd | 4 |
| Kenny, Kenny_Walk | 5 |
| Entrance_Walk (all three) | 3 |
| Walk_Stalk (gameplay, all three) | 2 |
| Run_Jog | 4 |
| Run_Drive | 3 |

Tests: `test_walks_look_natural` passes (10 cases). The ledger holds the 34
failing gates. No clip changed in this part.

## 17 Nov: the walks fixed (part 2)

This follows the walk test above ("work on the walk test and fixes"). Only
the walk generators in `wrestling_clips.py` changed. All 34 gates on the
`KNOWN_FAILS` ledger now pass and the ledger is empty, so every gate is
enforced for all seven walks.

- **No more pacing.** The upper body's yaw and arm phase were the wrong way
  round in `_heavy_gait`. They are flipped, and now timed to the measured
  phase of the feet, not to the contact window, so a run's arms no longer
  drift a quarter-cycle off its legs.
  - Hands against the legs: from about +0.9 to between -0.75 and -0.96
    (-1 is natural).
  - Hips +1.00 and shoulders -1.00 in every walk.
- **The generic and gameplay gaits are rebuilt.** `Entrance_Walk`,
  `Walk_Stalk`, `Run_Jog` and `Run_Drive` move from `_gait` to `_heavy_gait`,
  through a new `_natural_gait` wrapper (steady head, elbow poles, open
  hands). Each keeps its speed, lean and arm range, and gains:
  - weight that drops and shifts over the planted foot, with hip roll;
  - a chest that turns against the hips;
  - a heel-to-toe roll, so the sole no longer slides (it was 0.75-0.84 of
    the speed; now 0.97-1.02).
- **Entrance_Walk is a walk again.** Each foot is down 14 of 24 frames (it
  was 12), so both feet share the ground and nothing is in the air. The chest
  leans a little forward and the head is level.
- **The gameplay walk is a proper jog at the same 3.5 m/s.** `Walk_Stalk` was
  a 16-frame cycle at 225 steps a minute, a sprinter's turnover, with 10 cm of
  arm swing. It is now 22 frames at 164 steps a minute, close to a runner's at
  this speed, with the same planted contact and 0.29 m of opposed arm swing.
  `MOVE_SPEED` is unchanged. Its recipe moves from 0.533 to 0.733 s, and
  `test_authored_clips`'s pin moves with it, on purpose.
- **Heel strike** is 12 degrees toes-up (was 8) and toe-off is -20 (was -14).
  Roman keeps 8 because his walk is slow and square.
- **Arms and posture.**
  - Cody's and Kenny's arms carry less forward bias and less lag.
  - Roman stands taller (pelvis 0.89) and his swing stays small.
  - Run_Drive's hands stay outside the chest.
- **The seam.** The seven gait loops skip `overlap()` and use cycle-aware
  Bezier handles. Overlap could move each key only a third of a frame and
  never the seam, so the loop's last interval came out short: Run_Drive's
  hand hitched 19 degrees a frame there.
- **Not changed:** Cody's and Kenny's cadence, 138 steps a minute in a
  26-frame cycle. The reviewer called it mincing.
  `EntranceDirector.WALK_CYCLE_TICKS` and their gesture variants are keyed to
  that cycle, so slowing it is a director change. It is the next step if the
  owner wants it.

Sheets: `gauntlet/refs/walks/after/`, next to `before/`.

Measured (`tools/probe/walk_quality.gd`, `gauntlet/refs/walks/after/metrics.txt`):

| Walk | Gates failed, before → after | Hands vs legs (-1 natural) | Skate (1.0 = holds) |
|---|---|---|---|
| Roman, Walk_Slow_Look | 3 → 0 | +0.94 → -0.87 | 1.03 → 1.08 |
| Cody, Walk_Crowd | 3 → 0 | +0.81 → -0.89 | 0.99 → 1.02 |
| Kenny, Kenny_Walk | 3 → 0 | +0.65 → -0.75 | 0.99 → 1.03 |
| Entrance_Walk | 8 → 0 | +0.99 → -0.87 | 0.84 → 0.98 |
| Walk_Stalk | 8 → 0 | +0.62 → -0.96 | 0.80 → 0.97 |
| Run_Jog | 4 → 0 | +0.42 → -0.96 | 0.91 → 1.01 |
| Run_Drive | 5 → 0 | +0.30 → -0.95 | 0.75 → 0.99 |

Independent reviewer (read-only), before: Roman 4, Cody 4, Kenny 5,
Entrance_Walk 3, Walk_Stalk 2, Run_Jog 4, Run_Drive 3. The after-scores are
still pending and will be added in a follow-up.

Tests:
- These pass: `test_walks_look_natural` (10), `test_sixty_fps`,
  `test_clip_cadence`, `test_pose_lint`, `test_clip_authoring_gate` (sha
  re-pinned), `test_entrance_director` (46) and `test_authored_clips`.
  `gait_audit` passes.
- `test_pair_clearance` fails only on the two failures already on main:
  Cross Rhodes at 0.094 m, and snap_dragon_suplex_3 at body 0.080.
- The paired libraries are byte-identical; the fit passes were skipped
  because walks are not paired moves.

## 1 Dec: Kenny's Unreal skin, warmed to the owner's portrait

The owner picked up Codex's 07:48 Kenny likeness build (`codex/unreal-staged-assets`)
with a new studio portrait (`gauntlet/refs/characters/kenny_portrait_2026_12_01.jpg`):
"our skin colour is too pale compared to the reference".

- **Cause.** The Unreal GLBs carry the bare albedo. Godot never shows that:
  `KennyModel` multiplies it by `KENNY_SKIN_TINT` at runtime. Unreal reads the
  textures as colour, so Kenny arrived pale, and a filmic tonemap turned him
  pink-white.
- **Fix** (`tools/unreal/characters/kenny/refine_kenny.py`):
  - `SKIN_GRADE` (linear 1.20/0.67/0.52) is baked into the torso and arm
    atlases, and the head follows it at the neck.
  - The paler band from the forehead to the hairline is evened to the
    mid-face.
  - An 18 mm root fade now runs under the hairline, so the cap's sawtooth edge
    no longer sits on bare skin.
- **Measured** with the new `review_kenny.py`, using grey-card exposure under
  the existing review lights. The rendered face goes from G/R 0.78, B/R 0.69
  to 0.68/0.60. The cheeks are 0.64/0.53 against the portrait's 0.65/0.53.
  Sheet: `tools/unreal/characters/kenny/likeness_review_skin.jpg`.
- **Unchanged.** Geometry, the bind, weights, eyes and the groom, which is
  byte-identical. Triangles are still 111,731.
- **Mac.** Keep the Unreal skin tint at white, or the grade doubles.
- **Beard** (the owner: "His beard looks a little too grey, match that of my
  reference photo"). The stubble rendered ash-grey: a pale patch under the
  lip, cool sides, and nearly as light as the cheek. `warm_beard` maps its
  hair pattern onto the portrait's dark-brown, ginger and gold, fitted the
  same way. The rendered beard is G/R 0.595, B/R 0.498 against the
  portrait's 0.60/0.50.
- **Eyes, brows and nose** (the owner: "Inspect the reference photo's eye
  shape, also is there a slight darkness underneath the eyes... also inspect
  the eyebrows and nose. We need an exact match"). The new
  `face_metrics.py` (MediaPipe Face Mesh) finds the portrait's pose (2° yaw,
  15° from above) and measures there:
  - Brows: 0.163/0.133 of the IPD above the lid; ours were 0.209/0.183 and
    are now 0.164/0.143.
  - Lower lid: 0.97/0.95 iris radii under the centre; ours were 0.83/0.75,
    now 0.87/0.84.
  - Outer-corner tilt: -8.3/-7.3°; ours were -5.7/-6.4°, now -7.1/-5.8°.
  - Alar width: 0.581; ours was 0.606, now 0.594.
  - The fixes: lowered lids that slide over the eyeball (with an assertion
    that nothing enters it), narrower nostril wings, brows re-sampled 4 mm
    lower and warmed, a lid crease shadow, and a brown under-eye crescent in
    place of a red rim.
  - Not matched: wet catchlights and lash line (native materials in Unreal),
    and single-photo depth.
- **Irises now blue-grey** (the owner: "Yep" to matching the portrait).
  Corrected by the portrait's neutral backdrop, his irises are a cool,
  near-neutral grey with a darker limbal ring. `blue_grey_irises` recolours
  the eye map's iris band over its own luminance, so the fibres and pupil
  stay. The iris median goes from sRGB (73, 45, 28) to (58, 60, 63). This is
  the Unreal asset only; Godot's Kenny keeps its own eye maps.
- **Proportions and hair** (the owner: "Ensure his head shape, size and
  proportions match the reference exactly. Also match the hairstyle exactly",
  with the portrait as the main hair reference).
  - The face was 3-5% too wide at the cheekbones and temples and the mouth
    6-13% too wide. They are narrowed: the half-width at the eyes goes from
    74.7 to 72.0 mm, and each mouth corner comes in 1.7 mm with the mouth
    interior.
  - Head size has no scale in these photos, so he stays at his billed
    1.829 m.
  - The 101 groom guides are re-routed to the portrait: a curly fringe over
    the forehead, the heavy right lock, the front swept left along the scalp
    (an earlier route stood up as a horn, which the owner circled), the right
    side over the ear, and fuller sides. Every lock curls, with blond lengths
    over dark roots. The triangles are unchanged.
  - Not yet exact: the tube groom reads as rope up close, and the cap still
    shows at the crown and behind the ear. Fine, wet curls need a strand or
    card groom.
- **Hair sized to the portrait** (the owner: "ensure the hair isn't too
  big"). `hair_size.py` compares outlines at the portrait's pose. The first
  groom stood 2.55 IPD above the eyes against his 2.30, and up to 0.6 IPD too
  wide. It is now 2.33, and within about 0.1 IPD of his width from forehead to
  jaw. The fringe and right lock no longer stand off the forehead like a
  visor (circled by the owner).
- **Mac handover:** `tools/unreal/characters/kenny/MAC_HANDOFF.md`, merged
  to `main`.
- **Height** (the owner: "Ensure his height is accurate to real life Kenny",
  then billed 6'0" over fan estimates of 5'10"). Godot already stands him at
  1.829 m (`Roster.stature_m`). The GLB measures 1.837 m (boot sole to crown,
  without the hair), and nothing in the Unreal handover scaled it. The
  handover now has a height step: uniform 0.99565 on the visual skeletal
  mesh component, checked at 182.9 cm. It carries the matching factors for
  Cody (1.02341) and Roman (1.02090).
- **Correction.** The irises are brown, as Codex's notes say. An earlier note
  in this pass called them grey from a thumbnail; they render brown up close.
- **Open:**
  - One head tangent value varies by 1e-4 between rebuilds. This predates
    the pass and comes from Blender's threaded tangent pass.
  - The portrait's fringe over the forehead and its wet ringlets are groom
    work, not attempted here.
  - The Unreal import and the M1 check need the Mac.

## 1 Dec: Kenny's moveset, matched to AEW Fight Forever

The owner: "Research AEW Fight Forever for Kenny's moveset and wrestling
style. Ensure ours matches as closely to that as possible, based on the
animations and moves we already have in the game." The full research,
mapping and gaps are in `gauntlet/refs/kenny_moveset.md`.

- **Research.** The game's moves video (already catalogued) and
  `FFMoveLibrary` give his Fight Forever set:
  - **Signatures:** Running V-Trigger 3, the Powerbomb/V-Trigger Combo, and
    Snap Dragon Suplexes 2 and 3.
  - **Finishers:** One Winged Angel, Running V-Trigger 1, V-Trigger, the
    Avalanche One Winged Angel and the Middle Rope V-Trigger.
  - Search results (AEW Games Wiki, Operation Sports, Sportskeeda, All Elite
    Moves) confirm the inputs and his style. Those pages themselves are
    outside this environment's network allowlist.
  - All seven of his own library moves were already his. The work was
    placement.
- **Changes:**
  - The snap dragons move from his ordinary grapple and power draws into his
    signatures, at signature damage (32, the V-Trigger's).
  - The Mexican Destroyer (Penta's) is gone.
  - New: a V-Trigger into the corner, corner chops, and a diving crossbody
    onto a man just up.
  - `MovePlaybook` places V-Trigger 1 and the combo in the middle of the
    match. On the library default (the stretch run), the snap dragons crowded
    them out: standing V-Trigger 9 → 1 and combo 5 → 0 over nine matches.
- **Not changed, with reasons:**
  - V-Trigger 1 stays a signature, though Fight Forever calls it a special.
    As a finisher, an ungated rebound V-Trigger could end a match early.
  - Running V-Trigger 1 stays a running attack. The running-finisher slot is
    Roman's Spear stalk.
  - The Frog Splash (Christian Cage's in FF) was the owner's 24 Nov choice,
    so it is flagged rather than removed.
- **Measured.** `flow_probe` Kenny v Cody, seeds 1-9, old (from a worktree)
  against new:
  - Kenny's wins: 5 and 5.
  - Signature lands a match: 1.67 and 1.56.
  - V-Trigger knees: 18 and 20.
  - Corner V-Trigger: 0 and 8.
  - Combo 5 and 5; snap dragons 19 as everyday grapples against 4 as
    signatures.
- **Tests.** 224 across 12 suites pass, including a new test pinning his set
  to his Fight Forever moves and fits.
- **Unreal.** Part 2 of `tools/unreal/characters/kenny/MAC_HANDOFF.md` covers
  the move-sync bundle (the snap dragons' new damage), his `FMoveset` for
  `AegisStory::MovesetOf`, the match-story placements, the tiers the port
  lacks, and the determinism gate.
