"""Check the staged roster entries against the three paired aerial packs."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from merge_clips_glb import animation_names

cues = {}
for name in ("aerial_pair_60fps", "back_first_aerial_60fps", "headbutt_and_stomp_60fps"):
    manifest = json.loads((HERE / f"{name}.json").read_text())
    assert manifest["fps"] == 60
    clips = set(animation_names(HERE / f"{name}.glb"))
    for move in manifest["moves"]:
        move_id = move["move_id"]
        assert move_id not in cues
        assert {move["attacker_clip"], move["defender_clip"]} <= clips
        assert move["attacker_clip"] != move["defender_clip"]
        assert 0 <= move["launch_tick"] < move["contact_tick"] < move["end_tick"]
        if "reversal_window" in move:
            start, end = move["reversal_window"]
            assert move["launch_tick"] < start <= end < move["contact_tick"]
        cues[move_id] = move

roster = json.loads((HERE / "aerial_roster_assignments.json").read_text())
assert roster["schema_version"] == 1
entries = set()
for row in roster["assignments"]:
    move_id = row["move_id"]
    move = cues[move_id]
    assert row["wrestlers"]
    assert row["use"] in ("signature", "special", "alternate")
    assert set(row["contexts"]) <= {"top_rope", "ladder"} and "top_rope" in row["contexts"]
    if "ladder" in row["contexts"] and "ladder_review" in move:
        assert move["ladder_review"]
    for wrestler in row["wrestlers"]:
        assert wrestler and (wrestler, move_id) not in entries
        entries.add((wrestler, move_id))
assert {move for _, move in entries} == set(cues)
assert ("kenny", "ff_splash_450_1") in entries
print(f"Validated {len(entries)} wrestler assignments across {len(cues)} complete aerial pairs.")
