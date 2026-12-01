"""Render Kenny review views from a .blend and measure the rendered skin.

Run with Blender's Python. Lighting and cameras follow kenny_character.review
(Cycles, AgX, key/fill/rim area lights), without the Godot runtime skin tint,
because the Unreal import reads the GLB albedo as it is.

    blender -b --factory-startup --python review_kenny.py -- \
      --blend /tmp/kenny-unreal-likeness/Kenny_Unreal.blend --out /tmp/kenny-review
"""

import argparse
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
import numpy as np


VIEWS = [  # name, yaw (degrees), target height (m), distance (m), lens (mm)
    ("front", 0, 1.70, 0.95, 85),
    ("three_quarter", 40, 1.70, 0.95, 85),
    ("profile", 90, 1.70, 0.95, 85),
    ("body", 0, 1.00, 3.4, 50),
]
# Skin probes in the front view, as (row, column) fractions of the frame:
# forehead, the two cheeks and the bridge of the nose, clear of brows and lips.
FACE_PROBES = {"forehead": (0.33, 0.50), "cheek_l": (0.55, 0.37), "cheek_r": (0.55, 0.63),
               "nose": (0.47, 0.50)}


def stage(samples, size, exposure, transform):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.seed = 0
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = transform
    scene.view_settings.look = "None"
    scene.view_settings.exposure = exposure
    scene.render.film_transparent = False
    world = bpy.data.worlds.new("KennyReviewWorld")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (.035, .035, .04, 1)
    scene.world = world
    for name, loc, power, size_m in [("Key", (-1, -1.5, 2.4), 350, 1.2), ("Fill", (1, -1, 1.8), 150, 1.4),
                                     ("Rim", (0, 1, 2.1), 180, 1)]:
        light = bpy.data.lights.new(name, "AREA")
        light.energy, light.shape, light.size = power, "DISK", size_m
        obj = bpy.data.objects.new(name, light)
        scene.collection.objects.link(obj)
        obj.location = loc
        obj.rotation_euler = (Vector((0, 0, 1.7)) - obj.location).to_track_quat("-Z", "Y").to_euler()
    cam = bpy.data.objects.new("KennyReviewCamera", bpy.data.cameras.new("KennyReviewCamera"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    return scene, cam


def preview_grade(rgb):
    sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "tools/blender/characters"))
    import kenny_character as kenny
    for name in kenny.SKIN:
        tree = bpy.data.materials[name].node_tree
        shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
        link = shader.inputs["Base Color"].links[0]
        source = link.from_socket
        tree.links.remove(link)
        mul = tree.nodes.new("ShaderNodeMixRGB")
        mul.blend_type, mul.inputs[0].default_value = "MULTIPLY", 1
        mul.inputs[2].default_value = (*rgb, 1)
        tree.links.new(source, mul.inputs[1])
        tree.links.new(mul.outputs[0], shader.inputs["Base Color"])


def calibrate_exposure(scene, cam, out):
    """Exposure that renders an 18% grey sphere at the face as middle grey.

    The photo's photographer exposed for the face; this gives the render the
    same footing, so skin values can be set beside the reference's.
    """
    hidden = [o for o in scene.objects if o.type not in ("LIGHT", "CAMERA") and not o.hide_render]
    for o in hidden:
        o.hide_render = True
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.09, location=(.004, 0, 1.70), segments=64, ring_count=32)
    card = bpy.context.active_object
    mat = bpy.data.materials.new("KennyGreyCard")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (.18, .18, .18, 1)
    bsdf.inputs["Roughness"].default_value = 1
    bsdf.inputs["Specular IOR Level"].default_value = 0
    card.data.materials.append(mat)
    cam.data.lens = 85
    cam.location = Vector((.004, -.02 - .95, 1.70))
    cam.rotation_euler = (Vector((.004, -.02, 1.70)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    transform, exposure, size = scene.view_settings.view_transform, scene.view_settings.exposure, scene.render.resolution_x
    scene.view_settings.view_transform, scene.view_settings.exposure = "Standard", 0
    scene.render.resolution_x = scene.render.resolution_y = 160
    scene.render.filepath = str(out / "grey_card.png")
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(scene.render.filepath)
    pixels = np.array(image.pixels[:]).reshape(160, 160, 4)[::-1, :, :3]
    bpy.data.images.remove(image)
    display = float(np.median(pixels[72:88, 72:88]))
    linear_value = display / 12.92 if display <= .04045 else ((display + .055) / 1.055) ** 2.4
    bpy.data.objects.remove(card)
    for o in hidden:
        o.hide_render = False
    scene.view_settings.view_transform = transform
    scene.render.resolution_x = scene.render.resolution_y = size
    return exposure + math.log2(.18 / linear_value)


def probe(path):
    image = bpy.data.images.load(str(path))
    w, h = image.size
    pixels = np.array(image.pixels[:]).reshape(h, w, 4)[::-1, :, :3]  # top row first
    bpy.data.images.remove(image)
    out = {}
    for name, (r, c) in FACE_PROBES.items():
        y, x, s = int(r * h), int(c * w), max(3, w // 60)
        patch = pixels[y - s:y + s, x - s:x + s].reshape(-1, 3)
        rgb = np.median(patch, axis=0) * 255
        out[name] = {"srgb": [round(float(v), 1) for v in rgb],
                     "g_over_r": round(float(rgb[1] / rgb[0]), 3), "b_over_r": round(float(rgb[2] / rgb[0]), 3)}
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blend", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--samples", type=int, default=24)
    parser.add_argument("--size", type=int, default=720)
    # "grey" sets the exposure from an 18% grey sphere at the face (see
    # calibrate_exposure); a number sets it directly. The kenny_character.review
    # rig at 0 EV clips pale skin to white.
    parser.add_argument("--exposure", default="grey")
    # Preview a linear albedo multiply on the skin materials (r,g,b) without
    # touching the textures, to choose a grade before baking it.
    parser.add_argument("--skin-multiply", default="")
    parser.add_argument("--view-transform", default="AgX")
    # Extra head views as yaw:pitch in degrees (pitch > 0 looks down from
    # above), comma-separated, e.g. --orbit=-8:6,0:12 to match a reference
    # photo's pose. Each is saved as kenny_orbit_<yaw>_<pitch>.png.
    parser.add_argument("--orbit", default="")
    parser.add_argument("--views", default=",".join(v[0] for v in VIEWS))
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    args.out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(args.blend.resolve()))
    for name in ("KennyReviewCamera", "Key", "Fill", "Rim"):
        if name in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[name])
    if args.skin_multiply:
        preview_grade([float(v) for v in args.skin_multiply.split(",")])
    scene, cam = stage(args.samples, args.size, 0 if args.exposure == "grey" else float(args.exposure),
                       args.view_transform)
    if args.exposure == "grey":
        scene.view_settings.exposure = calibrate_exposure(scene, cam, args.out)
    views = [v for v in VIEWS if v[0] in args.views.split(",")]
    for spec in filter(None, args.orbit.split(",")):
        yaw, pitch = (float(v) for v in spec.split(":"))
        views.append((f"orbit_{yaw:g}_{pitch:g}", yaw, 1.70, 0.95, 85, pitch))
    for label, yaw, height, distance, lens, *pitch in views:
        a, e = math.radians(yaw), math.radians(pitch[0] if pitch else 0)
        target = Vector((.004, -.02, height))
        cam.data.lens = lens
        cam.location = target + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * distance
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(args.out / f"kenny_{label}.png")
        bpy.ops.render.render(write_still=True)
    report = {"exposure_ev": round(scene.view_settings.exposure, 3)}
    if "front" in args.views.split(","):
        report["face_probes"] = probe(args.out / "kenny_front.png")
    (args.out / "review_probes.json").write_text(json.dumps(report, indent=2) + "\n")
    print("KENNY_REVIEW", json.dumps(report))


if __name__ == "__main__":
    main()
