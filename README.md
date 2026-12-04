![alt text](https://github.com/Vertex-Rage-Studio/BlenderScripts/blob/main/images/VRS%20Blender%20Scripts.jpg)

# VRS Blender Scripts

Blender helpers for game asset work, collected in a small personal add-on.

## VRS Tools add-on

[`addons/vrs_tools`](addons/vrs_tools) adds a panel to the 3D View sidebar.
Developed and tested on Blender 5.2.1. Should work on 4+, but I didn't test that.

### Setup

1. In Blender, open **Edit > Preferences > File Paths > Script Directories**.
2. Add this repository root, e.g. `D:\src\BlenderScripts` (not its `addons` folder).
3. Save preferences and restart Blender.
4. Under **Preferences > Add-ons**, enable **VRS Tools**.
5. In the 3D View, press **N** and open the **VRS** tab.

To install it as an extension instead, build a zip with
`blender --command extension build --source-dir addons/vrs_tools` and install it
from **Preferences > Get Extensions > Install from Disk**. Use one setup or the
other, not both, or the two copies clash.



### Tools

![alt text](https://github.com/Vertex-Rage-Studio/BlenderScripts/blob/main/images/PanleLook.jpg)

| Category | Button | What it does |
| --- | --- | --- |
| Naming | Remove Extra Spaces | Trims selected object and data names and collapses repeated whitespace. |
| Naming | Remove Spaces | Removes spaces from selected object names and their data names. |
| Naming | Remove Collection Spaces | Removes spaces from the collection names in the current scene. |
| Naming | Match Mesh Names | Matches mesh names to selected object names. Skips meshes shared by multiple objects. |
| Mesh | Gamify Objects | Applies rotation and scale, rounds local positions, and adds Triangulate pinned last (Keep Normals on for custom or weighted normals). Shared meshes are applied once; unselected copies stay in place. |
| Mesh | Align Origin to Face | In Edit Mode, moves the origin and 3D cursor to the active face, aligning Z to its normal and X to its longest edge. Offsets mesh coordinates to keep the mesh in place. |
| Modifiers | Apply Single Modifier | Applies the modifier on selected objects that have exactly one. |
| Modifiers | Remove All Modifiers | Removes all modifiers from selected objects. |
| Reports | Count Mesh Hierarchy | Prints collection totals for visible meshes in the current view layer. Counts shared collection links once per total. |
| Reports | Print Long Paths | Prints collection/object paths longer than 85 characters, skipping hidden collections. |
| Reports | Print Collection Tree | Prints the full scene collection tree with direct and recursive object counts and collection visibility flags. |
| Export | Export Selected OBJ | Exports selected meshes to separate OBJ files in `obj/` beside the saved blend file. |
| Export | Export Collection Layout | Writes the meshes of the active collection (name, source asset, world transform) to `layout/<collection>.json` beside the saved blend file. |
| Export | Save Share Copy | Saves `<name>_share.blend` beside the saved blend file with all linked data made local and external files packed, so it opens on another PC. The open file is not changed. |
| Setup | Collapse Outliners | Collapses every Outliner in all workspaces. Needs Object Mode. Switches through the workspaces for a moment, then goes back to the current one. |
| Setup | Toggle Asset Browser | Opens an Asset Browser on the left quarter of the 3D View, or closes it if it's already there. Also closes it when used from inside the Asset Browser. Reopens with the last width, library, catalog, search and display settings (saved per workspace in the blend file). Shortcut: Ctrl+Shift+A. |
| Setup | Toggle Collisions and LODs | Hides or shows collision meshes (`UBX_`, `USP_`, `UCP_`, `UCX_`) and LOD levels (`_LOD1`, `_LOD2`...) that are parented to another object, in the whole scene. Turns them off in viewports and in renders. If any of them is still on, it hides all; otherwise it shows all. |
| UV | Select Off-Grid Islands | Selects the faces of every UV island whose bounding box isn't on whole texture pixels (in edito mode). Replaces the current selection and switches to face select mode and skips hidden islands. Needs Zen UV. |
| UV | Snap Selected Islands to Grid | Moves each UV island that has a selected face so the lower left corner of its bounding box lands on the nearest pixel (edit mode). The island moves as a whole and keeps its shape. Needs Zen UV. |

The Naming tools print a warning when a new name already exists and Blender adds `.001`.
Linked library data is skipped; the console says which file to rename it in.

A tool can set `SHORTCUT = "ctrl shift A"` to get a key in the Window keymap. Change or turn it off in
**Preferences > Keymap > Window** (it's listed as Run Tool).

Report output goes to Blender's console. On Windows, open it with **Window > Toggle System Console**.
The path length limit is `MAX_LENGTH` in `print_long_paths.py`.

Set `SHOW_OBJECTS = True` in `print_collection_tree.py` to include object names.
Tree totals count collection memberships, so objects linked to multiple collections
can be counted more than once. Visibility flags show the collection's viewport and
render settings, not view-layer exclusions or temporary hiding.

OBJ export temporarily sets each mesh's local location to zero, then restores its
position and the selection. Parent transforms still apply. Filenames use cleaned
object names, and existing exports are overwritten.

Layout export is for rebuilding a Blender scene in an engine from already exported assets.
The asset of each mesh is the one object that shares its mesh data and has the BfU
export type *Export recursive* (what UE Helper's *Mark selected for export* sets).
If any mesh has none or several, nothing is written and the console lists them.
Values are in Blender world space: meters, Z up, rotation as a WXYZ quaternion.
The engine side does the conversion. Existing files are overwritten.

Save Share Copy works on the saved file in a background Blender, so save your changes first.
It makes linked data local, purges unused data and packs external files. A missing
external file stops it before anything is written. Anything still linked or not packed
(movies, caches) is listed in the console. An existing share copy is overwritten.

## For devs: adding new scripts

Create a Python file directly in `addons/vrs_tools/tools/`, for example `my_helper.py`:

```python
LABEL = "Count Selected"
CATEGORY = "Objects"
TOOLTIP = "Show the number of selected objects"
ORDER = 10


def run(context):
    return f"Selected {len(context.selected_objects)} objects"
```

Only `run(context)` is required. The other fields are optional: the label defaults
to the filename as a title, category to `General`, tooltip to `Run <label>`, and
order to `1000`. Categories sort alphabetically, buttons sort by order, then label.
Set `HIDDEN = True` to keep a script out of the panel (as in `hello_world.py`).
Return a string to show a message in Blender, or return nothing.

Set `PANEL = "RENDER_PT_format"` to move the buton out of the sidebar to another one (e.g. `resolution_1080p.py`).

Add `disabled_reason(context)` to grey the button out when the tool cant run. Return the reason as a string (for the tooltip) or `None` when it can run. Called on every redraw of the panel. Changes need refresh.

Click the **Refresh Tools** icon in the panel header after adding or removing files, or changing their button
details. Changes inside a script take effect on the next click without refreshing.
Restart Blender after editing the add-on itself or shared modules imported by a script.

Use normal Python filenames, such as `rename_objects.py`. Files starting with `_`
and subfolders are skipped. Shared functions can go in `_common.py` and be imported
with `from ._common import helper` (not used currently, trying to keep the scripts 
small and self-contained :P).

Keep scene changes inside `run(context)`: files are also executed during discovery.
The context comes from the 3D View (or from the editor of the `PANEL`), so check the
current mode and selection where needed. Failed scripts show an error; full tracebacks go to Blender's console.
Errors don't roll back partial changes, but one Ctrl+Z undoes them. Undo doesn't cover file writes.
