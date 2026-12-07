"""Studio lighting + cyclorama floor + EEVEE settings (17_Studio_Lighting)."""
import sys, math
sys.path.insert(0, r"D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2\scripts")
import bpy
from mathutils import Vector, Euler
import v2_lib as L

sc = bpy.context.scene
col = bpy.data.collections['17_Studio_Lighting']
L.clear_coll(col)


def area(name, loc, rot, size, power, color=(1, 1, 1), shape='RECTANGLE', size_y=None):
    ld = bpy.data.lights.get(name) or bpy.data.lights.new(name, 'AREA')
    ld.type = 'AREA'
    ld.shape = shape
    ld.size = size
    ld.size_y = size_y or size
    ld.energy = power
    ld.color = color
    ob = bpy.data.objects.new(name, ld)
    col.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = Euler([math.radians(a) for a in rot])
    return ob


def aim(ob, target=(0, 0, 0.45)):
    d = Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


k = area('Light_Key_Softbox', (2.6, -2.8, 3.0), (0, 0, 0), 2.2, 900, (1.0, 0.98, 0.95))
aim(k)
f = area('Light_Fill_Cool', (-3.2, -1.6, 1.6), (0, 0, 0), 2.5, 320, (0.86, 0.93, 1.0))
aim(f)
r = area('Light_Rim_Back', (0.6, 3.4, 2.4), (0, 0, 0), 1.6, 650, (0.85, 0.95, 1.0))
aim(r)
t = area('Light_Top_Strip', (0, 0, 3.6), (0, 0, 0), 3.0, 260, (1, 1, 1), 'RECTANGLE', 0.8)
# cyclorama floor
me = bpy.data.meshes.new('Studio_Cyclorama')
verts, faces = [], []
W, D, H, Rr = 12.0, 12.0, 6.0, 2.0
prof = []
for i in range(14):
    prof.append((-D / 2 + (D - Rr) * i / 13 * 0.999, 0.0))
for i in range(1, 13):
    a = (math.pi / 2) * i / 12
    prof.append((D / 2 - Rr + math.sin(a) * Rr, Rr - math.cos(a) * Rr))
for i in range(1, 6):
    prof.append((D / 2, Rr + (H - Rr) * i / 5))
for j, (y, z) in enumerate(prof):
    verts.append((-W / 2, y, z))
    verts.append((W / 2, y, z))
for j in range(len(prof) - 1):
    faces.append((2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2))
me.from_pydata(verts, [], faces)
me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
fl = bpy.data.objects.new('Studio_Cyclorama', me)
col.objects.link(fl)
fm = bpy.data.materials.get('M_Studio_Floor') or bpy.data.materials.new('M_Studio_Floor')
nt = fm.node_tree
b = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
b.inputs['Base Color'].default_value = L.hexcol('#D9DEE4')
b.inputs['Roughness'].default_value = 0.22
b.inputs['Coat Weight'].default_value = 0.25
me.materials.append(fm)
fl.rotation_euler = (0, 0, math.radians(180))
fl.location = (0, 0.6, 0)
# world
w = sc.world or bpy.data.worlds.new('World')
sc.world = w
wnt = w.node_tree
bg = [n for n in wnt.nodes if n.type == 'BACKGROUND'][0]
bg.inputs['Color'].default_value = L.hexcol('#C9D2DC')
bg.inputs['Strength'].default_value = 0.55
# render settings
sc.render.engine = 'BLENDER_EEVEE'
ee = sc.eevee
ee.taa_render_samples = 32
try:
    ee.use_raytracing = True
    ee.ray_tracing_method = 'SCREEN'
except Exception as e:
    print('rt', e)
ee.use_shadows = True
try:
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
except TypeError as e:
    print(e)
sc.view_settings.exposure = 0.0
sc.render.fps = 30
print('lighting ok', [o.name for o in col.objects])
