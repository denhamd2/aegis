"""Find small axial corrections on Cody's real skin without moving the joints."""
import math

import numpy as np
from mathutils import Quaternion

JOINTS = ("upperarm_r", "lowerarm_r", "upperarm_l", "lowerarm_l")
Y = (0, 1, 0)


def apply_rolls(rig, degrees):
    """Compensate each child so elbow, wrist and finger placement stay fixed."""
    names = ("upperarm_r", "lowerarm_r", "hand_r", "upperarm_l", "lowerarm_l", "hand_l")
    bones = {name: rig.pose.bones[name] for name in names}
    matrices = {name: bone.matrix.copy() for name, bone in bones.items()}
    for name, angle in zip(JOINTS, degrees, strict=True):
        matrix = matrices[name]
        update = (matrix.to_quaternion() @ Quaternion(Y, math.radians(angle))).to_matrix().to_4x4()
        update.translation = matrix.translation
        matrices[name] = update
    for name, bone in bones.items():
        parent_pose = matrices.get(bone.parent.name, bone.parent.matrix)
        bone.matrix_basis = bone.bone.convert_local_to_pose(
            matrices[name], bone.bone.matrix_local, invert=True,
            parent_matrix=parent_pose, parent_matrix_local=bone.parent.bone.matrix_local)


class CodyRollFitter:
    def __init__(self, rig, mesh, edges, rest_lengths):
        self.rig = rig
        self.mesh_to_rig = rig.matrix_world.inverted() @ mesh.matrix_world
        self.rig_to_mesh = np.array(self.mesh_to_rig.inverted().to_3x3())
        self.vertices, indices = np.unique(edges, return_inverse=True)
        self.edges = indices.reshape(-1, 2)
        self.lengths = rest_lengths
        self.influences = {}
        groups = {group.index: group.name for group in mesh.vertex_groups}
        by_vertex = [
            {groups[item.group]: item.weight for item in mesh.data.vertices[int(i)].groups}
            for i in self.vertices
        ]
        coordinates = np.array([tuple(mesh.data.vertices[int(i)].co) for i in self.vertices])
        for name in JOINTS:
            weights = np.array([v.get(name, 0.0) for v in by_vertex])
            bound = rig.data.bones[name].matrix_local.inverted() @ self.mesh_to_rig
            local = coordinates @ np.array(bound.to_3x3()).T + np.array(bound.translation)
            self.influences[name] = weights[:, None], local[:, 0:1], local[:, 2:3]

    def cost(self, points):
        a, b = self.edges.T
        ratio = np.linalg.norm(points[a] - points[b], axis=1) / self.lengths
        stretch = np.maximum(ratio - 1.22, 0.0)
        pinch = np.maximum(.60 - ratio, 0.0)
        return float(np.mean(stretch**2 + .5 * pinch**2))

    def fit(self, vertices, previous):
        points = vertices[self.vertices].astype(np.float64)
        angles = []
        for name, last_angle in zip(JOINTS, previous, strict=True):
            weights, x, z = self.influences[name]
            posed = self.rig_to_mesh @ np.array(self.rig.pose.bones[name].matrix.to_3x3())
            best_score = float("inf")
            best_angle = 0
            best_delta = 0
            for angle in (0, -7, 7, -14, 14, -21, 21):
                phi = math.radians(angle)
                sin, cosine = math.sin(phi), math.cos(phi)
                dx = (cosine - 1) * x + sin * z
                dz = -sin * x + (cosine - 1) * z
                delta = weights * (dx * posed[:, 0] + dz * posed[:, 2])
                cost = self.cost(points + delta) + .000006 * angle**2 + .000003 * (angle-last_angle)**2
                if cost < best_score:
                    best_score = cost
                    best_angle = angle
                    best_delta = delta
            points += best_delta
            angles.append(best_angle)
        return angles


def interpolate_rolls(samples, tick):
    frames = [sample[0] for sample in samples]
    return [float(np.interp(tick, frames, [sample[axis] for sample in samples]))
            for axis in range(1, len(JOINTS) + 1)]


def smooth_roll_samples(samples):
    """Dampen sign changes caused by small differences in the sampled skin."""
    smoothed = [samples[0]]
    for previous, current, following in zip(samples, samples[1:], samples[2:]):
        angles = [
            round((left + 2 * middle + right) / 4, 3)
            for left, middle, right in zip(previous[1:], current[1:], following[1:], strict=True)
        ]
        smoothed.append([current[0], *angles])
    return [*smoothed, samples[-1]]
