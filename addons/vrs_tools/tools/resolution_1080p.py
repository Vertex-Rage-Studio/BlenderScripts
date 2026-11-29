LABEL = "1080p"
TOOLTIP = "Set the render resolution to 1920 x 1080 at 100%"
ORDER = 10
PANEL = "RENDER_PT_format"


def run(context):
    render = context.scene.render
    render.resolution_x = 1920
    render.resolution_y = 1080
    render.resolution_percentage = 100
