# The lower half contains material ramps, the upper half is twelve vane variants and four ruff variants.
texsize=2048
diffuse=np.ones((texsize,texsize,4),dtype=np.float32)
diffuse[:1024,:,:]=np.repeat(pixels,2,axis=1)
normal=np.ones_like(diffuse)
normal[:,:,:2]=.5
vv,uu=np.mgrid[0:256,0:512].astype('f')
u=uu/511
v=vv/255*2-1
for tile in range(16):
    col=tile%4
    row=tile//4
    bend=v+.074*np.sin(5*u+.25*col)-.049
    flow=u-.265*np.abs(bend)+.049*np.sin(7*u+col+v)
    filaments=.38*np.sin(154*flow)+.36*np.cos(246*flow+.5*v)+.26*np.sin(369*flow)
    ridge=np.exp(-(bend/.045)**2)
    fringe=np.exp(-((np.abs(bend)-.876)/.112)**2)
    shaft=np.exp(-(bend/.191)**2)
    positions=np.clip(.014+u**1.22*(.904+.048*col)-.17*v*v+.056*np.sin(9*flow)+.041*filaments+.158*shaft+.132*ridge,.0,1)
    if row<=2:
        positions=np.clip(positions+(.105+.041*col)*np.clip((u-.563)/.413,0,1)**1.36,0,1)
    palette=[
        ['510919','8d111a','c2260d','ee5410','ff9712','ffdd59'],
        ['48081c','711021','a11c16','cf390f','f8640e','ffc439'],
        ['561023','861421','c22e13','de3510','ee5b11','ffc036'],
        ['a65122','c47b34','d39854','efb86e','ffe4a6','fff2cd']][row]
    x0=col*512
    y0=1024+row*256
    block=diffuse[y0:y0+256,x0:x0+512]
    for k in range(3):
        colors=[int(h[k*2:k*2+2],16)/255 for h in palette]
        block[:,:,k]=np.clip(np.interp(positions,np.linspace(0,1,len(palette)),colors)*(.938+filaments*.117-.267*fringe)+ridge*.099,0,1)
    height=.25*filaments+ridge*2.02-.6*fringe+.34*shaft
    dy,dx=np.gradient(height)
    N=np.dstack([-dx,-dy,np.ones_like(dx)])
    N/=np.linalg.norm(N,axis=2)[:,:,None]
    normal[y0:y0+256,x0:x0+512,:3]=.5+.5*N
def packed_image(name,data,linear=False):
    im=B.data.images.new(name,width=texsize,height=texsize,alpha=False)
    if linear:im.colorspace_settings.name='Non-Color'
    im.pixels.foreach_set(data.ravel())
    im.filepath_raw=str(D/'Textures'/(name+'.png'))
    im.file_format='PNG'
    im.save()
    im.pack()
    return im
atlas=packed_image('Phoenix_Atlas',diffuse)
normalmap=packed_image('Phoenix_Normal',normal,True)
for name,m in mats.items():
    nt=m.node_tree
    t=next(n for n in nt.nodes if n.type=='TEX_IMAGE')
    t.image=atlas
    if name in ['Gold','Bronze']:
        bs(m).inputs['Roughness'].default_value=.237
        bs(m).inputs['Metallic'].default_value=.786
    elif name=='Nose':
        bs(m).inputs['Roughness'].default_value=.323
        bs(m).inputs['Coat Weight'].default_value=.14
    elif name=='Ruby':
        bs(m).inputs['Emission Strength'].default_value=.11
        bs(m).inputs['Coat Weight'].default_value=.41
    elif name not in ['White','Ink','Iris']:
        bs(m).inputs['Sheen Weight'].default_value=.115
        bs(m).inputs['Roughness'].default_value=.484
        t=nt.nodes.new('ShaderNodeTexImage')
        t.image=normalmap
        t.location=(-608,-240)
        bump=nt.nodes.new('ShaderNodeNormalMap')
        bump.location=(-275,-261)
        bump.inputs['Strength'].default_value=.526
        nt.links.new(t.outputs[0],bump.inputs['Color'])
        nt.links.new(bump.outputs[0],bs(m).inputs['Normal'])
del diffuse,normal

def vane_uv(o,rows,tile):
    uv=o.data.uv_layers.active.data
    for loop in o.data.loops:
        i=loop.vertex_index
        t=min(1,i//8/(rows-1))
        if i==rows*8:t=0
        b=.5+.464*cos(i*pi/4) if i<rows*8 else .5
        uv[loop.index].uv=((tile%4+.021+.957*t)/4,.5+(tile//4+b)/8)
