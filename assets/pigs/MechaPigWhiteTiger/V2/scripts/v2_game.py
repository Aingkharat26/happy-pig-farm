"""16_Optimized_Game_Model: one skinned mesh (rigid weights, 1 bone per part) built from the 160 render parts.
Steps (STEP global): 'mesh' -> decimate + join + UV ; 'bake' -> Cycles atlas bake ; 'material' -> game material.
Run in the live Blender. The render master is not modified (only bone use_deform is enabled on part bones)."""
import bpy, bmesh, math, sys, os, importlib
from mathutils import Matrix

G = globals()
V2 = r"D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2"
TEX = V2 + r"\textures"
os.makedirs(TEX, exist_ok=True)
STEP = G.get('STEP', 'mesh')
TARGET = G.get('TARGET', 24000)
RESO = G.get('RESO', 2048)
NAME = 'SM_MechaPigWhiteTiger_Game'
arm = bpy.data.objects['ARM_Mecha_Pig_WhiteTiger']
sc = bpy.context.scene
CH = ['02_Shared_Mechanical_Core', '03_Head_Mechanisms', '04_Torso_Armor', '05_Shoulder_Armor',
      '06_Front_Leg_Mechanisms', '07_Rear_Leg_Mechanisms', '08_Paw_And_Claw_Mechanisms', '09_Tail_Mechanisms']
GC = bpy.data.collections['16_Optimized_Game_Model']


def parts():
    return [o for c in CH for o in bpy.data.collections[c].all_objects if o.type == 'MESH']


def ntris(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


def view3d_override():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            if a.type == 'VIEW_3D':
                r = [r for r in a.regions if r.type == 'WINDOW'][0]
                return dict(window=w, area=a, region=r)
    return {}


def rest(on=True):
    arm.data.pose_position = 'REST' if on else 'POSE'
    bpy.context.view_layer.update()


# ------------------------------------------------------------------ mesh: decimate per part to the budget, join with rigid weights
def build_mesh():
    for o in list(GC.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    rest(True)
    ps = parts()
    tris = [ntris(o.data) for o in ps]
    mins = [min(t, 24) for t in tris]
    lo, hi = 0.0, 1.0
    for _ in range(40):                        # k so that sum(max(min_i, k * t_i)) == TARGET
        k = (lo + hi) / 2
        s = sum(max(m, k * t) for m, t in zip(mins, tris))
        lo, hi = (k, hi) if s < TARGET else (lo, k)
    k = (lo + hi) / 2
    groups = []
    inv = arm.matrix_world.inverted()
    tmp_coll = bpy.data.collections.new('TMP_DECIMATE')
    sc.collection.children.link(tmp_coll)
    objs = []
    for o, t, m in zip(ps, tris, mins):
        ratio = min(1.0, max(m, k * t) / t)
        if 'Hoof' in o.name:                    # ground-contact parts: keep the flat sole (heavy collapse sinks it ~2 cm)
            ratio = max(ratio, 0.35)
        me = o.data.copy()
        tmp = bpy.data.objects.new('tmp_' + o.name, me)
        tmp_coll.objects.link(tmp)
        tmp.matrix_world = o.matrix_world
        if ratio < 0.999:
            md = tmp.modifiers.new('dec', 'DECIMATE')
            md.decimate_type = 'COLLAPSE'
            md.ratio = ratio
            md.use_collapse_triangulate = True
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        nm = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))   # keeps materials + StripeField attribute
        nm.transform(inv @ tmp.matrix_world)                           # armature space at the rest pose
        pa = nm.attributes.new('part_id', 'INT', 'FACE')               # which render part each face came from
        pa.data.foreach_set('value', [len(objs)] * len(nm.polygons))
        ob2 = bpy.data.objects.new('dec_' + o.name, nm)
        GC.objects.link(ob2)
        ob2.matrix_world = arm.matrix_world
        bone = o.parent_bone if o.parent_type == 'BONE' else 'Root_CTRL'
        if bone not in groups:
            groups.append(bone)
        vg = ob2.vertex_groups.new(name=bone)
        vg.add(range(len(nm.vertices)), 1.0, 'REPLACE')
        objs.append(ob2)
        bpy.data.objects.remove(tmp, do_unlink=True)
        bpy.data.meshes.remove(me)
    bpy.data.collections.remove(tmp_coll)
    ov = view3d_override()
    go = objs[0]
    with bpy.context.temp_override(**ov, active_object=go, object=go, selected_objects=objs, selected_editable_objects=objs):
        r = bpy.ops.object.join()
    go.name = NAME
    go.data.name = NAME
    go['part_names'] = '|'.join(o.name for o in ps)
    gme = go.data
    bm = bmesh.new()                            # decimation leaves zero-area faces / zero-length edges: dissolve them
    bm.from_mesh(gme)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:])
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < 1e-9], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(gme)
    bm.free()
    for b in groups:
        arm.data.bones[b].use_deform = True
    go.parent = arm
    go.matrix_parent_inverse = Matrix()
    go.matrix_world = arm.matrix_world
    md = go.modifiers.new('Armature', 'ARMATURE')
    md.object = arm
    md.use_vertex_groups = True
    try:
        gme.set_sharp_from_angle(angle=math.radians(40))
    except Exception:
        pass
    # UVs: smart project + pack (atlas)
    while gme.uv_layers:
        gme.uv_layers.remove(gme.uv_layers[0])
    gme.uv_layers.new(name='UVMap')
    # edit-mode UV ops silently do nothing while the game collection is hidden in the viewport
    glc = bpy.context.view_layer.layer_collection.children['16_Optimized_Game_Model']
    glc.exclude = False
    glc.hide_viewport = False
    ov = view3d_override()
    for o in bpy.context.selected_objects:
        o.select_set(False)
    go.select_set(True)
    bpy.context.view_layer.objects.active = go
    with bpy.context.temp_override(**ov, active_object=go, object=go, selected_objects=[go], selected_editable_objects=[go]):
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(G.get('ANGLE', 80)), island_margin=G.get('MARGIN', 0.001), area_weight=0.0,
                                 correct_aspect=True, scale_to_bounds=False)
        bpy.ops.uv.pack_islands(rotate=True, margin=G.get('MARGIN', 0.001), shape_method='CONCAVE')
        bpy.ops.object.mode_set(mode='OBJECT')
    rest(False)
    print('game mesh', NAME, 'tris', ntris(gme), 'verts', len(gme.vertices), 'groups', len(groups), 'k', round(k, 4))
    return go


# ------------------------------------------------------------------ bake: high parts (selected) -> game mesh (active), Cycles
MAPS = [('BaseColor', 'sRGB'), ('Normal', 'Non-Color'), ('Roughness', 'Non-Color'), ('Metallic', 'Non-Color'),
        ('Emission', 'sRGB')]


_IMGS = {}


def img(nm, cs):
    full = 'T_MechaPigWhiteTiger_' + nm
    if full in _IMGS:              # same image for every pass of one bake (a baked image can report size 0 until
        return _IMGS[full]         # reloaded, which used to recreate it and drop the earlier passes)
    im = bpy.data.images.get(full)
    if im is None or im.size[0] != RESO or im.packed_file is not None:
        if im:
            bpy.data.images.remove(im)
        im = bpy.data.images.new(full, RESO, RESO, alpha=False, float_buffer=False)
    im.colorspace_settings.name = cs
    im.filepath_raw = TEX + "\\" + full + ".png"
    im.file_format = 'PNG'
    _IMGS[full] = im
    return im


def add_targets(mats):
    """Unconnected image node (label BAKE_TARGET) in every material of the game mesh; the bake writes into it."""
    out = []
    for m in mats:
        nt = m.node_tree
        tn = [n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.label == 'BAKE_TARGET']
        tn = tn[0] if tn else nt.nodes.new('ShaderNodeTexImage')
        tn.label = 'BAKE_TARGET'
        out.append((m, tn))
    return out


def remove_targets(tg):
    for m, tn in tg:
        m.node_tree.nodes.remove(tn)


def emission_swap(mats, what, default=0.0):
    """Temporarily route a Principled input into an Emission shader (EMIT bake = exact channel value).
    Emission-only materials use their own emission colour for 'Base Color', else `default`."""
    saved = []
    for m in mats:
        nt = m.node_tree
        out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output] or \
              [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL']
        if not out:
            continue
        out = out[0]
        src = out.inputs['Surface'].links[0].from_socket if out.inputs['Surface'].is_linked else None
        bs = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED']
        ems = [n for n in nt.nodes if n.type == 'EMISSION' and n.label != 'TMP_BAKE']
        em = nt.nodes.new('ShaderNodeEmission')
        em.label = 'TMP_BAKE'
        em.inputs['Strength'].default_value = 1.0
        inp = bs[0].inputs[what] if bs else (ems[0].inputs['Color'] if (ems and what == 'Base Color') else None)
        if inp is not None and inp.is_linked:
            nt.links.new(inp.links[0].from_socket, em.inputs['Color'])
        elif inp is not None:
            v = inp.default_value
            em.inputs['Color'].default_value = (v[0], v[1], v[2], 1) if hasattr(v, '__len__') else (v, v, v, 1)
        else:
            em.inputs['Color'].default_value = (default, default, default, 1)
        nt.links.new(em.outputs[0], out.inputs['Surface'])
        saved.append((m, out, src, em))
    return saved


def emission_restore(saved):
    for m, out, src, em in saved:
        nt = m.node_tree
        nt.nodes.remove(em)
        if src is not None:
            nt.links.new(src, out.inputs['Surface'])


def pose_form(ta):
    """No action, controls at rest, TransformAmount = ta (the game mesh and the parts then coincide)."""
    arm.data.pose_position = 'POSE'
    arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.rotation_euler = (0, 0, 0)
        pb.scale = (1, 1, 1)
    rp = arm.pose.bones['Root_CTRL']
    for k in ('EnergyPulse', 'RunTrail', 'Shockwave'):
        rp[k] = 0.0
    rp['TransformAmount'] = float(ta)
    arm.update_tag()
    sc.frame_set(1)
    bpy.context.view_layer.update()


def stripe_copy(go, stripe_mat, keep_parts, name='TMP_STRIPE_FACES'):
    """Temporary copy of the game mesh holding only the stripe-material faces of `keep_parts` (same UVs, same skin)."""
    me = go.data.copy()
    ob = bpy.data.objects.new(name, me)
    GC.objects.link(ob)
    ob.parent = go.parent
    ob.matrix_parent_inverse = go.matrix_parent_inverse.copy()
    ob.matrix_world = go.matrix_world.copy()
    for vg in go.vertex_groups:                 # weights live on the mesh, group names on the object
        ob.vertex_groups.new(name=vg.name)
    md = ob.modifiers.new('Armature', 'ARMATURE')
    md.object = arm
    bm = bmesh.new()
    bm.from_mesh(me)
    si = [i for i, s in enumerate(go.material_slots) if s.material == stripe_mat][0] if stripe_mat else -1
    names = go['part_names'].split('|')
    keep = {names.index(n) for n in keep_parts}
    pl = bm.faces.layers.int.get('part_id')
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if (si >= 0 and f.material_index != si) or f[pl] not in keep],
                     context='FACES')
    bm.to_mesh(me)
    bm.free()
    return ob


def bake_all():
    """Pass 1 (rest pose): self-bake of every channel from the game mesh's own (shared) materials: clean, no rays.
    Pass 2 (tiger pose, where the parts are spread out): stripe faces re-baked from the render parts so the
    stripe edges stay sharp (per-pixel StripeField instead of per-vertex), and the tangent normal map."""
    go = bpy.data.objects[NAME]
    ps = parts()
    mats = [s.material for s in go.material_slots if s.material]
    if any(m.name == 'M_Game_Atlas' for m in mats):
        raise RuntimeError('game mesh already has the atlas material: run STEP mesh first (it restores the part materials)')
    stripe_mat = bpy.data.materials['M_Ceramic_White_Tiger_Stripes']
    # pig-only plates stay self-baked: in the tiger pose they sit folded under other plates and would pick up their stripes
    stripe_parts = [o for o in ps if any(s.material == stripe_mat for s in o.material_slots) and '_Pig_' not in o.name]
    GC.hide_render = False                    # bake needs the game mesh enabled for rendering
    sc.render.engine = 'CYCLES'
    try:
        sc.cycles.device = 'GPU'
    except Exception:
        pass
    sc.cycles.samples = 2
    sc.render.bake.target = 'IMAGE_TEXTURES'
    for o in bpy.context.selected_objects:
        o.select_set(False)
    muted = []
    for mn in ('M_Ice_Blue_Glow', 'M_White_Energy', 'M_Eye_Ice_Blue'):      # driven emission -> fixed 1.0 for the bake
        mt = bpy.data.materials[mn]
        ad = mt.node_tree.animation_data
        if ad:
            for d in ad.drivers:
                if not d.mute:
                    d.mute = True
                    muted.append(d)
        for n in mt.node_tree.nodes:
            if n.type == 'EMISSION':
                n.inputs['Strength'].default_value = 1.0
    tg = add_targets(mats)
    ov = view3d_override()
    done = {}
    tmp = None

    def run(active, sel, im, swap, use_clear, margin, **kw):
        for m, tn in tg:
            tn.image = im
            m.node_tree.nodes.active = tn
        saved = emission_swap(mats, *swap) if swap else []
        try:
            for o in sel:
                o.select_set(True)
            with bpy.context.temp_override(**ov, active_object=active, object=active, selected_objects=sel,
                                           selected_editable_objects=sel):
                return bpy.ops.object.bake(margin=margin, target='IMAGE_TEXTURES', use_clear=use_clear, **kw)
        finally:
            for o in sel:
                o.select_set(False)
            emission_restore(saved)

    SWAP = {'BaseColor': ('Base Color',), 'Roughness': ('Roughness', 0.3), 'Metallic': ('Metallic', 0.0), 'Emission': None}
    try:
        rest(True)
        for nm, cs in MAPS:
            if nm == 'Normal' or (G.get('MAPS_ONLY') and nm not in G['MAPS_ONLY']):
                continue
            im = img(nm, cs)
            r = run(go, [go], im, SWAP[nm], True, 8, type='EMIT', use_selected_to_active=False)
            done[nm] = r
            print('pass1', nm, r, flush=True)
        pig_stripe = [o for o in ps if any(s.material == stripe_mat for s in o.material_slots) and '_Pig_' in o.name]
        for ta, group in ((1.0, stripe_parts), (0.0, pig_stripe)):   # each part baked in the form where it is outermost
            pose_form(ta)
            tmp = stripe_copy(go, stripe_mat, [o.name for o in group])
            bpy.context.view_layer.update()
            for nm in ('BaseColor', 'Roughness'):
                if G.get('MAPS_ONLY') and nm not in G['MAPS_ONLY']:
                    continue
                im = img(nm, 'sRGB' if nm == 'BaseColor' else 'Non-Color')
                r = run(tmp, group + [tmp], im, SWAP[nm], False, 1, type='EMIT', use_selected_to_active=True,
                        cage_extrusion=0.012, max_ray_distance=0.03)
                print('pass2 stripes TA', ta, nm, r, flush=True)
            me_t = tmp.data
            bpy.data.objects.remove(tmp, do_unlink=True)
            bpy.data.meshes.remove(me_t)
            tmp = None
        pose_form(1.0)
        if not G.get('MAPS_ONLY') or 'Normal' in G['MAPS_ONLY']:
            im = img('Normal', 'Non-Color')
            r = run(go, ps + [go], im, None, True, 8, type='NORMAL', normal_space='TANGENT', use_selected_to_active=True,
                    cage_extrusion=0.012, max_ray_distance=0.03)
            done['Normal'] = r
            print('pass2 normal (tiger pose)', r, flush=True)
            # pig-only parts: re-bake their normals in the pig pose, where they are on the outside
            pig_parts = [o for o in ps if '_Pig_' in o.name]
            pose_form(0.0)
            tmp2 = stripe_copy(go, None, [o.name for o in pig_parts], 'TMP_PIG_FACES')
            bpy.context.view_layer.update()
            try:
                r = run(tmp2, pig_parts + [tmp2], im, None, False, 1, type='NORMAL', normal_space='TANGENT',
                        use_selected_to_active=True, cage_extrusion=0.012, max_ray_distance=0.03)
                print('pass3 normal (pig pose, pig parts)', r, flush=True)
            finally:
                me2 = tmp2.data
                bpy.data.objects.remove(tmp2, do_unlink=True)
                bpy.data.meshes.remove(me2)
        for nm, cs in MAPS:
            im = bpy.data.images.get('T_MechaPigWhiteTiger_' + nm)
            if im and im.is_dirty:
                im.save()
            if im:
                done[nm] = (done.get(nm), os.path.getsize(im.filepath_raw))
    finally:
        if tmp:
            me = tmp.data
            bpy.data.objects.remove(tmp, do_unlink=True)
            bpy.data.meshes.remove(me)
        remove_targets(tg)
        for d in muted:
            d.mute = False
        rest(False)
        GC.hide_render = True                 # keep the game mesh out of the presentation renders
        sc.render.engine = 'BLENDER_EEVEE'
    return done


# ------------------------------------------------------------------ final game material (atlas textures)
def game_material():
    go = bpy.data.objects[NAME]
    m = bpy.data.materials.get('M_Game_Atlas') or bpy.data.materials.new('M_Game_Atlas')
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bs = nt.nodes.new('ShaderNodeBsdfPrincipled')
    nt.links.new(bs.outputs[0], out.inputs['Surface'])
    x = -700
    for i, (nm, cs) in enumerate(MAPS):
        im = bpy.data.images.get('T_MechaPigWhiteTiger_' + nm) or bpy.data.images.load(TEX + "\\T_MechaPigWhiteTiger_%s.png" % nm)
        im.colorspace_settings.name = cs
        tn = nt.nodes.new('ShaderNodeTexImage')
        tn.image = im
        tn.location = (x, 300 - i * 280)
        if nm == 'BaseColor':
            nt.links.new(tn.outputs['Color'], bs.inputs['Base Color'])
        elif nm == 'Roughness':
            nt.links.new(tn.outputs['Color'], bs.inputs['Roughness'])
        elif nm == 'Metallic':
            nt.links.new(tn.outputs['Color'], bs.inputs['Metallic'])
        elif nm == 'Emission':
            nt.links.new(tn.outputs['Color'], bs.inputs['Emission Color'])
            bs.inputs['Emission Strength'].default_value = 3.0
        elif nm == 'Normal':
            nm_node = nt.nodes.new('ShaderNodeNormalMap')
            nm_node.location = (x + 350, 300 - i * 280)
            nt.links.new(tn.outputs['Color'], nm_node.inputs['Color'])
            nt.links.new(nm_node.outputs['Normal'], bs.inputs['Normal'])
    go.data.materials.clear()
    go.data.materials.append(m)
    print('game material ok')


def uv_stats():
    """UV islands, UV fill and texel density (px/m at RESO) of the game mesh."""
    import collections
    go = bpy.data.objects[NAME]
    bm = bmesh.new()
    bm.from_mesh(go.data)
    uv = bm.loops.layers.uv.active
    parent = list(range(len(bm.faces)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    adj = collections.defaultdict(list)
    for f in bm.faces:
        for l in f.loops:
            adj[(round(l[uv].uv.x, 6), round(l[uv].uv.y, 6), l.vert.index)].append(f.index)
    for fs in adj.values():
        for f in fs[1:]:
            ra, rb = find(fs[0]), find(f)
            if ra != rb:
                parent[ra] = rb
    a3 = a2 = 0.0
    for f in bm.faces:
        a3 += f.calc_area()
        p = [l[uv].uv for l in f.loops]
        a2 += abs(sum(p[i].x * p[(i + 1) % len(p)].y - p[(i + 1) % len(p)].x * p[i].y for i in range(len(p)))) / 2
    st = dict(islands=len({find(i) for i in range(len(bm.faces))}), area3d=round(a3, 3), uv_fill=round(a2, 3),
              px_per_m=round((a2 * RESO * RESO / a3) ** 0.5, 1))
    bm.free()
    return st


if STEP == 'mesh':
    build_mesh()
    print(uv_stats())
elif STEP == 'bake':
    print(bake_all())
elif STEP == 'uvstats':
    print(uv_stats())
elif STEP == 'material':
    game_material()
