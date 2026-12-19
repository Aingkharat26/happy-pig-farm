def edge_fire(o,meshes,start,end):
    rng=random.Random(3706)
    vanes=[ob for ob in meshes if ob.name.startswith(('Streamer','Flight 1 '))]
    tail=[ob for ob in vanes if ob.name.startswith('Streamer') and 'tier 0' in ob.name]
    for f in range(start,end+1,2):
        sc.frame_set(f)
        graph=B.context.evaluated_depsgraph_get()
        for k in range(8):
            source=rng.choice(tail if k<=1 else [v for v in vanes if v.name.startswith('Flight 1')])
            ev=source.evaluated_get(graph)
            point=ev.matrix_world@ev.data.vertices[-1].co
            sign=1 if point.x>0 else -1
            drift=V((rng.uniform(.13,.581)*sign,rng.uniform(.02,.37),rng.uniform(.59,1.147)))
            if k==0 and (f-start)%4==0:
                particle(fx['Feather_Trail'],point,(sign*1.09,.54,-.45),f,16,.509,True)
            particle(fx['Sparks'],point,drift*1.72,f,13,rng.uniform(.017,.053))
            if k>=4:continue
            curl=rng.uniform(.5,1.3)
            path=[(sign*(.139*sin(t*6.328)*curl+t*.377),.087*t,t*.953*curl) for t in np.linspace(0,1,14)]
            core=sheet('Inner gold',[V(p)*.68+V((0,-.014,0)) for p in path],.047,hot,fx['Body_Aura'],(0,-1,0))
            pulse(core,[(f-1,0),(f+1,.701),(f+5,.441),(f+8,0)])
            keys(core,'location',[(f,point),(f+8,point+drift*.377)])
            wisp=sheet('Solar fringe',path,.108 if k else .138,amber if k%2 else scarlet,fx['Body_Aura'],(0,-1,0))
            pulse(wisp,[(f-1,0),(f+2,.926),(f+7,.338),(f+10,0)])
            keys(wisp,'location',[(f,point),(f+10,point+drift*.651)])
