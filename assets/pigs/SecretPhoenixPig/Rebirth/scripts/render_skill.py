from pathlib import Path
W=Path(__file__).resolve().parent
D=W.parent
exec((W/'studio.py').read_text(encoding='utf-8-sig'))
args=sys.argv[sys.argv.index('--')+1:]
for shot in args:
    key=shot.split(':')[0]
    name='Rebirth • '+key if key in ('Chain','Miss','Single') else 'Phoenix_03'
    sc=B.data.scenes[name]
    B.context.window.scene=sc
    gpu()
    sc.cycles.max_bounces=2
    sc.cycles.use_denoising=True
    sc.render.use_persistent_data=True
    sc.render.resolution_percentage=100
    f=int(shot.split(':')[1])
    size=int(shot.split(':')[2])
    sc.render.resolution_x=size
    sc.render.resolution_y=(size*13//16 if key!='Hover' else size)
    if f:
        sc.frame_set(f)
        sc.cycles.samples=5 if size<900 else 20
        sc.render.image_settings.file_format='PNG'
        sc.render.filepath=str(D/'Preview'/(key+str(f)+'.png'))
        assert B.ops.render.render(scene=name,write_still=True)=={'FINISHED'}
    else:
        sc.cycles.samples=5
        sc.render.image_settings.media_type='VIDEO'
        sc.render.image_settings.file_format='FFMPEG'
        sc.render.ffmpeg.format='MPEG4'
        sc.render.ffmpeg.codec='H264'
        sc.render.ffmpeg.constant_rate_factor='HIGH'
        sc.render.filepath=str(D/'Preview'/('Phoenix_Rebirth_'+key+'.mp4'))
        assert B.ops.render.render(animation=True,scene=name)=={'FINISHED'}
    print('SHOT',shot,flush=True)
