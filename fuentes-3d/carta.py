"""Las cuatro pizzas de la carta, renderizadas completas (los toppings se apoyan sobre el queso). Y la toma macro."""
import sys,os,time;sys.path.insert(0,sys.argv[1]);import tops;from tops import *
out=sys.argv[2];jobs=sys.argv[3].split(',');Q=float(sys.argv[4]) if len(sys.argv)>4 else 1;cache=sys.argv[1]+'/../cache';os.makedirs(out,exist_ok=True)
REC=dict(margarita=(1,['mozzarella','albahaca','aji']),pepperoni=(1,['mozzarella','pepperoni','miel']),quesos=(0,['mozzarella','gorgonzola','parmesano','cabra']),fugazzeta=(0,['mozzarella','cebolla','oregano']))
def over(H,objs,n=640,E=1.15):
    g=np.zeros(n*n,np.float32)
    for o in objs:
        a=np.empty(len(o.data.vertices)*3,np.float32);o.data.vertices.foreach_get('co',a);a=a.reshape(-1,3);x=((a[:,0]/E+1)*.5*(n-1)).round().astype(int).clip(0,n-1);y=((a[:,1]/E+1)*.5*(n-1)).round().astype(int).clip(0,n-1);np.maximum.at(g,x*n+y,a[:,2])
    from scipy.ndimage import maximum_filter,gaussian_filter
    g=gaussian_filter(maximum_filter(g.reshape(n,n),3),.8)
    def H2(x,y):
        x=np.asarray(x);y=np.asarray(y);u=(x/E+1)*.5*(n-1);v=(y/E+1)*.5*(n-1);h=map_coordinates(g,[u.ravel(),v.ravel()],order=1).reshape(u.shape);return np.maximum(H(x,y),h)
    return H2
def pizza(rec,q):
    sauce,L=REC[rec];d=cached(1,sauce,q,cache);objs=[d.obj(dough_mat())];mats();H=d.H
    for n in L:
        o=TOPS[n](1,H);objs+=o
        if n in('mozzarella','gorgonzola'): H=over(H,o)
    return objs
for j in jobs:
    t=time.time();q=1 if Q>=.9 else .5
    if os.path.exists(f'{out}/{j}.png'): continue
    if j.startswith('macro'):
        rec=j.split('_')[1];reset(int(80 if Q>=.9 else 40),(int(2200*Q),int(1240*Q)),transparent=False);world(.10,(1,.80,.62),(.05,.04,.035));area((-2.6,3.2,2.0),(0,0,0),1.5,300,(1,.74,.46),1.0,name='contra');area((2.8,1.2,2.6),(0,0,0),1.8,110,(1,.86,.70),name='lado');area((-1.0,-3.4,2.8),(0,0,0),2.2,42,(1,.9,.8),name='frente')
        pizza(rec,q);m=mat('piedra',color=tuple(hexc('#2A2420')),rough=.42,bump=.5,bump_scale=7);mesh('mesa',[[-9,-9,0],[9,-9,0],[9,9,0],[-9,9,0]],[[0,1,2,3]],mat=m)
        c=cam((.42,-2.35,1.22),(-.02,-.22,.06),lens=50);from mathutils import Vector
        c.data.dof.use_dof=True;c.data.dof.focus_distance=(Vector((.12,-.72,.10))-c.location).length;c.data.dof.aperture_fstop=.42
    else: reset(40 if Q>=.9 else 24,(int(1480*Q),int(1480*Q)));kitchen_light();cam_top(2.2);pizza(j,q)
    render(f'{out}/{j}.png');print('LISTO',j,round(time.time()-t),flush=True)
