LABEL = "1080p Vertical"
TOOLTIP = "Set the render resolution to 1080 x 1920 at 100%"
ORDER = 20
PANEL = "RENDER_PT_format"


def run(context):
    render = context.scene.render
    render.resolution_x = 1080
    render.resolution_y = 1920
    render.resolution_percentage = 100
