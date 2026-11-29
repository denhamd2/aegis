"""Compare Roman and Cody's roster routes with the Unreal bundle and import."""
import argparse
import json
from pathlib import Path
import re
import sys
import tempfile

here = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(here))
from audit_move_sync import MOVE_TABLE, capture_rows
import export_move_clips

SPECIAL_ROUTES = {
    "dive_crossbody": ("top_rope_standing", ("Crossbody_Leap", "Crossbody_Land", "Bump_Back")),
    "dive_moonsault": ("top_rope", ("Moonsault", "Down_Supine")),
    "submission_figure_four": ("submission", ("Figure_Four_Attacker", "Figure_Four_Defender")),
}


def roster(source):
    result = {}
    for index, wrestler in enumerate(("roman", "cody")):
        # The explicit roster retains the wrestler's primary signature and
        # finisher as well as the context-specific pools.
        card = source.split(f'"{wrestler}",', 1)[1].split("Entry.new(", 1)[0]
        pools = source.split(f"(list[{index}] as Entry).moveset = {{", 1)[1].split("\n\t}", 1)[0]
        moves = {}
        for resource in re.findall(r'"res://resources/moves/([a-z0-9_/]+)\.tres"', card):
            moves.setdefault(Path(resource).stem, set()).add("primary")
        entries = list(re.finditer(r'^\t\t"([a-z_]+)": \[', pools, re.M))
        for entry, end in zip(entries, [*(key.start() for key in entries[1:]), len(pools)]):
            for resource in re.findall(r'M \+ "([a-z0-9_/]+)\.tres"', pools[entry.end():end]):
                moves.setdefault(Path(resource).stem, set()).add(entry[1])
        if not moves:
            raise ValueError(f"Empty roster audit for {wrestler}")
        result[wrestler] = moves
    return result


def native_status(counters):
    if counters is None:
        return "unobserved"
    legal, attempts, lands = (counters[key] for key in ("legal_windows", "attempts", "lands"))
    if not all(type(count) is int and count >= 0 for count in (legal, attempts, lands)) or lands > attempts:
        raise ValueError(f"Invalid native move counters: {counters!r}")
    if lands:
        return "landed"
    if attempts:
        return "attempted_without_landing"
    return "never_selected" if legal else "no_legal_window"


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--shared-checkout", type=Path, required=True)
parser.add_argument("--bundle", type=Path, required=True)
parser.add_argument("--native-trace", type=Path, help="Optional JSON of per-wrestler per-move counters")
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
shared = args.shared_checkout.resolve()
bundle = args.bundle.resolve()
sys.path.append(str(shared / "tools" / "unreal"))
from move_sync import glb_clips, verify_bundle

manifest = verify_bundle(bundle)
available = glb_clips(bundle / "wrestling_clips.glb")
tools = shared / "tools" / "unreal"
previous, _, _ = capture_rows(tools, bundle)
export_move_clips.ANIM = str(shared / "game" / "resources" / "animations")
updated_clips = export_move_clips.move_clips()
with tempfile.TemporaryDirectory() as scratch:
    staged = Path(scratch)
    for filename in ("move_defs.json", "paired_trajectories.json"):
        (staged / filename).symlink_to(bundle / filename)
    (staged / "move_clips.json").write_text(json.dumps(updated_clips))
    current, _, _ = capture_rows(tools, staged)

old_rows = {r["Name"]: r for r in previous[MOVE_TABLE]}
rows = {r["Name"]: r for r in current[MOVE_TABLE]}
trace = json.loads(args.native_trace.read_text()) if args.native_trace else None
report = {"source_commit": manifest["source_commit"], "source_dirty": manifest["source_dirty"],
          "native_trace_supplied": trace is not None, "roster": {}}
for wrestler, moves in roster((shared / "game/core/ui/roster.gd").read_text()).items():
    entries = {}
    for name, contexts in sorted(moves.items()):
        before = old_rows.get(name, {})
        row = rows.get(name, {})
        roles = [row[k] for k in ("AttackerClip", "DefenderClip") if row.get(k)]
        route = SPECIAL_ROUTES.get(name)
        missing_assets = set(roles if roles else route[1] if route else ()) - available
        counters = (trace or {}).get(wrestler, {}).get(name) if trace is not None else None
        entries[name] = {
            "context": sorted(contexts),
            "before_attacker": before.get("AttackerClip") or None,
            "after_attacker": row.get("AttackerClip") or None,
            "after_defender": row.get("DefenderClip") or None,
            "native_sequence_route": route[0] if route else None,
            "native_sequence_clips": list(route[1]) if route else None,
            "missing_exported_definition": not bool(row),
            "missing_source_clips": sorted(missing_assets),
            "native_counters": counters,
            "native_status": native_status(counters),
        }
    report["roster"][wrestler] = entries
    print(wrestler, len(entries), "roster moves,",
          sum(not entry["before_attacker"] for entry in entries.values()), "previous unmapped rows,",
          sum(not entry["after_attacker"] for entry in entries.values()), "remaining custom routes")
args.output.write_text(json.dumps(report, indent=2) + "\n")
