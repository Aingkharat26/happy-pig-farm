"""Frame the live 3D viewport on the Christmas Sleigh Event scene and save a screenshot of it."""
import os, sys, math
import bpy
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(globals().get("__file__") or sys.argv[0]))
ROOT = os.path.dirname(HERE)
name = sys.argv[1] if len(sys.argv) > 1 else "viewport_live.png"
win = bpy.context.window_manager.windows[0]
scn = bpy.data.scenes["ChristmasSleighEvent"]
win.scene = scn
scn.frame_set(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
sp = area.spaces.active
sp.shading.type = "MATERIAL"
sp.overlay.show_bones = True
r3 = sp.region_3d
r3.view_perspective = "PERSP"
r3.view_location = Vector((1.6, 2.4, 0.9))
r3.view_rotation = Euler((math.radians(68), 0, math.radians(-32))).to_quaternion()
r3.view_distance = 10.5
region = next(r for r in area.regions if r.type == "WINDOW")
bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)
path = os.path.join(ROOT, "renders", name)
with bpy.context.temp_override(window=win, area=area, region=region, screen=win.screen):
    bpy.ops.screen.screenshot_area(filepath=path)
print("SHOT", path, os.path.getsize(path))
