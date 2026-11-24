import re

LABEL = "Toggle Collisions and LODs"
CATEGORY = "Setup"
TOOLTIP = "Hide or show collision meshes (UBX_, USP_, UCP_, UCX_) and LOD levels (_LOD1, _LOD2...) parented to other objects, in viewports and renders. Works on the whole scene"
ORDER = 40

COLLISION_PREFIXES = ("UBX_", "USP_", "UCP_", "UCX_")
LOD_NAME = re.compile(r"_LOD\d+$")


def run(context):
    found = []
    for obj in context.scene.objects:
        if obj.parent is None:
            continue
        if not obj.name.startswith(COLLISION_PREFIXES) and not LOD_NAME.search(obj.name):
            continue
        if obj.library:
            print(f"{obj.name} is linked, toggle it in {obj.library.filepath}")
            continue
        found.append(obj)
    if not found:
        return "No collisions or LOD levels to toggle"

    # anything still showing somewhere: hide all, otherwise show all
    hide = False
    for obj in found:
        if not obj.hide_viewport or not obj.hide_render:
            hide = True
    for obj in found:
        obj.hide_viewport = hide
        obj.hide_render = hide
    state = "Hid" if hide else "Showing"
    return f"{state} {len(found)} collisions and LOD levels"
