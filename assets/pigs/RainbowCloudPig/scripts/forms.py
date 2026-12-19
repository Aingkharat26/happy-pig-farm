from skimage.measure import marching_cubes
import numpy as np
from pathlib import Path
path=Path(__file__).parent
def grid(box,h):
 global x,y,z
 x,y,z=np.ogrid[tuple(slice(a,b,h) for a,b in box)]
def ball(a,b,c,r,s,t,n=2):
 return ((abs((x-a)/r)**n+abs((y-b)/s)**n+abs((z-c)/t)**n)**(1/n)-1)*min(r,s,t)
def union(a,b,k):
 return np.minimum(a,b)-np.maximum(k-abs(a-b),0)**2/(4*k)
def write(name,d):
 h=x[1,0,0]-x[0,0,0]
 v,f,_,_=marching_cubes(d,0,allow_degenerate=False)
 v=v*h+[x[0,0,0],y[0,0,0],z[0,0,0]]
 np.savez(path/(name+'.npz'),v=v,f=f)
 print(name,len(f),v.min(0),v.max(0))
grid([(-2,2),(-2.3,2.2),(.25,3.4)],.033)
d=ball(0,.15,1.62,1.30,1.55,.99)
def puff(*args,k=.109):
 global d
 d=union(d,ball(*args),k)
puff(0,-.955,1.75,1.075,.905,.955,k=.19)
puff(0,-1.05,2.39,.653,.646,.506,k=.16)
puff(0,-1.02,1.25,.755,.734,.605,k=.14)
puff(0,-.47,2.48,.72,.71,.54)
puff(0,.55,2.31,.82,.76,.53)
puff(0,1.13,1.78,.87,.73,.81)
for i in [-1,1]:
 puff(i*.781,-1.187,1.43,.56,.61,.58,k=.14)
 puff(i*.74,-.934,2.095,.518,.565,.545,k=.141)
 puff(i*1.064,-.47,1.76,.484,.55,.54)
 puff(i*1.24,.065,1.54,.53,.556,.544,k=.112)
 puff(i*1.02,.27,1.145,.54,.67,.51)
 puff(i*1.17,.85,1.625,.459,.58,.61)
 puff(i*.79,.82,2.095,.61,.63,.59)
 puff(i*.669,1.27,1.38,.615,.57,.62)
 puff(i*.964,-.602,1.174,.492,.529,.488)
 puff(i*.82,-.087,2.333,.506,.52,.469)
 puff(i*.46,1.1,2.13,.491,.62,.56)
 puff(i*.48,.42,.948,.66,.79,.39)
write('puff',d)
grid([(-.65,.65),(-2.42,-1.39),(1,2)],.011)
d=ball(0,-1.865,1.565,.493,.302,.333,2.48)
for i in [-1,1]:
 d=-union(-d,ball(i*.196,-2.165,1.585,.09,.128,.125),.027)
write('nose',d)
