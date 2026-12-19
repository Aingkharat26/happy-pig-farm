from pathlib import Path
import numpy as np
from skimage.measure import marching_cubes

def form(p, r, exponent=2):
    return ((abs((x-p[0])/r[0])**exponent + abs((y-p[1])/r[1])**exponent + abs((z-p[2])/r[2])**exponent)**(1/exponent)-1)*min(r)

def blend(a,b,k):
    return np.minimum(a,b)-np.maximum(0,k-abs(a-b))**2/(4*k)

def save(name, field):
    points, faces, _, _=marching_cubes(field,0,allow_degenerate=False)
    points=points*(x[1,0,0]-x[0,0,0])+[x.min(),y.min(),z.min()]
    np.savez(Path(__file__).with_name(name+'.npz'),v=points,f=faces)
    print(name,len(faces))

x,y,z=np.ogrid[-1.25:1.25:.027,-2.6:.1:.027,.84:3.45:.027]
head=form((0,-1.21,2.16),(1.008,.914,1.018))
for s in [-1,1]:
    head=blend(head,form((s*.513,-1.585,1.924),(.503,.548,.484)),.193)
head=blend(head,form((0,-1.715,1.78),(.696,.505,.515)),.211)
head=blend(head,form((0,-1.975,2.01),(.47,.396,.344)),.15)
save('cheeks',head)
x,y,z=np.ogrid[-.59:.6:.009,-2.72:-1.97:.009,1.61:2.43:.009]
nose=form((0,-2.357,2.027),(.403,.235,.273),2.45)
for s in [-1,1]:
    nose=-blend(-nose,form((s*.163,-2.59,2.035),(.082,.139,.109)),.023)
save('snout',nose)
