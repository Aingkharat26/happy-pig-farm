"""Step 4: Native Blender 5.3 Transformation Visual Effects (`08_VFX`):
- Geometry Nodes icy-blue electrical arcs (`GN_ElecArcs`)
- Geometry Nodes mechanical lock sparks (`GN_LockSparks`)
- Geometry Nodes subtle piston steam puffs (`GN_MechSteam`)
- Rotating segmented holographic energy rings (`VFX_HoloRing_01..03`)
- Expanding circular ground shockwave (`VFX_Shockwave_Ring`)
- Sweeping blue energy running trails (`VFX_RunTrail_L/R/Tail`)
- Synchronized Emissive Material Drivers on `M_Energy_Eyes` and `M_Energy_Core`.
"""
import math
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

from step01_scene_materials import link_exclusively
from step02_armature_rig import add_driver


def _clear_old_vfx():
    col = bpy.data.collections.get("08_VFX")
    if col:
        for o in list(col.objects):
            bpy.data.objects.remove(o, do_unlink=True)
    for ng_name in ("GN_ElecArcs", "GN_LockSparks", "GN_MechSteam"):
        ng = bpy.data.node_groups.get(ng_name)
        if ng:
            bpy.data.node_groups.remove(ng)


def _add_dual_var_driver(id_block, data_path: str, index: int, expr: str, arm_obj):
    """Driver with both `t` (TransformAmount) and `p` (EnergyPulse) and `r` (RunTrailAlpha)."""
    fcurve = id_block.driver_add(data_path, index) if index >= 0 else id_block.driver_add(data_path)
    drv = fcurve.driver
    drv.type = "SCRIPTED"
    for v in list(drv.variables):
        drv.variables.remove(v)
    for vname, ppath in [
        ("t", 'pose.bones["Root_CTRL"]["TransformAmount"]'),
        ("p", 'pose.bones["Root_CTRL"]["EnergyPulse"]'),
        ("r", 'pose.bones["Root_CTRL"]["RunTrailAlpha"]'),
    ]:
        var = drv.variables.new()
        var.name = vname
        var.type = "SINGLE_PROP"
        tgt = var.targets[0]
        tgt.id_type = "OBJECT"
        tgt.id = arm_obj
        tgt.data_path = ppath
    drv.expression = expr
    return fcurve


# ---------------------------------------------------------------------------
# 1. GEOMETRY NODES: ICY-BLUE ELECTRICAL ARCS (`VFX_ElecArcs_GN`)
# ---------------------------------------------------------------------------
def build_elec_arcs_gn(arm_obj):
    # Create multi-spline Curve bridging key mechanical transform seams
    cdata = bpy.data.curves.new("VFX_ElecArcs_Curve", type="CURVE")
    cdata.dimensions = "3D"
    arc_pairs = [
        ((-0.24, -0.42, 0.72), (-0.12, -0.02, 0.88)),
        (( 0.24, -0.42, 0.72), ( 0.12, -0.02, 0.88)),
        ((-0.14,  0.02, 0.90), (-0.22,  0.42, 0.76)),
        (( 0.14,  0.02, 0.90), ( 0.22,  0.42, 0.76)),
        ((-0.34, -0.34, 0.64), (-0.36, -0.42, 0.26)),
        (( 0.34, -0.34, 0.64), ( 0.36, -0.42, 0.26)),
        ((-0.30,  0.40, 0.62), (-0.32,  0.48, 0.24)),
        (( 0.30,  0.40, 0.62), ( 0.32,  0.48, 0.24)),
        (( 0.00, -0.66, 0.82), ( 0.00, -0.22, 0.96)),
    ]
    for p0, p1 in arc_pairs:
        sp = cdata.splines.new("POLY")
        sp.points.add(1)
        sp.points[0].co = (p0[0], p0[1], p0[2], 1.0)
        sp.points[1].co = (p1[0], p1[1], p1[2], 1.0)

    obj = bpy.data.objects.new("VFX_ElecArcs_GN", cdata)
    link_exclusively(obj, "08_VFX")
    obj.parent = arm_obj
    obj.parent_type = "BONE"
    obj.parent_bone = "Root_CTRL"
    obj.matrix_parent_inverse = Matrix.Identity(4)

    # Build Blender 5.3 Geometry Nodes tree for animated jagged electric arcs
    ng = bpy.data.node_groups.new("GN_ElecArcs", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    s_amp = ng.interface.new_socket("Amplitude", in_out="INPUT", socket_type="NodeSocketFloat")
    s_amp.default_value = 0.055

    n_in = ng.nodes.new("NodeGroupInput"); n_in.location = (-800, 0)
    n_out = ng.nodes.new("NodeGroupOutput"); n_out.location = (760, 0)

    n_res = ng.nodes.new("GeometryNodeResampleCurve"); n_res.location = (-560, 120)
    if "Mode" in n_res.inputs:
        try:
            n_res.inputs["Mode"].default_value = "Count"
        except Exception:
            pass
    n_res.inputs["Count"].default_value = 18

    n_time = ng.nodes.new("GeometryNodeInputSceneTime"); n_time.location = (-780, -260)
    n_mul_t = ng.nodes.new("ShaderNodeMath"); n_mul_t.operation = "MULTIPLY"; n_mul_t.location = (-580, -260)
    n_mul_t.inputs[1].default_value = 9.0

    n_noise = ng.nodes.new("ShaderNodeTexNoise"); n_noise.location = (-360, -220)
    n_noise.noise_dimensions = "4D"
    n_noise.inputs["Scale"].default_value = 5.5
    n_noise.inputs["Detail"].default_value = 3.0

    n_sub = ng.nodes.new("ShaderNodeVectorMath"); n_sub.operation = "SUBTRACT"; n_sub.location = (-160, -200)
    n_sub.inputs[1].default_value = (0.5, 0.5, 0.5)

    # Pin arc endpoints using spline factor sin(pi * factor)
    n_spl = ng.nodes.new("GeometryNodeSplineParameter"); n_spl.location = (-560, -440)
    n_pi = ng.nodes.new("ShaderNodeMath"); n_pi.operation = "MULTIPLY"; n_pi.location = (-380, -440)
    n_pi.inputs[1].default_value = math.pi
    n_sin = ng.nodes.new("ShaderNodeMath"); n_sin.operation = "SINE"; n_sin.location = (-200, -440)

    n_mul_amp = ng.nodes.new("ShaderNodeMath"); n_mul_amp.operation = "MULTIPLY"; n_mul_amp.location = (-20, -380)
    n_scale_v = ng.nodes.new("ShaderNodeVectorMath"); n_scale_v.operation = "SCALE"; n_scale_v.location = (120, -200)

    n_setp = ng.nodes.new("GeometryNodeSetPosition"); n_setp.location = (160, 120)
    n_prof = ng.nodes.new("GeometryNodeCurvePrimitiveCircle"); n_prof.location = (160, -20)
    n_prof.inputs["Resolution"].default_value = 6
    n_prof.inputs["Radius"].default_value = 0.0085

    n_c2m = ng.nodes.new("GeometryNodeCurveToMesh"); n_c2m.location = (380, 120)
    n_c2m.inputs["Fill Caps"].default_value = True

    n_mat = ng.nodes.new("GeometryNodeSetMaterial"); n_mat.location = (560, 120)
    n_mat.inputs["Material"].default_value = bpy.data.materials["M_VFX_ElecArc"]

    L = ng.links
    L.new(n_in.outputs["Geometry"], n_res.inputs["Curve"])
    L.new(n_time.outputs["Seconds"], n_mul_t.inputs[0])
    L.new(n_mul_t.outputs["Value"], n_noise.inputs["W"])
    L.new(n_noise.outputs["Color"], n_sub.inputs[0])
    L.new(n_spl.outputs["Factor"], n_pi.inputs[0])
    L.new(n_pi.outputs["Value"], n_sin.inputs[0])
    L.new(n_sin.outputs["Value"], n_mul_amp.inputs[0])
    L.new(n_in.outputs["Amplitude"], n_mul_amp.inputs[1])
    L.new(n_sub.outputs["Vector"], n_scale_v.inputs[0])
    L.new(n_mul_amp.outputs["Value"], n_scale_v.inputs["Scale"])
    L.new(n_res.outputs["Curve"], n_setp.inputs["Geometry"])
    L.new(n_scale_v.outputs["Vector"], n_setp.inputs["Offset"])
    L.new(n_setp.outputs["Geometry"], n_c2m.inputs["Curve"])
    L.new(n_prof.outputs["Curve"], n_c2m.inputs["Profile Curve"])
    L.new(n_c2m.outputs["Mesh"], n_mat.inputs["Geometry"])
    L.new(n_mat.outputs["Geometry"], n_out.inputs["Geometry"])

    mod = obj.modifiers.new("GN_ElecArcs", "NODES")
    mod.node_group = ng

    # Drive arc visibility/scale: ONLY active during transformation (0.04 < t < 0.96) or strong EnergyPulse (p > 0.20)!
    expr = "max(sin(pi*max(0,min(1,(t-0.03)/0.94)))**0.6, max(0,(p-0.20)/0.80))"
    for ax in range(3):
        _add_dual_var_driver(obj, "scale", ax, expr, arm_obj)
    return obj


# ---------------------------------------------------------------------------
# 2. GEOMETRY NODES: MECHANICAL LOCK SPARKS (`VFX_Sparks_GN`)
# ---------------------------------------------------------------------------
def build_lock_sparks_gn(arm_obj):
    # Emitter point cloud around armor lock seams
    bm = bmesh.new()
    pts = [
        ( 0.00, -0.25, 0.92), ( 0.00,  0.02, 0.95), ( 0.00,  0.28, 0.90),
        ( 0.34, -0.30, 0.72), (-0.34, -0.30, 0.72), ( 0.32,  0.36, 0.68), (-0.32,  0.36, 0.68),
        ( 0.24, -0.68, 0.78), (-0.24, -0.68, 0.78), ( 0.30, -0.42, 0.14), (-0.30, -0.42, 0.14),
        ( 0.30,  0.46, 0.14), (-0.30,  0.46, 0.14),
    ]
    for pt in pts:
        for k in range(4):
            ang = k * math.pi * 0.5 + pt[0] * 3.0
            bm.verts.new((pt[0] + math.cos(ang) * 0.05, pt[1] + math.sin(ang) * 0.05, pt[2] + (k - 1.5) * 0.02))
    me = bpy.data.meshes.new("VFX_Sparks_Mesh")
    bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new("VFX_Sparks_GN", me)
    link_exclusively(obj, "08_VFX")
    obj.parent = arm_obj
    obj.parent_type = "BONE"
    obj.parent_bone = "Root_CTRL"
    obj.matrix_parent_inverse = Matrix.Identity(4)

    ng = bpy.data.node_groups.new("GN_LockSparks", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    n_in = ng.nodes.new("NodeGroupInput"); n_in.location = (-600, 0)
    n_out = ng.nodes.new("NodeGroupOutput"); n_out.location = (640, 0)
    n_cone = ng.nodes.new("GeometryNodeMeshCone"); n_cone.location = (-360, -240)
    n_cone.inputs["Vertices"].default_value = 6
    n_cone.inputs["Radius Top"].default_value = 0.001
    n_cone.inputs["Radius Bottom"].default_value = 0.009
    n_cone.inputs["Depth"].default_value = 0.085

    n_rv = ng.nodes.new("FunctionNodeRandomValue"); n_rv.data_type = "FLOAT_VECTOR"; n_rv.location = (-360, -460)
    n_rv.inputs["Min"].default_value = (-3.14, -3.14, -3.14)
    n_rv.inputs["Max"].default_value = (3.14, 3.14, 3.14)

    n_inst = ng.nodes.new("GeometryNodeInstanceOnPoints"); n_inst.location = (0, 60)
    n_real = ng.nodes.new("GeometryNodeRealizeInstances"); n_real.location = (220, 60)
    n_mat = ng.nodes.new("GeometryNodeSetMaterial"); n_mat.location = (420, 60)
    n_mat.inputs["Material"].default_value = bpy.data.materials["M_VFX_Sparks"]

    L = ng.links
    L.new(n_in.outputs["Geometry"], n_inst.inputs["Points"])
    L.new(n_cone.outputs["Mesh"], n_inst.inputs["Instance"])
    L.new(n_rv.outputs["Value"], n_inst.inputs["Rotation"])
    L.new(n_inst.outputs["Instances"], n_real.inputs["Geometry"])
    L.new(n_real.outputs["Geometry"], n_mat.inputs["Geometry"])
    L.new(n_mat.outputs["Geometry"], n_out.inputs["Geometry"])

    mod = obj.modifiers.new("GN_LockSparks", "NODES")
    mod.node_group = ng

    # Sparks flash crisply at armor unlock (t~0.25), mid peak (t~0.55), and armor lock (t~0.86)!
    spark_expr = "max(sin(pi*max(0,min(1,(t-0.15)/0.22)))**3, sin(pi*max(0,min(1,(t-0.74)/0.22)))**3)"
    for ax in range(3):
        _add_dual_var_driver(obj, "scale", ax, spark_expr, arm_obj)
    return obj


# ---------------------------------------------------------------------------
# 3. GEOMETRY NODES: SUBTLE MECHANICAL STEAM (`VFX_Steam_GN`)
# ---------------------------------------------------------------------------
def build_mech_steam_gn(arm_obj):
    bm = bmesh.new()
    vents = [
        ( 0.24, -0.20, 0.62), (-0.24, -0.20, 0.62),
        ( 0.22,  0.24, 0.60), (-0.22,  0.24, 0.60),
        ( 0.28, -0.44, 0.34), (-0.28, -0.44, 0.34),
        ( 0.28,  0.44, 0.34), (-0.28,  0.44, 0.34),
    ]
    for v in vents:
        bm.verts.new(v)
    me = bpy.data.meshes.new("VFX_Steam_Mesh")
    bm.to_mesh(me); bm.free()
    obj = bpy.data.objects.new("VFX_Steam_GN", me)
    link_exclusively(obj, "08_VFX")
    obj.parent = arm_obj
    obj.parent_type = "BONE"
    obj.parent_bone = "Root_CTRL"
    obj.matrix_parent_inverse = Matrix.Identity(4)

    ng = bpy.data.node_groups.new("GN_MechSteam", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    n_in = ng.nodes.new("NodeGroupInput"); n_in.location = (-560, 0)
    n_out = ng.nodes.new("NodeGroupOutput"); n_out.location = (620, 0)
    n_ico = ng.nodes.new("GeometryNodeMeshIcoSphere"); n_ico.location = (-320, -200)
    n_ico.inputs["Radius"].default_value = 0.085
    n_ico.inputs["Subdivisions"].default_value = 2
    n_inst = ng.nodes.new("GeometryNodeInstanceOnPoints"); n_inst.location = (0, 60)
    n_real = ng.nodes.new("GeometryNodeRealizeInstances"); n_real.location = (200, 60)
    n_sm = ng.nodes.new("GeometryNodeSetShadeSmooth"); n_sm.location = (360, 60)
    n_mat = ng.nodes.new("GeometryNodeSetMaterial"); n_mat.location = (500, 60)
    n_mat.inputs["Material"].default_value = bpy.data.materials["M_VFX_Steam"]

    L = ng.links
    L.new(n_in.outputs["Geometry"], n_inst.inputs["Points"])
    L.new(n_ico.outputs["Mesh"], n_inst.inputs["Instance"])
    L.new(n_inst.outputs["Instances"], n_real.inputs["Geometry"])
    L.new(n_real.outputs["Geometry"], n_sm.inputs["Geometry"])
    L.new(n_sm.outputs["Geometry"], n_mat.inputs["Geometry"])
    L.new(n_mat.outputs["Geometry"], n_out.inputs["Geometry"])

    mod = obj.modifiers.new("GN_MechSteam", "NODES")
    mod.node_group = ng

    steam_expr = "sin(pi*max(0,min(1,(t-0.18)/0.64)))**1.4 * 0.9"
    for ax in range(3):
        _add_dual_var_driver(obj, "scale", ax, steam_expr, arm_obj)
    return obj


# ---------------------------------------------------------------------------
# 4. ROTATING HOLOGRAPHIC ENERGY RINGS + GROUND SHOCKWAVE + RUN TRAILS
# ---------------------------------------------------------------------------
def _make_segmented_ring(name, radius, width, height, segments, gaps, mat_name, loc, arm_obj):
    bm = bmesh.new()
    r_in = radius - width * 0.5
    r_out = radius + width * 0.5
    hz = height * 0.5
    for i in range(segments):
        if gaps > 0 and (i % gaps == 0):
            continue
        a0 = (i / segments) * math.tau
        a1 = ((i + 0.82) / segments) * math.tau
        v0 = bm.verts.new((math.cos(a0) * r_in,  math.sin(a0) * r_in,  -hz))
        v1 = bm.verts.new((math.cos(a0) * r_out, math.sin(a0) * r_out, -hz))
        v2 = bm.verts.new((math.cos(a1) * r_out, math.sin(a1) * r_out, -hz))
        v3 = bm.verts.new((math.cos(a1) * r_in,  math.sin(a1) * r_in,  -hz))
        v4 = bm.verts.new((math.cos(a0) * r_in,  math.sin(a0) * r_in,   hz))
        v5 = bm.verts.new((math.cos(a0) * r_out, math.sin(a0) * r_out,  hz))
        v6 = bm.verts.new((math.cos(a1) * r_out, math.sin(a1) * r_out,  hz))
        v7 = bm.verts.new((math.cos(a1) * r_in,  math.sin(a1) * r_in,   hz))
        for quad in [
            (v4, v5, v6, v7), (v3, v2, v1, v0),
            (v0, v1, v5, v4), (v2, v3, v7, v6),
            (v1, v2, v6, v5), (v3, v0, v4, v7),
        ]:
            bm.faces.new(quad)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(me); bm.free()
    me.materials.append(bpy.data.materials[mat_name])
    obj = bpy.data.objects.new(name, me)
    obj.location = loc
    link_exclusively(obj, "08_VFX")
    obj.parent = arm_obj
    obj.parent_type = "BONE"
    obj.parent_bone = "Root_CTRL"
    obj.matrix_parent_inverse = Matrix.Identity(4)
    return obj


def build_rings_shockwave_trails(arm_obj):
    objs = []
    # 3 Rotating Holographic Energy Rings (around robot during transformation)
    ring_cfgs = [
        ("VFX_HoloRing_01", 0.92, 0.032, 0.012, 36, 6, (0, 0, 0.22),  6.28, 0.0),
        ("VFX_HoloRing_02", 1.12, 0.024, 0.010, 48, 8, (0, 0, 0.68), -9.42, 0.25),
        ("VFX_HoloRing_03", 0.76, 0.028, 0.010, 32, 4, (0, 0, 1.05), 12.56, -0.22),
    ]
    for name, rad, w, h, segs, gaps, loc, spin, tilt in ring_cfgs:
        r = _make_segmented_ring(name, rad, w, h, segs, gaps, "M_VFX_HoloRing", loc, arm_obj)
        r.rotation_euler = (tilt, 0.0, 0.0)
        _add_dual_var_driver(r, "rotation_euler", 2, f"t * {spin:.3f}", arm_obj)
        scl_expr = "sin(pi*max(0,min(1,t)))**0.65"
        for ax in range(3):
            _add_dual_var_driver(r, "scale", ax, scl_expr, arm_obj)
        objs.append(r)

    # Circular Ground Shockwave Ring (ONLY fires when EnergyPulse > 0.38 on transform lock & Tiger Roar!)
    shock = _make_segmented_ring("VFX_Shockwave_Ring", 1.15, 0.14, 0.018, 48, 0, "M_VFX_Shockwave", (0, 0, 0.022), arm_obj)
    for ax in (0, 1):
        _add_dual_var_driver(shock, "scale", ax, "max(0,(p-0.38)/0.62)*1.85", arm_obj)
    _add_dual_var_driver(shock, "scale", 2, "max(0,(p-0.38)/0.62)", arm_obj)
    objs.append(shock)

    # Sweeping Blue Energy Run Trails (left shoulder, right shoulder, tail tip — visible when RunTrailAlpha > 0)
    trail_specs = [
        ("VFX_RunTrail_L",    ( 0.36, -0.35, 0.72), ( 0.42, 0.35, 0.68), ( 0.46, 1.35, 0.62)),
        ("VFX_RunTrail_R",    (-0.36, -0.35, 0.72), (-0.42, 0.35, 0.68), (-0.46, 1.35, 0.62)),
        ("VFX_RunTrail_Tail", ( 0.00,  1.25, 1.02), ( 0.00, 1.85, 0.96), ( 0.00, 2.55, 0.88)),
    ]
    for tname, p0, p1, p2 in trail_specs:
        cd = bpy.data.curves.new(tname + "_Curve", type="CURVE")
        cd.dimensions = "3D"
        cd.bevel_depth = 0.022
        cd.bevel_resolution = 3
        sp = cd.splines.new("BEZIER")
        sp.bezier_points.add(2)
        for idx, (pt, rad) in enumerate([(p0, 1.0), (p1, 0.55), (p2, 0.05)]):
            bp = sp.bezier_points[idx]
            bp.co = Vector(pt)
            bp.handle_left_type = "AUTO"
            bp.handle_right_type = "AUTO"
            bp.radius = rad
        cd.materials.append(bpy.data.materials["M_VFX_RunTrail"])
        tobj = bpy.data.objects.new(tname, cd)
        link_exclusively(tobj, "08_VFX")
        tobj.parent = arm_obj
        tobj.parent_type = "BONE"
        tobj.parent_bone = "Root_CTRL"
        tobj.matrix_parent_inverse = Matrix.Identity(4)
        for ax in range(3):
            _add_dual_var_driver(tobj, "scale", ax, "r", arm_obj)
        objs.append(tobj)

    return objs


def wire_emissive_drivers(arm_obj):
    """Synchronize icy-blue eye glow, internal energy core, and shockwave alpha with TransformAmount & EnergyPulse."""
    eye_mat = bpy.data.materials["M_Energy_Eyes"]
    core_mat = bpy.data.materials["M_Energy_Core"]
    for mat, expr in [
        (eye_mat, "4.5 + 3.0 * sin(pi * t) + 9.0 * p"),
        (core_mat, "3.2 + 9.0 * sin(pi * t) + 7.5 * p"),
    ]:
        bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        _add_dual_var_driver(mat.node_tree, f'nodes["{bsdf.name}"].inputs["Emission Strength"].default_value', -1, expr, arm_obj)


def run():
    _clear_old_vfx()
    arm_obj = bpy.data.objects["ARM_MechaPigTiger"]
    o_arc = build_elec_arcs_gn(arm_obj)
    o_spk = build_lock_sparks_gn(arm_obj)
    o_stm = build_mech_steam_gn(arm_obj)
    o_misc = build_rings_shockwave_trails(arm_obj)
    wire_emissive_drivers(arm_obj)
    bpy.context.view_layer.update()
    return {
        "ok": True,
        "vfx_objects": [o.name for o in [o_arc, o_spk, o_stm] + o_misc],
        "gn_trees": [ng.name for ng in bpy.data.node_groups],
    }


if __name__ == "__main__":
    print(run())
