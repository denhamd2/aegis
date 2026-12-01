"""Kenny's Unreal likeness pass, applied to the packed R8 Blender source.

Run in Blender. Builds a new editable scene and two skinned GLBs in an output
directory, using Kenny's own packed geometry, guide curves and material maps.
"""

import argparse
import hashlib
import io
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.kdtree import KDTree
import numpy as np
from PIL import Image


MID = 0.004
# Coordinates use metres in game space, with Y up and +Z forward. The small
# face fields leave the established lid margins, nose tip and lip seam alone.
SCULPT = [
    ((0.013, 1.738, 0.001), (0.026, 0.021, 0.033), (0, 0.0015, -0.0033), True),
    ((0.000, 1.696, 0.003), (0.017, 0.024, 0.022), (0, 0, 0.0034), False),
    ((0.000, 1.674, 0.016), (0.021, 0.017, 0.026), (0, -0.0017, 0.0021), False),
    ((0.015, 1.666, 0.002), (0.013, 0.016, 0.025), (0.0031, 0, 0.0016), True),
    ((0.046, 1.686, -0.039), (0.027, 0.026, 0.031), (0.0008, 0.0013, 0.0040), True),
    ((0.054, 1.665, -0.035), (0.032, 0.041, 0.050), (0.0020, 0.0015, 0.0036), True),
    ((0.049, 1.625, -0.045), (0.037, 0.033, 0.045), (0.0025, 0, 0.0034), True),
    ((0.021, 1.604, -0.013), (0.038, 0.027, 0.039), (0.0018, -0.0025, 0.0033), True),
    ((0.218, 1.421, -0.057), (0.100, 0.105, 0.108), (0.0065, 0.0015, 0.0025), True),
    ((0.144, 1.359, 0.045), (0.130, 0.092, 0.103), (0.0030, 0.0030, 0.0040), True),
    ((0.101, 1.281, 0.090), (0.106, 0.093, 0.096), (0, 0.0020, -0.0085), True),
    ((0.086, 1.455, 0.017), (0.085, 0.053, 0.075), (0, -0.0010, -0.0030), True),
    ((0.125, 1.476, -0.130), (0.110, 0.067, 0.098), (0, -0.0050, 0.0020), True),
    ((0.056, 1.151, 0.065), (0.075, 0.087, 0.092), (0, 0, 0.0025), True),
    # Face width against the 3-view front (eye level) and the 1 Dec portrait
    # at its pose: cheekbones 2.30/2.21 IPD against his 2.18/2.14, temples
    # 2.31/2.24 against 2.19/2.16 (3-5% too wide). Narrow the sides of the
    # face: measured on the mesh, the half-width at the eyes goes 74.7 -> 72 mm.
    ((0.074, 1.715, -0.050), (0.030, 0.070, 0.070), (-0.0033, 0, 0), True),
    # 1 Dec portrait, pose-matched (face_metrics.py): his alar width is 0.58
    # IPD against our 0.61. Draw each nostril wing in by 0.8 mm.
    ((0.017, 1.676, 0.002), (0.008, 0.011, 0.011), (-0.0016, 0, 0), True),
]

# Linear albedo grade on Kenny's torso and arm atlases; the head follows it
# through fit_skin's seam match. Fitted with review_kenny.py (grey-card
# exposure, AgX) so the rendered face carries the owner's 1 Dec studio
# portrait's warmth: face mean G/R 0.66, B/R 0.55 (it was 0.78/0.69, which
# read pale pink-white). Red is held at +20%: matching the portrait's level
# as well would push the albedo past real skin, and its sheen is not colour.
SKIN_GRADE = np.array([1.20, 0.67, 0.52])
# His beard in the 1 Dec portrait, sRGB: the dark hairs along the jaw, the
# chin's median and the golden light hairs. The beard's own hair pattern is
# mapped onto this palette (warm_beard).
BEARD_PALETTE_SRGB = np.array([[86, 51, 38], [164, 98, 82], [204, 134, 104]]) / 255
# Albedo compensation (green, blue, level) for the sheen and AgX tonemap,
# fitted with review_kenny.py: the rendered beard at the portrait's G/R 0.60,
# B/R 0.50 and 0.65 of the cheek's level.
# How far each beard texel moves to its palette colour: the rest is the
# projected skin and stubble, which keeps the skin showing between hairs.
BEARD_STRENGTH = 0.75
BEARD_FIT = np.array([0.84, 0.63, 0.36])
# Brows and under-eyes against the 1 Dec portrait at its pose: his brows sit
# 0.13-0.16 IPD above the upper lid against our 0.18-0.21 (about 3 mm), and
# read sandy (G/R 0.64, B/R 0.51) where ours were cooler (B/R 0.56). Under
# each eye he has a soft brown shadow, a quarter darker than the cheek; ours
# was a red rim (G/R 0.55). Linear multiplies, fitted with review_kenny.py.
BROW_DROP_M = 0.004
BROW_GRADE = np.array([0.90, 0.85, 0.70])
UNDER_EYE_GRADE = np.array([0.72, 0.95, 1.06])
# The upper-lid crease: in the portrait a soft shadow line about 4 mm above
# the lashes gives his hooded look; ours was a smooth lid.
CREASE_GRADE = np.array([0.74, 0.70, 0.68])
# His irises in the 1 Dec portrait are blue-grey (the owner: switch them).
# Corrected by the portrait's backdrop, a neutral grey shot at B/R 0.91, the
# inner iris is near neutral with a cool cast, darkening to the limbus. A
# linear chroma (normalised to unit luminance) and level over the old brown
# iris's own luminance, which keeps its fibres, crypts and limbal ring.
IRIS_CHROMA = np.array([0.86, 0.94, 1.02])
IRIS_LEVEL = 1.35
# The portrait's darker grey limbal ring, as a fraction taken off at the rim.
LIMBAL_DARKEN = 0.45
# Kenny's dark-blond roots, linear: the bed under the hairline and its fade.
ROOT_COLOUR = np.array([0.034, 0.022, 0.014])

LIDS = [
    ((0.031, 1.721, -0.018), (0.0175, 0.008, 0.020), (0, 0.0028, 0.0005), True),
    ((0.031, 1.706, -0.020), (0.016, 0.007, 0.021), (0, -0.0017, 0.0004), True),
]
# His mouth is 0.71 IPD wide on the 3-view front and 0.74 in the portrait;
# ours was 0.80/0.79. Bring each corner in 2.2 mm, the interior with it.
MOUTH_NARROW = [((0.027, 1.641, -0.012), (0.014, 0.012, 0.022), (-0.0022, 0, 0), True)]
# The 1 Dec portrait against a render at its pose (2 deg yaw, 15 deg from
# above; face_metrics.py): his lower lid sits at 0.95-0.97 iris radii under
# the iris centre against our 0.75-0.83, and his outer corners droop
# -7.3/-8.3 deg against our -5.7/-6.4. Lower the lid 1.1 mm at its centre and
# the outer corner 0.6 mm. These slide over the eyeball (glide_on_eyes).
LIDS_PORTRAIT = [
    ((0.032, 1.705, -0.017), (0.015, 0.0065, 0.016), (0, -0.0019, 0), True),
    ((0.046, 1.713, -0.026), (0.007, 0.007, 0.010), (0, -0.0006, 0), True),
]


def points(obj, kenny):
    return np.array([kenny.game(obj.matrix_world @ v.co)[:] for v in obj.data.vertices])


def weights(obj):
    names = [g.name for g in obj.vertex_groups]
    return [tuple((names[g.group], g.weight) for g in v.groups) for v in obj.data.vertices]


def eye_spheres(eye_points):
    """Least-squares sphere for each eyeball, from the protected eye vertices."""
    spheres = []
    for side in (eye_points[:, 0] > MID, eye_points[:, 0] <= MID):
        q = eye_points[side]
        solve = np.linalg.lstsq(np.c_[2 * q, np.ones(len(q))], (q ** 2).sum(axis=1), rcond=None)[0]
        spheres.append((solve[:3], float(np.sqrt(solve[3] + solve[:3] @ solve[:3]))))
    return spheres


def glide_on_eyes(eye_points, held, moved):
    """Keep each lid vertex's distance from its eyeball's centre through a move.

    Lowering a lid straight down would lift its margin off the eyeball, which
    curves away below the iris, and open a gap into the socket. Holding the
    radial distance slides the lid over the eye instead.
    """
    out = moved.copy()
    for centre, radius in eye_spheres(eye_points):
        near = (np.linalg.norm(held - centre, axis=1) < radius + 0.008) & np.any(moved != held, axis=1)
        d0 = np.linalg.norm(held[near] - centre, axis=1)
        offset = moved[near] - centre
        out[near] = centre + offset * (d0 / np.linalg.norm(offset, axis=1))[:, None]
        inside_before = np.count_nonzero(np.linalg.norm(held - centre, axis=1) < radius - 0.0003)
        inside_after = np.count_nonzero(np.linalg.norm(out - centre, axis=1) < radius - 0.0003)
        assert inside_after <= inside_before, "a lid vertex moved into the eyeball"
    return out


def fit_body(kenny):
    body = bpy.data.objects["Body"]
    mesh = body.data
    before = points(body, kenny)
    world = np.array(body.matrix_world)
    axes = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]])
    normals = np.array([n.vector[:] for n in mesh.corner_normals]) @ np.linalg.inv(world[:3, :3]) @ axes.T
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    loops = np.array([li.vertex_index for li in mesh.loops])
    protected = {i for f in mesh.polygons if mesh.materials[f.material_index].name in (kenny.EYE, kenny.MOUTH)
                 for i in f.vertices}
    fitted, normal_fit = kenny.field_numpy(before.copy(), normals, loops, SCULPT)
    # Freeze the eyes and mouth interior and fade through their neighbouring
    # skin. Position-based distance gives coincident UV islands the same fit.
    tree = KDTree(len(protected))
    for i, index in enumerate(sorted(protected)):
        tree.insert(before[index], i)
    tree.balance()
    clearance = np.ones(len(before))
    moved = np.flatnonzero(np.any(fitted != before, axis=1))
    distances = np.array([tree.find(before[i])[2] for i in moved])
    clearance[moved] = kenny.smooth((distances - 0.0002) / 0.009)
    fitted = before + (fitted - before) * clearance[:, None]
    normal_fit = normals + (normal_fit - normals) * clearance[loops, None]
    normal_fit /= np.linalg.norm(normal_fit, axis=1, keepdims=True)
    eye_skin = np.ones(len(before))
    eye_skin[list(protected)] = 0
    fitted, normal_fit = kenny.field_numpy(fitted, normal_fit, loops, LIDS, mask=eye_skin)
    held = fitted.copy()
    fitted, normal_fit = kenny.field_numpy(fitted, normal_fit, loops, LIDS_PORTRAIT, mask=eye_skin)
    fitted = glide_on_eyes(before[sorted(protected)], held, fitted)
    assert np.max(np.abs(fitted[list(protected)] - before[list(protected)])) < 1e-8
    # The mouth narrows with its interior, so the closed lips keep covering it.
    eyes = sorted(i for f in mesh.polygons if mesh.materials[f.material_index].name == kenny.EYE for i in f.vertices)
    fitted, normal_fit = kenny.field_numpy(fitted, normal_fit, loops, MOUTH_NARROW)
    assert np.max(np.abs(fitted[eyes] - before[eyes])) < 1e-8
    assert np.array_equal(fitted[before[:, 1] < 1.06], before[before[:, 1] < 1.06])
    kenny.set_game_geometry(body, fitted, normal_fit, world, axes)
    change = np.linalg.norm(fitted - before, axis=1)
    return {
        "vertices_moved": int(np.count_nonzero(change > 1e-6)),
        "head_max_mm": float(1000 * change[before[:, 1] > 1.575].max()),
        "body_max_mm": float(1000 * change[before[:, 1] <= 1.575].max()),
    }


def unpack(image):
    return np.asarray(Image.open(io.BytesIO(bytes(image.packed_file.data))).convert("RGB"), dtype=np.float32) / 255


def pack(name, pixels, output):
    path = output / f"{name}.png"
    pixels = np.uint8(np.rint(np.clip(pixels, 0, 1) * 255))
    Image.fromarray(pixels).save(path)
    image = bpy.data.images.load(str(path), check_existing=False)
    image.name = name
    image.pack()
    image.filepath = f"//{path.name}"
    return image


def linear(rgb):
    return np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)


def srgb(rgb):
    return np.where(rgb <= 0.0031308, rgb * 12.92, 1.055 * np.maximum(rgb, 0) ** (1 / 2.4) - 0.055)


def pixel(uv, array):
    h, w = array.shape[:2]
    return (min(h - 1, max(0, round((1 - uv[1]) * h - 0.5))),
            min(w - 1, max(0, round(uv[0] * w - 0.5))))


def skin_border(kenny):
    body = bpy.data.objects["Body"]
    mesh = body.data
    position = points(body, kenny)
    uvs = mesh.uv_layers.active.data
    head, neighbour = {}, {}
    for face in mesh.polygons:
        material = mesh.materials[face.material_index].name
        if material not in kenny.SKIN:
            continue
        for li in face.loop_indices:
            p = position[mesh.loops[li].vertex_index]
            if p[1] >= 1.575:
                continue
            key = tuple(p.round(5))
            bank = head if material == kenny.HEAD else neighbour
            bank.setdefault(key, set()).add((material, tuple(uvs[li].uv)))
    images = {}
    for name in kenny.SKIN:
        if name != kenny.HEAD:
            material = bpy.data.materials[name]
            image = next(node.image for node in material.node_tree.nodes if node.type == "TEX_IMAGE")
            images[name] = unpack(image)
    samples = []
    for key in sorted(head.keys() & neighbour.keys()):
        colours = [images[name][pixel(uv, images[name])] for name, uv in sorted(neighbour[key])]
        for _, uv in sorted(head[key]):
            samples.append((uv, np.median(colours, axis=0)))
    if len(samples) < 20:
        raise ValueError("Kenny's head and torso texture border was not found")
    return samples


def register_portrait(kenny, portrait_path, colour, torso_colour):
    """Re-register the uploaded diffuse over the actual face triangles."""
    import kenny_reference_surface as surface

    body = bpy.data.objects["Body"]
    mesh = body.data
    positions = points(body, kenny)
    uvs = mesh.uv_layers.active.data
    portrait = np.asarray(Image.open(portrait_path).convert("RGB"), dtype=np.float32) / 255
    ph, pw = portrait.shape[:2]
    source = linear(portrait)
    sampled_skin = np.median(source[int(ph * .14):int(ph * .23), int(pw * .44):int(pw * .57)], axis=(0, 1))
    portrait_gain = np.clip(torso_colour * .92 / np.maximum(sampled_skin, .01), .78, 1.35)
    source *= portrait_gain
    h, w = colour.shape[:2]
    # Artist registration in rest space against the visible anatomy. Source
    # values are pixel heights on the 627 px inspection of the owner upload.
    face_heights = np.array([1.574, 1.590, 1.604, 1.622, 1.634, 1.641, 1.648, 1.661,
                             1.673, 1.692, 1.709, 1.718, 1.731, 1.748, 1.769, 1.786])
    portrait_rows = np.array([626, 582, 535, 489, 457, 442, 426, 389,
                              348, 296, 251, 214, 174, 133, 87, 62])
    coverage = np.zeros((h, w), dtype=np.float32)
    for face in mesh.polygons:
        if mesh.materials[face.material_index].name != kenny.HEAD:
            continue
        p = positions[list(face.vertices)]
        if p[:, 2].max() < -0.125 or p[:, 1].max() < 1.578:
            continue
        uv = np.array([uvs[i].uv[:] for i in face.loop_indices])
        px = np.c_[uv[:, 0] * w, (1 - uv[:, 1]) * h] - 0.5
        lo = np.maximum(0, np.floor(px.min(axis=0)).astype(int))
        hi = np.minimum([w - 1, h - 1], np.ceil(px.max(axis=0)).astype(int))
        if np.any(hi < lo):
            continue
        to_pixel = np.column_stack((px[1] - px[0], px[2] - px[0]))
        if abs(np.linalg.det(to_pixel)) < 1e-8:
            continue
        ys, xs = np.mgrid[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1]
        weights = (np.c_[xs.ravel(), ys.ravel()] - px[0]) @ np.linalg.inv(to_pixel).T
        weights = np.c_[1 - weights.sum(axis=1), weights]
        inside = np.all(weights >= -0.004, axis=1)
        if not inside.any():
            continue
        rows, cols = ys.ravel()[inside], xs.ravel()[inside]
        x, y, depth = (weights[inside] @ p).T
        x -= MID
        eye = np.sqrt(((np.abs(x) - .032) / .018) ** 2 + ((y - 1.713) / .009) ** 2)
        # Preserve the existing eyelid pigment at the aperture and keep the
        # portrait's flat painted eye patches off the live eye and tear duct.
        blend = kenny.smooth((eye - 0.81) / .55)
        stubble_side = kenny.smooth((y - 1.597) / .020) * (1 - kenny.smooth((y - 1.659) / .022))
        stubble_side *= kenny.smooth((depth + .143) / .052) * (1 - kenny.smooth((abs(x) - .073) / .027))
        front = kenny.smooth((depth + .071) / .038) * (1 - kenny.smooth((abs(x) - .059) / .024))
        blend *= np.maximum(front, .75 * stubble_side)
        blend *= kenny.smooth((y - 1.574) / .028) * (1 - kenny.smooth((y - 1.757) / .028))
        row = np.interp(y, face_heights, portrait_rows)
        # The baked portrait is centred on the nose and spans 222 px between
        # eyes. It supplies eyebrows, skin frequency, lips and stubble.
        col = np.clip(310 + (222 / .064) * x, 24, 600)
        observed = surface.sample(source, np.c_[col * pw / 627, row * ph / 627])
        # Register subtle brow density to the bony ridge. The photo's fine
        # hairs remain visible underneath the pigment curve.
        eyebrow = kenny.smooth((abs(x) - .012) / .008) * (1 - kenny.smooth((abs(x) - .051) / .012))
        arch = 1.727 + .0042 * np.sin(math.pi * np.clip((abs(x) - .013) / .050, 0, 1))
        eyebrow *= np.exp(-((y - arch) / .0034) ** 2) * kenny.smooth((depth + .063) / .037)
        fibres = .77 + .23 * np.sin(col * 1.9 + row * .41) ** 2
        observed *= 1 - .30 * (eyebrow * fibres)[:, None]
        # A low, broad lower lip and lightly shaded Cupid's bow read in the
        # new front portrait without painting an open mouth into the texture.
        lip = np.exp(-(x / .021) ** 4 - ((y - 1.6405) / .0088) ** 4)
        lip *= kenny.smooth((depth + .021) / .015)
        observed *= 1 - lip[:, None] * np.array([.04, .11, .13])
        delta = np.maximum(0, .92 * blend - coverage[rows, cols])
        colour[rows, cols] = colour[rows, cols] * (1 - delta[:, None]) + observed * delta[:, None]
        coverage[rows, cols] = np.maximum(coverage[rows, cols], .92 * blend)
    return int(np.count_nonzero(coverage > .50))


def blue_grey_irises(kenny, output):
    """Recolour the iris band of the shared eye map from brown to blue-grey."""
    material = bpy.data.materials[kenny.EYE]
    image = next(node.image for node in material.node_tree.nodes if node.type == "TEX_IMAGE")
    before = unpack(image)
    h, w = before.shape[:2]
    ys, xs = np.mgrid[0:h, 0:w]
    # One eyeball map centred in the square: pupil to 24/512, iris to 92/512.
    radius = np.hypot(xs - (w - 1) / 2, ys - (h - 1) / 2) / (w / 512)
    iris = kenny.smooth((radius - 21) / 5) * (1 - kenny.smooth((radius - 90) / 6))
    colour = linear(before)
    band = (radius > 30) & (radius < 80)
    old = np.median(colour[band], axis=0)
    if not old[2] < 0.5 * old[0]:
        raise ValueError("expected the brown iris at the centre of the eye map")
    luma = colour @ np.array([0.2126, 0.7152, 0.0722])
    chroma = IRIS_CHROMA / (IRIS_CHROMA @ np.array([0.2126, 0.7152, 0.0722]))
    limbus = 1 - LIMBAL_DARKEN * kenny.smooth((radius - 66) / 20)
    blue = np.clip((luma * IRIS_LEVEL * limbus)[..., None] * chroma, 0, 1)
    colour = colour + iris[..., None] * (blue - colour)
    kenny.material_image(material, pack("Kenny_Eye_BlueGrey", srgb(colour), output))
    after = np.median(srgb(colour)[band], axis=0)
    return {"iris_median_srgb_before": srgb(old).round(4).tolist(), "iris_median_srgb_after": after.round(4).tolist()}


def grade_body_skin(kenny, output):
    """Warm the torso and arm albedo by SKIN_GRADE before the head is fitted."""
    report = {}
    for name in sorted(kenny.SKIN):
        if name == kenny.HEAD:
            continue
        material = bpy.data.materials[name]
        image = next(node.image for node in material.node_tree.nodes if node.type == "TEX_IMAGE")
        before = unpack(image)
        after = srgb(np.clip(linear(before) * SKIN_GRADE, 0, 1))
        stem = Path(kenny.SKIN[name]).stem
        kenny.material_image(material, pack(f"Kenny_{stem}_graded", after, output))
        clipped = float(np.mean(np.any(linear(before) * SKIN_GRADE > 1, axis=-1)))
        report[stem] = {"median_srgb_before": np.median(before.reshape(-1, 3), axis=0).round(4).tolist(),
                        "median_srgb_after": np.median(after.reshape(-1, 3), axis=0).round(4).tolist(),
                        "clipped_fraction": round(clipped, 6)}
    return report


def head_texels(kenny, shape):
    """Each front head texel's rest position: (rows, cols, x, y, depth)."""
    body = bpy.data.objects["Body"]
    mesh = body.data
    positions = points(body, kenny)
    uvs = mesh.uv_layers.active.data
    h, w = shape
    seen = np.zeros((h, w), dtype=bool)
    out = []
    for face in mesh.polygons:
        if mesh.materials[face.material_index].name != kenny.HEAD:
            continue
        p = positions[list(face.vertices)]
        if p[:, 2].max() < -0.125 or p[:, 1].max() < 1.578:
            continue
        uv = np.array([uvs[i].uv[:] for i in face.loop_indices])
        for tri in ((0, 1, 2), (0, 2, 3))[:len(uv) - 2]:
            px = np.c_[uv[list(tri), 0] * w, (1 - uv[list(tri), 1]) * h] - 0.5
            lo = np.maximum(0, np.floor(px.min(axis=0)).astype(int))
            hi = np.minimum([w - 1, h - 1], np.ceil(px.max(axis=0)).astype(int))
            to_pixel = np.column_stack((px[1] - px[0], px[2] - px[0]))
            if np.any(hi < lo) or abs(np.linalg.det(to_pixel)) < 1e-8:
                continue
            ys, xs = np.mgrid[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1]
            bary = (np.c_[xs.ravel(), ys.ravel()] - px[0]) @ np.linalg.inv(to_pixel).T
            bary = np.c_[1 - bary.sum(axis=1), bary]
            inside = np.all(bary >= -0.004, axis=1)
            rows, cols = ys.ravel()[inside], xs.ravel()[inside]
            fresh = ~seen[rows, cols]
            if not fresh.any():
                continue
            seen[rows[fresh], cols[fresh]] = True
            out.append(np.c_[rows[fresh], cols[fresh], bary[inside][fresh] @ p[list(tri)]])
    texels = np.concatenate(out)
    return (texels[:, 0].astype(int), texels[:, 1].astype(int),
            texels[:, 2] - MID, texels[:, 3], texels[:, 4])


def hairline(kenny):
    """Front hairline height against x: the cap's lowest edge in 1 cm bins."""
    cap = bpy.data.objects["CurlCap"]
    p = points(cap, kenny)
    p = p[p[:, 2] > -0.065]
    centres, heights = [], []
    for x0 in np.arange(-0.085, 0.085, 0.01):
        band = p[(p[:, 0] - MID >= x0) & (p[:, 0] - MID < x0 + 0.01)]
        if len(band):
            centres.append(x0 + 0.005)
            heights.append(band[:, 1].min())
    heights = np.convolve(np.pad(heights, 1, mode="edge"), [.25, .5, .25], mode="valid")
    return np.array(centres), heights


def even_forehead(kenny, colour):
    """Carry the mid-face tone up the forehead, and lay roots under the hair.

    register_portrait fades out by 1.757 m, so the band up to the hairline
    (1.795 m at the centre) kept the older, paler projection. The portrait
    shows one tanned face from brow to hair, darkening under the roots.
    """
    rows, cols, x, y, depth = head_texels(kenny, colour.shape[:2])
    front = (depth > -0.06) & (np.abs(x) < 0.075)
    mid = front & (np.abs(x) < 0.045) & (y > 1.660) & (y < 1.700)
    brow = front & (np.abs(x) < 0.045) & (y > 1.750) & (y < 1.785)
    mid_tone = np.median(colour[rows[mid], cols[mid]], axis=0)
    brow_tone = np.median(colour[rows[brow], cols[brow]], axis=0)
    # Full chroma from the mid-face; half the level, since a lit forehead does
    # read a little brighter than the cheeks in the portrait.
    level = (mid_tone.mean() / brow_tone.mean()) ** 0.5
    gain = np.clip(mid_tone / mid_tone.mean() * brow_tone.mean() / brow_tone * level, 0.5, 1.6)
    up = kenny.smooth((y - 1.732) / 0.026) * front
    colour[rows, cols] *= 1 + up[:, None] * (gain - 1)
    # Roots: an 18 mm fade below the cap's edge into a dark bed above it, so
    # the gaps between the cap's tips read as hair rather than bare scalp,
    # and the edge carries the shadow and fine hairs the portrait shows under
    # his fringe. Fine vertical strands break the fade up into a natural edge.
    centres, heights = hairline(kenny)
    edge = np.interp(x, centres, heights)
    strands = 0.62 + 0.38 * np.sin(x * 2 * math.pi / 0.0021 + 7 * np.sin(x * 90)) ** 2
    reach = 0.018 * (0.75 + 0.25 * np.sin(x * 2 * math.pi / 0.009 + 1.3))
    reach *= 0.82 + 0.18 * np.sin(x * 2 * math.pi / 0.0037 + 3 * np.sin(x * 210))
    roots = kenny.smooth((y - (edge - reach)) / reach) ** 0.6 * strands
    roots = np.maximum(roots, kenny.smooth((y - edge) / 0.004)) * 0.9 * front
    colour[rows, cols] = colour[rows, cols] * (1 - roots[:, None]) + ROOT_COLOUR * roots[:, None]
    return {"mid_face_linear": mid_tone.round(4).tolist(), "forehead_linear_before": brow_tone.round(4).tolist(),
            "forehead_gain": gain.round(4).tolist(), "hairline_centre_m": round(float(np.interp(0, centres, heights)), 4),
            "root_texels": int(np.count_nonzero(roots > 0.5))}


def box_blur(image, radius):
    """Three box passes along each axis: close to a Gaussian, sigma ~ radius."""
    out = image.astype(np.float64)
    for axis in (0, 1):
        for _ in range(3):
            pad = [(0, 0)] * out.ndim
            pad[axis] = (radius + 1, radius)
            total = np.cumsum(np.pad(out, pad, mode="edge"), axis=axis)
            out = (np.take(total, range(2 * radius + 1, total.shape[axis]), axis=axis)
                   - np.take(total, range(0, total.shape[axis] - 2 * radius - 1), axis=axis)) / (2 * radius + 1)
    return out.astype(np.float32)


def portrait_eyes(kenny, colour):
    """Lower and warm the brows; lay a soft brown shadow under each eye."""
    rows, cols, x, y, depth = head_texels(kenny, colour.shape[:2])
    ax = np.abs(x)
    front = (depth > -0.07) & (ax < 0.075)
    # Brows: move the painted brow, and the skin either side of it, down by
    # BROW_DROP_M. Each texel in the band takes the colour from BROW_DROP_M
    # above it; the lid crease below is compressed, the forehead stretched.
    lift = (kenny.smooth((y - 1.716) / 0.006) * (1 - kenny.smooth((y - 1.748) / 0.020))
            * (1 - kenny.smooth((ax - 0.062) / 0.012)) * front)
    band = lift > 0
    source_y = y[band] + BROW_DROP_M * lift[band]
    tree = KDTree(int(np.count_nonzero(front)))
    for i, (px, py) in enumerate(zip(x[front], y[front])):
        tree.insert((px, py, 0), i)
    tree.balance()
    lookup = np.flatnonzero(front)
    found = np.array([lookup[tree.find((px, py, 0))[1]] for px, py in zip(x[band], source_y)])
    colour[rows[band], cols[band]] = colour[rows[found], cols[found]]
    # Brow hairs warmed to his sandy colour, along the lowered arch.
    arch = 1.727 - BROW_DROP_M + 0.0042 * np.sin(math.pi * np.clip((ax - 0.013) / 0.050, 0, 1))
    brow = (np.exp(-((y - arch) / 0.0055) ** 2) * kenny.smooth((ax - 0.006) / 0.008)
            * (1 - kenny.smooth((ax - 0.060) / 0.012)) * front)
    colour[rows, cols] *= 1 + brow[:, None] * (BROW_GRADE - 1)
    # Under-eye: a crescent from the lower lid's bulge down into the trough,
    # where ours was a red rim. Clear of the lid margin itself.
    under = np.zeros_like(x)
    crease = np.zeros_like(x)
    for eye_x in (0.032, -0.032):
        u = (x - eye_x) / 0.017
        v = (y - (1.7020 - 0.0025 * u ** 2)) / 0.0050
        margin = 1 - kenny.smooth((y - (1.7062 - 0.002 * u ** 2)) / 0.0010)
        under = np.maximum(under, np.exp(-u ** 4 - v ** 2) * margin)
        # The crease follows the lid's arc, a little flatter, 4 mm over it.
        c = (y - (1.7225 + 0.0016 * (1 - np.clip(u, -1.2, 1.2) ** 2))) / 0.0017
        crease = np.maximum(crease, np.exp(-c ** 2 - (u / 1.05) ** 6))
    under *= front
    crease *= front
    colour[rows, cols] *= 1 + under[:, None] * (UNDER_EYE_GRADE - 1)
    colour[rows, cols] *= 1 + crease[:, None] * (CREASE_GRADE - 1)
    return {"brow_texels_moved": int(np.count_nonzero(band)),
            "brow_texels": int(np.count_nonzero(brow > 0.5)), "under_eye_texels": int(np.count_nonzero(under > 0.5)),
            "crease_texels": int(np.count_nonzero(crease > 0.5))}


def warm_beard(kenny, colour):
    """Map the stubble's hair pattern onto the portrait's beard palette.

    The stubble rendered ash-grey: a pale patch under the lower lip, cool dark
    sides, light hairs at B/R 0.65 against the portrait's 0.53, and the chin
    nearly as light as the cheek (0.76 against 0.62). Each texel's brightness
    against its surroundings (the hairs, not the patchy level underneath)
    picks a colour from dark brown through ginger to gold.
    """
    rows, cols, x, y, depth = head_texels(kenny, colour.shape[:2])
    ax = np.abs(x)
    # Chin and jaw: up to the mouth at the front, rising to the lower cheek
    # at the sides, back along the jaw towards the ear.
    top = 1.636 + 0.020 * kenny.smooth((ax - 0.022) / 0.030)
    # Wide feathers: stubble thins out into the cheek rather than stopping.
    jaw = (1 - kenny.smooth((y - top + 0.006) / 0.018)) * kenny.smooth((y - 1.574) / 0.010)
    jaw *= (1 - kenny.smooth((ax - 0.066) / 0.020)) * kenny.smooth((depth + 0.115) / 0.030)
    moustache = (kenny.smooth((y - 1.643) / 0.003) * (1 - kenny.smooth((y - 1.656) / 0.009))
                 * (1 - kenny.smooth((ax - 0.026) / 0.014)) * kenny.smooth((depth + 0.030) / 0.012))
    lip = np.exp(-(x / 0.024) ** 4 - ((y - 1.6405) / 0.0072) ** 4) * kenny.smooth((depth + 0.021) / 0.015)
    beard = np.clip(np.maximum(jaw, moustache) * (1 - lip), 0, 1) * BEARD_STRENGTH
    luma = colour @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    detail = np.log2(np.maximum(luma, 1e-4) / np.maximum(box_blur(luma, 6), 1e-4))[rows, cols]
    t = np.clip(0.5 + detail / 0.8, 0, 1)[:, None]
    dark, mid, light = linear(BEARD_PALETTE_SRGB) * np.r_[1, BEARD_FIT[:2]] * BEARD_FIT[2]
    hair = np.where(t < 0.5, dark + (mid - dark) * 2 * t, mid + (light - mid) * (2 * t - 1))
    texel = colour[rows, cols]
    colour[rows, cols] = texel + beard[:, None] * (hair - texel)
    inside = beard > 0.5 * BEARD_STRENGTH
    before = np.median(texel[inside], axis=0)
    return {"beard_texels": int(np.count_nonzero(inside)),
            "median_srgb_before": srgb(before).round(4).tolist(),
            "median_srgb_after": srgb(np.median(colour[rows[inside], cols[inside]], axis=0)).round(4).tolist()}


def fit_skin(kenny, portrait, output):
    material = bpy.data.materials[kenny.HEAD]
    old_image = next(n.image for n in material.node_tree.nodes if n.type == "TEX_IMAGE")
    baked = unpack(old_image)
    prior = unpack(bpy.data.images["Map::kenny_head.png"])
    assert baked.shape == prior.shape
    h, w = baked.shape[:2]
    rows = (np.arange(h, dtype=np.float32) + 0.5) / h
    # The pre-projection map holds the artist's original cheek and jaw stubble.
    # Bring that texture back into the lower face and preserve more of the
    # multi-view projection around the upper face and brow.
    use_portrait = (0.30 + 0.54 * kenny.smooth((rows - 0.42) / 0.16)
                    * (1 - kenny.smooth((rows - 0.74) / 0.17)))[:, None, None]
    colour = linear(baked) * (1 - use_portrait) + linear(prior) * use_portrait
    seam = [(pixel(uv, colour), linear(target)) for uv, target in skin_border(kenny)]
    reference = np.array([target for _, target in seam])
    raw = np.array([colour[pos] for pos, _ in seam])
    # Fit broad exposure/chroma from the nearest owned body material. Leave
    # skin texture and the separate eyes intact.
    # The floor admits SKIN_GRADE, which takes green and blue to about half.
    gain = np.clip(np.median(reference / np.maximum(raw, 0.016), axis=0), 0.45, 4.0)
    colour *= gain
    reprojected = register_portrait(kenny, portrait, colour, np.median(reference, axis=0))
    # Continue local differences at real UV seam samples. Overlapping smooth
    # kernels blend into the overall skin grade and keep adjacent anchor noise
    # from drawing individual rings around sampled vertices.
    width = max(6, round(w * 0.020))
    acc = np.zeros_like(colour)
    amount = np.zeros((h, w), dtype=np.float32)
    for (row, col), target in seam:
        y = slice(max(0, row - width), min(h, row + width + 1))
        x = slice(max(0, col - width), min(w, col + width + 1))
        dy, dx = np.ogrid[y.start:y.stop, x.start:x.stop]
        radial = np.hypot((dy - row) / width, (dx - col) / width)
        blend = (1 - kenny.smooth(radial)) ** 3
        amount[y, x] += blend
        acc[y, x] += blend[..., None] * (target - colour[row, col])
    colour += acc / np.maximum(1, amount[..., None])
    forehead = even_forehead(kenny, colour)
    eyes = portrait_eyes(kenny, colour)
    beard = warm_beard(kenny, colour)
    fitted = srgb(np.clip(colour, 0, 1))
    kenny.material_image(material, pack("Kenny_Head_Likeness", fitted, output))
    # The owned RGBA files carry legacy alpha payloads. Treat the albedo as
    # RGB consistently across face and torso, so different alpha contents
    # cannot darken different parts of the skin in the Blender preview.
    for name in kenny.SKIN:
        nodes = bpy.data.materials[name].node_tree.nodes
        image = next(node.image for node in nodes if node.type == "TEX_IMAGE")
        image.alpha_mode = "NONE"
    return {
        "border_samples": len(seam),
        "portrait_texels_above_half_coverage": reprojected,
        "median_srgb_gap_before": float(np.median(np.linalg.norm(srgb(reference) - srgb(raw), axis=1))),
        "median_srgb_gap_after": float(np.median(np.linalg.norm(
            srgb(reference) - np.array([fitted[pos] for pos, _ in seam]), axis=1))),
        "linear_gain": gain.tolist(),
        "forehead": forehead,
        "eyes": eyes,
        "beard": beard,
    }


def shape_guides(kenny, groom):
    collection = bpy.data.collections[groom.COLLECTION]
    for guide in sorted(collection.objects, key=lambda obj: obj.name):
        region = guide["region"]
        number = int(guide.name.rsplit("_", 1)[-1])
        phase = number * 2.39996323
        points = guide.data.splines[0].bezier_points
        for i, point in enumerate(points):
            x, y, z = kenny.game(point.co)
            t = i / (len(points) - 1)
            if region == "close_forelock":
                # Bring the signature viewer-left lock back to the temple.
                z -= (0, 0.008, 0.025, 0.025, 0.017, 0.010)[i]
                x += (0, 0.001, 0.006, 0.008, 0.004, 0.002)[i]
                y += 0.003 * math.sin(phase + 2.5 * t) * t
            elif region == "front_crest":
                if i == 0:
                    y += 0.005 + 0.003 * math.sin(phase)
                    z -= 0.006
                x += 0.0030 * math.sin(phase + 4 * t) * t
                y -= 0.005 * math.sin(math.pi * t)
            elif region in ("side_fall", "nape_fall"):
                wave = math.sin(phase + 8.5 * t) * t
                x += 0.006 * wave
                z += 0.006 * math.cos(phase + 6.5 * t) * t
                y += (0.012 + 0.008 * math.sin(phase)) * t * t
            elif region == "inner_coverage":
                y += 0.024 * t * t
                z += 0.010 * t
            else:
                x += 0.004 * math.sin(phase + 5.5 * t) * t
                y += 0.003 * math.sin(phase + 2 * t) * t
            point.co = kenny.native(Vector((x, y, z)))
        guide["radius_m"] *= (0.79 if region == "close_forelock" else
                             0.75 if region == "inner_coverage" else
                             0.92 + 0.07 * math.sin(phase))
        guide["tip_taper_start"] = 0.62 + 0.12 * (0.5 + 0.5 * math.sin(phase))


# The 1 Dec portrait is the hair reference (the owner); the 3-view and back
# photos supply what it cannot show, the shoulder-length back. In the
# portrait wet curls fall forward over his forehead, one heavy lock reaching
# his right brow; the rest of the front sweeps up and over to his left; his
# right side falls over the ear to the jaw while the left ear shows; the top
# is full. Every lock curls. Dark roots and underlayer, blond lengths.
CURL = {  # region: (amplitude m, wavelength m)
    "front_crest": (0.0030, 0.050), "close_forelock": (0.0040, 0.050), "crown_occiput": (0.0020, 0.070),
    "temple_sweep": (0.0030, 0.055), "side_fall": (0.0045, 0.065), "nape_fall": (0.0055, 0.065),
    "inner_coverage": (0.0025, 0.070),
}
# Thicker locks so the curls close into one mass, as in the portrait, rather
# than separate tubes over the dark cap. The triangle count is unchanged.
LOCK_RADIUS = {
    "front_crest": 1.25, "close_forelock": 1.25, "crown_occiput": 1.10, "temple_sweep": 1.25,
    "side_fall": 1.32, "nape_fall": 1.40, "inner_coverage": 1.30,
}
# Linear-ish sRGB hair palette from the portrait: roots, then by guide tone
# light platinum-gold, golden, dark blond. The underlayer stays darker.
HAIR_ROOT = (48, 35, 24)
CAP_SRGB = (92, 70, 46)
CAP_CROWN_SRGB = (138, 110, 72)
HAIR_TIPS = [(222, 192, 140), (182, 146, 98), (122, 94, 62)]


def set_guide(guide, kenny, points):
    """Replace a guide's control points; the build's step count is unchanged."""
    spline = guide.data.splines[0]
    guide.data.splines.remove(spline)
    spline = guide.data.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for point, p in zip(spline.bezier_points, points):
        point.co = kenny.native(Vector(p))
        point.handle_left_type = point.handle_right_type = "AUTO"


def portrait_groom(kenny, groom):
    """Re-route the guides to the portrait's hairstyle and curl every lock."""
    collection = bpy.data.collections[groom.COLLECTION]
    guides = sorted(collection.objects, key=lambda obj: obj.name)
    scalp = groom.surface(bpy.data.objects["Body"], kenny)
    fringe = 0
    for guide in guides:
        region = guide["region"]
        n = int(guide.name.rsplit("_", 1)[-1])
        phase = n * 2.39996323
        p0 = kenny.game(guide.data.splines[0].bezier_points[0].co)
        x = p0[0] - MID
        if region == "front_crest" and x < 0.022:
            # Forward fringe: up off the hairline, over and down the forehead.
            # Each point is held a few mm off the forehead (groom.on_scalp):
            # a first route aimed 2.5 cm in front of the skin and stood out
            # like a visor in three-quarter view (the owner circled it).
            drop = 1.770 - 0.016 * (0.5 + 0.5 * math.sin(phase)) - 0.010 * (x < -0.035)
            lean = -0.006 + 0.004 * math.sin(phase * 1.7)
            route = [(p0[0] + lean, 1.806, p0[2] + 0.010), (p0[0] + 2 * lean, 1.795, 0.0),
                     (p0[0] + 3 * lean, 1.782, 0.0), (p0[0] + 3.5 * lean, drop, 0.0)]
            lifts = (0.008, 0.007, 0.006, 0.005)
            set_guide(guide, kenny, [tuple(p0)] + [tuple(groom.on_scalp(q, scalp, lift)) for q, lift in zip(route, lifts)])
            guide["radius_m"] *= 0.85
            fringe += 1
        elif region == "front_crest":
            # Over to his left and down the side, held a set height off the
            # scalp. (A first route arced above the skull and hooked down,
            # which stood up as a horn in front view; the owner circled it.)
            route = [(p0[0] + 0.012, 1.828, p0[2] - 0.020), (p0[0] + 0.030, 1.832, -0.060),
                     (p0[0] + 0.048, 1.808, -0.100), (p0[0] + 0.062, 1.770, -0.130), (p0[0] + 0.068, 1.725, -0.150)]
            lifts = (0.005, 0.005, 0.005, 0.006, 0.006)
            set_guide(guide, kenny, [tuple(p0)] + [tuple(groom.on_scalp(q, scalp, lift)) for q, lift in zip(route, lifts)])
        elif region == "close_forelock":
            # His heavy right lock: from the parting down past the temple to
            # the brow's tail, then curling out over the cheekbone.
            # Held 5-8 mm off the forehead and temple, like the fringe.
            d = (n - 2) * 0.003
            route = [(MID - 0.030 + d, 1.826, -0.034), (MID - 0.046 + d, 1.818, -0.012),
                     (MID - 0.060 + d, 1.790, -0.010), (MID - 0.068 + d, 1.758, -0.016),
                     (MID - 0.075 + d, 1.730, -0.026), (MID - 0.086 + d, 1.708, -0.046)]
            lifts = (0.007, 0.008, 0.007, 0.006, 0.006, 0.006)
            set_guide(guide, kenny, [tuple(groom.on_scalp(q, scalp, lift)) for q, lift in zip(route, lifts)])
            guide["radius_m"] *= 0.85
        elif region == "temple_sweep" and x < 0:
            # His right side falls over the ear to the jaw.
            j = n % 5
            set_guide(guide, kenny, [
                (p0[0], p0[1], p0[2]),
                (MID - 0.085 - 0.002 * j, 1.770, -0.045 - 0.004 * j),
                (MID - 0.098 - 0.002 * j, 1.715, -0.066 - 0.004 * j),
                (MID - 0.104 - 0.002 * j, 1.655, -0.080 - 0.004 * j),
                (MID - 0.103 - 0.002 * j, 1.600, -0.090 - 0.004 * j)])
        elif region in ("crown_occiput", "temple_sweep"):
            # Volume: lift each lock off the skull, most at its middle.
            points = [np.array(kenny.game(b.co)) for b in guide.data.splines[0].bezier_points]
            centre = np.array([MID, 1.70, -0.105])
            lifted = []
            for i, q in enumerate(points):
                out = (q - centre) / np.linalg.norm(q - centre)
                lifted.append(tuple(q + out * (-0.004 if region == "crown_occiput" else 0.004)
                                    * math.sin(math.pi * min(1, 1.4 * i / (len(points) - 1)))))
            set_guide(guide, kenny, lifted)
        elif region == "side_fall":
            # Measured against the portrait's outline (hair_size in the
            # audit): R8's side masses ran wide at the brow and eye line,
            # so they draw in there and keep their width below.
            points = [kenny.game(b.co) for b in guide.data.splines[0].bezier_points]
            spread = (0, -0.01, -0.03, 0.04, 0.08, 0.04, 0)
            wide = [(MID + (q[0] - MID) * (1 + spread[i]), q[1], q[2]) for i, q in enumerate(points)]
            set_guide(guide, kenny, wide)
    for guide in guides:
        guide["radius_m"] *= LOCK_RADIUS[guide["region"]]
    return {"fringe_guides": fringe}


def curled_sampler(kenny, sample):
    """Wrap the groom's sampler to wind each lock into a loose ringlet."""
    def sample_curl(obj, steps, k):
        path = sample(obj, steps, k)
        amplitude, wavelength = CURL[obj["region"]]
        phase = int(obj.name.rsplit("_", 1)[-1]) * 2.39996323
        arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
        t = arc / max(arc[-1], 1e-9)
        tangent = np.gradient(path, axis=0)
        tangent /= np.maximum(np.linalg.norm(tangent, axis=1, keepdims=True), 1e-9)
        side = np.cross(tangent, [0.0, 1.0, 0.0])
        side[np.linalg.norm(side, axis=1) < 1e-3] = [1.0, 0.0, 0.0]
        side /= np.linalg.norm(side, axis=1, keepdims=True)
        other = np.cross(tangent, side)
        angle = math.tau * arc / wavelength + phase
        grow = amplitude * np.asarray(kenny.smooth((t - 0.10) / 0.25))[:, None]
        return path + grow * (np.cos(angle)[:, None] * side + 0.7 * np.sin(angle)[:, None] * other)
    return sample_curl


def hair_atlas(output):
    # Eight variants avoid putting the same highlights across adjacent locks.
    # Coverage is opaque at this scale. The vertex alpha remains free for sway.
    width, height = 1024, 512
    y, x = np.mgrid[0:height, 0:width]
    u, v = (x % 128) / 128, y / height
    seed = (x // 128) * 1.618
    strand = u + 0.026 * np.sin(12 * v + seed) + 0.008 * np.sin(39 * v - seed)
    band = 0.75 + 0.15 * np.sin(2 * np.pi * (11.4 * strand + seed))
    band += 0.08 * np.sin(2 * np.pi * (24.3 * strand - 0.18 * v))
    band += 0.04 * np.sin(2 * np.pi * (45.2 * strand + 0.07 * v + seed))
    band *= 0.91 + 0.09 * np.cos(2 * np.pi * (0.42 * v + 0.16 * seed))
    map_rgb = band[..., None] * np.array([1.13, 1.03, 0.86])
    return pack("Kenny_Groom_Strands", map_rgb, output)


def coat_bundle_surfaces(kenny, groom, atlas):
    guides = bpy.data.collections[groom.COLLECTION].objects
    head_surface = groom.surface(bpy.data.objects["Body"], kenny)
    for name in ("CurlSlick", "CurlRinglets", "CurlUndercoat"):
        obj = bpy.data.objects[name]
        mesh = obj.data
        uv_layer = mesh.uv_layers.active.data
        colour = mesh.color_attributes.active_color.data
        target = sorted((g for g in guides if g["target_mesh"] == name), key=lambda g: g.name)
        offset = 0
        new_uvs = np.empty((len(mesh.vertices), 2))
        world = obj.matrix_world
        inverse = world.inverted()
        for index, guide in enumerate(target):
            steps, sides = int(guide["steps"]), int(guide["sides"])
            region = guide["region"]
            lane = (index * 5 + index // 7) % 8
            for ring in range(steps):
                ids = range(offset + ring * sides, offset + (ring + 1) * sides)
                centre = sum((mesh.vertices[i].co for i in ids), Vector()) / sides
                t = ring / (steps - 1)
                root_shift = Vector()
                if t < 0.16:
                    p = kenny.game(world @ centre)
                    contact, normal, _, distance = head_surface.find_nearest(p)
                    if contact is not None and distance < 0.018:
                        if normal.dot(contact - Vector((MID, 1.63, -0.105))) < 0:
                            normal.negate()
                        # The root emerges through the bed of short hair and
                        # overlaps the cap rather than ending in a visible tube.
                        settle = 1 - float(kenny.smooth(t / 0.16))
                        root_shift = (inverse @ kenny.native(contact - normal * 0.001) - centre) * settle
                for j, i in enumerate(ids):
                    # Supplant the original abrupt root cylinder cap with a
                    # tapered root and narrow irregular lobes along the locks.
                    root_width = 0.28 + 0.72 * float(kenny.smooth(t / 0.14))
                    profile = 1 + 0.087 * math.cos(4 * math.pi * j / sides + index + 2.5 * t)
                    mesh.vertices[i].co = centre + root_shift + (mesh.vertices[i].co - centre) * (root_width * profile)
                    # The portrait's palette: dark roots into blond lengths;
                    # each lock its own shade; the underlayer darker.
                    # Top locks show their lengths almost from the root.
                    early = region in ("front_crest", "crown_occiput", "temple_sweep", "close_forelock")
                    blond = float(kenny.smooth((t - 0.03) / 0.16) if early else kenny.smooth((t - 0.06) / 0.30))
                    tip = np.array(HAIR_TIPS[int(guide["tone"])], dtype=float)
                    tip *= 0.92 + 0.12 * math.sin(index * 2.39996)
                    if region == "inner_coverage":
                        tip *= 0.55
                    shade = linear((np.array(HAIR_ROOT) + (tip - HAIR_ROOT) * blond) / 255)
                    colour[i].color = (*shade, colour[i].color[3])
                    new_uvs[i] = ((lane + 0.06 + 0.88 * j / (sides - 1)) / 8, 1 - t)
            offset += steps * sides
        assert offset == len(mesh.vertices)
        for loop in mesh.loops:
            uv_layer[loop.index].uv = new_uvs[loop.vertex_index]
        mesh.update()
        material = mesh.materials[0]
        nodes = material.node_tree.nodes
        bsdf = next(node for node in nodes if node.type == "BSDF_PRINCIPLED")
        tex = next(node for node in nodes if node.type == "TEX_IMAGE")
        tex.image = atlas
        for link in list(bsdf.inputs["Alpha"].links):
            material.node_tree.links.remove(link)
        bsdf.inputs["Alpha"].default_value = 1
        bsdf.inputs["Roughness"].default_value = 0.62
        bsdf.inputs["Specular IOR Level"].default_value = 0.22

    # The cap remains a dark root backing with low contrast and short strand
    # variation between curls. Retain its geometry, rig and per-vertex alpha.
    cap = bpy.data.objects["CurlCap"]
    inverse = cap.matrix_world.inverted()
    cap_uvs = []
    for vertex, item in zip(cap.data.vertices, cap.data.color_attributes.active_color.data):
        x, y, z = kenny.game(cap.matrix_world @ vertex.co)
        # Shorten the cap's stiff strips at the nape, where the curved strands
        # now supply the outline. The hairline and cap binding stay in place.
        nape = float(kenny.smooth((1.654 - y) / 0.061) * kenny.smooth((-z - 0.060) / 0.040))
        y += 0.72 * max(0, 1.654 - y) * nape
        z -= 0.004 * nape
        vertex.co = inverse @ kenny.native(Vector((x, y, z)))
        # Map narrow strands up and back. The rear wrap seam sits under the
        # overlapping crown and nape locks.
        around = (math.atan2(x - MID, z + 0.105) / math.tau + 0.5)
        cap_uvs.append(((around + 0.034 * math.sin(15 * y + 3 * around)) % 1,
                        float(np.clip((y - 1.51) / 0.33, 0, 1))))
        stripe = 0.87 + 0.12 * math.sin(270 * x + 24 * z + 6 * math.sin(y * 12))
        # Shadowed dark blond, so gaps between curls read as hair in shade.
        alpha = item.color[3]
        # Lighter over the crown, where the portrait's dark roots break up
        # into blond rather than reading as a skullcap.
        crown = float(kenny.smooth((y - 1.795) / 0.040))
        cap_srgb = np.array(CAP_SRGB) + (np.array(CAP_CROWN_SRGB) - CAP_SRGB) * crown
        item.color = (*(linear(cap_srgb / 255) * stripe), alpha)
    cap_uv = cap.data.uv_layers.active.data
    for loop in cap.data.loops:
        cap_uv[loop.index].uv = cap_uvs[loop.vertex_index]
    tree = cap.data.materials[0].node_tree
    vertex_color = next(n for n in tree.nodes if n.type == "VERTEX_COLOR")
    shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    tex = tree.nodes.new("ShaderNodeTexImage")
    tex.image = atlas
    mult = tree.nodes.new("ShaderNodeMixRGB")
    mult.blend_type = "MULTIPLY"
    mult.inputs[0].default_value = 1
    tree.links.new(tex.outputs["Color"], mult.inputs[1])
    tree.links.new(vertex_color.outputs["Color"], mult.inputs[2])
    tree.links.new(mult.outputs[0], shader.inputs["Base Color"])
    cap.data.update()


def refine(source, portrait, output, kenny, groom):
    output.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(source))
    if bpy.context.scene.get("kenny_round") != 8 or bpy.context.scene.get("kenny_unreal_likeness"):
        raise ValueError("Start this pass from the packed R8 Kenny.blend")
    previous_triangles = kenny.audit()
    body_weights = weights(bpy.data.objects["Body"])
    hair_weights = {name: weights(bpy.data.objects[name]) for name in kenny.HAIR}
    report = {"sculpt": fit_body(kenny), "body_grade": grade_body_skin(kenny, output)}
    report["skin"] = fit_skin(kenny, portrait, output)
    report["irises"] = blue_grey_irises(kenny, output)
    shape_guides(kenny, groom)
    report["groom"] = portrait_groom(kenny, groom)
    kenny.AUDIT_OVERRIDE = str(output)
    groom.sample_curve = curled_sampler(kenny, groom.sample_curve)
    groom.build(kenny)
    coat_bundle_surfaces(kenny, groom, hair_atlas(output))
    # The re-routed locks take the build's positional head/neck/spine weights,
    # the same rule R8's were made by; R8's per-index weights would pin a lock
    # that now ends at the jaw to the weights of one that reached the neck.
    for name in ("CurlSlick", "CurlRinglets", "CurlUndercoat"):
        assert {b for v in weights(bpy.data.objects[name]) for b, _ in v} <= {"Head", "neck_01", "spine_03"}
    assert weights(bpy.data.objects["Body"]) == body_weights
    assert weights(bpy.data.objects["CurlCap"]) == hair_weights["CurlCap"]
    assert kenny.audit() == previous_triangles
    report["triangles"] = previous_triangles
    bpy.context.scene["kenny_unreal_likeness"] = "reference fit and skin grade 2026-12-01"
    return report


def export(output, kenny):
    arm = next(obj for obj in bpy.context.scene.objects if obj.type == "ARMATURE")
    # Interchange receives the same texture × COLOR_0 as the Blender preview.
    # Connect the texture directly in the disposable export scene so the
    # exporter retains it alongside the active vertex colour attribute.
    for name in kenny.HAIR:
        tree = bpy.data.objects[name].data.materials[0].node_tree
        tex = next(n for n in tree.nodes if n.type == "TEX_IMAGE")
        shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
        tree.links.new(tex.outputs["Color"], shader.inputs["Base Color"])
    for names, filename in [(["Body"], "kenny_body_unreal.glb"), (kenny.HAIR, "kenny_groom_unreal.glb")]:
        bpy.ops.object.select_all(action="DESELECT")
        arm.select_set(True)
        for name in names:
            bpy.data.objects[name].select_set(True)
        bpy.ops.export_scene.gltf(
            filepath=str(output / filename), export_format="GLB", use_selection=True,
            export_skins=True, export_animations=False, export_morph=False,
            export_materials="EXPORT", export_vertex_color="ACTIVE",
            export_normals=True, export_tangents=True, export_yup=True,
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--portrait", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    source, output = args.source.resolve(), args.out.resolve()
    portrait = args.portrait or source.parents[3] / "tools/assets/sources/kenny_face_owner.png"
    if source.parent == output:
        raise ValueError("Use a separate output directory for the Unreal assets")
    sys.path.insert(0, str(source.parent))
    import kenny_character as kenny
    import kenny_hero_groom as groom

    result = refine(source, portrait, output, kenny, groom)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(output / "Kenny_Unreal.blend"), compress=True)
    export(output, kenny)
    result["assets"] = {name: hashlib.sha256((output / name).read_bytes()).hexdigest()
                        for name in ("kenny_body_unreal.glb", "kenny_groom_unreal.glb")}
    (output / "likeness_audit.json").write_text(json.dumps(result, indent=2) + "\n")
    print("KENNY_UNREAL_LIKENESS", json.dumps(result))


if __name__ == "__main__":
    main()
