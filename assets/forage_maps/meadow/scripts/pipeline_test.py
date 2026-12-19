import bpy, bmesh, sys
bpy.ops.wm.read_factory_settings(use_empty=True)
img = bpy.data.images.new("T_Test", 4, 4)
px=[]
for y in range(4):
    for x in range(4):
        px += [1.0,0.0,0.0,1.0] if x<2 else [0.0,0.0,1.0,1.0]
img.pixels = px
img.filepath_raw = r"D:\ModelPigHappyPigFarm\ForageMaps\Meadow\export\T_Test.png"; img.file_format='PNG'; img.save()
mat = bpy.data.materials.new("M_Test"); mat.use_nodes=True
bsdf = mat.node_tree.nodes["Principled BSDF"]
tex = mat.node_tree.nodes.new("ShaderNodeTexImage"); tex.image=img; tex.interpolation='Closest'
mat.node_tree.links.new(tex.outputs[0], bsdf.inputs["Base Color"])
def box(name, sx, sy, sz, loc, u):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co.x*=sx; v.co.y*=sy; v.co.z*=sz
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        for l in f.loops: l[uv].uv=(u,0.5)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); ob.location=loc; me.materials.append(mat)
    bpy.context.scene.collection.objects.link(ob)
box("BoxRed_X2_Y4_Z8", 2,4,8,(10,0,0),0.25)   # blender dims x2 y4 z8 -> roblox X2 Y8 Z4
box("BoxBlue_X6_Y1_Z1", 6,1,1,(0,0,20),0.75)
bpy.ops.export_scene.gltf(filepath=r"D:\ModelPigHappyPigFarm\ForageMaps\Meadow\export\pipeline_test.glb", export_format='GLB', export_yup=True, export_apply=True)
print("OK")