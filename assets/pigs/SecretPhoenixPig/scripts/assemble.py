assets=[]
for age,name in enumerate(forms):
    scale=sizes[age]
    scene(name)
    if age==3:import_current()
    model=group(name)
    socketcol=group(name+' • Mounts')
    rig=original_rig() if age==3 else skeleton()
    anatomy()
    mounts=markers()
    actions={clip:animate(rig,age,clip,name+' • '+clip) for clip in loops[age]}
    play(rig,next(iter(actions.values())))
    stage(age,views=True)
    sc.frame_end=48
    sc.frame_set(1)
    assets.append((sc,model,rig,actions,mounts))
    print('FORM',name,len(model.objects),sum(len(o.data.loop_triangles) for o in model.objects if o.type=='MESH'),flush=True)
    if 'coat' in args and age==3:
        testrig=rig.copy()
        testrig.animation_data_clear()
        model.objects.link(testrig)
        animate(testrig,3,'Transform','Transform_To_03')
        B.data.objects.remove(testrig,do_unlink=True)
        sc.frame_set(10)
        B.ops.wm.save_as_mainfile(filepath=str(W/'coat.blend'),compress=True)
    if 'test' in args:
        render(W/('form%d.png'%age),1,600,8)
        if age>=2:render(W/('wing%d.png'%age),12,512,6)
if 'test' not in args and 'coat' not in args:module('scenes')
