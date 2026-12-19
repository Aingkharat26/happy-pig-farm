def gem(name,x,y,z,w,h,b):
    for depth,factor,mat in [(0,1.31,'Gold'),(-.051,1,'Ruby')]:
        rows=[]
        for shift,a in [(.085,.76),(0,1),(-.044,.76),(-.104,.27)]:
            rows.append([(x+w*factor*a*sin(t),y+shift+depth,z+h*factor*a*cos(t)) for t in angles(4)])
        skin(rings(name+' • '+mat,rows,mat,smooth=False),b,lambda p,i:.12+.63*(i//4)/4+.12*(i%2))

def regalia():
    high=age==3
    existing=set(model.objects)
    if high:
        sun_crown()
    else:
        rows=[]
        for t in angles(84):
            lift=.168*(1-abs(sin(3*t)))**1.44
            z=3.064-.058*cos(t)
            rows.append([(r*sin(t),-1.251-r*cos(t),z+h) for r,h in [(.398,0),(.451,0),(.476,.141),(.501,.177+lift),(.445,.177+lift),(.402,.101)]])
        skin(rings('Royal coronet',rows,'Gold',closed=True),'Head')
        for h in [0,.131]:
            skin(tube('Milled edge',[(.461*sin(q),-1.251-.461*cos(q),3.064+h-.058*cos(q)) for q in angles(56)],.023,'Gold',(0,0,1),8,True),'Head')
        for t in angles(6):
            p=(.501*sin(t),-1.251-.501*cos(t),3.409-.058*cos(t))
            skin(ball('Sun point',p,(.054,)*3,'Gold',12,6),'Head')
        gem('Crown seal',0,-1.733,3.131,.057,.076,'Head')
    # A sloping torc follows the shoulders and dips into a central setting.
    def necklace(q):
        return V((.954*sin(q),-1.311-.733*cos(q),1.652-.537*cos(q)))
    for rad,h,mat in [(.127,0,'Bronze'),(.035,.111,'Gold'),(.035,-.111,'Gold')]:
        skin(tube('Royal torque',[necklace(t)+V((0,0,h)) for t in angles(64)],rad,mat,(0,0,1),10,True))
    for s,side in sides:
        for j in range(3 if high else 1):
            path=vectorpath([(s*.042,-2.07+.041*j,1.155-j*.094),(s*.35,-2.18+.046*j,1.113-j*.045),(s*.72,-1.88,1.345-j*.05),(s*.96,-1.341,1.628-j*.108)],12)
            feather('Embossed gorget'+side,path,.152 if high else .087,'Gold','Body',kind='Gorget',thin=.58)
            scroll=[]
            for t in np.linspace(0,2.17*pi,23):
                a=.107-.012*t
                scroll.append((s*(.364+a*cos(t)),-2.062+.075*cos(t),1.212-j*.091+a*sin(t)))
            line('Filigree'+side,scroll,.018,'Gold','Body')
    if high:
        for s,side in sides:
            for k in range(3):
                path=vectorpath([(s*.034,-2.146,1.02-.084*k),(s*.36,-2.224,1.148-.10*k),(s*.76,-1.904,1.121-.12*k),(s*(1.046-.079*k),-1.565,1.702-.178*k)],15)
                feather('Breastplate'+side,path,.121,'Bronze' if k==1 else 'Gold','Body',kind='Gorget',thin=.72)
                line('Chased edge'+side,[p+V((0,-.059-.013*k,.013*k)) for p in path],.022,'Gold','Body')
    gem('Heart of dawn',0,-2.187,1.141,.223 if high else .145,.257 if high else .172,'Body')

    if high:
        for o in set(model.objects)-existing:
            if 'Head' in o.vertex_groups:continue
            for v in o.data.vertices:
                taper=max(.0,1-abs(v.co.x/scale)*.867)
                v.co.z-=scale*(.107+.298*taper)
                v.co.y+=scale*.096*taper
        for k in range(-3,4):
            u=k/3
            p=vectorpath([(u*.663,-1.783,1.295),(.461*u,-2.116,1.21),(.388*u,-2.12,1.063),(.278*u,-2.14,.899+.16*abs(u))],9)
            feather('Ivory heart',p,.092,'Cream','Body',kind='Ruff',thin=.52)

        # Chased V, alternating recessed bands and raised double scrolls.
        for s,side in sides:
            def raised(name,pts,radius,finish='Gold'):
                path=[(s*x,-2.195-(.039 if name=="Raised edge" else 0)+.515*x*x+(.028 if x>.7 else 0),z) for x,z in pts]
                skin(tube(name+side,path,radius,finish,(0,1,0),6),'Body',kind='Gorget')
            def curve(points,steps=18):
                return [(p.x,p.z) for p in vectorpath([(x,0,z) for x,z in points],steps)]
            for k in (0,1):
                path=curve([(.035,.388+.17*k),(.276,.772+.146*k),(.812,.583+.18*k),(.993,1.365+.113*k)])
                raised('Incised border',path,[.017+.039*sin(pi*j/18)**.75 for j in range(19)],'Bronze')
                raised('Raised edge',[(x,z-.025) for x,z in path],[.007+.021*sin(pi*j/18)**.75 for j in range(19)])
            for k in (0,1):
                scroll=[]
                for t in np.linspace(0,2.44*pi,19):
                    a=(.158-.018*t)*(1-k*.21)
                    scroll.append((.364+.269*k+a*cos(t-2.3),.819+.132*k+a*sin(t-2.3)))
                raised('Acanthus',scroll,[.031-.019*j/18 for j in range(19)])
            raised('Flame onlay',curve([(.266,.828),(.423,1.241),(.816,.819),(.928,1.515)]),[.011+.022*sin(pi*j/18) for j in range(19)])
            for sign in (-1,1):
                line('Gem bezel',[(s*.006,-2.229,.737+sign*.336),(s*.281,-2.216,.737+sign*.005),(0,-2.229,.737-sign*.336)][:2],.022,'Gold','Body')
def face():
    head=sdf('cheeks',['Rose','Peach','Cheek','Cheek'][age],6150)
    def surface(x,z):
        ok,v,_,_=head.ray_cast(V((x,-3.5,z)),V((0,1,0)))
        if not ok:raise ValueError((x,z))
        return v.y
    def skincolor(v,i):
        if age==0:
            return .605-.36*exp(-((abs(v.x)-.678)/.227)**2-((v.z-1.931)/.17)**2)
        if age==1:return .025+.11*max(0,v.z-1.992)
        if age==3:
            plane=2.067+.084*exp(-((abs(v.x)-.549)/.356)**2)-.069*min(1.,max(0.,v.y+1.877))
            return .005+.85*max(0,min(1,(v.z-plane)*1.466))+.239*max(0,min(1,(abs(v.x)-.677)*2.4))+.439*exp(-((abs(v.x)-.545)/.27)**2-((v.z-2.321)/.185)**2)
        return .036+.861*max(0,min(1,(v.z-1.89)*1.51))+abs(v.x)*.092
    for s,side in sides:
        x=s*(.423 if age==3 else .487)
        z=2.284 if age==3 else 2.304
        y=surface(x,z)-.003
        for label,offset,r,m in [
            ('Eye rim',.013,(.206,.113,.238),'Brow'),('Eye white',-.009,(.195,.119,.222),'White'),
            ('Iris',-.043,(.171,.126,.208),'Iris' if age else 'Ink'),('Pupil',-.097,(.116,.081,.153),'Ink')]:
            if age==3 and label=='Eye white':m='Brow'
            if age==3 and label=='Iris':r=(.183,.127,.218)
            eye=ball(label+side,(x,y+offset,z),r,m,20,12)
            for v in eye.data.vertices:
                u=v.co.x-x
                v.co.y+=s*.319*u
                if age==3:
                    v.co.y-=.022
                    v.co.z=z+.857*(v.co.z-z)+s*.292*u
            skin(eye,'Head',lambda p,i:(2.51-p.z)/.42)
        for dx,dz,r in [(-.041,.074,.034),(.06,-.043,.014)]:
            skin(ball('Glimmer'+side,(x+dx,y-(.189 if age==3 else .159)+s*.319*dx,z+dz),(r,.024,r),'White',10,6),'Head')
        path=[]
        for j in range(12):
            t=j/11
            u=s*(.291+.381*t)
            h=2.591+.056*sin(pi*t)+(.157*t-.044 if age>=2 else -.042*t)
            path.append((u,surface(u,h)-.012,h))
        if age!=3:line('Arch'+side,path,[.007+.025*sin(j*pi/11) for j in range(12)],'Brow')
        if age==2:
            for j in range(3):
                root=V((s*(.187+.037*j),-2.169+.081*j,2.378+.057*j))
                end=V((s*((.927 if age==3 else 1.003)-.085*j),-1.694,2.632+.149*j))
                arch=vectorpath([root,(s*.409,-2.216+.062*j,2.625+.041*j),(s*.743,-1.935+.057*j,2.549+.059*j),end],11)
                feather('Flame brow'+side,arch,.077+.013*j,'Saffron' if j==0 else 'Red','Head',kind='FaceVanes' if age==3 else 'Plume',thin=.53)
            line('Kohl'+side,vectorpath([(s*.272,-2.172,2.342),(s*.416,-2.205,2.539),(s*.651,-2.027,2.488),(s*.769,-1.952,2.521)],10),[.009+.026*sin(pi*k/10) for k in range(11)],'Brow')
            for j in range(7):
                root=(s*(.586+.015*j),-1.973+.094*j,1.819+.114*j)
                tip=(s*(1.087+.148*sin(j*.707)),-1.502+.091*j,1.599+.178*j)
                path=vectorpath([root,(s*.733,-2.108+.111*j,1.874+.094*j),(s*.969,-1.843+.121*j,1.512+.138*j),tip],10)
                feather('Temple fan'+side,path,.126,['Cream','Saffron','Ember','Red'][min(3,j//2)],'Head',thin=.51)
        rows=[]
        for j in range(19):
            t=j/18
            if age==3:
                center=V((s*(.659+.741*t),-1.262-.138*t,2.55+.594*t**1.47))
                width=.304*(1-t)**.62+.015+.116*sin(pi*t)
            else:
                center=V((s*(.689+.724*t),-1.191-.196*sin(t*pi),2.597+.174*sin(t*pi*1.66)-.127*t))
                width=.091*(1-t)+.397*sin(pi*t)**.53+.016
            row=[]
            for q in angles(24):
                h=cos(q)
                y=width*(.336*sin(q)-.593*h*h)-.214*t**3
                row.append(center+V((s*(.087*h if age<3 else -.067*h),y,width*h)))
            rows.append(row)
        ear=rings('Folded silk'+side,rows,'Petal')
        skin(ear,'Ear'+side,lambda p,i:.114+.643*abs(cos(i*pi/12))**1.55+.191*(1+sin(i*pi/12)),'Ear')
        if 0<age<3:
            for k in range(3):
                path=[]
                for t in np.linspace(0,1,10):
                    u=s*(.408+.54*t-.053*k)
                    h=1.963+.094*sin(t*pi*2)+(.193-k*.109)*t
                    path.append((u,surface(u,h)-.006,h))
                feather('Painted cheek'+side,path,.028+k*.008,'Saffron' if k!=1 else 'Vermilion','Head',thin=.39)
    # Open smiling mouth, inset against the actual surface.
    def mouth(name,w,start,depth,mat,offset):
        rows=[]
        for j in range(25):
            t=j/12-1
            x=w*t
            h=start+((1.932 if age==3 else 1.822)-start)*t*t-(.014*t**8 if age==3 else 0)
            r=depth*(1-t*t)+.004
            row=[]
            for a in angles(10):
                z=h+r*cos(a)
                row.append((x,surface(x,z)-offset-.017*sin(a),z))
            rows.append(row)
        skin(rings(name,rows,mat),'Head')
    mouth('Joy',.465 if age==3 else .402,1.694 if age<3 else 1.786,.145 if age<3 else .019,'Smile',.012)
    if age<3:mouth('Tongue',.189,1.622,.037,'Tongue',.032)
    if 0<age<3:
        for j in range(-2,3):
            path=[]
            for t in np.linspace(0,1,10):
                x=.146*j*(.65+.34*t)+(.117*sin(t*5.4) if age==1 else 0)
                z=2.609+(.412 if age==1 else .48)*t-.041*abs(j)
                path.append((x,surface(x,z)-.012,z))
            feather('Forelock',path,.056 if age==1 else .104,'Saffron' if j%2 else 'Ember','Head',thin=.17 if age==1 else .67)
    if age==3:countenance()
    skin(head,'Head',skincolor)
    skin(sdf('snout','Nose',2390),'Head',lambda p,i:.78-.762*exp(-(((abs(p.x)-.163)/.084)**2+((p.z-2.035)/.105)**2)**2))

def anatomy():
    if age==3:
        torso=preserve_shape('Pear shaped body')
        torso.data.materials.append(mats['Velvet'])
        contour()
    else:torso=ball('Pear shaped body',(0,.214,1.372),(1.094,1.624,1.097),['Rose','Peach','Cinder','Velvet'][age],40,24)
    skin(torso,'Body',lambda v,i:.506+.08*v.z if age==0 else .058+.873*(v.z-.274)/2.195)
    face()
    for s,side in sides:
        for d,title in [(-1,'Fore'),(1,'Hind')]:
            x,y=s*.628,d*.941+.105
            bone=title+side
            rows=[]
            for z,r in [(.134,.171),(.214,.204),(.358,.214),(.508,.251),(.707,.297),(.943,.332),(1.059,.345),(1.226,.284),(1.385,.142)]:
                rows.append([(x+r*cos(t),y+d*.071*(z-.32)+1.18*r*sin(t),z) for t in angles(20)])
            skin(rings('Hock '+bone,rows,['Rose','Peach','Cinder','Velvet'][age]),bone,lambda p,i:.447+.117*p.z if age==0 else .052+.419*p.z)
            for toe in (-1,1):
                rows=[]
                for z,r in [(0,.088),(.013,.107),(.074,.111),(.167,.107),(.234,.067)]:
                    rows.append([(x+toe*.105+r*cos(q),y-.091+.33*z+1.98*r*sin(q),z) for q in angles(14)])
                skin(rings('Cloven hoof '+bone,rows,'Shoe'),bone,lambda p,i:.17+p.z*2.67)
        if age:
            for patch in range(3 if age<3 else 0):
                for j in range(4):
                    path=[]
                    for t in np.linspace(0,1,12):
                        az=-.86+patch*.836+.595*t
                        el=.18+.55*(patch==1)+.133*j+.153*sin(t*5.1)+.201*t
                        path.append((1.103*s*cos(el)*cos(az),.214+1.637*cos(el)*sin(az),1.372+1.11*sin(el)))
                    feather('Fire brush'+side,path,.081,['Red','Ember','Vermilion','Saffron'][j],'Body',(s,0,0),'Markings',thin=.19 if age==1 else .47)
    if age<2:
        path=[(0,1.566,1.699),(0,1.765,1.745),(.096,1.924,1.773)]
        for a in np.linspace(0,2.55*pi,47):
            r=.291-.028*a
            path.append((.19+.697*r*sin(a),2.003+.717*r*sin(a),2.083-r*cos(a)))
        line('Piglet curl',path,list(np.linspace(.095,.054,len(path))),'Rose','Tail',(.71,-.7,0))
        skin(ball('Curl tip',path[-1],(.054,)*3,'Rose',10,6),'Tail')
    else:plumage()
    if age in [0,3]:regalia()
    if age==3:coat(torso)
