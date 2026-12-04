bl_info = {
    "name": "VRS Tools",
    "author": "Vertex Rage Studio",
    "version": (0, 1, 0),
    "blender": (5, 2, 1), # probably works with 4 as well, but I'm too lazy to test it across many versions...
    "location": "3D View > Sidebar > VRS",
    "description": "Personal helpers developed during my other work. Too small for stand alone addons.",
    "category": "3D View",
}

import importlib
import importlib.util
import hashlib
import sys
import textwrap
import traceback
from pathlib import Path

import bpy
from bpy.props import StringProperty


TOOLS_DIRECTORY = Path(__file__).parent / "tools"
_tools = {}
_errors = {}
_category_panels = {}
_keymap_items = []
_extended_panels = []


def load_tool(name):
    importlib.import_module(f"{__package__}.tools")
    path = TOOLS_DIRECTORY / f"{name}.py"
    module_name = f"{__package__}.tools.{name}"
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    try:
        exec(compile(path.read_bytes(), str(path), "exec"), module.__dict__)
        if not callable(getattr(module, "run", None)):
            raise ValueError("Tool must define run(context)")
    except Exception:
        sys.modules.pop(module_name, None)
        raise
    return module


def refresh_tools():
    importlib.invalidate_caches()
    _tools.clear()
    _errors.clear()
    for path in sorted(TOOLS_DIRECTORY.glob("*.py")):
        name = path.stem
        if name.startswith("_") or not name.isidentifier():
            continue
        try:
            module = load_tool(name)
            if getattr(module, "HIDDEN", False):
                continue
            label = getattr(module, "LABEL", name.replace("_", " ").title())
            category = getattr(module, "CATEGORY", "General")
            tooltip = getattr(module, "TOOLTIP", f"Run {label}")
            order = getattr(module, "ORDER", 1000)
            if not all(isinstance(value, str) for value in (label, category, tooltip)):
                raise ValueError("LABEL, CATEGORY and TOOLTIP must be strings")
            if not isinstance(order, (int, float)):
                raise ValueError("ORDER must be a number")
            shortcut = getattr(module, "SHORTCUT", None)
            if shortcut is not None and not isinstance(shortcut, str):
                raise ValueError("SHORTCUT must be a string like 'ctrl shift A'")
            panel = getattr(module, "PANEL", None)
            if panel is not None and not isinstance(panel, str):
                raise ValueError("PANEL must be a string like 'RENDER_PT_format'")
            disabled_reason = getattr(module, "disabled_reason", None)
            if disabled_reason is not None and not callable(disabled_reason):
                raise ValueError("disabled_reason must be a function taking context")
            _tools[name] = {
                "label": label,
                "category": category.strip() or "General",
                "tooltip": tooltip,
                "order": order,
                "shortcut": shortcut,
                "panel": panel,
                "disabled_reason": disabled_reason,
            }
        except Exception as exc:
            _errors[name] = str(exc)
            traceback.print_exc()


# returns why the tool can't run right now or None when it can
def tool_disabled_reason(name, context):
    check = _tools[name]["disabled_reason"]
    if check is None:
        return None
    return check(context)


class VRS_OT_run_tool(bpy.types.Operator):
    bl_idname = "vrs_tools.run"
    bl_label = "Run Tool"
    bl_options = {'REGISTER', 'UNDO'}

    tool_id: StringProperty(options={'HIDDEN'})

    @classmethod
    def description(cls, context, properties):
        tool = _tools.get(properties.tool_id)
        if tool is None:
            return "Run a VRS helper"
        reason = tool_disabled_reason(properties.tool_id, context)
        if reason:
            return f"{tool['tooltip']}.\nDisabled: {reason}"
        return tool["tooltip"]

    def execute(self, context):
        if self.tool_id not in _tools:
            self.report({'ERROR'}, "Tool unavailable. Click Refresh Tools.")
            return {'CANCELLED'}
        try:
            tool = load_tool(self.tool_id)
            message = tool.run(context)
            if isinstance(message, str):
                self.report({'INFO'}, message)
        except Exception as exc:
            traceback.print_exc()
            self.report({'ERROR'}, f"{self.tool_id}: {exc}")
        # FINISHED even on error, so an undo step is pushed for partial changes
        return {'FINISHED'}


class VRS_OT_refresh_tools(bpy.types.Operator):
    bl_idname = "vrs_tools.refresh"
    bl_label = "Refresh Tools"
    bl_description = "Find added or removed scripts and reload labels, categories and tooltips"

    def execute(self, context):
        refresh_tools()
        sync_category_panels()
        sync_panel_buttons()
        sync_keymaps()
        for window in context.window_manager.windows:
            for area in window.screen.areas:
                area.tag_redraw()
        level = {'WARNING'} if _errors else {'INFO'}
        self.report(level, f"Loaded {len(_tools)} tools; {len(_errors)} errors")
        return {'FINISHED'}


class VRS_PT_tools(bpy.types.Panel):
    bl_label = "VRS Tools"
    bl_idname = "VRS_PT_tools"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "VRS"

    def draw_header_preset(self, context):
        self.layout.operator(
            "vrs_tools.refresh", text="", icon='FILE_REFRESH', emboss=False,
        )

    def draw(self, context):
        layout = self.layout
        if not _tools:
            layout.label(text="No tools found. Add a script and refresh.")
        if _errors:
            box = layout.box()
            box.label(text="Fix these scripts, then refresh:", icon='ERROR')
            width = max(20, int(context.region.width / 7))
            for name, error in _errors.items():
                for line in textwrap.wrap(f"{name}: {error}", width):
                    box.label(text=line)


def draw_tool_buttons(layout, context, shown):
    tools = sorted(
        ((name, tool) for name, tool in _tools.items() if shown(tool)),
        key=lambda item: (item[1]["order"], item[1]["label"].casefold(), item[0]),
    )
    for name, tool in tools:
        # each button gets its own row, so one can be greyed out without the others
        row = layout.row(align=True)
        row.enabled = tool_disabled_reason(name, context) is None
        row.operator("vrs_tools.run", text=tool["label"]).tool_id = name


def draw_category(self, context):
    category = self.bl_label
    draw_tool_buttons(
        self.layout.column(align=True),
        context,
        lambda tool: not tool["panel"] and tool["category"] == category,
    )


# Added to the Blender panels that tools name in PANEL, so self is that panel
def draw_panel_tools(self, context):
    panel = self.bl_idname
    draw_tool_buttons(
        self.layout.row(align=True),
        context,
        lambda tool: tool["panel"] == panel,
    )


def sync_category_panels():
    categories = sorted(
        {tool["category"] for tool in _tools.values() if not tool["panel"]},
        key=lambda category: (category.casefold(), category),
    )
    if list(_category_panels) == categories:
        return
    unregister_category_panels()
    for index, category in enumerate(categories):
        suffix = hashlib.sha256(category.encode("utf-8")).hexdigest()[:16]
        panel_id = f"VRS_PT_category_{suffix}"
        panel = type(panel_id, (bpy.types.Panel,), {
            "__module__": __name__,
            "bl_idname": panel_id,
            "bl_label": category,
            "bl_space_type": 'VIEW_3D',
            "bl_region_type": 'UI',
            "bl_category": "VRS",
            "bl_parent_id": "VRS_PT_tools",
            "bl_order": index,
            "bl_options": {'DEFAULT_CLOSED'} if category in {"Export", "Reports"} else set(),
            "draw": draw_category,
        })
        bpy.utils.register_class(panel)
        _category_panels[category] = panel


def unregister_category_panels():
    for panel in reversed(list(_category_panels.values())):
        bpy.utils.unregister_class(panel)
    _category_panels.clear()


def sync_panel_buttons():
    unregister_panel_buttons()
    for name, tool in _tools.items():
        if not tool["panel"]:
            continue
        panel = getattr(bpy.types, tool["panel"], None)
        if panel is None:
            _errors[name] = f"Unknown PANEL: {tool['panel']}"
            continue
        if panel not in _extended_panels:
            panel.prepend(draw_panel_tools)
            _extended_panels.append(panel)


def unregister_panel_buttons():
    for panel in _extended_panels:
        panel.remove(draw_panel_tools)
    _extended_panels.clear()


def sync_keymaps():
    unregister_keymaps()
    keyconfig = bpy.context.window_manager.keyconfigs.addon
    if not keyconfig:
        return
    for name, tool in _tools.items():
        if not tool["shortcut"]:
            continue
        *modifiers, key = tool["shortcut"].split()
        modifiers = {modifier.lower(): True for modifier in modifiers}
        keymap = keyconfig.keymaps.new(name="Window", space_type='EMPTY')
        try:
            item = keymap.keymap_items.new("vrs_tools.run", key.upper(), 'PRESS', **modifiers)
        except (TypeError, ValueError) as exc:
            _errors[name] = f"Bad SHORTCUT: {exc}"
            continue
        item.properties.tool_id = name
        _keymap_items.append((keymap, item))


def unregister_keymaps():
    for keymap, item in _keymap_items:
        keymap.keymap_items.remove(item)
    _keymap_items.clear()


classes = (VRS_OT_run_tool, VRS_OT_refresh_tools, VRS_PT_tools)


def register():
    refresh_tools()
    for cls in classes:
        bpy.utils.register_class(cls)
    sync_category_panels()
    sync_panel_buttons()
    sync_keymaps()


def unregister():
    unregister_keymaps()
    unregister_panel_buttons()
    unregister_category_panels()
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
    _tools.clear()
    _errors.clear()
