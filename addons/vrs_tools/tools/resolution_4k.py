LABEL = "4K"
TOOLTIP = "Set the render resolution to 3840 x 2160 at 100%"
ORDER = 30
PANEL = "RENDER_PT_format"


def run(context):
    render = context.scene.render
    render.resolution_x = 3840
    render.resolution_y = 2160
    render.resolution_percentage = 100
