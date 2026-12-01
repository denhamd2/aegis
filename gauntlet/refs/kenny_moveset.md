# kenny_moveset.md: Kenny Omega's Fight Forever moveset, and what the game gives him

The owner (1 Dec): "Research AEW Fight Forever for Kenny's moveset and
wrestling style. Ensure ours matches as closely to that as possible, based on
the animations and moves we already have in the game."

This doc follows `ricochet_moveset.md`: every claim says where it came from,
and every game move named is a file under `game/resources/moves/`. Nothing new
was animated; this pass only moves what is built into the right places.

## Sources

**Fight Forever itself (primary):**

- `gauntlet/refs/ff_video_catalogue.md`, the game's moves video, section
  8:01-8:38 ("Kenny Omega signatures/finishers").
  - **Finishers:** One Winged Angel (Grapple, Rear); Running V-Trigger 1
    (Running, Front); V-Trigger 3 (Rebound); Avalanche One Winged Angel
    (Corner, Front); Middle Rope V-Trigger (Running, Middle Rope Stunned
    Opp.), all Power 5.
  - **Signatures:** Powerbomb/V-Trigger Combo (Grapple, Front); Snap Dragon
    Suplex 2 (Grapple, Rear); Running V-Trigger 3 (Running, Front); Snap
    Dragon Suplex 3 (Grapple, Rear), all Power 4.
- `game/resources/moves/ff_library.gd` (`FFMoveLibrary`), built from that
  video.
  - Kenny's signatures are Running V-Trigger 3, the Powerbomb/V-Trigger
    Combo and Snap Dragon Suplexes 3 and 2. His specials are Running
    V-Trigger 1, V-Trigger 1 and the One Winged Angel.
  - The library's "fits" for him add the Tiger Driver '98.
- `gauntlet/refs/aew_ff_animation_review.md`, with the same set. It records
  that the middle-rope and standing V-Trigger and the Avalanche One Winged
  Angel are not in the video.
- [AEW Games Wiki, Kenny Omega](https://aew-games.fandom.com/wiki/Kenny_Omega),
  read from search results (the page itself is outside this session's network
  allowlist).
  - The Running V-Trigger is thrown running at the front of the opponent,
    and the One Winged Angel grappling from behind.
  - The Avalanche One Winged Angel is a finisher at a man in the corner.
  - The Middle Rope V-Trigger is a run at a man stunned on the middle rope.
  - A full-momentum taunt opens his five finishers.
- [Operation Sports review](https://www.operationsports.com/aew-fight-forever-review-a-worthy-first-entry/),
  from search results: four signatures, "a variety of dragon suplexes and two
  V-Triggers", and the powerbomb rolled through into a V-Trigger.

**His real-life ring style (secondary, for the moves around the FF set):**

- [Sportskeeda, Kenny Omega finisher](https://www.sportskeeda.com/aew/kenny-omega-finisher),
  citing AEW's site.
  - **Finishers:** One-Winged Angel, V-Trigger.
  - **Trademarks:** Aoi Shoudou, Basement Dropkick + Kotaro Krusher,
    Kamigoye, Powerbomb + V-Trigger, Rain Trigger, Rise of the Terminator,
    Tiger Driver '98, You Can't Escape.
- [All Elite Moves, Kenny Omega](https://allelitemoves.com/men/Kenny%20Omega/),
  from search results (the page is outside this session's allowlist). It
  lists Corner Back Elbow, Cross-Legged Superplex, Diving Crossbody,
  **V-Trigger in corner** and **V-Trigger in ropes**.
- Not reachable here: Smackdown Hotel, All Elite Moves and the AEW Games Wiki
  pages themselves, all three blocked by the network allowlist. No published
  source lists his full Fight Forever default moveset (strikes, grapples,
  corner, top rope, taunts) beyond the signatures and finishers above.

## His style, in Fight Forever and in the ring

- **The knee is the identity.** The V-Trigger comes in every context he has:
  standing, running, off the ropes, at a man on the middle rope and into the
  corner. The powerbomb combo ends in one. In Fight Forever, three of his
  five finishers and two of his four signatures are V-Triggers.
- **Snap dragons** are his suplexes: two of his four signatures.
- **The One Winged Angel** is the finisher, including off the top rope from
  the corner.
- Around those, the "Best Bout Machine": chops and kicks, a high-angle driver
  (the Tiger Driver '98), and dives to the floor. Our roster entry already
  reads that way: power 0.68, speed 0.88, technique 0.94.

## Fight Forever against ours

**Built** means our moveset now uses that exact Fight Forever move.
**Closest** means it maps to an adjacent clip. **None** means the game has no
clip for it.

| Fight Forever | FF slot | Ours before | Ours now |
| --- | --- | --- | --- |
| One Winged Angel | Finisher, rear grapple | His finisher (`Entry.finisher`) | Unchanged. **Built** |
| Running V-Trigger 1 | Finisher, running front | Running pool | Unchanged. **Built**, but drawn as a running attack, not a finisher (see note 1) |
| V-Trigger 3 | Finisher, rebound | `v_trigger_1` first in the rebound tier | Unchanged. **Closest**: V-Trigger 1 is the only standing V-Trigger clip (note 2) |
| Avalanche One Winged Angel | Finisher, corner | Nothing | **None**. The corner tier now has the corner V-Trigger (below) |
| Middle Rope V-Trigger | Finisher, man stunned on the middle rope | Nothing | **None** |
| Powerbomb/V-Trigger Combo | Signature, front grapple | Signature pool | Signature pool. **Built** |
| Snap Dragon Suplex 2 | Signature, rear grapple | **Grapple** pool | **Signature** pool. **Built** |
| Snap Dragon Suplex 3 | Signature, rear grapple | **Power** pool | **Signature** pool. **Built** |
| Running V-Trigger 3 | Signature, running front | Running, the tier's guaranteed move | Unchanged. **Built** |
| V-Trigger 1 (standing) | Special in `FFMoveLibrary` | Signature, guaranteed | Unchanged (note 2). **Built** |

## Changes, and why

- **Snap Dragon Suplexes 2 and 3 move to the signature tier**, beside V-Trigger
  1 and the Powerbomb/V-Trigger Combo. That is Fight Forever's own signature
  set: before, they were ordinary grapple and power draws he threw all match.
- **The snap dragons hit as signatures:** 16/12/4 (head/torso/legs, total
  32, the V-Trigger's), up from the library's 10/8/2.
  - `WrestlerAI._opponent_is_ripe` reaches for a signature only when the
    weakest one in the draw would put the man down. At 20 they lowered that
    bar, and his signatures fell to 0/1/1 a match.
  - This is the builder's existing `DRAW_DAMAGE` rule (Cody's Code Breaker,
    Kenny's combo). The two `.tres` files were edited directly, because
    re-running the builder would overwrite the refined frame data of all 139
    moves.
- **The story places them** (`MovePlaybook`). V-Trigger 1 goes to the middle
  of the match, twice; the Powerbomb/V-Trigger Combo to the middle, once. On
  the default (the stretch run, once), the story offered only the snap
  dragons until late: over nine matches, the standing V-Trigger fell from 9
  to 1 and the combo from 5 to 0. The playbook already made the same call
  for the running V-Trigger ("his staple, not a stretch-run special").
- **Mexican Destroyer removed.** It is Penta's move in Fight Forever
  (`ff_wrestlers = penta`), and it is not among the library's fits for Kenny.
  No record says why it was given to him.
- **Corner: the V-Trigger into the corner** (`running_corner_knee`, a running
  knee into a man in the buckle). All Elite Moves lists "V-Trigger in corner".
  Fight Forever's corner finisher, the Avalanche One Winged Angel, has no
  clip. Before this he had no corner move at all.
- **Corner strike: chops** (`strike_chop`). His strike draw already leads with
  the chop. Before this he had no corner strike.
- **Off the top onto a man just up: the diving crossbody** (`dive_crossbody`,
  All Elite Moves). Before this he had no standing top-rope move.
- **Kept:**
  - the strike draw (the owner's 11 Nov striker set)
  - the running draw, led by Running V-Trigger 3
  - the rebound draw
  - his dives: tope suicida and springboard moonsault (owner, 13 Nov)
  - the Tiger Driver '98: in Fight Forever it is Cody's, but it is one of
    Kenny's real trademarks and `FFMoveLibrary` lists it as his fit

**Note 1, Running V-Trigger 1 as a finisher.** The only running-finisher slot
(`finisher_run`) is wired to Roman's Spear build: the AI stalks, pounds the
canvas, roars and coils before the run (`WrestlerAI._spear_stalk_input`,
`WrestlerController.begin_spear_setup`). Giving it to Kenny would have him do
Roman's routine, so it stays in his running draw.

**Note 2, V-Trigger 1 as a finisher.** Fight Forever classes the standing
V-Trigger as a special. Ours stays a signature. Putting it in the finisher
pool makes `tier_of()` call it a finisher everywhere, including off the ropes,
and `try_rebound_move()` does not check `can_finisher()`. An Irish whip early
in the match could then land a "finisher", and the referee pins after a
finisher.

**Flagged, not changed: the Diving Frog Splash.** His top-rope move is
`ff/diving_frog_splash`, which is Christian Cage's in Fight Forever. It was
added to Kenny specifically, in a commit under the owner's name (24 Nov,
`76d5b550`), so it is treated as the owner's choice. `dive_moonsault` is the
alternative if he wants it changed.

## Gaps worth authoring, in order of how much they are him

1. **Avalanche One Winged Angel.** Corner, off the top rope; his corner
   finisher in Fight Forever.
2. **Middle Rope V-Trigger.** The run at a man draped on the middle rope.
3. **A running-finisher path that is not Roman's.** It would let Running
   V-Trigger 1 be the finisher Fight Forever makes it, with no Spear stalk.
4. **V-Trigger 3.** The rebound V-Trigger proper; `v_trigger_1` stands in.
5. **Real-life trademarks with no clip:**
   - Kotaro Krusher (after the basement dropkick)
   - You Can't Escape
   - the Terminator dive

## Checks

- **Tests:** 224 gdUnit tests across 12 suites, all passing on Godot 4.6.3
  headless:
  - `test_ff_library` (with the new `test_kenny_throws_only_his_fight_forever_moves`)
  - `test_match_story`, `test_working_offence`, `test_paired_moveset`,
    `test_grapple_rig_placement`
  - `test_match_audio`, `test_title_screen`, `test_roster`
  - `test_match_flow_2k26`, `test_wrestler_ai_match_shape`
  - `test_camera_impact_shake`, `test_weapon_ai`
- **The new test** pins three things:
  - every Fight Forever move in his set is his in the game or one of his
    fits (the Frog Splash excepted, by name)
  - his corner, corner-strike and standing top-rope moves
  - no signature below the V-Trigger's damage
- **Match flow,** from `flow_probe --wrestlers kenny,cody --moves 1`, seeds
  1-9 for each version. The old version ran from a clean worktree of the last
  commit.

| Over 9 matches | Old moveset | This pass |
| --- | --- | --- |
| Kenny's wins | 5 | 5 |
| Signature-tier lands a match (both men) | 1.67 | 1.56 |
| V-Trigger 1 / Powerbomb-V-Trigger Combo | 9 / 5 | 5 / 5 |
| Snap dragons | 19, as ordinary grapples | 4, as signatures |
| All V-Trigger knees (standing, running, corner) | 18 | 20 |
| Corner V-Trigger | 0 | 8 |
| Mexican Destroyer | 2 | 0 |
| One Winged Angel landed | 5 | 6 |

Neither version reached a dive or a top-rope move in these nine seeds.
Those spots are unchanged.
