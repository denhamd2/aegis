"""Build only the revised ladder with the shared Aegis prop pipeline."""
import argparse
from pathlib import Path
import sys

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--weapon-authoring-dir", required=True, type=Path)
parser.add_argument("--builder", required=True, type=Path, help="Path to patched set_pieces.py")
parser.add_argument("--output-dir", required=True, type=Path)
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
sys.path[:0] = [str(args.builder.resolve().parent), str(args.weapon_authoring_dir.resolve())]
import set_pieces

if Path(set_pieces.__file__).resolve() != args.builder.resolve():
    raise RuntimeError("Expected the patched ladder builder.")
set_pieces.kit.OUT_DIR = args.output_dir.resolve()
set_pieces.kit.TEX_DIR = set_pieces.kit.OUT_DIR / "textures"
counts = []
set_pieces.build_more(counts, only_ladder=True)
print("\n".join(counts))
