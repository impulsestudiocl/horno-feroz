"""Interior del horno a leña: cúpula y piso de ladrillo, leña y brasas. Placas por grupo de luz para animar el parpadeo."""
import sys,os,time;sys.path.insert(0,sys.argv[1]);from core import *
from mathutils import Vector,Matrix,Euler
out=sys.argv[2];modo=sys.argv[3];Q=float(sys.argv[4]) if len(sys.argv)>4 else 1;os.makedirs(out,exist_ok=True)
RD=3.35;FX,FY=-1.55,1.35
CAM=(0.0,-4.55,3.15);TGT=(0.0,.28,.42)
VISTAS=dict(ancha=(1920,1200,33.0,(.0,.0)),alta=(960,1920,33.0,(-.030,.0)))  # px, focal (sobre el lado mayor), shift
def brickmat():
    m=mat('ladrillo',color=(.5,.4,.3),rough=.92,bump=0,spec=.15);N=m.node_tree.nodes;L=m.node_tree.links;b=next(n for n in N if n.type=='BSDF_PRINCIPLED')
    oi=N.new('ShaderNodeObjectInfo');r=N.new('ShaderNodeValToRGB');e=r.color_ramp;e.elements[0].color=(*hexc('#8E6B4C'),1);e.elements[1].color=(*hexc('#C9AE8C'),1);x=e.elements.new(.45);x.color=(*hexc('#A88460'),1);x=e.elements.new(.75);x.color=(*hexc('#97633F'),1);L.new(oi.outputs['Random'],r.inputs[0])
    g=N.new('ShaderNodeNewGeometry');n=N.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=1.7;n.inputs['Detail'].default_value=8;L.new(g.outputs['Position'],n.inputs['Vector']);n2=N.new('ShaderNodeTexNoise');n2.inputs['Scale'].default_value=14;n2.inputs['Detail'].default_value=8;L.new(g.outputs['Position'],n2.inputs['Vector'])
    a=N.new('ShaderNodeMix');a.data_type='RGBA';a.blend_type='MULTIPLY';a.inputs[0].default_value=.75;gr=N.new('ShaderNodeValToRGB');gr.color_ramp.elements[0].position=.30;gr.color_ramp.elements[0].color=(.22,.20,.18,1);gr.color_ramp.elements[1].position=.68;gr.color_ramp.elements[1].color=(1,1,1,1);L.new(n2.outputs['Fac'],gr.inputs[0]);L.new(r.outputs[0],a.inputs[6]);L.new(gr.outputs[0],a.inputs[7])
    # hollín: sube con la altura, se quema (blanco) cerca de la llama
    s=N.new('ShaderNodeSeparateXYZ');L.new(g.outputs['Position'],s.inputs[0]);mz=N.new('ShaderNodeMapRange');mz.inputs[1].default_value=.55;mz.inputs[2].default_value=2.3;L.new(s.outputs['Z'],mz.inputs[0]);ad=N.new('ShaderNodeMath');ad.operation='MULTIPLY_ADD';ad.inputs[1].default_value=1.5;ad.inputs[2].default_value=-.75;L.new(n.outputs['Fac'],ad.inputs[0]);su=N.new('ShaderNodeMath');su.operation='ADD';su.use_clamp=True;L.new(mz.outputs[0],su.inputs[0]);L.new(ad.outputs[0],su.inputs[1])
    d=N.new('ShaderNodeVectorMath');d.operation='DISTANCE';d.inputs[1].default_value=(FX,FY+.5,1.0);L.new(g.outputs['Position'],d.inputs[0]);md=N.new('ShaderNodeMapRange');md.inputs[1].default_value=.9;md.inputs[2].default_value=2.1;L.new(d.outputs['Value'],md.inputs[0]);mu=N.new('ShaderNodeMath');mu.operation='MULTIPLY';L.new(su.outputs[0],mu.inputs[0]);L.new(md.outputs[0],mu.inputs[1])
    c=N.new('ShaderNodeMix');c.data_type='RGBA';L.new(mu.outputs[0],c.inputs[0]);L.new(a.outputs[2],c.inputs[6]);c.inputs[7].default_value=(.012,.010,.009,1);L.new(c.outputs[2],b.inputs['Base Color'])
    bu=N.new('ShaderNodeBump');bu.inputs['Strength'].default_value=.75;bu.inputs['Distance'].default_value=.035;L.new(n2.outputs['Fac'],bu.inputs['Height']);L.new(bu.outputs[0],b.inputs['Normal']);return m
def floormat():
    m=mat('piso',color=(.5,.4,.3),rough=.85,spec=.2);N=m.node_tree.nodes;L=m.node_tree.links;b=next(n for n in N if n.type=='BSDF_PRINCIPLED');oi=N.new('ShaderNodeObjectInfo');r=N.new('ShaderNodeValToRGB');e=r.color_ramp;e.elements[0].color=(*hexc('#B59C7E'),1);e.elements[1].color=(*hexc('#D6C2A4'),1);x=e.elements.new(.5);x.color=(*hexc('#A2866A'),1);L.new(oi.outputs['Random'],r.inputs[0])
    g=N.new('ShaderNodeNewGeometry')
    def nz(sc,det,lo,hi,c0,c1): n=N.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=det;L.new(g.outputs['Position'],n.inputs['Vector']);q=N.new('ShaderNodeValToRGB');q.color_ramp.elements[0].position=lo;q.color_ramp.elements[0].color=(*c0,1);q.color_ramp.elements[1].position=hi;q.color_ramp.elements[1].color=(*c1,1);L.new(n.outputs['Fac'],q.inputs[0]);return n,q
    n1,q1=nz(1.5,9,.36,.62,(.16,.13,.11),(1,1,1));n2,q2=nz(11,9,.34,.60,(.38,.33,.29),(1,1,1));k=r.outputs[0]
    for q in (q1,q2): a=N.new('ShaderNodeMix');a.data_type='RGBA';a.blend_type='MULTIPLY';a.inputs[0].default_value=.85;L.new(k,a.inputs[6]);L.new(q.outputs[0],a.inputs[7]);k=a.outputs[2]
    n3,q3=nz(2.3,10,.56,.70,(0,0,0),(1,1,1));a=N.new('ShaderNodeMix');a.data_type='RGBA';L.new(q3.outputs[0],a.inputs[0]);L.new(k,a.inputs[6]);a.inputs[7].default_value=(.60,.55,.49,1);L.new(a.outputs[2],b.inputs['Base Color'])
    bu=N.new('ShaderNodeBump');bu.inputs['Strength'].default_value=.5;bu.inputs['Distance'].default_value=.02;L.new(n2.outputs['Fac'],bu.inputs['Height']);L.new(bu.outputs[0],b.inputs['Normal']);return m
def bevcube(size,bev,name):
    bpy.ops.mesh.primitive_cube_add(size=1);o=bpy.context.object;o.scale=size;bpy.ops.object.transform_apply(scale=True);md=o.modifiers.new('b','BEVEL');md.width=bev;md.segments=2;bpy.ops.object.modifier_apply(modifier='b');me=o.data;me.name=name;bpy.data.objects.remove(o);return me
def build():
    g=np.random.default_rng(7);sc=bpy.context.scene.collection;bm=brickmat();fm=floormat();mort=mat('mortero',color=(.10,.085,.07),rough=1,bump=.6,bump_scale=9,spec=.05)
    me=bevcube((.56,.30,.24),.022,'l');me.materials.append(bm);dz=.262
    nr=int(RD*math.pi/2/dz)
    for k in range(nr):
        el=(k+.55)*dz/RD
        if el>1.50: break
        rr=RD*math.cos(el);n=max(5,int(round(2*math.pi*rr/.585)))
        for j in range(n):
            a=(j+(k%2)*.5+g.uniform(-.03,.03))/n*2*math.pi
            if math.sin(a)*rr<-.55: continue           # frente abierto, por donde mira la cámara
            p=Vector((math.cos(a)*rr,math.sin(a)*rr,RD*.80*math.sin(el)+.02));o=bpy.data.objects.new('l',me);sc.objects.link(o)
            z=(Vector((0,0,.1))-p).normalized();x=Vector((-math.sin(a),math.cos(a),0));y=z.cross(x);M=Matrix((x,z,y)).transposed().to_4x4();M.translation=p-z*g.uniform(-.018,.018);o.matrix_world=M@Euler((g.normal(0,.02),g.normal(0,.02),g.normal(0,.02))).to_matrix().to_4x4()@Matrix.Diagonal((min(1.02,2*math.pi*rr/n/.585)*g.uniform(.97,1.0),1,g.uniform(.95,1.02),1))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1,segments=96,ring_count=48);o=bpy.context.object;o.scale=(RD+.055,RD+.055,RD*.80+.055);o.data.materials.append(mort)
    # abre la boca en la esfera de mortero
    import bmesh;b=bmesh.new();b.from_mesh(o.data);dl=[f for f in b.faces if f.calc_center_median().z<-.05 or f.calc_center_median().y<-.20];bmesh.ops.delete(b,geom=dl,context='FACES');b.to_mesh(o.data);b.free()
    fl=bevcube((.985,.985,.12),.014,'t');fl.materials.append(fm)
    for i in range(-5,6):
        for j in range(-8,6): o=bpy.data.objects.new('t',fl);sc.objects.link(o);a=.12;x=i*1.0+.42;y=j*1.0+.30;o.location=(x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a),-.06+g.uniform(-.010,.010));o.rotation_euler=(g.normal(0,.004),g.normal(0,.004),a)
    mesh('base',[[-9,-9,-.09],[9,-9,-.09],[9,9,-.09],[-9,9,-.09]],[[0,1,2,3]],mat=mort)
    # leña: corteza carbonizada con grietas encendidas
    lm=mat('lena',rough=.95,bump=.4,bump_scale=16,spec=.1);N=lm.node_tree.nodes;L=lm.node_tree.links;b=next(n for n in N if n.type=='BSDF_PRINCIPLED');em=N.new('ShaderNodeAttribute');em.attribute_name='glow';L.new(em.outputs['Fac'],b.inputs['Emission Strength']);b.inputs['Emission Color'].default_value=(1,.17,.018,1)
    def log(c,ang,L_,r,seed,pitch=0,glow=1.):
        nt,ns=160,220;t=np.linspace(0,2*np.pi,nt,endpoint=False);s=np.linspace(-1,1,ns);T_,S_=np.meshgrid(t,s,indexing='ij');cap=(1-np.clip((np.abs(S_)-.965)/.035,0,1)**2)**.5;p=np.stack([np.cos(T_),np.sin(T_),S_*L_/r*.5],-1)
        cr=ridged(p*[1,1,.35]+seed,1.5,4,3);n=fbm(p+seed,2.4,4,5);R_=r*cap*(1+.16*n+.12*cr-.10);P=np.stack([S_*L_/2,R_*np.cos(T_),R_*np.sin(T_)],-1);cell=ss(.80,.99,ridged(p*[1,1,1.]+seed*2,1.9,3,9))
        C=mixc(hexc('#1A1512'),hexc('#3A2C22'),np.clip(.4+.8*n,0,1));C=mixc(C,hexc('#6E675F'),ss(.30,.95,fbm(p+seed,3.6,4,15)+.45*np.sin(T_))*.8);low=ss(.35,-.8,np.sin(T_));gl=(cell*(.35+1.2*low)+low*ss(.05,.7,fbm(p+seed,1.4,3,21))*.55)*glow
        o=mesh('lena',P.astype(np.float32),grid_faces(nt,ns,wrap_u=True),C,np.full(T_.shape,.95),{'glow':gl*7.5},lm);o.location=c;o.rotation_euler=(0,pitch,ang)
    log((FX-.22,FY-.02,.19),.45,1.65,.155,1);log((FX+.30,FY-.14,.18),-.42,1.55,.150,2);log((FX+.02,FY+.16,.44),.14,1.45,.135,3,.10,.8);log((FX-.62,FY+.52,.20),1.25,1.2,.14,4,0,.6);log((FX+.42,FY-.62,.12),-.10,.95,.085,6,0,.5)
    # brasas y ceniza
    cm=mat('brasa',rough=.95,spec=.1,bump=.4,bump_scale=30);N=cm.node_tree.nodes;L=cm.node_tree.links;b=next(n for n in N if n.type=='BSDF_PRINCIPLED');em=N.new('ShaderNodeAttribute');em.attribute_name='glow';L.new(em.outputs['Fac'],b.inputs['Emission Strength']);b.inputs['Emission Color'].default_value=(1,.20,.022,1)
    V=[];F=[];C=[];G=[];o_=0;u=np.linspace(0,2*np.pi,14,endpoint=False);v=np.linspace(0,np.pi,9);U,W=np.meshgrid(u,v,indexing='ij');D=np.stack([np.cos(U)*np.sin(W),np.sin(U)*np.sin(W),np.cos(W)],-1);ff=grid_faces(14,9,wrap_u=True)
    for i in range(900):
        d=abs(g.normal(0,.62));a=g.uniform(0,6.283);x=FX+d*math.cos(a)*1.25;y=FY+d*math.sin(a)*.95-.08
        if math.hypot(x,y)>RD-.35: continue
        s=g.uniform(.018,.075)*(1.15-.35*min(d,1.5));k=1+.42*fbm(D+i*1.37,1.3,3,i%17);e=Euler((g.uniform(0,6),g.uniform(0,6),g.uniform(0,6))).to_matrix();P=(D*k[...,None]*[1,.75,.62]*s)@np.array(e).T+[x,y,s*.5+max(0,.10*(1-d/.7))*g.random()]
        hot=max(0,1.15-d/.85)*g.uniform(.2,1.);V.append(P.reshape(-1,3));F.append(ff+o_);o_+=P.shape[0]*P.shape[1];ash=g.random();C.append(np.tile(mixc(hexc('#1B1613'),hexc('#8D867D'),ash**2),(126,1)));G.append((np.clip(.55+fbm(D*1.3+i,1.8,3,i%13)*1.1,0,1.5)*hot*9).ravel())
    mesh('brasas',np.concatenate(V),np.concatenate(F),np.concatenate(C),.95,{'glow':np.concatenate(G)},cm)
def lights():
    def pt(n,loc,p,r,c,grp): l=bpy.data.lights.new(n,'POINT');l.energy=p;l.color=c;l.shadow_soft_size=r;o=bpy.data.objects.new(n,l);bpy.context.scene.collection.objects.link(o);o.location=loc;o.lightgroup=grp;return o
    pt('f1',(FX-.15,FY-.05,.75),330,.34,(1,.40,.105),'izq');pt('f2',(FX+.30,FY-.10,1.25),300,.38,(1,.44,.125),'der');pt('f3',(FX+.05,FY+.05,1.95),190,.42,(1,.36,.085),'alto')
    l=area((1.8,-5.6,3.6),(0,0,0),2.6,58,(1,.86,.72),name='boca');l.lightgroup='boca'
    for o in bpy.data.objects:
        if o.name.startswith(('lena','brasas')): o.lightgroup='brasa'
def setup(v,q):
    w,h,f,sh=VISTAS[v];s=bpy.context.scene;s.render.resolution_x,s.render.resolution_y=int(w*q),int(h*q);cam(CAM,TGT,lens=f,shift=sh);return w,h,f,sh
if __name__=='__main__':
    PZ=(.30,-.85)
    reset(int(72 if Q>=1 else 40),transparent=False,look='Raw');s=bpy.context.scene;s.world.node_tree.nodes['Background'].inputs[1].default_value=0;s.cycles.max_bounces=7;s.cycles.diffuse_bounces=5
    vl=bpy.context.view_layer
    for n in ('izq','der','alto','boca','brasa'): vl.lightgroups.add(name=n)
    build();lights()
    if len(sys.argv)>5: d=mesh('pz',np.stack([PZ[0]+np.cos(np.linspace(0,2*np.pi,65)[:-1]),PZ[1]+np.sin(np.linspace(0,2*np.pi,65)[:-1]),np.full(64,.08)],-1),[[0,i,i+1] for i in range(1,63)],mat=mat('p',color=(.7,.5,.3),rough=.6))
    setup(modo,Q);t=time.time();vl.cycles.denoising_store_passes=False
    s.render.image_settings.media_type='MULTI_LAYER_IMAGE';s.render.image_settings.file_format='OPEN_EXR_MULTILAYER';s.render.image_settings.color_depth='16'
    render(f'{out}/placa_{modo}.exr');print('LISTO',modo,round(time.time()-t),flush=True)
