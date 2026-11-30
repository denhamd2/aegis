"""Transfer sampled source poses into the real-character review rigs."""
import bpy


def primary_bones(mesh):
    names = [group.name for group in mesh.vertex_groups]
    return [names[max(vertex.groups, key=lambda group: group.weight).group] if vertex.groups else ""
            for vertex in mesh.data.vertices]


def apply_pose(rig_sources):
    for rig, (source, bones) in rig_sources.items():
        target = {bone.name: source.pose.bones[bone.name].matrix.copy() for bone in bones}
        for bone in bones:
            inherited = {}
            if bone.parent:
                inherited["parent_matrix"] = target.get(bone.parent.name, bone.parent.matrix)
                inherited["parent_matrix_local"] = bone.parent.bone.matrix_local
            bone.matrix_basis = bone.bone.convert_local_to_pose(
                target[bone.name], bone.bone.matrix_local, invert=True, **inherited)
    bpy.context.view_layer.update()
