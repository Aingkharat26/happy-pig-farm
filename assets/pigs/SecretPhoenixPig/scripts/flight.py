def weights(names,x):
    t=min(.99999,max(0.,x))*2
    j=int(t)
    if t-j<.01:return [(names[j],1)]
    if t-j>.99:return [(names[j+1],1)]
    return [(names[j],1-t+j),(names[j+1],t-j)]

def span():
    return 1.683 if age==2 else 3.21

def wingpoint(s,t):
    return V((s*(.774+span()*t),-.213+.979*t,1.822+span()*(.77*t+.15*t*t)))

def plumage():
    for s,side in sides:
        bones=[n+side for n in ('WingBase','WingMid','WingTip')]
        def bind(p,i):
            return weights(bones,((abs(p.x)-.774)/span()-.161)*1.36)
        # Graduated primaries, secondaries and two banks of overlapping coverts.
        edge=[(.82,1.026),(.993,.971),(1.126,.844),(1.202,.704),(1.244,.539),(1.217,.366),(1.154,.203),(1.067,.064),(.949,-.078),(.807,-.182),(.651,-.239),(.486,-.263)]
        for row,count in enumerate([12,11,9,7]):
            for j in range(count):
                u=j/(count-1)
                dx,dz=edge[round(u*11)]
                L=span()*[1,.765,.537,.355][row]
                root=V((s*(.797+.233*(1-u)+.016*row),-.034-.106*row+.31*u+.012*(j%2),1.737+.508*(1-u)-.043*row))
                tip=V((s*(.841+dx*L),-.13-.211*row+.027*(j%2)+L*(.332+.215*u),1.847+L*dz+.04*sin(17*u+row)))
                p1=root+V((s*L*(.283-.138*u),-.213+.126*u,L*(.049-.414*u)))
                p2=tip-V((s*L*(.049+.373*u),.268*L,L*(.331-.336*u)))
                if age==3:
                    shift=.065+.042*row+.035*sin(j*2.13)
                    if row==0:
                        tip.z+=.151+.221*(1-u)+.094*sin(2.276*j)
                        tip.x+=s*(.061*sin(j*2.72)-.119*(1-u))
                        p2.z-=.239*(1-.81*u)
                        p2.x+=s*.197*(1-u)
                    if row==1 and j==1:
                        shift-=.037
                        p2.z-=.047
                    root.y+=shift
                    p1.y+=shift
                    if row==1:
                        root.z+=.012*(j%3)
                        p1.z+=.043*sin(j*1.43)
                        p2.y+=.071*sin(j*1.7)
                    if row:
                        p2.y-=.116
                        tip.y-=.232
                    if row in [1,2]:
                        base=root+V((0,.054,.007))
                        backpath=vectorpath([base,p1+V((0,.201+.063*row,.093)),p2+V((0,.619+.316*row,.115)),tip+V((-s*.129,.588+.249*row,.082))],10)
                        feather('Dorsal fan %d %02d%s'%(row,j,side),backpath,L*(.119+.019*row),'Garnet' if row==1 else ('Red' if j%3 else 'Ember'),bind,kind='Wing'+side,thin=.218)
                path=vectorpath([root,p1,p2,tip],12)
                paint=['Flame' if j%3 else 'Ember','Garnet' if j%2 else 'Red','Vermilion' if j%2 else 'Ember','Garnet'][row]
                feather('Flight %d %02d%s'%(row+1,j,side),path,L*(.087+.019*row+(.008*cos(j*2.714)+.013*row if age==3 else 0)),paint,bind,kind='Wing'+side,lit=row==0,thin=.264)
        for j in range(6):
            t=j/5
            path=vectorpath([(s*.842,-.181-.118*t,1.794+.078*t),(s*1.046,-.299-.138*t,1.784+.194*t),(s*1.215,-.282-.143*t,1.69+.505*t),(s*(1.522-.215*t),-.354-.191*t,1.706+.786*t)],9)
            if age==3:
                for k,p in enumerate(path):p.y-=.012*(j%2)+.009*t*k
            feather('Mantle'+side,path,.144,'Saffron' if j==5 else 'Red',bind,kind='Wing'+side)
        for j in range(6):
            t=j/5
            path=vectorpath([(s*(.382+.464*t),-1.643+.369*t,1.544+.353*t),(s*.449,-1.796+.327*t,1.453+.25*t),(s*.291,-1.951+.347*t,1.172+.117*t),(s*(.021+.55*t),-1.815+.18*t,.895+.256*t)],9)
            feather('Ruff'+side,path,.148,'Cream' if age==3 else 'Saffron','Body',kind='Ruff',thin=.482)
    if age==3:
        fire_train()
        return
    for j in range(-5,6):
        t=j/5
        L=(2.354 if age==2 else 3.67)*(1-.377*abs(t))
        root=V((.174*t,1.369,1.802-.204*abs(t)))
        p1=root+V((.57*t,L*.61,.32-.075*(j%2)))
        p2=root+V((t*.85,L*.565,-2.15 if age==2 else -3.86))
        tip=root+V((t*1.396+.329,L,-1.032+.537*abs(t) if age==2 else -2.105+1.11*abs(t)))
        def train(p,i):
            return weights(['Tail','TailMid','TailTip'],min(1,i//8/15))
        feather('Streamer %02d'%(j+6),vectorpath([root,p1,p2,tip],15),.259 if age==2 else .339,'Flame' if j%2==0 else 'Garnet',train,(0,0,1),'Train',True,.31)
    for j in range(-3,4):
        t=j/3
        path=vectorpath([(.198*t,1.31,1.926),(.459*t,2.19,2.397),(.691*t,2.35,1.69),(.91*t,2.874-.56*abs(t),1.213+.265*abs(t))],10)
        feather('Coverts',path,.217,'Ember' if j%2 else 'Red',lambda p,i:weights(['Tail','TailMid','TailTip'],min(.59,i//8/18)),(0,0,1),'Train')
