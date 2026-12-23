"""Caja: bandeja con papel (box_tray.png), tapa cerrada en grande (box_closed.png) y secuencia de la tapa (lid_XX.png)."""
import sys,os,time;sys.path.insert(0,sys.argv[1]);from core import *
tex,out,what=sys.argv[2],sys.argv[3],sys.argv[4];Q=float(sys.argv[5]) if len(sys.argv)>5 else 1
W=1.20;Hh=.27;T=.022
DN=(2,1) if what.startswith('lid') else (9,5)  # la tapa en movimiento no necesita tanto detalle
def img_mat(name,path,rough=.62,bump=.12,edge=None,tint=1.0,sss=0):
    m=bpy.data.materials.new(name);m.use_nodes=True;N=m.node_tree.nodes;L=m.node_tree.links;b=next(n for n in N if n.type=='BSDF_PRINCIPLED')
    t=N.new('ShaderNodeTexImage');t.image=bpy.data.images.load(path);t.interpolation='Cubic';u=N.new('ShaderNodeUVMap');u.uv_map='uv';L.new(u.outputs[0],t.inputs[0])
    # fibra del cartón y leve desgaste
    c=N.new('ShaderNodeTexCoord');n=N.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=3.2;n.inputs['Detail'].default_value=DN[0];L.new(c.outputs['Object'],n.inputs['Vector'])
    r=N.new('ShaderNodeMapRange');r.inputs[1].default_value=.3;r.inputs[2].default_value=.7;r.inputs[3].default_value=.93*tint;r.inputs[4].default_value=1.0*tint;L.new(n.outputs['Fac'],r.inputs[0])
    x=N.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';x.inputs[0].default_value=1;L.new(t.outputs[0],x.inputs[6]);L.new(r.outputs[0],x.inputs[7]);L.new(x.outputs[2],b.inputs['Base Color'])
    f=N.new('ShaderNodeTexNoise');f.inputs['Scale'].default_value=140;f.inputs['Detail'].default_value=DN[1];L.new(c.outputs['Object'],f.inputs['Vector']);bb=N.new('ShaderNodeBump');bb.inputs['Strength'].default_value=bump;bb.inputs['Distance'].default_value=.004;L.new(f.outputs['Fac'],bb.inputs['Height']);L.new(bb.outputs[0],b.inputs['Normal'])
    b.inputs['Roughness'].default_value=rough;b.inputs['Specular IOR Level'].default_value=.35
    if sss: b.inputs['Subsurface Weight'].default_value=sss;b.inputs['Subsurface Scale'].default_value=.02
    return m
def panel(name,P,uv,mt):
    o=mesh(name,P,grid_faces(P.shape[0],P.shape[1]),mat=mt);me=o.data;l=me.uv_layers.new(name='uv');vi=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',vi);l.data.foreach_set('uv',uv.reshape(-1,2)[vi].astype(np.float32).ravel());return o
def sheet(name,x0,x1,y0,y1,z,mt,n=120,warp=.006,seed=1,flip=False,crumple=0):
    X,Y=np.meshgrid(np.linspace(x0,x1,n),np.linspace(y0,y1,n),indexing='ij');p=np.stack([X,Y,0*X],-1);Z=z+warp*fbm(p,.6,2,seed);U=np.stack([(X-x0)/(x1-x0),(Y-y0)/(y1-y0)],-1)
    return panel(name,np.stack([X,Y,Z],-1),U,mt)
def boxslab(name,size,loc,mt,bev=.006):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name;o.scale=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    b=o.modifiers.new('b','BEVEL');b.width=bev;b.segments=3;o.data.materials.append(mt);return o
def build(sc_tray=False):
    kraft=mat('kraft',color=tuple(hexc('#CDA87E')),rough=.82,bump=.35,bump_scale=60,spec=.25);cream=mat('crema',color=tuple(hexc('#F1E7D6')),rough=.66,bump=.15,bump_scale=90,spec=.3)
    lidm=img_mat('tapa',tex+'/lid.png',rough=.50);inn=img_mat('interior',tex+'/inner.png',rough=.85,bump=.3);pap=img_mat('papel',tex+'/paper.png',rough=.48,bump=.05,sss=.15)
    tray=[boxslab('piso',(2*W,2*W,T),(0,0,T/2),kraft)]
    for sx,sy in ((1,0),(-1,0),(0,1),(0,-1)):
        s=(T,2*W,Hh) if sx else (2*W-T*2,T,Hh);tray.append(boxslab('pared',s,(sx*(W-T/2),sy*(W-T/2),Hh/2),kraft))
        s2=(.0035,2*W+.004,Hh-.012) if sx else (2*W+.004,.0035,Hh-.012);tray.append(boxslab('cara',s2,(sx*(W+.001),sy*(W+.001),Hh/2-.004),cream,.001))
    # doblez superior de las paredes (cartón doble)
    for sx in (1,-1): tray.append(boxslab('doblez',(T*1.5,2*W-.10,T*.6),(sx*(W-T*1.6),0,Hh-T*.2),kraft,.005))
    for sx in (1,-1):
        for sy in (1,-1): tray.append(boxslab('orejilla',(.26,T*.8,Hh-.05),(sx*(W-.18),sy*(W-T*2.1),Hh/2),kraft,.004))
    # papel antigrasa arrugado que sube por las esquinas
    n=420;a=W-T*2.2;g=np.linspace(-1.19,1.19,n);X,Y=np.meshgrid(g,g,indexing='ij');c,s=np.cos(.03),np.sin(.03);Xr=(X*c-Y*s);Yr=(X*s+Y*c);p=np.stack([X,Y,0*X],-1)
    cr=ridged(p,1.6,4,5);cr2=ridged(p+3,3.4,3,9);edge=np.maximum(np.abs(X),np.abs(Y));Z=T+.012+.030*(cr-.5)*ss(.55,1.05,edge)+.010*(cr2-.5)+.004*fbm(p,9,3,2)+(.13+.05*fbm(p,2.2,2,14))*ss(1.02,1.17,np.maximum(np.abs(Xr),np.abs(Yr)))
    q=np.stack([np.clip(Xr,-a,a),np.clip(Yr,-a,a),np.maximum(Z,T+.002)],-1);tray.append(panel('papel',q,np.stack([(X+1.19)/2.38,(Y+1.19)/2.38],-1),pap))
    # tapa
    piv=bpy.data.objects.new('bisagra',None);bpy.context.scene.collection.objects.link(piv);piv.location=(0,W,Hh+T);L=W+.012
    lid=[sheet('sup',-L,L,-L,L,Hh+T*2,lidm,seed=2),sheet('inf',-L,L,-L,L,Hh+T,inn,seed=2)]
    # interior: el texto se lee desde el centro con la tapa abierta
    me=lid[1].data;uv=me.uv_layers['uv'];a=np.empty(len(me.loops)*2,np.float32);uv.data.foreach_get('uv',a);a=1-a;a[0::2]=1-a[0::2];uv.data.foreach_set('uv',a)
    me.flip_normals()
    for sx,sy in ((1,0),(-1,0),(0,1),(0,-1)):
        s=(T*.55,2*L,T) if sx else (2*L,T*.55,T);lid.append(boxslab('canto',s,(sx*L,sy*L,Hh+T*1.5),kraft,.004))
    fl=Hh-.03;lid.append(boxslab('solapa',(2*L-.10,T,fl),(0,-L+T*.2,Hh+T-fl/2),cream,.006))
    for sx in (1,-1): lid.append(boxslab('solapita',(T*.9,.62,fl*.92),(sx*(L-T*2.0),-L+.37,Hh+T-fl/2),kraft,.006))
    M=piv.matrix_world.copy()
    bpy.context.view_layer.update()
    for o in lid: o.parent=piv;o.matrix_parent_inverse=piv.matrix_world.inverted()
    return tray,lid,piv
def camera(wide,tall,yc,res,lens_z=9.0):
    s=bpy.context.scene;s.render.resolution_x,s.render.resolution_y=res;c=cam((0,0,lens_z),(0,0,0),lens=36*lens_z/max(wide,tall));c.rotation_euler=(0,0,0);c.data.shift_y=yc/max(wide,tall)
def ground():
    o=mesh('suelo',[[-9,-9,0],[9,-9,0],[9,9,0],[-9,9,0]],[[0,1,2,3]],mat=mat('s',color=(.02,.018,.016),rough=.7));o.is_shadow_catcher=True;return o
reset(36);kitchen_light();tray,lid,piv=build();ground();os.makedirs(out,exist_ok=True)
Wd,Td,Yc=3.7,4.3,.57
if what=='tray':
    for o in lid: o.hide_render=True
    camera(Wd,Td,Yc,(int(1480*Q),int(1720*Q)));render(out+'/box_tray.png')
elif what=='closed':
    camera(2.9,2.9,0,(int(1800*Q),int(1800*Q)));render(out+'/box_closed.png')
elif what.startswith('lid'):
    # tapa sola (color) y su sombra aparte en baja, para poder suavizarla al abrir
    a,b=map(int,what[3:].split('-'));sc=bpy.context.scene;bpy.data.objects['fill'].data.energy*=2.6;bpy.context.scene.world.node_tree.nodes['Background'].inputs[1].default_value=.75
    for o in tray: o.is_shadow_catcher=True
    disc=mesh('pz',np.stack([np.cos(np.linspace(0,2*np.pi,65)[:-1]),np.sin(np.linspace(0,2*np.pi,65)[:-1]),np.full(64,.09)],-1),[[0,i,i+1] for i in range(1,63)],mat=mat('p',color=(.6,.4,.2),rough=.6));disc.is_shadow_catcher=True;gr=bpy.data.objects['suelo']
    for f in range(a,b+1):
        if os.path.exists(f'{out}/lidc_{f:02d}.png'): continue
        t=time.time();piv.rotation_euler=(-math.radians(99*f/25),0,0);hi=f in (0,25)
        for o in tray+[disc,gr]: o.hide_render=True
        k=Q*(1.0 if hi else .75);camera(Wd,Td,Yc,(int(1480*k),int(1720*k)));sc.cycles.samples=30 if hi else 14;render(f'{out}/lidc_{f:02d}.png')
        for o in tray+[disc,gr]: o.hide_render=False
        camera(Wd,Td,Yc,(370,430));sc.cycles.samples=12;render(f'{out}/lids_{f:02d}.png');print('LISTO',f,round(time.time()-t),flush=True)
