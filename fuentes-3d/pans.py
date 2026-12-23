"""Potes con ingredientes, utilería y mesa."""
import sys,os,time;sys.path.insert(0,sys.argv[1]);import tops;from tops import *
out=sys.argv[2];jobs=sys.argv[3].split(',');Q=float(sys.argv[4]) if len(sys.argv)>4 else 1;os.makedirs(out,exist_ok=True)
PW,PH=.66,.60
def rrect(w,h,r,n=24):
    r=min(r,w/2,h/2);P=[]
    for cx,cy,a0 in ((w/2-r,h/2-r,0),(-w/2+r,h/2-r,90),(-w/2+r,-h/2+r,180),(w/2-r,-h/2+r,270)):
        for t in np.linspace(0,90,n): a=np.radians(a0+t);P.append((cx+r*np.cos(a),cy+r*np.sin(a)))
    return np.array(P)
def loft(loops,mt,name='loft',cap=True):
    V=np.array([[(x,y,z) for x,y in l] for l,z in loops],np.float32);n=V.shape[1];V=V.transpose(1,0,2);o=mesh(name,V,grid_faces(n,V.shape[1],wrap_u=True),mat=mt)
    if cap: mesh(name+'c',np.r_[V[:,-1],[V[:,-1].mean(0)]],[[i,(i+1)%n,n] for i in range(n)],mat=mt)
    return o
def pan():
    steel=mat('acero',color=(.62,.61,.59),rough=.20,metal=1,bump=.04,bump_scale=30);d=.20;L=[]
    for w,z,r in ((-.0,.0,.07),(.0,d-.012,.07),(.005,d-.004,.072),(-.004,d,.07),(-.040,d,.058),(-.050,d-.006,.055),(-.056,d-.022,.053),(-.075,.05,.048),(-.090,.018,.045),(-.13,.010,.03)): L.append((rrect(PW+w,PH+w,r),z))
    loft(L,steel,'pote')
def ground():
    o=mesh('suelo',[[-9,-9,0],[9,-9,0],[9,9,0],[-9,9,0]],[[0,1,2,3]],mat=mat('s',color=(.02,.018,.016),rough=.7));o.is_shadow_catcher=True
IW,IH=PW-.10,PH-.10
def mound(z0,top): return lambda x,y: z0+top*(1-np.clip(np.abs(x)/(IW/2),0,1)**2.4)*(1-np.clip(np.abs(y)/(IH/2),0,1)**2.4)
def pts(n,m,seed,mind):
    g=np.random.default_rng(seed);P=[]
    while mind>.004:
        P=[]
        for _ in range(3000):
            p=np.array([g.uniform(-IW/2+m,IW/2-m),g.uniform(-IH/2+m,IH/2-m)])
            if all(np.hypot(*(p-q))>mind for q in P): P.append(p)
            if len(P)==n: return np.array(P)
        mind*=.9
    return np.array(P)
def layered(name,layers,n,m,mind,z0=.05,dz=.035,top=.05):
    for k in range(layers):
        P=pts(n,m+k*.006,100+k*13+len(name),mind);tops.spread=lambda *a,**b:np.concatenate([P,P]) if name in('gorgonzola','cabra') else P
        if name in('gorgonzola','cabra'):
            Q2=np.repeat(P,2,0);tops.spread=lambda *a,Q2=Q2,**b:Q2
        TOPS[name](0,mound(z0+k*dz,top))
def bowl(liquid):
    cer=mat('loza',color=tuple(hexc('#F3ECDF')),rough=.18,coat=0,bump=.03,bump_scale=20,sss=.1);r=.27;a=np.linspace(0,2*np.pi,96,endpoint=False);c=lambda q:np.stack([q*np.cos(a),q*np.sin(a)],-1)
    loft([(c(r*.55),0),(c(r*.80),.02),(c(r*.96),.10),(c(r),.165),(c(r*.985),.172),(c(r*.955),.168),(c(r*.92),.12),(c(r*.74),.045),(c(r*.4),.03)],cer,'bol')
    # líquido
    n=200;rr=np.linspace(0,1,n)[None,:]*r*.93;A=np.linspace(0,2*np.pi,240,endpoint=False)[:,None];X=rr*np.cos(A);Y=rr*np.sin(A);e=ss(.94,1,rr/(r*.93));Z=.128+.006*e+0*X;P=np.stack([X,Y,Z],-1).astype(np.float32);q=rr/(r*.93)*np.ones_like(X);nn=fbm(P,9,3,4)
    if liquid=='aji': C=mixc(hexc('#B3280A'),hexc('#E86A12'),ss(.45,1,q+.15*nn));m=mat('liq',sss=.35,sss_r=(1,.25,.05),sss_scale=.05,coat=1,coat_r=.02,spec=.6)
    else: C=mixc(hexc('#C8700E'),hexc('#F5AE2B'),ss(.35,1,q+.15*nn));m=mat('liq',sss=.5,sss_r=(1,.5,.08),sss_scale=.07,coat=1,coat_r=.02,spec=.6)
    mesh('liq',P,grid_faces(240,n,wrap_u=True),C,np.full(P.shape[:2],.06),None,m)
    g=np.random.default_rng(3);k=230 if liquid=='aji' else 60;V=[];F=[];Cc=[];o=0
    for i in range(k):
        x0,y0=(lambda s,t:(s*np.cos(t),s*np.sin(t)))(r*.86*np.sqrt(g.random()) if liquid!='aji' or g.random()<.5 else r*.5*np.sqrt(g.random()),g.uniform(0,6.283));s=g.uniform(.006,.016);an=np.sort(g.uniform(0,6.283,5));seed=g.random()<.30
        V.append(np.stack([x0+np.cos(an)*s,y0+np.sin(an)*s*g.uniform(.4,.9),.131+g.uniform(0,.5,5)*s],-1));Cc.append(np.repeat((hexc('#EBCB7E') if seed else mixc(hexc('#B3170A'),hexc('#5E0B05'),g.random()))[None],5,0));F+=[[o,o+j,o+j+1] for j in (1,2,3)];o+=5
    mesh('flk',np.concatenate(V),F,np.concatenate(Cc),.3,None,M['herb'],smooth=False)
    if liquid=='miel': dipper()
def lathe(prof,mt,name,n=64):
    a=np.linspace(0,2*np.pi,n,endpoint=False);p=np.array(prof,np.float32);P=np.stack([np.outer(np.cos(a),p[:,1]),np.outer(np.sin(a),p[:,1]),np.tile(p[:,0],(n,1))],-1);return mesh(name,P,grid_faces(n,len(p),wrap_u=True),mat=mt)
def wood(name,c1='#C99A62',c2='#8A5A2E',rough=.5,sx=22):
    m=mat(name,color=(.5,.3,.15),rough=rough,bump=.12,bump_scale=40);N=m.node_tree.nodes;L=m.node_tree.links;b=next(n for n in N if n.type=='BSDF_PRINCIPLED');t=N.new('ShaderNodeTexCoord');mp=N.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(sx,sx,1.4);n=N.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=1.6;n.inputs['Detail'].default_value=8;n.inputs['Distortion'].default_value=.6
    r=N.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=.32;r.color_ramp.elements[0].color=(*hexc(c2),1);r.color_ramp.elements[1].position=.66;r.color_ramp.elements[1].color=(*hexc(c1),1);L.new(t.outputs['Object'],mp.inputs[0]);L.new(mp.outputs[0],n.inputs[0]);L.new(n.outputs['Fac'],r.inputs[0]);L.new(r.outputs[0],b.inputs['Base Color']);return m
def dipper():
    pr=[(0,0)]
    for i in range(6): z=.012+i*.021;pr+=[(z,.026+.012*np.sin(np.pi*(i+.5)/6)),(z+.004,.036+.014*np.sin(np.pi*(i+.5)/6)),(z+.011,.036+.014*np.sin(np.pi*(i+.5)/6)),(z+.015,.022)]
    pr+=[(.15,.013),(.30,.011),(.52,.012),(.56,.015),(.58,.010),(.585,0)];o=lathe(pr,wood('mad'),'cuchara');o.rotation_euler=(math.radians(72),0,math.radians(-38));o.location=(-.02,.02,.125)
def pepper_pan():
    k=0;tops.spread=None
    for row in range(3):
        for i in range(9):
            g=np.random.default_rng(3000+k);q0=[]
            tops.spread=lambda *a,**b:np.array([[0.,0.]]);o=TOPS['pepperoni'](0,lambda x,y:0*x)[0];o.rotation_euler=(g.uniform(-.05,.05),math.radians(-33+g.uniform(-5,5)),g.uniform(-.1,.1))
            # giro propio para que no se repitan
            a=g.uniform(0,6.283);V=np.empty(len(o.data.vertices)*3,np.float32);o.data.vertices.foreach_get('co',V);V=V.reshape(-1,3);x=V[:,0]*np.cos(a)-V[:,1]*np.sin(a);y=V[:,0]*np.sin(a)+V[:,1]*np.cos(a);o.data.vertices.foreach_set('co',np.stack([x,y,V[:,2]],-1).ravel())
            o.location=(-.205+i*.0500+g.uniform(-.006,.006),(row-1)*.158+g.uniform(-.008,.008),.135+g.uniform(0,.008));k+=1
def scatter_herb():
    g=np.random.default_rng(5);n=5200;H=mound(.06,.095);x0=g.uniform(-IW/2,IW/2,n)*.99;y0=g.uniform(-IH/2,IH/2,n)*.99;V=[];F=[];C=[];o=0;h0=H(x0,y0)+g.uniform(-.012,.012,n)
    for i in range(n):
        s=g.uniform(.006,.018);an=np.sort(g.uniform(0,6.283,5));t=g.uniform(0,6.283);e=np.stack([np.cos(an)*s,np.sin(an)*s*g.uniform(.3,.8),g.uniform(-.6,.8,5)*s],-1);x=e[:,0]*np.cos(t)-e[:,1]*np.sin(t)+x0[i];y=e[:,0]*np.sin(t)+e[:,1]*np.cos(t)+y0[i];V.append(np.stack([x,y,e[:,2]+h0[i]],-1));C.append(np.repeat(mixc(hexc('#8F9650'),hexc('#464A20'),g.random())[None],5,0));F+=[[o,o+j,o+j+1] for j in (1,2,3)];o+=5
    mesh('or',np.concatenate(V),F,np.concatenate(C),.8,None,M['herb'],smooth=False);gx=np.linspace(-IW/2,IW/2,60);gy=np.linspace(-IH/2,IH/2,60);X,Y=np.meshgrid(gx,gy,indexing='ij');mesh('b',np.stack([X,Y,H(X,Y)-.012],-1),grid_faces(60,60),mat=mat('bb',color=tuple(hexc('#4A4E22')),rough=.9))
def contents(n):
    if n in('aji','miel'): return bowl(n)
    pan()
    if n=='mozzarella':
        for k in range(3):
            for i,c in enumerate(pts(13-k*2,.075,60+k,.125)):
                g=np.random.default_rng(60+k*20+i);r=g.uniform(.066,.090);P,D,kk=blob(c,(r,r*g.uniform(.72,.95),r*.52),mound(.040+k*.046,.03),200+k*20+i,.13,2.0,.55,n=(110,70),sink=.1);q=off(P,i);m=fbm(q,18,3,3);fib=fbm(q*[1,3.2,1],15,3,8);P[...,2]+=(.0045*fib+.002*fbm(q,40,2,9))*(D[...,2]>0)
                C=mixc(hexc('#FDFAF2'),hexc('#EDE4D0'),np.clip(.35+.6*m+.5*fib,0,1));C=mixc(C,hexc('#D9CDB4'),ss(.35,-.35,D[...,2])*.8);add(P,C,.30+.1*m,M['cheese'],'mz',.5)
    elif n=='gorgonzola': layered(n,3,14,.085,.10,.045,.04,.045)
    elif n=='cabra': layered(n,3,11,.125,.10,.045,.04,.045)
    elif n=='parmesano': layered(n,5,42,.045,.05,.055,.022,.055)
    elif n=='pepperoni': pepper_pan()
    elif n=='albahaca':
        g=np.random.default_rng(4)
        for k in range(5):
            for i,c in enumerate(pts(8,.10,40+k,.13)): L=g.uniform(.24,.33);P,C,r,co=leaf(c,L,L*g.uniform(.68,.8),mound(.05+k*.026,.05),g.uniform(0,6.283),800+k*10+i);add(P,C,r,M['leaf'],'h',co,wrap=False)
    elif n=='cebolla':
        for i,c in enumerate(pts(20,.175,7,.065)): joinadd(onion_strands(c,19,.080,mound(.05+.012*(i%5),.07),2100+i,0,L=(.13,.23),rad=(.0110,.0180),lift=.05),M['onion'],'c',.85)
    elif n=='oregano': scatter_herb()
# ---------- utilería ----------
def tomato(loc,rot,seed,s=.20):
    t=np.linspace(0,np.pi,90);prof=np.sin(t)**.92*(1+.10*np.cos(t));zz=-np.cos(t)*1.45;a=np.linspace(0,2*np.pi,140,endpoint=False)
    rib=1+.022*np.cos(3*a+seed)[:,None]*np.sin(t)[None,:];X=np.cos(a)[:,None]*prof*rib;Y=np.sin(a)[:,None]*prof*rib;Z=np.tile(zz,(140,1));dip=np.exp(-((np.pi-t)/.30)**2)*.17;Z=Z-dip;P=np.stack([X,Y,Z],-1);P=P*(1+.03*fbm(P*.6+seed,1.1,2,3)[...,None])*s
    n=fbm(P+seed,9,4,5);C=mixc(hexc('#C41E12'),hexc('#9A1009'),np.clip(.4+.7*n,0,1));C=mixc(C,hexc('#E0701E'),ss(.80,1,Z/1.3)*.55);m=mat('tom',sss=.25,sss_r=(1,.2,.1),sss_scale=.03,coat=.6,coat_r=.08,bump=.02,bump_scale=70)
    o=mesh('tomate',P,grid_faces(140,90,wrap_u=True),C,np.full(P.shape[:2],.26),None,m);parts=[o];g=np.random.default_rng(seed)
    for j in range(6):
        ang=j*np.pi/3+g.uniform(-.2,.2);l=g.uniform(.12,.17);u=np.linspace(0,1,26);v=np.linspace(-1,1,9);U,V=np.meshgrid(u,v,indexing='ij');r=U*l;z=s*1.30+.012+.040*np.sin(U*2.6)*g.uniform(.5,1.4)-.10*U**2.4*g.uniform(.1,.9);y=V*.016*(1-U)**.7*(1+.4*np.sin(U*3));x=r;parts.append(mesh('cal',np.stack([x*np.cos(ang)-y*np.sin(ang),x*np.sin(ang)+y*np.cos(ang),z+.012*V**2],-1),grid_faces(26,9),mixc(hexc('#4E7A2A'),hexc('#2E5218'),U),.55,{'coat':np.zeros(U.shape)},M['leaf']))
    st=np.linspace(0,1,20);pp=np.stack([.03*st**2,.02*st,s*1.28+.13*st],-1);parts.append(mesh('tallo',tube(pp,.012*(1-.2*st),1,10),grid_faces(20,10,wrap_v=True),np.tile(hexc('#4B6E28'),(200,1)),.6,{'coat':np.zeros(200)},M['leaf']))
    e=bpy.data.objects.new('e',None);bpy.context.scene.collection.objects.link(e)
    for p in parts: p.parent=e
    e.location=loc;e.rotation_euler=rot
def chili(loc,rot,seed,L=.62):
    g=np.random.default_rng(seed);t=np.linspace(0,1,120);k=g.uniform(.6,1.5)*g.choice([-1,1]);a=k*t+.35*fbm(np.stack([t*2+seed,0*t,0*t],-1),1,2,3);x=np.cumsum(np.cos(a))*L/120;y=np.cumsum(np.sin(a))*L/120;r=.044*np.clip(np.sin(np.pi*(t*.97+.03)**.45),0,1)**.75*(1-.35*t);p=np.stack([x-x.mean(),y-y.mean(),.045+0*t],-1);P=tube(p,r,.85,40);n=fbm(P+seed,9,3,4);w=ridged(P*[1,1,1]+seed,13,3,8);c=np.repeat(p[:,None],40,1);P=c+(P-c)*(1-.20*w+.12*n)[...,None]
    C=mixc(hexc('#9E130B'),hexc('#4A0705'),np.clip(.35+.7*n+.4*w,0,1));m=mat('ajiseco',sss=.05,coat=.55,coat_r=.12,bump=.1,bump_scale=80);o=mesh('ajiseco',P,grid_faces(120,40,wrap_v=True),C,np.full(P.shape[:2],.30),None,m)
    s=np.linspace(0,1,24);q=p[0]+np.stack([-.13*s,.03*s**2*g.choice([-1,1]),.01*s],-1);b=mesh('cabo',tube(q,.017*(1-.45*s),1,10),grid_faces(24,10,wrap_v=True),np.tile(hexc('#7E7A3C'),(240,1)),.7,{'coat':np.zeros(240)},M['leaf'])
    for z in (o,b): z.location=loc;z.rotation_euler=(0,0,rot)
def cutter():
    st=mat('ac',color=(.66,.65,.63),rough=.16,metal=1);blk=mat('neg',color=(.02,.018,.016),rough=.35);w=wood('mango','#A8693A','#5A2F16',.38)
    o=lathe([(-.004,0),(-.004,.27),(0,.285),(.004,.27),(.004,0)],st,'disco',160);o.location=(0,0,.10);lathe([(-.03,0),(-.03,.034),(.02,.036),(.03,.026),(.032,0)],blk,'eje').location=(0,0,.10)
    h=lathe([(.0,0),(.0,.018),(.16,.020),(.165,.030),(.19,.032),(.20,.042),(.30,.050),(.46,.042),(.58,.050),(.64,.046),(.665,.028),(.67,0)],w,'mango');h.rotation_euler=(0,math.radians(90),0);h.location=(.06,0,.115)
    f=lathe([(0,0),(0,.034),(.05,.036),(.055,0)],st,'virola');f.rotation_euler=(0,math.radians(90),0);f.location=(.215,0,.115)
def cloth():
    n=760;g=np.linspace(-1,1,n);U,V=np.meshgrid(g,g,indexing='ij');p=np.stack([U,V,0*U],-1);wx=fbm(p,1.0,3,5)*.20;wy=fbm(p,1.0,3,9)*.20
    X=(U*1.0+wx)*.95;Y=(V*1.15+wy)*.95;f=.115*(np.sin((U*.8+V*.5+wx*2.2)*7.5)*.5+.5)**1.7+.095*(np.sin((V*1.0-U*.35+wy*2.6)*5.2+1)*.5+.5)**2+.018*fbm(p,4.5,3,3);Z=np.maximum(.012+f*(.35+.65*ss(1.02,.72,np.maximum(np.abs(U),np.abs(V)))),.010)
    thr=(np.sin(U*n*.62)*.5+np.sin(V*n*.62)*.5);C=mixc(hexc('#F1E8D8'),hexc('#DDD0BA'),np.clip(.35+.25*thr+.4*fbm(p,30,2,2),0,1));red=hexc('#B52B2F')
    for c,wd in ((-.72,.050),(-.60,.018),(-.52,.018),(.72,.050),(.60,.018),(.52,.018)):
        for A in (U,V): k=ss(wd+.004,wd-.004,np.abs(A-c));C=mixc(C,red*(.9+.12*thr[...,None]),k*.86)
    P=np.stack([X,Y,Z],-1);m=mat('lino',sss=.12,sss_scale=.01,bump=.5,bump_scale=170,bump_detail=2,sheen=.25);mesh('pano',P,grid_faces(n,n),C,np.full(U.shape,.9),{'coat':np.zeros(U.shape)},m)
def prop(n):
    if n=='tomates': tomato((-.16,.02,.215),(math.radians(80),math.radians(8),math.radians(35)),1);tomato((.24,-.17,.205),(math.radians(96),0,math.radians(-70)),2,.19);tomato((.20,.30,.20),(math.radians(28),math.radians(-20),math.radians(20)),3,.185);return 1.5
    if n=='ajies': chili((0,.20,0),.3,1);chili((.08,-.06,0),-.20,2,.56);chili((-.10,-.30,.0),.45,5,.50);return 1.3
    if n=='ramita':
        for i,(a,l) in enumerate(((.4,.36),(2.3,.40),(4.3,.34),(5.6,.22))): P,C,r,co=leaf(np.array([np.cos(a),np.sin(a)])*l*.50,l,l*.72,lambda x,y:0*x+.01,a,860+i);add(P,C,r,M['leaf'],'h',co,wrap=False)
        return 1.0
    if n=='cortador': cutter();return 1.5
    if n=='pano': cloth();return 2.9
def table():
    n=2048;E=8.;g=(np.arange(n)+.5)/n*E-E/2;Y,X=np.meshgrid(-g,g,indexing='ij');Y=Y;p=np.stack([X,Y,0*X],-1).astype(np.float32)
    b=fbm(p,.9,5,3);f=fbm(p,14,4,8);sp=noise(p,70,5);v=ss(.80,.98,ridged(p+.3*fbm(p,1.2,3,4)[...,None],.55,5,17))
    f2=fbm(p,34,4,9);C=mixc(hexc('#4A423B'),hexc('#2B2622'),np.clip(.5+.9*b+.30*f+.25*f2,0,1));C=mixc(C,hexc('#7A6E63'),v*.34);C=mixc(C,hexc('#6A5F55'),ss(.55,.95,sp)*.35);C=mixc(C,hexc('#1B1715'),ss(.5,.95,-sp)*.4);scr=ss(.965,.995,1-np.abs(noise(np.stack([X*.35+Y*1.1,(Y*.35-X*1.1)*.05,0*X],-1),6,77)))*ss(-.1,.5,fbm(p,1.1,2,78));C=mixc(C,hexc('#8A7D70'),scr*.22)
    r=np.hypot(X,Y);a=np.arctan2(Y,X);sw=fbm(np.stack([a*2.2,r*5.5,0*r],-1)+4,1,4,12);sw2=fbm(np.stack([X*.8+Y*.6,(Y*.8-X*.6)*6,0*X],-1),1.1,4,31)
    veil=ss(-.25,1.05,fbm(p,.55,4,40)+.38*sw+.22*fbm(p,3,4,41))*np.exp(-((r-1.85)/1.05)**2);wipe=ss(.15,1.15,fbm(p+9,.45,3,42)+.55*sw2)
    dens=np.clip(veil*.85+wipe*.50,0,1);R0=np.random.default_rng(1);fine=gaussian(R0.random((n,n)),.55);gr=(fine-fine.mean())/fine.std();cl=fbm(p,19,4,44)
    fl=dens**1.35*np.clip(.62+.24*gr+.55*cl,0,1.35)*.62
    k=5200;a0=R0.uniform(0,6.283,k);r0=np.abs(R0.normal(1.75,.75,k));rad=.0022+.013*R0.power(.45,k)**4;t=cKDTree(np.stack([r0*np.cos(a0),r0*np.sin(a0)],-1));dd,ii=t.query(np.stack([X.ravel(),Y.ravel()],-1),workers=-1);dd=dd.reshape(n,n);ii=ii.reshape(n,n)
    spk=ss(1.15,.55,dd/rad[ii]+.35*gr*.4);fl=np.clip(np.maximum(fl,spk*.82),0,.9);C=mixc(C,hexc('#EFE6D8'),fl)
    def im(nm,A,cs):
        i=bpy.data.images.new(nm,n,n,float_buffer=True);i.colorspace_settings.name=cs;B=np.ones((n,n,4),np.float32);B[...,:3]=A if A.ndim==3 else A[...,None];i.pixels.foreach_set(B[::-1].ravel());i.update();return i
    m=mat('mesa',color=(.1,.1,.1),rough=.5);N=m.node_tree.nodes;L=m.node_tree.links;bs=next(q for q in N if q.type=='BSDF_PRINCIPLED');uv=N.new('ShaderNodeTexCoord')
    def tx(i): t=N.new('ShaderNodeTexImage');t.image=i;t.interpolation='Cubic';L.new(uv.outputs['UV'],t.inputs[0]);return t
    L.new(tx(im('c',C,'Linear Rec.709')).outputs[0],bs.inputs['Base Color']);L.new(tx(im('r',np.clip(.40+.18*b+.12*f+.5*fl,.2,1),'Non-Color')).outputs[0],bs.inputs['Roughness']);h=tx(im('h',.35*b+.12*f+.05*sp+.9*fl+.10*fl*gr,'Non-Color'));bu=N.new('ShaderNodeBump');bu.inputs['Strength'].default_value=.55;bu.inputs['Distance'].default_value=.02;L.new(h.outputs[0],bu.inputs['Height']);L.new(bu.outputs[0],bs.inputs['Normal']);bs.inputs['Specular IOR Level'].default_value=.4
    o=mesh('mesa',[[-4,-4,0],[4,-4,0],[4,4,0],[-4,4,0]],[[0,1,2,3]],mat=m);u=o.data.uv_layers.new(name='UVMap');u.data.foreach_set('uv',np.array([0,0,1,0,1,1,0,1],np.float32))
from scipy.ndimage import gaussian_filter as gaussian
if __name__=='__main__':
    for j in jobs:
        t=time.time();k,n=j.split('-')
        if os.path.exists(f'{out}/{n}.png'): continue
        if k=='pote': reset(36,(int(480*Q),int(480*Q)));kitchen_light();ground();mats();contents(n);cam_top(.88)
        elif k=='prop': reset(36);kitchen_light();ground();mats();s=prop(n);r=int(min(1100,s*440)*Q);bpy.context.scene.render.resolution_x=bpy.context.scene.render.resolution_y=r;cam_top(s)
        elif k=='mesa': reset(24,(int(2400*Q),int(2400*Q)),transparent=False);kitchen_light();mats();table();cam_top(7.6)
        render(f'{out}/{n}.png');print('LISTO',j,round(time.time()-t),flush=True)
