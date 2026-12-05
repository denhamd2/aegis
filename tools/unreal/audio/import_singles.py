"""Validate the singles bank offline or import it through Unreal Editor Python.

From a shell, this validates PCM, checksums and routing, then reports asset
paths. On the Mac use runpy.run_path with AEGIS_SINGLES_APPLY=True in the
editor. AEGIS_SINGLES_BANK may override the bundled source path.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import wave

DESTINATION = "/Game/Aegis/Audio/Staging/Singles"
NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]*")


def validate(bank):
    manifest = json.loads((bank / "bank.json").read_text())
    if manifest["batch"] != "standard_singles" or manifest["sample_rate_hz"] != 48000:
        raise ValueError("Expected the 48 kHz standard singles bank")
    groups, events = manifest["groups"], manifest["events"]
    for group, (count, rule) in groups.items():
        if not NAME.fullmatch(group) or not isinstance(count, int) or count < 1:
            raise ValueError(f"Bad concurrency group {group}")
        if rule not in {"PREVENT_NEW", "STOP_OLDEST", "STOP_QUIETEST"}:
            raise ValueError(f"Unsupported concurrency rule {rule}")
    routes = {name: {**row, "waves": []} for name, row in events.items()}
    files = set()
    for item in manifest["assets"]:
        relative = Path(item["file"])
        if relative.parent != Path("waves") or relative.suffix != ".wav" or not NAME.fullmatch(relative.stem):
            raise ValueError(f"Unexpected sound path {relative}")
        if relative.stem.casefold() in files:
            raise ValueError(f"Duplicate wave {relative}")
        files.add(relative.stem.casefold())
        if not item["takes"] or any(take["source"] not in manifest["sources"] for take in item["takes"]):
            raise ValueError(f"Missing source receipt for {relative}")
        path = bank / relative
        if hashlib.sha256(path.read_bytes()).hexdigest() != item["sha256"]:
            raise ValueError(f"Checksum failed for {relative}")
        with wave.open(str(path), "rb") as audio:
            if (audio.getframerate(), audio.getsampwidth(), audio.getnchannels()) != (48000, 2, item["channels"]):
                raise ValueError(f"Unexpected PCM format for {relative}")
            if audio.getnframes() != round(item["seconds"] * 48000) or audio.getnframes() == 0:
                raise ValueError(f"Wrong length for {relative}")
        route = routes[item["event"]]
        group = route["group"]
        if group not in groups or item["channels"] != (2 if group.startswith("Crowd") else 1):
            raise ValueError(f"Wrong group or channel layout for {relative}")
        if item["loop"] != (group == "CrowdBeds"):
            raise ValueError(f"Wrong loop mode for {relative}")
        route["waves"].append(f"{DESTINATION}/Waves/{relative.stem}")
    if not routes or any(not route["waves"] for route in routes.values()):
        raise ValueError("Some event families have no waves")
    return manifest, routes


def apply(unreal, bank, manifest):
    editor = unreal.get_editor_subsystem(unreal.EditorAssetSubsystem)
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    wave_dir, mix_dir = f"{DESTINATION}/Waves", f"{DESTINATION}/Mix"

    # Stage in a dedicated path. Refuse type conflicts before mutating assets.
    specs = []
    for group in manifest["groups"]:
        specs.extend([
            (f"SC_{group}", unreal.SoundClass, unreal.SoundClassFactory),
            (f"SM_{group}", unreal.SoundSubmix, unreal.SoundSubmixFactory),
            (f"CC_{group}", unreal.SoundConcurrency, unreal.SoundConcurrencyFactory),
        ])
    for dir_name, names in [
        (mix_dir, [(name, kind) for name, kind, _ in specs]),
        (wave_dir, [(Path(row["file"]).stem, unreal.SoundWave) for row in manifest["assets"]]),
    ]:
        for name, kind in names:
            address = f"{dir_name}/{name}"
            if editor.does_asset_exist(address) and not isinstance(editor.load_asset(address), kind):
                raise TypeError(f"Expected {kind.__name__} at {address}")

    mix = {}
    for name, kind, factory in specs:
        address = f"{mix_dir}/{name}"
        asset = editor.load_asset(address) if editor.does_asset_exist(address) else tools.create_asset(
            name, mix_dir, kind, factory()
        )
        if not isinstance(asset, kind):
            raise RuntimeError(f"Could not create or load {address}")
        mix[name] = asset

    for group, (count, rule) in manifest["groups"].items():
        settings = unreal.SoundConcurrencySettings(
            max_count=count, limit_to_owner=False,
            resolution_rule=getattr(unreal.MaxConcurrentResolutionRule, rule),
        )
        mix[f"CC_{group}"].set_editor_property("concurrency", settings)

    tasks = []
    for item in manifest["assets"]:
        task = unreal.AssetImportTask()
        task.set_editor_property("filename", str(bank / item["file"]))
        task.set_editor_property("destination_path", wave_dir)
        task.set_editor_property("automated", True)
        task.set_editor_property("replace_existing", True)
        task.set_editor_property("replace_existing_settings", False)
        task.set_editor_property("save", False)
        tasks.append(task)
    tools.import_asset_tasks(tasks)

    waves = []
    for item, task in zip(manifest["assets"], tasks):
        name = Path(item["file"]).stem
        address = f"{wave_dir}/{name}"
        matches = [wave for wave in task.get_objects() if isinstance(wave, unreal.SoundWave)
                   and wave.get_path_name() == f"{address}.{name}"]
        if len(matches) != 1:
            raise RuntimeError(f"SoundWave import failed or changed package name: {address}")
        wave_asset = matches[0]
        group = manifest["events"][item["event"]]["group"]
        wave_asset.set_editor_property("looping", item["loop"])
        wave_asset.set_editor_property("sound_class_object", mix[f"SC_{group}"])
        wave_asset.set_editor_property("sound_submix_object", mix[f"SM_{group}"])
        wave_asset.set_editor_property("override_concurrency", False)
        wave_asset.set_editor_property("concurrency_set", {mix[f"CC_{group}"]})
        waves.append(wave_asset)

    for asset in [*mix.values(), *waves]:
        if not editor.save_loaded_asset(asset, only_if_is_dirty=False):
            raise RuntimeError(f"Could not save {asset.get_path_name()}")
    return len(waves)


def main():
    default_bank = Path(__file__).resolve().with_name("singles")
    requested_bank = globals().get("AEGIS_SINGLES_BANK")
    enabled = globals().get("AEGIS_SINGLES_APPLY", False) is True
    if requested_bank is None and not enabled:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--bank", type=Path, default=default_bank)
        bank = parser.parse_args().bank.resolve()
    else:
        bank = Path(requested_bank or default_bank).resolve()
    manifest, routes = validate(bank)
    report = {"waves_verified": len(manifest["assets"]), "routes": routes}
    if enabled:
        import unreal
        report["waves_imported"] = apply(unreal, bank, manifest)
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    main()
