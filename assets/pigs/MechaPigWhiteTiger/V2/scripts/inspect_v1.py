import bpy
sc = bpy.context.scene
print('fps', sc.render.fps, 'frames', sc.frame_start, sc.frame_end, 'engine', sc.render.engine,
      'unit', sc.unit_settings.system, sc.unit_settings.scale_length)
for c in bpy.data.collections:
    print('COL', c.name, len(c.objects), [o.name for o in c.objects][:6])
for a in [o for o in bpy.data.objects if o.type == 'ARMATURE']:
    ad = a.animation_data
    print('ARM', a.name, len(a.data.bones), ad.action.name if ad and ad.action else None,
          len(ad.drivers) if ad else 0)
print('ACTIONS', [(ac.name, tuple(ac.frame_range)) for ac in bpy.data.actions])
print('MATS', [m.name for m in bpy.data.materials])
print('IMGS', [i.name for i in bpy.data.images])
print('NG', [n.name for n in bpy.data.node_groups])
tris = 0
for o in bpy.data.objects:
    if o.type == 'MESH':
        tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
print('base tris', tris)
print('screens', [s.name for s in bpy.data.screens][:5], 'window ws', bpy.context.window.workspace.name if bpy.context.window else None)
