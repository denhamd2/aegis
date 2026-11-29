"""Audit the Unreal move import serializers outside the editor.

Runs the actual two table builders with in-memory asset and table calls.
The results describe serialization only. Use Unreal to check table structs
and gameplay consumers.
"""
import argparse
import json
from pathlib import Path
import runpy
import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import patch

MOVE_TABLE = "/Game/AegisTest/Data/DT_AegisMoves"
TRAJECTORY_TABLE = "/Game/AegisTest/Data/DT_AegisPairedTrajectories"


def capture_rows(tools_dir, bundle):
    tables = {MOVE_TABLE: [], TRAJECTORY_TABLE: []}

    def fill(table, rows_json):
        tables[table] = json.loads(rows_json)
        return True

    unreal = ModuleType("unreal")
    unreal.load_asset = lambda path: path
    unreal.EditorAssetLibrary = SimpleNamespace(
        load_asset=unreal.load_asset, does_asset_exist=tables.__contains__,
        save_loaded_asset=lambda table: table in tables,
    )
    unreal.DataTableFunctionLibrary = SimpleNamespace(
        fill_data_table_from_json_string=fill,
        get_data_table_row_names=lambda table: [row["Name"] for row in tables[table]],
        get_data_table_column_as_string=lambda table, column: [str(row[column]) for row in tables[table]],
    )
    unreal.EditorActorSubsystem = object()
    unreal.get_editor_subsystem = lambda editor_type: SimpleNamespace(get_all_level_actors=lambda: [])

    with patch.dict(sys.modules, {"unreal": unreal}):
        move_result = runpy.run_path(
            str(tools_dir / "build_move_table.py"), init_globals={"SYNC_BUNDLE": bundle})["result"]
        trajectory_result = runpy.run_path(
            str(tools_dir / "build_trajectory_table.py"),
            init_globals={"JSON_PATH": bundle / "paired_trajectories.json",
                          "STRICT_TRAJECTORIES": True})["result"]
    return tables, move_result, trajectory_result


def audit(bundle, tools_dir):
    sys.path.insert(0, str(tools_dir))
    try:
        from move_sync import glb_clips, read_json, sha256, validate_joins, verify_bundle
    finally:
        sys.path.pop(0)

    manifest = verify_bundle(bundle)
    body = read_json(bundle / "move_defs.json")
    definitions = body["move_defs"]
    paired_rules = body["paired_rules"]
    clips = read_json(bundle / "move_clips.json")
    trajectories = read_json(bundle / "paired_trajectories.json")
    validate_joins(definitions, clips, trajectories)
    missing_clips = sorted(set(manifest["required_unreal_source_clips"]) -
                           glb_clips(bundle / "wrestling_clips.glb"))
    if missing_clips:
        raise ValueError(f"Missing source clips: {', '.join(missing_clips)}")

    tables, move_result, trajectory_result = capture_rows(tools_dir, bundle)
    moves = {row["Name"]: row for row in tables[MOVE_TABLE]}
    trajectory_rows = {row["Name"]: row for row in tables[TRAJECTORY_TABLE]}
    counters, grip_examples = {}, {}
    for move, row in sorted(definitions.items()):
        replacement = row.get("paired_counter_id")
        if replacement:
            imported = moves[move]
            source_window = [row["reversal_window_start"], row["reversal_window_end"]]
            imported_window = [imported["ReversalWindowStart"], imported["ReversalWindowEnd"]]
            if imported_window != source_window:
                raise ValueError(f"Counter window changed in the move table for {move}")
            counters[move] = {
                "window_ticks": source_window,
                "replacement_pair_in_bundle": replacement,
                "replacement_pair_in_move_row": imported.get("PairedCounterId"),
                "replacement_row_and_trajectory_present": replacement in moves and replacement in trajectory_rows,
            }
    for move in ("finisher_cross_rhodes", "running_grapple_inverted_drop"):
        src = definitions.get(move)
        if src is None:
            continue
        pair_id = src["animation_pair_id"]
        if pair_id not in paired_rules or move not in trajectory_rows:
            continue
        rule = paired_rules[pair_id]
        grip_examples[move] = {
            "pair_id": pair_id,
            "clip_ticks": trajectory_rows[move]["Ticks"],
            "source_grip_until_tick": rule.get("attacker_grips_until_tick"),
            "source_hand_contact_windows": {
                entry["id"]: entry["window_ticks"]
                for entry in rule.get("hand_contacts", {}).get("expected", [])
            },
            "source_separation_height_release_ticks": rule.get("separation_height_release_ticks"),
            "source_camera_impact_tick": rule.get("camera_impact_at_tick"),
            "source_head_away": src.get("defender_lands_head_away"),
            "serialized_move_row_fields": sorted(moves[move]),
            "serialized_trajectory_row_fields": sorted(trajectory_rows[move]),
        }
    return {
        "scope": "bundle integrity and serialized row payloads",
        "source_commit": manifest["source_commit"],
        "source_dirty": manifest["source_dirty"],
        "bundle_payload_sha256": manifest["files"],
        "builders_sha256": {
            name: sha256(tools_dir / name)
            for name in ("build_move_table.py", "build_trajectory_table.py")
        },
        "source_clip_names_checked": len(manifest["required_unreal_source_clips"]),
        "move_rows": move_result["rows"],
        "unmapped_moves": move_result["unmapped"],
        "trajectory_rows": trajectory_result["rows"],
        "source_paired_rule_count": len(paired_rules),
        "counter_moves": counters,
        "paired_rule_examples": grip_examples,
        "native_runtime_status": "unverified",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--tools-dir", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = audit(args.bundle.resolve(), args.tools_dir.resolve())
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
