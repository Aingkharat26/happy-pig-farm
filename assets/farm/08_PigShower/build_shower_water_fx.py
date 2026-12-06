"""
Happy Pig Farm - PigShower stylized WATER FX (Blender 5.x)  v2

Run inside Blender with 08_PigShower_Animated.blend (needs SM_PigShower for reference):
    exec(open(r"<this file>", encoding="utf-8").read())

Builds a ballistic, cartoon water flow that leaves the sunflower face, arcs forward,
and lands in the pool. Everything is exported in the SAME world space as SM_PigShower
so Roblox can place each piece with one offset from SM_PigShower_Mesh.

Meshes (all exported to ./animated/):
    SM_PigShower_WaterCore        - 14 soft tapered streams (translucent, static)
    SM_PigShower_WaterDrops_F1..F4 - flipbook: teardrop beads sliding along the streams
                                     (cycle F1->F4 at ~14 fps = continuous flowing water)
    SM_PigShower_Splash_F1..F4    - flipbook: crown splash + flying droplets at each impact
    SM_PigShower_Ripple           - ring on the pool surface (Roblox tweens size/transparency)
"""
import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

BASE_DIR = r"C:\Users\mketc\OneDrive\Documents\HappinessPig\assets\farm\08_PigShower"
OUT_DIR = os.path.join(BASE_DIR, "animated")
os.makedirs(OUT_DIR, exist_ok=True)

HEAD_C = Vector((0.0, -0.35, 3.30))          # sunflower seed-disc centre
N = Vector((0.0, -0.616, -0.788)).normalized()  # face normal
TX = Vector((1, 0, 0))
TY = N.cross(TX).normalized()
WATER_Z = 0.14
G = 9.8
FRAMES = 4
STREAMS = 14
BEADS = 6
rnd = random.Random(7)

coll = bpy.context.scene.collection
for ob in [o for o in bpy.data.objects if o.name.startswith(("SM_PigShower_Water", "SM_PigShower_Splash", "SM_PigShower_Ripple"))]:
    bpy.data.objects.remove(ob, do_unlink=True)


def mat(name, rgba, emit=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = rgba
    b.inputs["Alpha"].default_value = rgba[3]
    b.inputs["Roughness"].default_value = 0.08
    try:
        b.inputs["Emission Color"].default_value = rgba
        b.inputs["Emission Strength"].default_value = emit
    except KeyError:
        pass
    m.surface_render_method = "BLENDED" if rgba[3] < 1 else "DITHERED"
    return m


M_CORE = mat("M_Water_Core", (0.62, 0.88, 1.0, 0.45), 0.15)
M_DROP = mat("M_Water_Drop", (0.78, 0.95, 1.0, 0.9), 0.25)
M_SPLASH = mat("M_Water_Splash", (0.92, 0.98, 1.0, 0.85), 0.3)


# ------------------------------------------------------------ stream paths
class Stream:
    def __init__(self, start, vel):
        self.p0, self.v0 = start, vel
        # solve z(t) = WATER_Z  -> p0.z + v0.z t - g/2 t^2
        a, b, c = -0.5 * G, vel.z, start.z - WATER_Z
        self.T = (-b - math.sqrt(b * b - 4 * a * c)) / (2 * a)

    def at(self, t):
        return self.p0 + self.v0 * t + Vector((0, 0, -0.5 * G * t * t))

    def vel(self, t):
        return self.v0 + Vector((0, 0, -G * t))


streams = []
# golden-angle spiral over the seed disc so holes look hand-placed, not ringed
for i in range(STREAMS):
    rr = 0.42 * math.sqrt((i + 0.5) / STREAMS)
    a = i * 2.39996
    off = TX * (rr * math.cos(a)) + TY * (rr * math.sin(a))
    start = HEAD_C + N * 0.10 + off
    out = off.normalized() if off.length > 1e-4 else Vector()
    speed = 1.55 + rnd.uniform(-0.15, 0.15)
    vel = N * speed + out * (0.55 + rr * 0.9)
    streams.append(Stream(start, vel))


def frame_along(d):
    d = d.normalized()
    up = Vector((0, 0, 1)) if abs(d.z) < 0.95 else Vector((1, 0, 0))
    x = d.cross(up).normalized()
    y = d.cross(x).normalized()
    return x, y, d


# ------------------------------------------------------------ core streams
def build_core():
    bm = bmesh.new()
    sides, segs = 6, 14
    for s in streams:
        rings = []
        for k in range(segs + 1):
            u = k / segs
            t = s.T * (u ** 0.85)
            p = s.at(t)
            x, y, _ = frame_along(s.vel(t))
            # thin at the nozzle, swell a touch, then break up into a thinner thread
            r = 0.022 + 0.012 * math.sin(math.pi * min(u * 1.6, 1.0)) - 0.016 * u
            ring = [bm.verts.new(p + (x * math.cos(2 * math.pi * j / sides) + y * math.sin(2 * math.pi * j / sides)) * r)
                    for j in range(sides)]
            rings.append(ring)
        for k in range(segs):
            for j in range(sides):
                bm.faces.new((rings[k][j], rings[k][(j + 1) % sides], rings[k + 1][(j + 1) % sides], rings[k + 1][j]))
        bm.faces.new(list(reversed(rings[0])))
    return finish(bm, "SM_PigShower_WaterCore", M_CORE)


# ------------------------------------------------------------ teardrop bead
def add_teardrop(bm, center, direction, radius, length):
    """Teardrop: round head leading (down-stream), pointed tail trailing."""
    x, y, d = frame_along(direction)
    seg, rings = 6, 4
    verts = []
    tip_tail = bm.verts.new(center - d * length * 0.75)
    tip_head = bm.verts.new(center + d * radius * 0.95)
    for r in range(1, rings + 1):
        v = r / (rings + 1)  # 0 tail -> 1 head
        along = -length * 0.75 + (length * 0.75 + radius * 0.95) * v
        prof = radius * (math.sin(math.pi * v) ** 0.55 if v < 0.75 else math.sin(math.pi * v) ** 0.9)
        prof = max(prof, radius * 0.08)
        ring = [bm.verts.new(center + d * along + (x * math.cos(2 * math.pi * j / seg) + y * math.sin(2 * math.pi * j / seg)) * prof)
                for j in range(seg)]
        verts.append(ring)
    for j in range(seg):
        bm.faces.new((tip_tail, verts[0][(j + 1) % seg], verts[0][j]))
        bm.faces.new((tip_head, verts[-1][j], verts[-1][(j + 1) % seg]))
    for r in range(rings - 1):
        for j in range(seg):
            bm.faces.new((verts[r][j], verts[r][(j + 1) % seg], verts[r + 1][(j + 1) % seg], verts[r + 1][j]))


def build_drops(f):
    bm = bmesh.new()
    for si, s in enumerate(streams):
        phase0 = (si * 0.37) % 1.0
        jr = random.Random(100 + si)
        jit = [jr.uniform(-0.18, 0.18) for _ in range(BEADS)]
        size = [jr.uniform(0.8, 1.2) for _ in range(BEADS)]
        for b in range(BEADS):
            # stream is continuous near the nozzle, breaks into beads lower down
            w = ((b + jit[b] + phase0 + f / FRAMES) / BEADS) % 1.0
            u = 0.18 + 0.82 * w
            t = s.T * u
            p = s.at(t)
            v = s.vel(t)
            spd = v.length
            radius = (0.022 + 0.022 * w) * size[b]
            length = 0.04 + 0.035 * spd  # stretch with speed
            add_teardrop(bm, p, v, radius, length)
    return finish(bm, f"SM_PigShower_WaterDrops_F{f + 1}", M_DROP)


# ------------------------------------------------------------ splash
def build_splash(f):
    bm = bmesh.new()
    k = (f + 0.5) / FRAMES  # 0..1 life of one splash cycle
    for si, s in enumerate(streams):
        hit = s.at(s.T)
        hit.z = WATER_Z
        local_k = (k + (si * 0.29) % 1.0) % 1.0
        # crown: short open cylinder flaring outward, grows then collapses
        crown_r = 0.05 + 0.13 * local_k
        crown_h = 0.10 * math.sin(math.pi * local_k)
        if crown_h > 0.01:
            seg = 10
            low = [bm.verts.new(hit + Vector((math.cos(2 * math.pi * j / seg) * crown_r * 0.75, math.sin(2 * math.pi * j / seg) * crown_r * 0.75, 0.0)))
                   for j in range(seg)]
            top = [bm.verts.new(hit + Vector((math.cos(2 * math.pi * (j + 0.5) / seg) * crown_r * 1.15, math.sin(2 * math.pi * (j + 0.5) / seg) * crown_r * 1.15, crown_h)))
                   for j in range(seg)]
            for j in range(seg):
                bm.faces.new((low[j], low[(j + 1) % seg], top[j]))
                bm.faces.new((low[(j + 1) % seg], top[(j + 1) % seg], top[j]))
        # 4 flying droplets
        for d in range(4):
            ang = si * 1.3 + d * (math.pi / 2) + 0.4
            vel = Vector((math.cos(ang) * 0.75, math.sin(ang) * 0.75, 1.5 + 0.25 * (d % 2)))
            tt = local_k * 0.32
            p = hit + vel * tt + Vector((0, 0, -0.5 * G * tt * tt))
            if p.z >= WATER_Z:
                add_teardrop(bm, p, vel + Vector((0, 0, -G * tt)), 0.022, 0.035)
    return finish(bm, f"SM_PigShower_Splash_F{f + 1}", M_SPLASH)


def build_ripple():
    bm = bmesh.new()
    R, r, n, sides = 1.0, 0.035, 40, 4
    rings = []
    for i in range(n):
        a = 2 * math.pi * i / n
        c = Vector((math.cos(a), math.sin(a), 0))
        rings.append([bm.verts.new(Vector((0, -0.85, WATER_Z)) + c * (R + math.cos(2 * math.pi * j / sides + math.pi / 4) * r)
                                   + Vector((0, 0, math.sin(2 * math.pi * j / sides + math.pi / 4) * r * 0.5))) for j in range(sides)])
    for i in range(n):
        for j in range(sides):
            bm.faces.new((rings[i][j], rings[i][(j + 1) % sides], rings[(i + 1) % n][(j + 1) % sides], rings[(i + 1) % n][j]))
    return finish(bm, "SM_PigShower_Ripple", M_SPLASH)


def finish(bm, name, material):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_mesh")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(material)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


built = [build_core()]
built += [build_drops(f) for f in range(FRAMES)]
built += [build_splash(f) for f in range(FRAMES)]
built.append(build_ripple())

# ------------------------------------------------------------ report + export
report = {}
for ob in built:
    ws = [ob.matrix_world @ v.co for v in ob.data.vertices]
    mn = Vector((min(w.x for w in ws), min(w.y for w in ws), min(w.z for w in ws)))
    mx = Vector((max(w.x for w in ws), max(w.y for w in ws), max(w.z for w in ws)))
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    report[ob.name] = {"tris": tris, "center": tuple(round(c, 4) for c in (mn + mx) / 2), "size": tuple(round(c, 4) for c in (mx - mn))}
    ob.hide_viewport = False
    ob.hide_set(False)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT_DIR, ob.name + ".glb"), export_format="GLB",
                              use_selection=True, export_apply=True, export_yup=True, export_animations=False)
for k, v in report.items():
    print(k, v)

# Blender preview animation: flipbook visibility keyed per frame (loops 1..8)
scn = bpy.context.scene
scn.frame_start, scn.frame_end = 1, 16
for group in ("WaterDrops", "Splash"):
    obs = [bpy.data.objects[f"SM_PigShower_{group}_F{i + 1}"] for i in range(FRAMES)]
    for fr in range(1, 17):
        for i, ob in enumerate(obs):
            hidden = ((fr - 1) % FRAMES) != i
            ob.hide_render = hidden
            ob.hide_viewport = hidden
            ob.keyframe_insert("hide_render", frame=fr)
            ob.keyframe_insert("hide_viewport", frame=fr)
scn.frame_set(1)


