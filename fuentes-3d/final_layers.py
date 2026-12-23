"""Capas finales de la pizza: base (con salsa / blanca) y cada ingrediente, crudo y horneado. Exporta color, ids y altura."""
import sys,os,time;sys.path.insert(0,sys.argv[1]);from tops import *
out=sys.argv[2];jobs=sys.argv[3].split(',');RES=1280;SC=2.30;HR=512
os.makedirs(out,exist_ok=True);cache=sys.argv[1]+'/../cache'
def px(V,res): return ((V[:,0]/SC+.5)*res).astype(int),((.5-V[:,1]/SC)*res).astype(int)
def splat(V,res):
    z=np.zeros(res*res,np.float32);x,y=px(V,res);k=(x>=0)&(x<res)&(y>=0)&(y<res);np.maximum.at(z,y[k]*res+x[k],V[k,2]);return z.reshape(res,res)
def verts(o):
    a=np.empty(len(o.data.vertices)*3,np.float32);o.data.vertices.foreach_get('co',a);return a.reshape(-1,3)
for j in jobs:
    name,b=j.split(':');b=int(b)
    if os.path.exists(f'{out}/{name}_{b}.png'): continue
    t=time.time();base=name.startswith('base');sauce=0 if name=='baseblanca' else 1
    reset(56 if base else 26,(RES,RES));kitchen_light();cam_top(SC);d=cached(b,sauce,1 if base else .6,cache);o=d.obj(dough_mat() if base else mat('simple',color=(.45,.20,.10),rough=.75,spec=.2));np.savez_compressed(f'{out}/h_{name}_{b}.npz',h=splat(d.P.reshape(-1,3),HR)) if base else None
    if not base:
        o.is_shadow_catcher=True;mats();ps=TOPS[name](b,d.H);idm=np.zeros((RES,RES),np.uint8);zz=np.full((RES,RES),-1,np.float32);hh=np.zeros((HR,HR),np.float32)
        for i,p in enumerate(ps):
            V=verts(p);s=splat(V,RES);m=s>zz;m&=s>0;idm[m]=i+1;zz[m]=s[m];hh=np.maximum(hh,splat(V,HR))
        np.savez_compressed(f'{out}/i_{name}_{b}.npz',id=idm,h=hh,c=np.array([verts(p)[:,:2].mean(0) for p in ps]))
    render(f'{out}/{name}_{b}.png');print('LISTO',j,round(time.time()-t),flush=True)
