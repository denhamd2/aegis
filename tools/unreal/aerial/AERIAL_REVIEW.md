# Six aerial moves for Unreal 5.9

The independent animation review used the supplied AEW Fight Forever
footage and original Aegis Blender renders. The judge scored preparation and
launch, flight and silhouette, contact, sell and recovery, and readability
and continuity. Each category was worth two points. The scores are for
Aegis animation quality and how clearly each move's mechanics read.

Footage times are approximate. Times marked as live precede the replay cuts.
The observed air times are based on 10 fps samples.

| Move | Live reference | Observed flight | Aegis flight |
|---|---|---:|---:|
| Diving Shooting Star | Sammy Guevara at 18:58.8–18:59.4, PAC at 15:51.6–15:52.1 | 0.5–0.6 s | 0.73 s |
| 450 Splash 1 | Nick Jackson at 14:24.8–14:25.3 | 0.5 s | 0.73 s |
| Swanton Bomb | Jeff Hardy at 8:35.3–8:36.0 | 0.7 s | 0.77 s |
| Grounded Coffin Drop | Darby Allin at 7:07.2–7:07.7 | 0.5 s | 0.63 s |
| Diving Headbutt 1 | Bryan Danielson at 3:48.9–3:49.3 | 0.4 s | 0.63 s |
| Diving Foot Stomp 1 | Riho at 18:05.0–18:05.5 | 0.5 s | 0.63 s |

[Supplied compilation](https://drive.google.com/file/d/1SYI-phi8Ci-WmbtxqtFEswarYHfhKGqc/view) · [Public upload](https://www.youtube.com/watch?v=CJxioYQXcUw)

## Checks and scores

Round 1 assessed the existing Blender exports. Later rounds used footage
samples and candidate renders together. The final front-splash preview
applies the authored yaw to the defender's rig. Earlier front-splash scores
used the older preview, which had left that rig in quaternion rotation mode
and ignored its Euler yaw. The final check also reports the attacker's
contact bones and both wrestlers' sampled mat clearance.

| Move | Round 1 | Round 2 | Round 3 | Round 4 | Blender review frames |
|---|---:|---:|---:|---:|---|
| Diving Shooting Star | 6.3 | 7.1 | 7.3 | **8.3** | [Shooting Star](shooting_star_review.jpg) |
| 450 Splash 1 | 6.2 | 6.8 | 7.1 | **8.2** | [450 Splash](splash_450_review.jpg) |
| Swanton Bomb | 6.7 | 7.5 | 8.0 | **8.0** | [Swanton](swanton_bomb_review.jpg) |
| Grounded Coffin Drop | 6.4 | 7.2 | 7.8 | **7.9** | [Coffin Drop](grounded_coffin_drop_review.jpg) |
| Diving Headbutt 1 | 7.2 | 7.2 | 7.7 | **8.4** | [Headbutt](diving_headbutt_review.jpg) |
| Diving Foot Stomp 1 | 7.8 | 8.0 | 8.6 | **8.8** | [Foot Stomp](diving_foot_stomp_review.jpg) |

The judge's final subscores follow the five categories in the opening
paragraph. The two back-first dives still share much of their recovery and
defender reaction. The front splashes still have a springy retreat, and the
450 and headbutt spend visibly longer in the air than the reference.

| Move | Launch | Flight | Contact | Sell and recovery | Readability |
|---|---:|---:|---:|---:|---:|
| Diving Shooting Star | 1.9 | 1.8 | 1.8 | 1.2 | 1.6 |
| 450 Splash 1 | 1.9 | 1.7 | 1.8 | 1.2 | 1.6 |
| Swanton Bomb | 1.9 | 1.8 | 1.4 | 1.3 | 1.6 |
| Grounded Coffin Drop | 1.8 | 1.8 | 1.4 | 1.3 | 1.6 |
| Diving Headbutt 1 | 1.9 | 1.6 | 1.8 | 1.5 | 1.6 |
| Diving Foot Stomp 1 | 1.9 | 1.7 | 1.9 | 1.7 | 1.6 |

Blender measured the first hit on the authored tick in all six pairs.
The front splashes had one sampled chest contact each, followed by a clear
exit. The three ladder-capable moves also hit on cue from a 264.18 cm
proxy tread. Launch sole clearance across all six ranged from −0.2 to
1.9 cm on the proxy support. Four dives still have 6.3–6.6 cm of boot
clearance at the recovery handoff. Verify planted boots with the live
turnbuckle, mat and IK. The reimport rehearsal preserved all twelve role indices.

## Roster

The six roster routes follow the reference wrestlers. Ricochet's Shooting
Star is an alternate backed by AEW match footage and reporting. Kenny's
450 is an Aegis alternate and sits behind his Frog Splash and springboards.
Cody keeps his moonsault, crossbody and springboards. The manifest contains
nine assignments and retains entries for future roster additions.
[Aerial assignments](aerial_roster_assignments.json) · [Ricochet's top-rope offence](https://www.allelitewrestling.com/news/a-tribute-to-pac-show-recap-match-results)

`ff_coffin_drop_1` is the established Aegis identifier for a grounded
defender. Darby also performs a standing-target version at about 7:01.5.
The review used the grounded version. Apply the grounded-opponent check to
the top-rope and ladder paths for this asset.

## Upgrading an existing Unreal import

1. Check which of the six moves the live project already uses. Replace
   each matching animation in place with its new asset and cue data.
   Keep the native import indices and the existing move and role IDs.
2. Read the revised launch ticks and the first pair's revised recovery
   offsets and defender placement. Confirmed hit, end and authored reversal ticks stay on the
   previous move clock. Update the animation and cue for each pair
   together so an old launch tick cannot advance the root under a planted foot.
3. Check the roster bindings against the native wrestler IDs. Keep the
   specialists in their signature or special slots, and use Ricochet and
   Kenny's alternates as situational choices. Check the player's move
   entry and a legal AI launch from both physical slots. The headbutt,
   Swanton and grounded Coffin Drop are the ladder candidates in this set.
4. Check gripping, launch clearance, confirmed contact, a moving defender,
   reversal, cancellation, pin handoff and release on the live meshes.
   Native Mac packaging and performance verification are pending.

[Unreal handover](../UNREAL_HANDOFF.md)
