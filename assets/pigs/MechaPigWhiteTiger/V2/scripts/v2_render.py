"""Render helpers (live or headless)."""
import bpy, os, math
from mathutils import Vector

ARM = 'ARM_Mecha_Pig_WhiteTiger'
V2 = r"D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2"


def set_ta(v, frame=None):
    arm = bpy.data.objects[ARM]
    ad = arm.animation_data
    if ad and ad.action:
        ad.action = None
    arm.pose.bones['Root_CTRL']['TransformAmount'] = float(v)
    if frame is not None:
        bpy.context.scene.frame_set(frame)
    arm.update_tag()
    bpy.context.view_layer.update()
    bpy.context.evaluated_depsgraph_get().update()


def clay_mode(on=True):
    sc = bpy.context.scene
    if on:
        sc.render.engine = 'BLENDER_WORKBENCH'
        sh = sc.display.shading
        sh.light = 'STUDIO'
        sh.color_type = 'SINGLE' if on == 'clay' else 'MATERIAL'
        sh.single_color = (0.8, 0.8, 0.8)
        sh.show_cavity = True
        sh.cavity_type = 'BOTH'
        sh.show_shadows = False
        sh.show_object_outline = True
        sc.display.render_aa = '8'


LIGHT_FLOOR = (0.6938717365264893, 0.7304607629776001, 0.7758222222328186, 1.0)
LIGHT_WORLD = (0.584, 0.644, 0.716, 1.0)


def look(mode='dark', bloom=0.6):
    """'dark' = graphite presentation studio + bloom (VFX read clearly); 'light' = the review studio."""
    sc = bpy.context.scene
    fl = bpy.data.materials['M_Studio_Floor']
    bs = [n for n in fl.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    bg = [n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND'][0]
    if mode == 'dark':
        bs.inputs['Base Color'].default_value = (0.030, 0.036, 0.046, 1.0)
        bs.inputs['Roughness'].default_value = 0.32
        bg.inputs[0].default_value = (0.030, 0.040, 0.058, 1.0)
        bg.inputs[1].default_value = 1.0
    else:
        bs.inputs['Base Color'].default_value = LIGHT_FLOOR
        bs.inputs['Roughness'].default_value = 0.22
        bg.inputs[0].default_value = LIGHT_WORLD
        bg.inputs[1].default_value = 0.55
    ng = bpy.data.node_groups.get('COMP_Present_Bloom')
    if ng is None:
        ng = bpy.data.node_groups.new('COMP_Present_Bloom', 'CompositorNodeTree')
        ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
        rl, gl, out = ng.nodes.new('CompositorNodeRLayers'), ng.nodes.new('CompositorNodeGlare'), ng.nodes.new('NodeGroupOutput')
        gl.inputs['Type'].default_value = 'Bloom'
        gl.inputs['Quality'].default_value = 'High'
        gl.inputs['Threshold'].default_value = 1.2
        gl.inputs['Size'].default_value = 0.55
        ng.links.new(rl.outputs['Image'], gl.inputs['Image'])
        ng.links.new(gl.outputs['Image'], out.inputs[0])
    gl = [n for n in ng.nodes if n.type == 'GLARE'][0]
    gl.inputs['Strength'].default_value = bloom
    gl.inputs['Threshold'].default_value = 4.0     # only emissive VFX/eyes bloom, not the lit white plates
    sc.compositing_node_group = ng if (mode == 'dark' and bloom > 0) else None
    sc.render.use_compositing = True


def render_cam(cam, path, res=(900, 600), engine=None, samples=None, transparent=False):
    sc = bpy.context.scene
    if engine:
        sc.render.engine = engine
    if samples and sc.render.engine == 'BLENDER_EEVEE':
        sc.eevee.taa_render_samples = samples
    sc.camera = bpy.data.objects[cam]
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = transparent
    sc.render.image_settings.file_format = 'PNG'
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path
