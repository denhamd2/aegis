# Aegis sound audit and Unreal direction

**Direction agreed with the owner.** Live TV broadcast at hard cam, with room for bigger main-event peaks. Benchmark standard singles first, then stress the same mix in Lights Out. The live Unreal project is on the Mac. This audit covers the shared source library and its legacy cue wiring. Native playback, imports, and performance remain to be checked.

## What is in the game library

The [file inventory](audio_inventory.csv) covers every OGG in `game/assets/audio/` at source revision `76d5b55`. FFprobe and FFmpeg decoded 185 files (126 match/menu effects, 50 commentary lines, four announcer clips, five music tracks, 28.0 MB total). Each row includes duration, channel count, sample rate, mean and decoded sample peak. These are source file measurements. They do not measure the mixed output, true peak, or whether the Unreal project plays a file. [Audio credits](https://github.com/denhamd2/aegis/blob/76d5b550843b09487bb2f0a65013664729c79b5e/game/assets/audio/CREDITS.md)

| Sound | What exists in shared source | Direction |
|---|---|---|
| Crowd | Five concurrent bed/heat loops, five pops, four gasps, finish cheer and four named chants. The 53 s bed, 43 s swell and 29 s roar reuse source cheer/pop recordings. | Keep reaction logic and the owner's cheering-led bed. Give the lower bowl and upper bowl independent recordings and gently vary which section answers. Audition near fans as occasional voices and whistles. Keep intelligible chatter, audible PA bleed and sustained clapping out of the default bed. |
| Strikes and moves | Six punch, three forearm, three chop, three kick and 14 bump files. Several attacks collapse into one family by their filename. Wrestler pelvis deceleration and height trigger many of the landing bumps. | Preserve the useful canvas recordings. Give knees, feet, open hands and forearms distinct close transients. For paired moves, cue grip, exertion and surface contact from authored or confirmed events. Use a single shared contact identity for each actual landing so fall detection and animation cues cannot both play the same bump. |
| Weapons and breaks | Five chair hits and specific wood, glass, kendo, can, sledge, ladder and metal banks. Table, desk and glass have dedicated breaks. The table break also receives a slowed pyro boom. Pickup routes to an optional commentary line. Cage impact uses the general metal bank. | Keep the useful recorded hits. Add retrieval scrape, hinge and latch handling, contact with body versus floor, and a short settling tail. Give each break one main contact with subordinate debris. Audition table impact with the real deck/body layer before adding more low end. |
| Ring and wrestler Foley | Three count slaps, bell variants, breath, strain, pain and screams. The inspected match paths expose few cues for routine surface movement and grips. | Add boots on canvas, apron, padded ringside and steel. Give a loaded rope and turnbuckle a short tension-and-release voice. Add sparse gear/cloth and strained breathing in close shots. Reserve full yells for a small number of events. |
| Entrances, set pieces and UI | Pyro bang/boom plus a generic whoosh, cue-driven entrance music, four announcer clips, 50 commentary lines and three menu effects. | Separate launch, travel, overhead burst and the short arena tail. Audit ladder feet, cell panel and chain, casket hinge/latch, ambulance door/step and extinguisher pin/handle/hiss when those native paths are accessible. Keep options for music, commentary, crowd and effects volume. |
| Mix and playback | Shared legacy one-shots are 2D and round-robin across ten voices. Crowd has ducking under voice, and the master uses compression and limiting. Four files decode at 192 kHz. Five reach within 0.1 dBFS of full scale, including the title theme, two commentary lines and two yells. | In Unreal, give ring contact, Foley, crowd, PA, commentary/music and props separate controls. Use the actual emitter at ring, apron or floor with restrained broadcast panning. Reserve voice slots for bell, count, principal impact and speech, and let quiet layers yield. Convert outlier masters to 48 kHz on import and check the summed output in the loudest sequence. |

The existing credits distinguish CC0 effects from owner-supplied title and entrance music, ring announcer, chants, and commentary sources. Carry each source's actual terms into the Unreal inventory. A source receipt for each new sound should carry the creator, item URL, licence/version, and edit notes. [Legacy event routing](https://github.com/denhamd2/aegis/blob/76d5b550843b09487bb2f0a65013664729c79b5e/game/core/audio/match_audio.gd) · [Crowd layer generator](https://github.com/denhamd2/aegis/blob/76d5b550843b09487bb2f0a65013664729c79b5e/tools/audio/build_crowd_beds.py)

## First audition shortlist

The item pages below identify the recordings and their terms. Audition for music bleed, recognisable speech and usable tails before choosing individual takes.

| Job | Candidate | Licence and use |
|---|---|---|
| Independent sustained crowd layer | [Crowd_Cheering.wav by ken788](https://freesound.org/people/ken788/sounds/386762/) | CC0. Over three minutes in stereo. Look for independent, low-repetition cheer windows. |
| Upper bowl or near-fall swell | [Strong and soft rhythmic cheering by GregorQuendel](https://freesound.org/people/GregorQuendel/sounds/481780/) | CC BY 4.0. Use with credit. Reserve rhythmic material for a brief reaction. |
| Ring deck and steps | [Steps on wooden floor #1](https://bigsoundbank.com/steps-on-a-wooden-floor-1-s1515.html) and [canvas bag on floor](https://bigsoundbank.com/canvas-bag-on-floor-s0576.html) | CC0. Audition wood resonance and dry canvas texture as two layers. Reuse Aegis's real mat-fall source for the body impact. |
| Lockups, apron and attire | [Synthetic coat rubbed](https://bigsoundbank.com/manteau-synthetique-frotte-s1104.html) | CC0. Small cloth slides and grips, strongest in close camera. |
| Chair retrieval and hollow-metal handling | [Folding chair by randbsoundbites](https://freesound.org/people/randbsoundbites/sounds/852927/) and [metal trash can](https://bigsoundbank.com/metal-trash-can-s1266.html) | CC0. The chair is a concrete scrape. The can provides lid movement. Use these for handling and tails with the existing hits. |
| Cell panel oscillation | [Fence Rattle 1 Front by Starvolt](https://freesound.org/people/Starvolt/sounds/189220/) | CC0. Separate the moving mesh from the heavy frame attack. |
| Extinguisher spray | [Air leak](https://bigsoundbank.com/air-leak-s1486.html) and [short spray](https://bigsoundbank.com/short-spray-s0044.html) | CC0 candidates for the sustained hiss and open/close accents. Bind playback to the active spray event. |
| Additional clean production Foley | [Sonniss GameAudioGDC archive](https://sonniss.com/gameaudiogdc/) · [Bundle licence](https://sonniss.com/gdc-bundle-license/) | Free commercial game use under bundle terms. Audition by manifest for gear handling, rope tension, metal rungs, wood collapse and short pressure releases. Keep raw source files within their distribution terms. |

## Reference analysis

I inspected the owner's 23:09 Fight Forever compilation and decoded the stereo audio around nine catalogued contact beats. It has one stereo AAC program track. A cut at a clean-looking frame still carries the mix at that moment. Use the footage to study timing and balance. Build in-game effects from original recordings or from sources with reuse rights. [Owner video](https://drive.google.com/file/d/1SYI-phi8Ci-WmbtxqtFEswarYHfhKGqc/view) · [Reference cue times](https://github.com/denhamd2/aegis/blob/76d5b550843b09487bb2f0a65013664729c79b5e/gauntlet/refs/ff_review/sig_loops/moves.txt)

| Reference beat | Catalogue time | Strongest 20 ms RMS in a ±220 ms window over pre-contact RMS |
|---|---:|---:|
| Cross Rhodes | 06:24.950 | +5.7 dB |
| Standing V-Trigger | 10:15.800 | +15.8 dB |
| Snap Dragon 2 | 10:22.300 | +4.4 dB |
| Snap Dragon 3 | 10:27.900 | +12.4 dB |
| Corner V-Trigger | 10:32.350 | +0.7 dB |
| One-Winged Angel | 10:40.850 | +3.1 dB |
| Powerbomb | 10:48.100 | +6.0 dB |
| Follow-up knee | 10:49.700 | +6.4 dB |
| Starks Spear | 18:25.500 | +16.9 dB |

The pre-contact window is 620 to 250 ms before each catalogue mark. This comparison includes all sounds in the recording. It cannot identify isolated effects, cue latency, or the engine's mix gains. The large range supports giving moves distinct envelopes and letting arena context carry some of the weight. The powerbomb and follow-up knee are 1.6 s apart in the catalogue. Give both contacts room in the mix, with a different signature for deck and knee.

The [Fight Forever controls tutorial](https://www.youtube.com/watch?v=jTjxU0evfAs) has whips and rebounds around 03:02–03:37 and apron movement around 06:18–06:56. A [commentary-free WWE 2K25 gameplay capture](https://www.youtube.com/watch?v=cXJJiVlYqVU) gives a second reference for scale. Those are follow-up listening references. The measured examples above come from the supplied signature compilation.

## First Unreal pass

[Staged singles bank and Mac integration](README.md)

1. **Standard singles.** Capture a fixed-seed Kenny–Cody match with the current game audio. Include enough quiet movement to hear the room, a whip, a chop, a Snap Dragon, a V-Trigger, a near fall and the finish. Build and compare one version with independent lower/upper crowd recordings, canvas steps, rope contacts, a ring-deck landing, and the existing bell/count. Match overall playback loudness before choosing the better mix.
2. **Lights Out stress test.** Repeat the baseline across the apron and floor, then test chair retrieval, a miss, a body hit, a drop, and a table collapse. A clean miss has movement sound, a dropped prop has a surface sound, and only confirmed contact has the impact. Check the ring-to-floor change and whether concurrent crowd, commentary, impact and debris keep the count and main contact clear.
3. **Production pass.** Extend the validated event routing to ladder, cell, entrances/pyro, casket, ambulance and extinguisher. Preserve simulation determinism, use bounded concurrency per family, and monitor audio-thread cost and streaming on the M1/16 GB target. Capture the hardest overlapping case and check for clipped output and voice stealing. Native Mac evidence is pending.
