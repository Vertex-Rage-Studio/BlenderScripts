import json
from pathlib import Path

import bpy

LABEL = "Export Collection Layout"
CATEGORY = "Export"
TOOLTIP = "Write the world transforms of the active collection's meshes to layout/<collection>.json beside the blend file; overwrite existing file. Objects whose layout_skip custom property is on are left out"
ORDER = 20


def run(context):
    if not bpy.data.filepath:
        raise ValueError("Save the blend file before exporting")
    collection = context.view_layer.active_layer_collection.collection
    if collection == context.scene.collection:
        raise ValueError("Make a collection active in the Outliner first")
    placements = sorted(
        (obj for obj in collection.all_objects if obj.type == 'MESH' and not obj.get("layout_skip")),
        key=lambda obj: obj.name,
    )
    if not placements:
        return f"No meshes in {collection.name}"

    # Local placements find their asset through the mesh they share with it.
    # Linked objects and their overrides share that mesh too, so they stay out.
    sources = {}
    for obj in bpy.data.objects:
        if obj.type != 'MESH' or obj.bfu_export_type != 'export_recursive':
            continue
        if obj.library or obj.override_library:
            continue
        sources.setdefault(obj.data, []).append(obj)

    records = []
    missing = []
    for obj in placements:
        if obj.override_library:
            # A library override is a placement of the linked object it overrides.
            source = obj.override_library.reference
            if source.bfu_export_type != 'export_recursive':
                continue
            asset = source.name
        else:
            candidates = sources.get(obj.data, [])
            if len(candidates) != 1:
                missing.append(f"{obj.name} (mesh {obj.data.name}: {len(candidates)} exported objects)")
                continue
            asset = candidates[0].name
        location, rotation, scale = obj.matrix_world.decompose()
        records.append({
            "name": obj.name,
            "asset": asset,
            "location": [round(v, 6) for v in location],
            "rotation": [round(v, 6) for v in rotation],
            "scale": [round(v, 6) for v in scale],
        })
    if missing:
        print("Objects without exactly one exported object sharing their mesh:")
        for line in missing:
            print(f"  {line}")
        raise ValueError(f"{len(missing)} objects have no single source object, see console")

    path = Path(bpy.data.filepath).parent / "layout" / (bpy.path.clean_name(collection.name) + ".json")
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps({"collection": collection.name, "objects": records}, indent=2))
    return f"Exported {len(records)} objects to {path}"
