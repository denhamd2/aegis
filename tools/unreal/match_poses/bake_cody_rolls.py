"""Bake selected Cody axial corrections as a compact 60 Hz Unreal import GLB."""
import argparse
from bisect import bisect_right
from copy import deepcopy
import json
import math
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from merge_clips_glb import joint_names, read_glb, write_glb

ARMS = ("upperarm_r", "lowerarm_r", "hand_r", "upperarm_l", "lowerarm_l", "hand_l")


def blend_keys(keys, times, time, rotation=False):
    index = bisect_right(times, time)
    if index == 0:
        return keys[0]
    if index >= len(keys):
        return keys[-1]
    t = (time - times[index-1]) / (times[index] - times[index-1])
    left, right = keys[index-1], keys[index]
    if rotation:
        dot = sum(a*b for a, b in zip(left, right, strict=True))
        if dot < 0:
            right = tuple(-part for part in right)
            dot = -dot
        if dot < .9995:
            angle = math.acos(max(-1, min(1, dot)))
            l_weight = math.sin((1-t)*angle) / math.sin(angle)
            r_weight = math.sin(t*angle) / math.sin(angle)
            return tuple(l_weight*a+r_weight*b for a,b in zip(left,right,strict=True))
        values = [a+(b-a)*t for a,b in zip(left,right,strict=True)]
        length = math.sqrt(sum(value**2 for value in values))
        return tuple(value/length for value in values)
    return tuple(a+(b-a)*t for a,b in zip(left,right,strict=True))


def turn_y(angle):
    half = math.radians(angle)/2
    return (0, math.sin(half), 0, math.cos(half))


def multiply(q, r):
    x, y, z, w = q
    a, b, c, d = r
    return (w*a+x*d+y*c-z*b, w*b-x*c+y*d+z*a, w*c+x*b-y*a+z*d, w*d-x*a-y*b-z*c)


def rotate_y(vector, angle):
    x, y, z = vector
    sine, cosine = math.sin(math.radians(angle)), math.cos(math.radians(angle))
    return cosine*x+sine*z, y, -sine*x+cosine*z


class ClipLibrary:
    """Copy only animation accessors and the shared rig's bind data."""
    def __init__(self, template):
        self.document = deepcopy(template[0])
        self.document.update(animations=[], accessors=[], bufferViews=[], buffers=[{"byteLength": 0}])
        self.binary = bytearray()
        self.node_indices = {node["name"]: index for index, node in enumerate(self.document["nodes"])}
        for skin in self.document["skins"]:
            previous = skin.get("inverseBindMatrices")
            if previous is not None:
                skin["inverseBindMatrices"] = self.copy_accessor(template, previous)

    @staticmethod
    def accessor(source, index):
        document, binary = source
        accessor = document["accessors"][index]
        view = document["bufferViews"][accessor["bufferView"]]
        if "sparse" in accessor or "byteStride" in view or view.get("buffer", 0):
            raise ValueError("Animation archive needs contiguous GLB accessors")
        start = view.get("byteOffset", 0)
        return accessor, binary[start:start + view["byteLength"]]

    @classmethod
    def read_floats(cls, source, index, width):
        accessor, data = cls.accessor(source, index)
        if accessor["componentType"] != 5126:
            raise ValueError("Expected float animation channels")
        start = accessor.get("byteOffset", 0)
        return list(struct.iter_unpack("<" + "f"*width, data[start:start+4*width*accessor["count"]]))

    def append(self, accessor, data):
        self.binary.extend(b"\0" * (-len(self.binary) % 4))
        self.document["bufferViews"].append({"buffer": 0, "byteOffset": len(self.binary), "byteLength": len(data)})
        self.binary.extend(data)
        self.document["accessors"].append(dict(accessor, bufferView=len(self.document["bufferViews"])-1))
        return len(self.document["accessors"])-1

    def copy_accessor(self, source, index):
        return self.append(*self.accessor(source, index))

    def copy_action(self, source, action, samples):
        output = {"name": action["name"], "channels": [], "samplers": []}
        accessors = {}
        times = [sample[0] for sample in samples]
        duration = samples[-1][0]
        source_end = max(source[0]["accessors"][row["input"]]["max"][0] for row in action["samplers"])
        if abs(source_end * 60 - duration) > .001:
            raise ValueError(f"Fit would change the duration of {action['name']}")
        basis_times = [tick/60 for tick in range(duration+1)]
        time_data = struct.pack(f"<{len(basis_times)}f", *basis_times)
        fitted_time = self.append(
            {"componentType": 5126, "count": len(basis_times), "type":"SCALAR",
             "min":[0], "max":[duration/60]}, time_data)
        corrections = [blend_keys([row[1:] for row in samples], times, tick)
                       for tick in range(duration+1)]

        for channel in action["channels"]:
            entry = action["samplers"][channel["sampler"]]
            target = channel["target"]
            node = source[0]["nodes"][target["node"]]["name"]
            path = target["path"]
            if node in ARMS and (path == "rotation" or (path == "translation" and not node.startswith("upperarm_"))):
                sampler = self.fit_channel(source, entry, node, path, corrections, basis_times, fitted_time)
            else:
                sampler = deepcopy(entry)
                for key in ("input", "output"):
                    original = entry[key]
                    if original not in accessors:
                        accessors[original] = self.copy_accessor(source, original)
                    sampler[key] = accessors[original]
            output["channels"].append({"sampler":len(output["samplers"]),
                                       "target":dict(target,node=self.node_indices[node])})
            output["samplers"].append(sampler)
        self.document["animations"].append(output)

    def fit_channel(self, source, entry, node, path, corrections, basis_times, fitted_time):
        interpolation = entry.get("interpolation", "LINEAR")
        if interpolation not in ("LINEAR", "STEP"):
            raise ValueError(f"Unsupported interpolation for {node} {path}")
        width = 4 if path == "rotation" else 3
        key_times = [key[0] for key in self.read_floats(source, entry["input"],1)]
        keys = self.read_floats(source, entry["output"],width)
        values = []
        joint = ARMS.index(node)
        for time, (upper_r, fore_r, upper_l, fore_l) in zip(basis_times,corrections,strict=True):
            parent, current = ((0,upper_r),(upper_r,fore_r),(fore_r,0),
                               (0,upper_l),(upper_l,fore_l),(fore_l,0))[joint]
            if interpolation == "STEP":
                base = keys[max(0, bisect_right(key_times,time+1e-7)-1)]
            else:
                base = blend_keys(keys,key_times,time,rotation=width==4)
            if width == 4:
                value = multiply(multiply(turn_y(-parent),base),turn_y(current))
                if values and sum(a*b for a,b in zip(values[-1],value,strict=True)) < 0:
                    value = tuple(-part for part in value)
            else:
                value = rotate_y(base,-parent)
            values.append(value)
        encoded = b"".join(struct.pack("<"+"f"*width,*value) for value in values)
        channel = self.append({"componentType":5126,"count":len(values),"type":f"VEC{width}"},encoded)
        return {"input":fitted_time,"output":channel,"interpolation":"LINEAR"}

    def write(self, destination):
        self.document["buffers"][0]["byteLength"] = len(self.binary)
        write_glb(destination,self.document,bytes(self.binary))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, action="append", required=True, help="Later packs take precedence")
    parser.add_argument("--rolls", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    fits = json.loads(args.rolls.read_text())
    library = None
    sources = {}
    bind = None
    for path in args.source:
        pack = read_glb(path)
        if library is None:
            library = ClipLibrary(pack)
            bind = joint_names(pack[0])
        if joint_names(pack[0]) != bind:
            raise ValueError(f"Incompatible skeleton in {path}")
        for action in pack[0]["animations"]:
            if action["name"] in fits:
                sources[action["name"]] = pack,action
    for name, samples in fits.items():
        if not samples or samples[0] != [0,0,0,0,0] or samples[-1][1:] != [0,0,0,0]:
            raise ValueError(f"Fit endpoints must preserve the original for {name}")
        if any(len(sample) != 5 or any(not math.isfinite(angle) or abs(angle) > 21 for angle in sample[1:])
               for sample in samples) or any(left[0] >= right[0] for left, right in zip(samples, samples[1:])):
            raise ValueError(f"Invalid axial samples for {name}")
        library.copy_action(*sources[name], samples)
    library.write(args.output)
    print(f"Wrote {len(fits)} Cody-specific pose actions.")


if __name__ == "__main__":
    main()
