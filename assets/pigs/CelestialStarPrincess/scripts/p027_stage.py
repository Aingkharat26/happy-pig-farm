"""P027 stage - exec'd from p027_build.py: dark-navy starry world, lights, ground, render defaults."""
import math
import bpy
import bmesh
from mathutils import Vector

# --- world: dark navy with sparse background stars
w = bpy.data.worlds.new("W_P027_Navy")
scn.world = w
nt = w.node_tree
for n in list(nt.nodes):
    nt.nodes.remove(n)
out = nt.nodes.new("ShaderNodeOutputWorld")
bg = nt.nodes.new("ShaderNodeBackground")
lp = nt.nodes.new("ShaderNodeLightPath")
tc = nt.nodes.new("ShaderNodeTexCoord")
vo = nt.nodes.new("ShaderNodeTexVoronoi")
vo.inputs["Scale"].default_value = 140.0
nt.links.new(tc.outputs["Generated"], vo.inputs["Vector"])
mr = nt.nodes.new("ShaderNodeMapRange")
mr.inputs["From Min"].default_value = 0.0
mr.inputs["From Max"].default_value = 0.05
mr.inputs["To Min"].default_value = 1.0
mr.inputs["To Max"].default_value = 0.0
nt.links.new(vo.outputs["Distance"], mr.inputs[0])
gt = nt.nodes.new("ShaderNodeMath")
gt.operation = "GREATER_THAN"
gt.inputs[1].default_value = 0.93
nt.links.new(vo.outputs["Color"], gt.inputs[0])
mul = nt.nodes.new("ShaderNodeMath")
mul.operation = "MULTIPLY"
nt.links.new(mr.outputs[0], mul.inputs[0])
nt.links.new(gt.outputs[0], mul.inputs[1])
grad = nt.nodes.new("ShaderNodeSeparateXYZ")
nt.links.new(tc.outputs["Generated"], grad.inputs[0])
cr = nt.nodes.new("ShaderNodeValToRGB")
cr.color_ramp.elements[0].position = 0.35
cr.color_ramp.elements[0].color = (0.004, 0.006, 0.022, 1)
cr.color_ramp.elements[1].position = 0.75
cr.color_ramp.elements[1].color = (0.016, 0.020, 0.075, 1)
nt.links.new(grad.outputs["Z"], cr.inputs[0])
mix = nt.nodes.new("ShaderNodeMix")
mix.data_type = "RGBA"
mix.blend_type = "ADD"
nt.links.new(mul.outputs[0], mix.inputs["Factor"])
nt.links.new(cr.outputs[0], mix.inputs[6])
mix.inputs[7].default_value = (0.9, 0.85, 1.0, 1)
# camera sees navy+stars; lighting gets a soft lavender-navy fill
lmix = nt.nodes.new("ShaderNodeMix")
lmix.data_type = "RGBA"
nt.links.new(lp.outputs["Is Camera Ray"], lmix.inputs["Factor"])
lmix.inputs[6].default_value = (0.022, 0.022, 0.06, 1)
nt.links.new(mix.outputs[2], lmix.inputs[7])
nt.links.new(lmix.outputs[2], bg.inputs["Color"])
bg.inputs["Strength"].default_value = 1.0
nt.links.new(bg.outputs[0], out.inputs[0])


# --- lights
def area(name, loc, target, power, color, size):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy, ld.color, ld.size = power, color, size
    ob = L.link(bpy.data.objects.new(name, ld), C_STAGE)
    ob.location = loc
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return ob


TGT = (0, -0.1, 0.65)
area("P027_Key", (-2.2, -2.6, 2.8), TGT, 230, (1.0, 0.93, 0.86), 2.0)
area("P027_Fill", (2.6, -1.8, 1.4), TGT, 80, (0.80, 0.75, 1.0), 2.5)
area("P027_RimBlue", (1.8, 2.6, 2.0), TGT, 520, (0.45, 0.62, 1.0), 1.2)
area("P027_RimGold", (-2.0, 2.4, 1.6), TGT, 380, (1.0, 0.78, 0.45), 1.2)
area("P027_Top", (0, 0, 3.6), TGT, 60, (0.95, 0.90, 1.0), 2.0)

# --- ground: dark glossy navy disc
bm = bmesh.new()
bmesh.ops.create_circle(bm, cap_ends=True, segments=96, radius=9.0)
gm = L.principled("M_P027_Ground", (0.006, 0.008, 0.030), rough=0.32, viewport=(0.02, 0.03, 0.08))
ground = L.obj_from_bm("P027_Ground", bm, gm, C_STAGE, smooth=False)

# --- render defaults
scn.render.resolution_x, scn.render.resolution_y = 1920, 1080
scn.render.film_transparent = False
try:
    scn.view_settings.view_transform = "AgX"
    scn.view_settings.look = "AgX - Punchy"
except TypeError:
    pass
