import bpy
for im in [i for i in bpy.data.images if i.name.startswith('T_MechaPigWhiteTiger_')]:
    bpy.data.images.remove(im)
lc = bpy.context.view_layer.layer_collection.children['16_Optimized_Game_Model']
lc.exclude = False; lc.hide_viewport = False
TARGET = 19500
for STEP in ('mesh', 'bake', 'material'):
    exec(open(r'D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2\scripts\v2_game.py', encoding='utf-8').read())
exec(open(r'C:\Users\DARKRE~1\AppData\Local\Temp\claude\s\237920984198\scratchpad\repack.py', encoding='utf-8').read())
exec(open(r'C:\Users\DARKRE~1\AppData\Local\Temp\claude\s\237920984198\scratchpad\uvcorr.py', encoding='utf-8').read())
for _s in ('run_game_check.py', 'v2_export.py', 'v2_map.py', 'v2_qa_game.py'):
    print('=====', _s)
    exec(open(r'D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2\scripts' + chr(92) + _s, encoding='utf-8').read())
exec(open(r'C:\Users\DARKRE~1\AppData\Local\Temp\claude\s\237920984198\scratchpad\dims.py', encoding='utf-8').read())
exec(open(r'C:\Users\DARKRE~1\AppData\Local\Temp\claude\s\237920984198\scratchpad\packsave.py', encoding='utf-8').read())
