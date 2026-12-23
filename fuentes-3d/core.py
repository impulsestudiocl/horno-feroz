"""Utilidades: ruido, mallas con color por vértice, materiales, luz y cámara."""
import bpy, numpy as np, math
from scipy.ndimage import map_coordinates, spline_filter, gaussian_filter1d
from scipy.spatial import cKDTree

# ---------- ruido ----------
_L={}
def _lat(seed,n=32):
    k=(seed,n)
    if k not in _L:
        a=np.random.default_rng(seed).uniform(-1,1,(n,n,n)).astype(np.float32)
        _L[k]=spline_filter(a,order=3,mode='grid-wrap').astype(np.float32)
    return _L[k]
def noise(p,freq,seed=0):
    p=np.asarray(p,dtype=np.float32); q=(p*freq+17.31).reshape(-1,3).T
    return map_coordinates(_lat(seed),q,order=3,mode='grid-wrap',prefilter=False).reshape(p.shape[:-1])*1.35
def fbm(p,freq,octv=4,seed=0,gain=.5,lac=2.03):
    s=0;a=1;t=0
    for i in range(octv):
        s=s+a*noise(p,freq,seed+i*7);t+=a;a*=gain;freq*=lac
    return s/t
def ridged(p,freq,octv=4,seed=0):
    s=0;a=1;t=0
    for i in range(octv):
        s=s+a*(1-np.abs(noise(p,freq,seed+i*7))*2).clip(0,1);t+=a;a*=.5;freq*=2.1
    return s/t
def worley(p,pts,k=2):
    d,i=cKDTree(pts).query(p.reshape(-1,3),k=k,workers=-1)
    return d.reshape(p.shape[:-1]+(k,)),i.reshape(p.shape[:-1]+(k,))
def ss(a,b,x):
    t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def lin(c):
    c=np.asarray(c,dtype=np.float32)
    if c.max()>1: c=c/255
    return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4).astype(np.float32)
def hexc(h): h=h.lstrip('#');return lin([int(h[i:i+2],16) for i in (0,2,4)])
def mixc(a,b,t): t=np.asarray(t)[...,None];return a*(1-t)+b*t

# ---------- mallas ----------
def mesh(name,V,F,col=None,rough=None,extra=None,mat=None,smooth=True,coll=None):
    V=np.asarray(V,np.float32).reshape(-1,3);F=np.asarray(F,np.int32)
    me=bpy.data.meshes.new(name);n=F.shape[1]
    me.vertices.add(len(V));me.vertices.foreach_set('co',V.ravel())
    me.loops.add(F.size);me.loops.foreach_set('vertex_index',F.ravel())
    me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.arange(0,F.size,n,dtype=np.int32))
    if smooth: me.polygons.foreach_set('use_smooth',np.ones(len(F),bool))
    me.update(calc_edges=True)
    if col is not None:
        c=np.asarray(col,np.float32).reshape(-1,3);a=me.attributes.new('col','FLOAT_COLOR','POINT')
        a.data.foreach_set('color',np.concatenate([c,np.ones((len(c),1),np.float32)],1).ravel())
    ex=dict(extra or {})
    if rough is not None: ex['rough']=rough
    for k,v in ex.items():
        a=me.attributes.new(k,'FLOAT','POINT');a.data.foreach_set('value',np.broadcast_to(np.asarray(v,np.float32),V.shape[:1] if np.ndim(v)==0 else np.shape(v)).astype(np.float32).ravel())
    o=bpy.data.objects.new(name,me);(coll or bpy.context.scene.collection).objects.link(o)
    if mat: me.materials.append(mat)
    return o
def grid_faces(nu,nv,wrap_u=False,wrap_v=False):
    iu=np.arange(nu if wrap_u else nu-1);iv=np.arange(nv if wrap_v else nv-1)
    a,b=np.meshgrid(iu,iv,indexing='ij');a=a.ravel();b=b.ravel();a2=(a+1)%nu;b2=(b+1)%nv
    return np.stack([a*nv+b,a2*nv+b,a2*nv+b2,a*nv+b2],1)
def normals_grid(P,wrap_u=False):
    if wrap_u: du=np.roll(P,-1,0)-np.roll(P,1,0)
    else: du=np.gradient(P,axis=0)
    dv=np.gradient(P,axis=1);n=np.cross(du,dv);l=np.linalg.norm(n,axis=-1,keepdims=True);l[l<1e-12]=1
    return n/l

# ---------- materiales ----------
def mat(name,sss=0,sss_r=(1,.4,.2),sss_scale=.03,coat=0,coat_r=.08,bump=0,bump_scale=60,bump_detail=6,spec=.5,sheen=0,alpha=False,ior=1.45,trans=0,color=None,rough=None,metal=0,emis=None):
    m=bpy.data.materials.new(name)
    m.use_nodes=True;nt=m.node_tree;N=nt.nodes;L=nt.links
    b=next(n for n in N if n.type=='BSDF_PRINCIPLED')
    if color is None:
        a=N.new('ShaderNodeAttribute');a.attribute_name='col';L.new(a.outputs['Color'],b.inputs['Base Color'])
    else: b.inputs['Base Color'].default_value=(*color,1)
    if rough is None:
        r=N.new('ShaderNodeAttribute');r.attribute_name='rough';L.new(r.outputs['Fac'],b.inputs['Roughness'])
    else: b.inputs['Roughness'].default_value=rough
    b.inputs['Metallic'].default_value=metal;b.inputs['IOR'].default_value=ior
    b.inputs['Specular IOR Level'].default_value=spec
    b.inputs['Subsurface Weight'].default_value=sss;b.inputs['Subsurface Radius'].default_value=sss_r;b.inputs['Subsurface Scale'].default_value=sss_scale
    b.inputs['Coat Weight'].default_value=0
    if coat:
        if isinstance(coat,str):
            c=N.new('ShaderNodeAttribute');c.attribute_name=coat;L.new(c.outputs['Fac'],b.inputs['Coat Weight'])
        else: b.inputs['Coat Weight'].default_value=coat
        b.inputs['Coat Roughness'].default_value=coat_r
    if sheen: b.inputs['Sheen Weight'].default_value=sheen
    if trans: b.inputs['Transmission Weight'].default_value=trans
    if alpha:
        a=N.new('ShaderNodeAttribute');a.attribute_name='alpha';L.new(a.outputs['Fac'],b.inputs['Alpha'])
    if bump:
        t=N.new('ShaderNodeTexCoord');n=N.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=bump_scale;n.inputs['Detail'].default_value=bump_detail
        u=N.new('ShaderNodeBump');u.inputs['Strength'].default_value=bump;u.inputs['Distance'].default_value=.01
        L.new(t.outputs['Object'],n.inputs['Vector']);L.new(n.outputs['Fac'],u.inputs['Height']);L.new(u.outputs['Normal'],b.inputs['Normal'])
    return m

# ---------- escena ----------
def reset(samples=64,res=(700,700),transparent=True,look='Khronos PBR Neutral',exposure=0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;s.render.engine='CYCLES';c=s.cycles;c.device='CPU';c.samples=samples;c.use_adaptive_sampling=True;c.adaptive_threshold=.035
    c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE';c.max_bounces=8;c.diffuse_bounces=3;c.glossy_bounces=3;c.transmission_bounces=6;c.transparent_max_bounces=16
    c.sample_clamp_indirect=6;c.caustics_reflective=False;c.caustics_refractive=False
    s.render.resolution_x,s.render.resolution_y=res;s.render.film_transparent=transparent
    s.view_settings.view_transform=look;s.view_settings.look='None';s.view_settings.exposure=exposure
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA' if transparent else 'RGB';s.render.image_settings.color_depth='8'
    s.render.use_persistent_data=True
    w=bpy.data.worlds.new('w');s.world=w;w.use_nodes=True
    return s
def world(strength=.35,top=(1,.93,.84),bot=(.22,.18,.16)):
    """Cúpula suave: cálida arriba, oscura abajo."""
    w=bpy.context.scene.world;nt=w.node_tree;N=nt.nodes;L=nt.links;bg=next(n for n in N if n.type=='BACKGROUND')
    t=N.new('ShaderNodeTexCoord');x=N.new('ShaderNodeSeparateXYZ');r=N.new('ShaderNodeValToRGB')
    r.color_ramp.elements[0].position=.0;r.color_ramp.elements[0].color=(*bot,1);r.color_ramp.elements[1].position=1;r.color_ramp.elements[1].color=(*top,1)
    L.new(t.outputs['Generated'],x.inputs[0]);L.new(x.outputs['Z'],r.inputs[0]);L.new(r.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=strength
def area(loc,target,size,power,color=(1,1,1),size_y=None,spread=math.pi,name='area'):
    from mathutils import Vector
    l=bpy.data.lights.new(name,'AREA');l.energy=power;l.color=color;l.size=size;l.spread=spread
    if size_y: l.shape='RECTANGLE';l.size_y=size_y
    o=bpy.data.objects.new(name,l);bpy.context.scene.collection.objects.link(o);o.location=loc
    o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler();return o
def kitchen_light(k=1.0):
    """Luz única para todo lo que vive en la mesa: ventana grande arriba a la izquierda."""
    world(.42)
    area((-3.6,3.9,3.9),(0,0,0),2.6,430*k,(1,.92,.82),2.2,name='key')
    area((4.2,-2.4,4.5),(0,0,0),4,70*k,(.80,.88,1),name='fill')
    area((.5,5.2,2.0),(0,0,0),2.2,95*k,(1,.80,.58),1.0,name='rim')
def cam_top(scale=2.3,z=6,center=(0,0)):
    c=bpy.data.cameras.new('c');c.type='ORTHO';c.ortho_scale=scale;o=bpy.data.objects.new('c',c);o.location=(center[0],center[1],z)
    bpy.context.scene.collection.objects.link(o);bpy.context.scene.camera=o;return o
def cam(loc,target,lens=50,dof=None,fstop=2.8,shift=(0,0)):
    from mathutils import Vector
    c=bpy.data.cameras.new('c');c.lens=lens;o=bpy.data.objects.new('c',c);bpy.context.scene.collection.objects.link(o);o.location=loc
    o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler();c.shift_x,c.shift_y=shift
    if dof is not None: c.dof.use_dof=True;c.dof.focus_distance=dof;c.dof.aperture_fstop=fstop
    bpy.context.scene.camera=o;return o
def render(path):
    bpy.context.scene.render.filepath=path;bpy.ops.render.render(write_still=True)
