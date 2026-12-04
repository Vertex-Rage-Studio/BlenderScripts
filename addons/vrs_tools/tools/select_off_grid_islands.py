import bmesh
import bpy
from bpy_extras.bmesh_utils import bmesh_linked_uv_islands

from ._uv_pixel_grid import box_in_pixels, disabled_reason, edit_bmeshes, is_off_grid, texture_size

LABEL = "Select Off-Grid Islands"
CATEGORY = "UV"
TOOLTIP = "Select only the faces of UV islands whose bounding box isn't on whole pixels (in edit mode). The texture size comes from Zen UV's Texture Size"
ORDER = 10


def run(context):
    width, height = texture_size(context)
    meshes = edit_bmeshes(context)
    # in vertex or edge mode a face of another island gets selected to when all its vertices are
    bpy.ops.mesh.select_mode(type='FACE')
    found = 0
    for mesh, bm, uv_layer in meshes:
        for face in bm.faces:
            face.select_set(False)
        for island in bmesh_linked_uv_islands(bm, uv_layer):
            if all(face.hide for face in island):
                continue
            if is_off_grid(box_in_pixels(island, uv_layer, width, height)):
                found += 1
                for face in island:
                    face.select_set(True)
        bm.select_flush_mode()
        # with UV sync selection on the UV editor would be showing old selection
        bm.uv_select_sync_valid = False
        bmesh.update_edit_mesh(mesh, loop_triangles=False, destructive=False)
    return f"Selected {found} islands off the {width} x {height} pixel grid"
