"""Measure eye, brow and nose proportions on a photo or a render.

Runs MediaPipe Face Mesh (refined, 478 landmarks) and reports pose-light
ratios, each normalised by the distance between the iris centres (IPD), so a
reference photo and a Blender render of Kenny can be compared directly.
Needs `mediapipe==0.10.14` and Pillow in their own environment (MediaPipe
pulls numpy 2, which Blender 4.3's bpy cannot load).

    python face_metrics.py photo.jpg render.png [--json out.json] [--overlay dir]

"Right"/"left" are the subject's own sides.
"""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

EYES = {  # outer corner, inner corner, upper lid (3), lower lid (3), iris centre, iris ring
    "right": dict(outer=33, inner=133, upper=(160, 159, 158), lower=(144, 145, 153), iris=468,
                  ring=(469, 470, 471, 472), brow=(70, 63, 105, 66, 107), brow_low=(46, 53, 52, 65, 55)),
    "left": dict(outer=263, inner=362, upper=(387, 386, 385), lower=(373, 374, 380), iris=473,
                 ring=(474, 475, 476, 477), brow=(300, 293, 334, 296, 336), brow_low=(276, 283, 282, 295, 285)),
}
NOSE = dict(root=168, bridge=6, tip=1, base=2, alar_r=64, alar_l=294, side_r=122, side_l=351)


def landmarks(path):
    import mediapipe as mp
    image = np.asarray(Image.open(path).convert("RGB"))
    with mp.solutions.face_mesh.FaceMesh(static_image_mode=True, refine_landmarks=True, max_num_faces=1) as mesh:
        found = mesh.process(image)
    if not found.multi_face_landmarks:
        raise ValueError(f"no face found in {path}")
    h, w = image.shape[:2]
    return np.array([(p.x * w, p.y * h) for p in found.multi_face_landmarks[0].landmark]), image


def measure(points):
    p = points
    ipd = np.linalg.norm(p[EYES["left"]["iris"]] - p[EYES["right"]["iris"]])
    eye_axis = (p[EYES["left"]["iris"]] - p[EYES["right"]["iris"]]) / ipd
    up = np.array([eye_axis[1], -eye_axis[0]])  # image "up", perpendicular to the eye line
    if up[1] > 0:
        up = -up
    out = {"ipd_px": round(float(ipd), 2), "roll_deg": round(float(np.degrees(np.arctan2(eye_axis[1], eye_axis[0]))), 2)}
    for side, e in EYES.items():
        width = np.linalg.norm(p[e["outer"]] - p[e["inner"]])
        upper = p[list(e["upper"])].mean(axis=0)
        lower = p[list(e["lower"])].mean(axis=0)
        iris = p[e["iris"]]
        radius = np.mean([np.linalg.norm(p[i] - iris) for i in e["ring"]])
        corners = p[e["inner"]] - p[e["outer"]] if side == "right" else p[e["outer"]] - p[e["inner"]]
        tilt = np.degrees(np.arctan2(-(corners @ up), corners @ eye_axis))  # + = outer corner higher
        brow = p[list(e["brow_low"])]
        brow_mid = brow[2]
        out[side] = {
            "eye_width_ipd": round(float(width / ipd), 4),
            "aperture_over_width": round(float(np.linalg.norm(upper - lower) / width), 4),
            # How far the upper lid sits above the iris centre, in iris radii:
            # 1.0 just touches the top of the iris, lower covers it.
            "upper_lid_over_iris_r": round(float(((upper - iris) @ up) / radius), 3),
            "lower_lid_under_iris_r": round(float(((iris - lower) @ up) / radius), 3),
            "iris_radius_ipd": round(float(radius / ipd), 4),
            "canthal_tilt_deg": round(float(tilt if side == "left" else -tilt), 2),
            "brow_above_lid_ipd": round(float(((brow_mid - upper) @ up) / ipd), 4),
            "brow_arch_ipd": round(float(((brow_mid - (brow[0] + brow[4]) / 2) @ up) / ipd), 4),
            "brow_length_ipd": round(float(np.linalg.norm(brow[0] - brow[4]) / ipd), 4),
        }
    n = NOSE
    out["nose"] = {
        "length_root_to_base_ipd": round(float(np.linalg.norm(p[n["root"]] - p[n["base"]]) / ipd), 4),
        "alar_width_ipd": round(float(np.linalg.norm(p[n["alar_r"]] - p[n["alar_l"]]) / ipd), 4),
        "bridge_side_width_ipd": round(float(np.linalg.norm(p[n["side_r"]] - p[n["side_l"]]) / ipd), 4),
        "inner_canthi_ipd": round(float(np.linalg.norm(p[EYES["right"]["inner"]] - p[EYES["left"]["inner"]]) / ipd), 4),
    }
    return out


def overlay(image, points, path):
    canvas = Image.fromarray(image).copy()
    draw = ImageDraw.Draw(canvas)
    ids = {i for e in EYES.values() for k, v in e.items() for i in (v if isinstance(v, tuple) else (v,))}
    ids |= set(NOSE.values())
    for i in ids:
        x, y = points[i]
        draw.ellipse((x - 2, y - 2, x + 2, y + 2), outline=(0, 255, 120))
    canvas.save(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("images", nargs="+", type=Path)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--overlay", type=Path)
    args = parser.parse_args()
    report = {}
    for path in args.images:
        points, image = landmarks(path)
        report[path.name] = measure(points)
        if args.overlay:
            args.overlay.mkdir(parents=True, exist_ok=True)
            overlay(image, points, args.overlay / (path.stem + "_landmarks.png"))
    text = json.dumps(report, indent=2)
    if args.json:
        args.json.write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
