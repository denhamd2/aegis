# Swanton Bomb and Coffin Drop 1 for Unreal 5.9

Both moves have original paired animation on the shared Aegis rig plus a
60 Hz trajectory manifest. Swanton builds a forward turn after leaving the
support, opens out and meets the defender back-first. Coffin starts facing
away, tips backward with much less rotation and meets him back-first.
Each defender compresses on the shared impact tick and returns to Down.

| Move | Takeoff | First contact | End | Attack pitch |
|---|---:|---:|---:|---|
| Swanton Bomb | 22 | 72 | 116 | 270° forward |
| Coffin Drop 1 | 28 | 72 | 118 | 90° backward |

The source pack contains four roles. Give each move its own entry-facing
requirement, travel direction and recovery path. Keep the attacker rooted at
landing height and use clip-authored elevation with the trajectory manifest.
The last field identifies the height of the authored launch support. Reserve a
clear landing and follow-through lane by the ropes. Only dispatch one hit event,
at confirmed contact. Clear both roles and any reserved lane after cancellation,
a failed setup or a counter. [Ladder setup](../set_pieces/README.md#ladder-aerials).

## Rebuild and review

```sh
blender -b --python-exit-code 1 --python author_back_first_dives.py -- \
  --authoring-dir "$AEGIS_AUTHORING_DIR" --output back_first_aerial_60fps.glb

blender -b --python-exit-code 1 --python review_back_first_dives.py -- \
  back_first_aerial_60fps.glb /tmp/aegis-back-first-review \
  --model-dir "$AEGIS_SHARED_CHECKOUT/game/assets/characters" --render

blender -b --python-exit-code 1 --python review_back_first_dives.py -- \
  back_first_aerial_60fps.glb /tmp/aegis-ladder-dive-review \
  --model-dir "$AEGIS_SHARED_CHECKOUT/game/assets/characters" --launch-support-cm 264.18 --render
```

The Blender check uses the real Kenny attack mesh and Cody defender mesh
on a simplified launch block and mat. It measures signed pelvis rotation,
mesh contact timing and sampled attacker mat clearance. The 264.18 cm option
adds launch height using the ladder's top-tread marker and blends it out
before contact. It uses the original authored clock. Native climb, launch
timing, ladder collision, retargeting, both slot orders, model-specific fits
and Mac packaging remain open.

Animations are original source work informed by the move descriptions and
reference catalogue. A frame-by-frame comparison with the user's complete
Fight Forever compilation remains open. [Reference catalogue](../../../gauntlet/refs/ff_review/aerial_moves.md)
· [Owner-supplied compilation](https://drive.google.com/file/d/1SYI-phi8Ci-WmbtxqtFEswarYHfhKGqc/view)
