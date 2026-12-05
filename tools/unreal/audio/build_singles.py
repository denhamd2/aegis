"""Build the Aegis Unreal singles SoundWave bank and offline comparison."""
import argparse
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
import subprocess
import wave

import numpy as np

RATE = 48000
AUDIO_COMMIT = "76d5b550843b09487bb2f0a65013664729c79b5e"
CREDITS = f"https://github.com/denhamd2/aegis/blob/{AUDIO_COMMIT}/game/assets/audio/CREDITS.md"
EXTERNAL = {
    "steps.wav": ("Joseph SARDIN", "https://bigsoundbank.com/steps-on-a-wooden-floor-1-s1515.html"),
    "canvas.wav": ("Joseph SARDIN", "https://bigsoundbank.com/canvas-bag-on-floor-s0576.html"),
    "cloth.wav": ("Joseph SARDIN", "https://bigsoundbank.com/manteau-synthetique-frotte-s1104.html"),
    "crowd.mp3": ("ken788", "https://freesound.org/people/ken788/sounds/386762/"),
}

# Engine-facing keys. Groups map directly to staging SoundClass and Submix assets.
EVENTS = {
    "crowd.lower_bowl": ("CrowdBeds", 0, "Start once at match ambience start"),
    "crowd.upper_bowl": ("CrowdBeds", -3, "Start once with lower bowl; fade by match intensity"),
    "crowd.anticipation": ("CrowdEvents", -6, "Begin once during a live near-fall setup; cancel on escape"),
    "crowd.gasp": ("CrowdEvents", -3, "A surprising confirmed contact or escape"),
    "crowd.cheer": ("CrowdEvents", -2, "Confirmed positive reaction"),
    "crowd.boo": ("CrowdEvents", -4, "Confirmed negative reaction"),
    "crowd.near_fall": ("CrowdEvents", 0, "Confirmed kickout after two"),
    "crowd.finish": ("CrowdEvents", 0, "Confirmed match result"),
    "ring.step.canvas": ("Foley", -7, "Foot plant on canvas"),
    "ring.step.apron": ("Foley", -6, "Foot plant on apron"),
    "ring.grip": ("Foley", -7, "Grip closes or gear shifts at an authored beat"),
    "ring.rope.load": ("Foley", -4, "Rope absorbs weight"),
    "ring.rope.release": ("Foley", -4, "Committed return off the rope"),
    "ring.hit.chop": ("Impact", 0, "Confirmed open-hand strike"),
    "ring.hit.forearm": ("Impact", 0, "Confirmed forearm contact"),
    "ring.hit.punch": ("Impact", 0, "Confirmed fist contact"),
    "ring.hit.boot": ("Impact", 0, "Confirmed boot contact"),
    "ring.hit.knee": ("Impact", 0, "Confirmed knee contact"),
    "ring.land.canvas": ("Impact", 0, "Confirmed landing on canvas, once per physical contact"),
    "official.count": ("Officials", 0, "Authoritative count contact"),
    "official.bell.open": ("Officials", 0, "Opening bell event"),
    "official.bell.close": ("Officials", 0, "Finish bell event"),
}
GROUPS = {
    "CrowdBeds": (2, "PREVENT_NEW"),
    "CrowdEvents": (3, "STOP_OLDEST"),
    "Foley": (6, "STOP_QUIETEST"),
    "Impact": (6, "STOP_QUIETEST"),
    "Officials": (3, "PREVENT_NEW"),
}


def ms(seconds):
    return round(seconds * RATE)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def db(gain):
    return 10 ** (gain / 20)


@lru_cache(maxsize=32)
def load(path, channels, filters="anull"):
    raw = subprocess.check_output([
        "ffmpeg", "-v", "error", "-xerror", "-i", str(path), "-vn", "-af", filters,
        "-ar", str(RATE), "-ac", str(channels), "-f", "f32le", "-",
    ])
    samples = np.frombuffer(raw, "<f4").reshape(-1, channels)
    if not len(samples) or not np.isfinite(samples).all():
        raise ValueError(f"Invalid source {path}")
    return samples


def clip(path, channels, start=0, duration=None, filters="anull"):
    audio = load(path, channels, filters)
    lo, hi = ms(start), len(audio) if duration is None else ms(start + duration)
    if not 0 <= lo < hi <= len(audio):
        raise ValueError(f"{path.name} has no requested window {start}+{duration}")
    return audio[lo:hi].copy()


def fade(samples, head=.003, tail=.050):
    out = samples.copy()
    for seconds, reverse in ((head, False), (tail, True)):
        length = min(ms(seconds), len(out) // 2)
        if length:
            gain = np.linspace(0, 1, length, dtype=np.float32)[:, None]
            if reverse:
                out[-length:] *= gain[::-1]
            else:
                out[:length] *= gain
    return out


def level(audio, peak, rms=None):
    cap = db(peak) / max(float(np.max(np.abs(audio))), 1e-8)
    if rms is not None:
        cap = min(cap, db(rms) / max(float(np.sqrt(np.mean(audio**2))), 1e-8))
    return audio * cap


def loop_window(audio, overlap):
    # Equal-gain tail overlap keeps the seam close to the source RMS. The
    # final sample and first sample remain adjacent in the original recording.
    n = ms(overlap)
    if not 0 < 2 * n < len(audio):
        raise ValueError("Invalid loop overlap")
    ramp = np.linspace(0, 1, n, dtype=np.float32)[:, None]
    out = audio[:-n].copy()
    out[:n] = audio[-n:] * (1 - ramp) + audio[:n] * ramp
    return out


def wav(path, samples):
    if np.max(np.abs(samples)) >= 1:
        raise ValueError(f"PCM would clip: {path.name}")
    with wave.open(str(path), "wb") as file:
        file.setnchannels(samples.shape[1])
        file.setsampwidth(2)
        file.setframerate(RATE)
        file.writeframes(np.rint(samples * 32767).astype("<i2").tobytes())


def build(legacy, sources, output):
    output.mkdir(parents=True, exist_ok=True)
    asset_dir = output / "waves"
    asset_dir.mkdir(exist_ok=True)
    assets = []
    consumed = {}
    rendered = {}

    def record(path, *, start=0, duration=None, filters="anull", channels=1):
        digest = sha(path)
        key = ("legacy/" if path.parent == legacy else "external/") + path.name
        if key not in consumed:
            creator, url = EXTERNAL.get(path.name, ("See Aegis credits for the original contributors", CREDITS))
            consumed[key] = {"sha256": digest, "creator": creator, "page": url, "license": "CC0"}
        return clip(path, channels, start, duration, filters), {
            "source": key, "start_seconds": start, "duration_seconds": duration, "filter": filters,
        }

    def add(event, audio, takes, *, loop=False, edit="Trim, fade and peak-match"):
        n = len(rendered.get(event, [])) + 1
        stem = "SW_" + re.sub(r"[^a-zA-Z0-9]+", "_", event) + f"_{n:02}"
        path = asset_dir / f"{stem}.wav"
        wav(path, audio)
        assets.append({
            "event": event, "file": f"waves/{path.name}", "sha256": sha(path),
            "seconds": len(audio) / RATE, "channels": audio.shape[1], "loop": loop,
            "edit": edit, "takes": takes,
        })
        rendered.setdefault(event, []).append(audio)

    # The lower bowl reuses the established wrestling bed. Upper bowl uses
    # a different recording, cut from the publisher's stereo MP3 preview.
    lower, lower_take = record(legacy / "crowd_bed.ogg", channels=2)
    add("crowd.lower_bowl", level(lower, -10, -23), [lower_take], loop=True,
        edit="Preserve established seam; set bed level")
    upper, upper_take = record(sources / "crowd.mp3", start=20, duration=38,
                               filters="highpass=f=105,lowpass=f=3700", channels=2)
    add("crowd.upper_bowl", level(loop_window(upper, 2), -15, -28), [upper_take], loop=True,
        edit="Distant-bowl EQ; two-second loop seam; low bed level")

    for event, names, peak in [
        ("crowd.anticipation", ["crowd_swell"], -18),
        ("crowd.gasp", [f"crowd_ooh_{n}" for n in range(4)], -14),
        ("crowd.cheer", ["crowd_pop_0", "crowd_pop_2"], -13),
        ("crowd.boo", ["crowd_boo"], -15),
        ("crowd.near_fall", ["crowd_pop_1", "crowd_pop_3"], -11),
        ("crowd.finish", ["crowd_finish"], -8),
    ]:
        for name in names:
            duration = {"crowd_swell": 3.8, "crowd_boo": 3.2}.get(name)
            a, take = record(legacy / f"{name}.ogg", duration=duration, channels=2)
            add(event, level(fade(a, head=.10 if duration else .008, tail=.25), peak), [take])

    for wood_time, canvas_time in zip((4.86, 5.74, 11.59, 15.05, 21.49, 24.43),
                                      (.05, .90, 1.73, 2.51, 3.34, 4.22)):
        wood, wood_take = record(sources / "steps.wav", start=wood_time, duration=.235,
                                 filters="highpass=f=85,lowpass=f=3500")
        canvas, canvas_take = record(sources / "canvas.wav", start=canvas_time, duration=.235,
                                     filters="highpass=f=170,lowpass=f=6200")
        surface = .55 * level(wood, -21) + .62 * level(canvas, -20)
        add("ring.step.canvas", fade(surface, tail=.045), [wood_take, canvas_take],
            edit="Layer wood deck and canvas onsets; fade tail")
        if wood_time in (4.86, 11.59, 21.49, 24.43):
            add("ring.step.apron", level(fade(wood, tail=.045), -18), [wood_take])

    for start in (.36, 1.42, 3.46, 4.50):
        a, take = record(sources / "cloth.wav", start=start, duration=.38, filters="highpass=f=160")
        add("ring.grip", level(fade(a, tail=.070), -21), [take])

    for event, cloth_start, wood_start in [
        ("ring.rope.load", 2.57, 8.62), ("ring.rope.release", 5.82, 15.945),
    ]:
        cloth, cloth_take = record(sources / "cloth.wav", start=cloth_start, duration=.40,
                                   filters="highpass=f=120,lowpass=f=3200")
        deck, deck_take = record(sources / "steps.wav", start=wood_start, duration=.40,
                                 filters="highpass=f=120,lowpass=f=2100")
        # A first-pass Foley composite from cloth flex and deck resonance.
        # The two contacts have independent takes and different envelopes.
        combined = level(cloth, -20) + .38 * level(deck, -20)
        add(event, level(fade(combined, head=.03 if event.endswith("load") else .003,
                              tail=.12), -19), [cloth_take, deck_take],
            edit="Cloth flex and filtered deck resonance; provisional rope Foley")

    for event, family, choices, peak, freq in [
        ("ring.hit.chop", "hit_chop", range(3), -9, 11000),
        ("ring.hit.forearm", "hit_forearm", range(3), -10, 8500),
        ("ring.hit.punch", "hit_punch", range(6), -11, 9000),
        ("ring.hit.boot", "hit_kick", range(3), -10, 10000),
        ("ring.hit.knee", "hit_kick", range(3), -8, 4600),
        ("ring.land.canvas", "bump", [0, 1, 2, 3, 4, 5, 12, 13], -7, 7300),
        ("official.count", "count_slap", range(3), -13, 11000),
        ("official.bell.open", "bell_start", [None], -9, 14000),
        ("official.bell.close", "bell_end", [None], -9, 14000),
    ]:
        for n in choices:
            key = family if n is None else f"{family}_{n}"
            a, take = record(legacy / f"{key}.ogg", filters=f"highpass=f=38,lowpass=f={freq}")
            add(event, level(fade(a, head=.001, tail=.035), peak), [take],
                edit="Frequency-shape and peak-match existing credited take")

    manifest = {
        "batch": "standard_singles", "sample_rate_hz": RATE, "source_revision": AUDIO_COMMIT,
        "groups": GROUPS,
        "events": {name: {"group": group, "starting_gain_db": gain, "trigger": trigger}
                   for name, (group, gain, trigger) in EVENTS.items()},
        "sources": consumed, "assets": assets,
    }
    (output / "bank.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return rendered


def audition(rendered, output):
    # Fixed schedule for comparison, independent of the Unreal simulation.
    # Shared contact levels are identical. The newer pass adds independent
    # room depth, contact Foley and the sharper knee family.
    def make(new):
        mix = np.zeros((ms(19.0), 2), np.float32)

        def at(t, a, gain=0, pan=0):
            start = ms(t)
            frames = min(len(a), len(mix) - start)
            mix[start:start + frames] += a[:frames] * db(gain) * np.array([1 - pan, 1 + pan])

        at(0, rendered["crowd.lower_bowl"][0])
        if new:
            at(0, rendered["crowd.upper_bowl"][0], -3)
            for i, t in enumerate((2.16, 2.55, 3.04, 3.40, 4.68, 4.90, 5.13, 5.37, 6.08, 6.32, 6.56)):
                at(t, rendered["ring.step.canvas"][i % 6], -4, -.15 + .03 * i)
            at(3.63, rendered["ring.grip"][0], -4)
            at(5.62, rendered["ring.rope.load"][0], -4, .18)
            at(5.96, rendered["ring.rope.release"][0], -4, .18)
            at(10.7, rendered["crowd.anticipation"][0], -6)
        for t, key in [(1.0, "official.bell.open"), (4.05, "ring.hit.chop"),
                       (7.30, "ring.land.canvas"), (9.10, "ring.hit.knee" if new else "ring.hit.boot"),
                       (12.00, "official.count"), (13.25, "official.count"),
                       (13.38, "crowd.near_fall"), (15.8, "ring.land.canvas"),
                       (16.15, "crowd.finish"), (17.05, "official.bell.close")]:
            at(t, rendered[key][0])
        return fade(mix, .25, .65)

    outputs = [make(False), make(True)]
    # Match integrated loudness using a single gain per whole mix. Clamp the
    # common target low enough that neither requires a dynamics processor.
    def loudness(data):
        result = subprocess.run([
            "ffmpeg", "-hide_banner", "-nostats", "-f", "f32le", "-ar", str(RATE), "-ac", "2",
            "-i", "-", "-af", "loudnorm=print_format=json", "-f", "null", "-",
        ], input=data.astype("<f4").tobytes(), capture_output=True, check=True)
        report = "{" + result.stderr.decode().rsplit("{", 1)[-1]
        return json.JSONDecoder().raw_decode(report)[0]

    stats = [loudness(sound) for sound in outputs]
    target = min(-20.0, *(float(s["input_i"]) - float(s["input_tp"]) - 1.5 for s in stats))
    for name, sound, s in zip(("control", "candidate"), outputs, stats):
        wav(output / f"singles_{name}.wav", sound * db(target - float(s["input_i"])))
    print(f"Offline comparison at {target:.2f} LUFS-I before PCM quantization")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy", type=Path, required=True)
    parser.add_argument("--sources", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--audition", action="store_true")
    args = parser.parse_args()
    rendered = build(args.legacy.resolve(), args.sources.resolve(), args.output.resolve())
    if args.audition:
        audition(rendered, args.output.resolve())
    print(f"{sum(len(v) for v in rendered.values())} WAV assets in {len(rendered)} event families")


if __name__ == "__main__":
    main()
