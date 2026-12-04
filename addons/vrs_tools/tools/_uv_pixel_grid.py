import bmesh

# a side of an island's UV box this close to a pixel line counts as on it
TOLERANCE_PX = 0.02


# the tools import this as their own disabled_reason so their buttons are greyd out without Zen UV
def disabled_reason(context):
    if hasattr(context.scene, "zen_uv"):
        return None
    return "Needs the Zen UV add-on for the texture size"


def texture_size(context):
    td_props = context.scene.zen_uv.td_props
    width = td_props.TD_TextureSizeX
    # Zen UV uses its Y field only with the Custom size
    if td_props.td_im_size_presets == 'Custom':
        return width, td_props.TD_TextureSizeY
    return width, width


def edit_bmeshes(context):
    if context.mode != 'EDIT_MESH':
        raise RuntimeError("Select a mesh and enter Edit Mode")
    found = []
    for obj in context.objects_in_mode_unique_data:
        bm = bmesh.from_edit_mesh(obj.data)
        uv_layer = bm.loops.layers.uv.active
        if uv_layer is None:
            raise RuntimeError(f"{obj.name} has no UV map")
        found.append((obj.data, bm, uv_layer))
    return found


def box_in_pixels(island, uv_layer, width, height):
    us = []
    vs = []
    for face in island:
        for loop in face.loops:
            uv = loop[uv_layer].uv
            us.append(uv.x * width)
            vs.append(uv.y * height)
    return min(us), min(vs), max(us), max(vs)


# sides - any number of box sides (pixels)
def is_off_grid(sides):
    return any(abs(side - round(side)) > TOLERANCE_PX for side in sides)
