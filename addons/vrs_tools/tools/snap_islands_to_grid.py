import bmesh
from bpy_extras.bmesh_utils import bmesh_linked_uv_islands
from mathutils import Vector

from ._uv_pixel_grid import box_in_pixels, disabled_reason, edit_bmeshes, is_off_grid, texture_size

LABEL = "Snap Selected Islands to Grid"
CATEGORY = "UV"
TOOLTIP = "Move each UV island with a selected face so the lower left corner of its bounding box lands on the nearest pixel (in edit mode). Islands move as a whole. The texture size comes from Zen UV's Texture Size"
ORDER = 20


def run(context):
    width, height = texture_size(context)
    snapped = 0
    still_off = 0
    for mesh, bm, uv_layer in edit_bmeshes(context):
        for island in bmesh_linked_uv_islands(bm, uv_layer):
            if not any(face.select for face in island):
                continue
            left, bottom, right, top = box_in_pixels(island, uv_layer, width, height)
            if is_off_grid((left, bottom)):
                shift_x = round(left) - left
                shift_y = round(bottom) - bottom
                shift = Vector((shift_x / width, shift_y / height))
                for face in island:
                    for loop in face.loops:
                        loop[uv_layer].uv += shift
                right += shift_x
                top += shift_y
                snapped += 1
            # the right and top sides are on the grid only when the box is whole pixels wide and tall
            if is_off_grid((right, top)):
                still_off += 1
        bmesh.update_edit_mesh(mesh, loop_triangles=False, destructive=False)
    message = f"Snapped {snapped} islands to the {width} x {height} pixel grid"
    if still_off:
        message += f"; {still_off} selected islands aren't whole pixels in size; their right or top side stays off the grid"
    return message
