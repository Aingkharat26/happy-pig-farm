import bpy
for im in list(bpy.data.images):
    if im.name.startswith('T_MechaPigWhiteTiger_'):
        bpy.data.images.remove(im)
lc = bpy.context.view_layer.layer_collection.children['16_Optimized_Game_Model']
lc.exclude = False
lc.hide_viewport = False
for st in ('mesh', 'bake', 'material'):
    STEP = st
    TARGET = 19500
    exec(open(r'D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2\scripts\v2_game.py', encoding='utf-8').read())
lc.hide_viewport = True
print('imgs', [(i.name, i.packed_file is not None, tuple(i.size)) for i in bpy.data.images if i.name.startswith('T_Mecha')])