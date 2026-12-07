"""Geometry / material helpers for the Christmas Farmhouse build.
Units: metres. 1 Roblox stud = 0.28 m. Blender front = -Y, right = +X, up = +Z.
Adapted from ChristmasPorkFactory/scripts/fx_lib.py (same builder, same palette family).
"""
import bpy, bmesh, math
from mathutils import Vector, Matrix, Euler

STUD = 0.28
FPS = 60
RES = 0.62          # global curve resolution factor (game-ready density)


def _r(n, lo):
    return max(lo, int(round(n * RES)))

# ---------------------------------------------------------------- materials
MATS = {}


def mat(name, color, rough=0.55, metal=0.0, emit=None, emit_strength=0.0, alpha=1.0):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if emit is not None:
        bsdf.inputs["Emission Color"].default_value = (*emit, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_strength
        m["fh_glow"] = True
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
        bsdf.inputs["Specular IOR Level"].default_value = 0.4
        try:
            m.surface_render_method = "BLENDED"
        except Exception:
            pass
        m["fh_glass"] = True
    m.diffuse_color = (*color, alpha)
    MATS[name] = m
    return m


def base_color(m):
    bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    return tuple(bsdf.inputs["Base Color"].default_value) if bsdf else tuple(m.diffuse_color)


# ---------------------------------------------------------------- matrices
def T(v):
    return Matrix.Translation(Vector(v))


def Rx(d):
    return Matrix.Rotation(math.radians(d), 4, "X")


def Ry(d):
    return Matrix.Rotation(math.radians(d), 4, "Y")


def Rz(d):
    return Matrix.Rotation(math.radians(d), 4, "Z")


def _M(loc=(0, 0, 0), rot=(0, 0, 0)):
    return T(loc) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4()


def _S(s):
    return Matrix.Diagonal((s[0], s[1], s[2], 1.0))


def arc(center, R, a0, a1, n, plane="XZ"):
    pts = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        c, s = math.cos(a) * R, math.sin(a) * R
        if plane == "XZ":
            pts.append((center[0] + c, center[1], center[2] + s))
        elif plane == "YZ":
            pts.append((center[0], center[1] + c, center[2] + s))
        else:
            pts.append((center[0] + c, center[1] + s, center[2]))
    return pts


# ---------------------------------------------------------------- builder
class B:
    """Accumulates primitives (world coordinates) into one mesh."""

    def __init__(self):
        self.bm = bmesh.new()
        self.mats = []

    def _mi(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def _tag(self, verts, m, smooth):
        idx = self._mi(m)
        faces = {f for v in verts for f in v.link_faces}
        for f in faces:
            f.material_index = idx
            f.smooth = smooth
        return faces

    def box(self, m, size, loc=(0, 0, 0), rot=(0, 0, 0), M=None):
        M = (M if M is not None else _M(loc, rot)) @ _S(size)
        r = bmesh.ops.create_cube(self.bm, size=1.0, matrix=M)
        self._tag(r["verts"], m, False)
        return self

    def box2(self, m, x0, x1, y0, y1, z0, z1):
        return self.box(m, (x1 - x0, y1 - y0, z1 - z0), loc=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))

    def cyl(self, m, r, h, loc=(0, 0, 0), rot=(0, 0, 0), segs=16, r2=None, M=None, smooth=True):
        """Cylinder/cone centred on loc, axis local Z."""
        M = M if M is not None else _M(loc, rot)
        segs = segs if segs <= 6 else _r(segs, 8)
        res = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=segs,
                                    radius1=r, radius2=(r if r2 is None else r2), depth=h, matrix=M)
        faces = self._tag(res["verts"], m, smooth)
        for f in faces:
            if len(f.verts) > 4:
                f.smooth = False
        return self

    def sph(self, m, r, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), u=14, v=8, M=None):
        M = (M if M is not None else _M(loc, rot)) @ _S(scale)
        tiny = r * max(scale) < 0.05
        uu, vv = (5, 3) if (tiny or u <= 5) else (_r(u, 6), _r(v, 4))
        res = bmesh.ops.create_uvsphere(self.bm, u_segments=uu, v_segments=vv, radius=r, matrix=M)
        self._tag(res["verts"], m, True)
        return self

    def tor(self, m, R, r, loc=(0, 0, 0), rot=(0, 0, 0), seg=24, sseg=8, arc_deg=360.0, M=None):
        M = M if M is not None else _M(loc, rot)
        seg, sseg = _r(seg, 8), (_r(sseg, 4) if r >= 0.03 else 4)
        n = seg if arc_deg >= 360 else seg + 1
        rings = []
        for i in range(n):
            a = math.radians(arc_deg) * i / seg
            c = Vector((math.cos(a) * R, math.sin(a) * R, 0))
            out = Vector((math.cos(a), math.sin(a), 0))
            ring = []
            for j in range(sseg):
                b = 2 * math.pi * j / sseg
                p = c + out * (math.cos(b) * r) + Vector((0, 0, math.sin(b) * r))
                ring.append(self.bm.verts.new(M @ p))
            rings.append(ring)
        allv = [v for rr in rings for v in rr]
        pairs = range(n) if arc_deg >= 360 else range(n - 1)
        for i in pairs:
            a, b2 = rings[i], rings[(i + 1) % n]
            for j in range(sseg):
                self.bm.faces.new((a[j], a[(j + 1) % sseg], b2[(j + 1) % sseg], b2[j]))
        if arc_deg < 360:
            self.bm.faces.new(list(reversed(rings[0])))
            self.bm.faces.new(rings[-1])
        self._tag(allv, m, True)
        return self

    def prism(self, m, pts, thick, M):
        """pts: 2D (x, z) outline in local XZ, extruded along local Y by thick (centred)."""
        f = [self.bm.verts.new(M @ Vector((x, -thick / 2, z))) for x, z in pts]
        b = [self.bm.verts.new(M @ Vector((x, thick / 2, z))) for x, z in pts]
        n = len(pts)
        self.bm.faces.new(list(reversed(f)))
        self.bm.faces.new(b)
        for i in range(n):
            self.bm.faces.new((f[i], f[(i + 1) % n], b[(i + 1) % n], b[i]))
        self._tag(f + b, m, False)
        return self

    def tube(self, m, pts, r, segs=8, caps=True):
        segs = min(segs, 6) if r >= 0.03 else 4
        pts = [Vector(p) for p in pts]
        n = len(pts)
        tans = []
        for i in range(n):
            a = pts[max(i - 1, 0)]
            b = pts[min(i + 1, n - 1)]
            tans.append((b - a).normalized())
        up = Vector((0, 0, 1)) if abs(tans[0].z) < 0.9 else Vector((1, 0, 0))
        u = tans[0].cross(up).normalized()
        rings = []
        prev_t = tans[0]
        for i in range(n):
            t = tans[i]
            q = prev_t.rotation_difference(t)
            u = (q @ u).normalized()
            v = t.cross(u).normalized()
            prev_t = t
            ring = [self.bm.verts.new(pts[i] + (u * math.cos(2 * math.pi * j / segs) + v * math.sin(2 * math.pi * j / segs)) * r)
                    for j in range(segs)]
            rings.append(ring)
        for i in range(n - 1):
            a, b = rings[i], rings[i + 1]
            for j in range(segs):
                self.bm.faces.new((a[j], a[(j + 1) % segs], b[(j + 1) % segs], b[j]))
        if caps:
            self.bm.faces.new(list(reversed(rings[0])))
            self.bm.faces.new(rings[-1])
        self._tag([v for rr in rings for v in rr], m, True)
        return self

    def meshes(self, name, pivot=(0, 0, 0), bevel=0.0, segs=2):
        """Finish: returns [main_mesh] or [main_mesh, glow_mesh] (emissive faces split off so the
        runtime can switch them to Neon / animate them separately). Geometry is local to pivot."""
        piv = Vector(pivot)
        bmesh.ops.translate(self.bm, verts=self.bm.verts, vec=-piv)
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        if bevel > 0:
            # chamfer only long, sharp structural edges (small details stay crisp and cheap)
            edges = [e for e in self.bm.edges if e.is_manifold and e.calc_length() > 0.5
                     and e.calc_face_angle(0.0) > math.radians(40)]
            if edges:
                bmesh.ops.bevel(self.bm, geom=edges, offset=bevel, offset_type="OFFSET", segments=1,
                                profile=0.5, affect="EDGES", clamp_overlap=True)
        glow_idx = {i for i, m in enumerate(self.mats) if m.get("fh_glow")}
        used = {f.material_index for f in self.bm.faces}
        groups = [("", None)]
        if glow_idx & used and used - glow_idx:
            groups = [("", False), ("_Glow", True)]
        out = []
        for suffix, want_glow in groups:
            bm = self.bm.copy() if len(groups) > 1 else self.bm
            if want_glow is not None:
                kill = [f for f in bm.faces if (f.material_index in glow_idx) != want_glow]
                bmesh.ops.delete(bm, geom=kill, context="FACES")
                loose = [v for v in bm.verts if not v.link_faces]
                if loose:
                    bmesh.ops.delete(bm, geom=loose, context="VERTS")
            uidx = sorted({f.material_index for f in bm.faces})
            remap = {o: n for n, o in enumerate(uidx)}
            for f in bm.faces:
                f.material_index = remap[f.material_index]
            me = bpy.data.meshes.new(name + suffix)
            bm.to_mesh(me)
            if bm is not self.bm:
                bm.free()
            for o in uidx:
                me.materials.append(self.mats[o])
            is_glow = bool(want_glow) or (want_glow is None and used and used <= glow_idx)
            me["fh_bevel"] = 0.0 if is_glow else bevel
            me["fh_bevel_segs"] = segs
            out.append(me)
        self.bm.free()
        return out


def make_object(name, me, M, coll):
    ob = bpy.data.objects.new(name, me)
    ob.matrix_world = M
    coll.objects.link(ob)
    bw = 0.0  # bevels are baked into the mesh in B.meshes()
    if bw and bw > 0:
        md = ob.modifiers.new("Bevel", "BEVEL")
        md.width = bw
        md.segments = int(me.get("fh_bevel_segs", 2))
        md.limit_method = "ANGLE"
        md.angle_limit = math.radians(35)
        md.use_clamp_overlap = True
        md.harden_normals = False
    return ob
