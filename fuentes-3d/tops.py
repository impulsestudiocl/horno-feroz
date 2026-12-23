from pizza import *
# ---------- generadores ----------
def blob(c,a,H,seed,rough_amp=.18,freq=3.0,flat=.55,col=None,n=(120,80),rot=None,sink=.15,fold=0):
    """Trozo irregular apoyado sobre la superficie. a=(rx,ry,rz)"""
    u=np.linspace(0,2*np.pi,n[0],endpoint=False);v=np.linspace(0,np.pi,n[1]);U,V=np.meshgrid(u,v,indexing='ij')
    D=np.stack([np.cos(U)*np.sin(V),np.sin(U)*np.sin(V),np.cos(V)],-1).astype(np.float32);off=np.array([seed*1.7,seed*.9,seed*2.3],np.float32)
    k=1+rough_amp*fbm(D+off,freq*.55,3,seed%50)*1.8+rough_amp*.55*ridged(D+off,freq*1.6,3,seed%50+3)-rough_amp*.3
    X=D*k[...,None];z=X[...,2];z=np.sign(z)*np.abs(z)**(1-flat*.6);X=np.stack([X[...,0]*a[0],X[...,1]*a[1],z*a[2]],-1)
    if fold: X[...,2]+=fold*np.sin(X[...,0]/a[0]*2.2+seed)*a[2]
    r=np.random.default_rng(seed).uniform(0,2*np.pi) if rot is None else rot
    x=X[...,0]*np.cos(r)-X[...,1]*np.sin(r)+c[0];y=X[...,0]*np.sin(r)+X[...,1]*np.cos(r)+c[1]
    P=np.stack([x,y,X[...,2]+a[2]*(1-sink)+H(x,y)],-1).astype(np.float32);return P,D,k
def puddle(c,rad,H,seed,T=.016,lobes=.34,n=(260,70)):
    """Queso derretido: película con borde redondeado."""
    u=np.linspace(0,2*np.pi,n[0],endpoint=False);t=np.linspace(0,1,n[1]);U,V=np.meshgrid(u,t,indexing='ij')
    ring=np.stack([np.cos(u),np.sin(u),0*u],-1);k=1+lobes*fbm(ring+[seed*1.3,seed*.7,0],1.0,3,seed%40,gain=.36)*1.7
    r=V*rad*k[:,None];x=r*np.cos(U)+c[0];y=r*np.sin(U)+c[1];p=np.stack([x,y,0*x],-1)
    e=(1-V**3.4)**.55;b=fbm(p,9,3,seed%30+5);b2=fbm(p,24,2,seed%30+8)
    z=.72*H(x,y)+.28*np.median(H(x,y))+T*e*(1+.62*b+.13*b2)-.004*(1-e)-.002;return np.stack([x,y,z],-1).astype(np.float32),V,p
def add(P,C,rough,m,name,coat=0,extra=None,wrap=True):
    ex={'coat':np.broadcast_to(np.asarray(coat,np.float32),P.shape[:2])};ex.update(extra or {})
    return mesh(name,P,grid_faces(P.shape[0],P.shape[1],wrap_u=wrap),np.clip(C,0,1),np.clip(np.broadcast_to(rough,P.shape[:2]),.03,1),ex,m)
def spread(n,rmax,seed,mind,rmin=0,tries=6000):
    """puntos bien repartidos en el disco"""
    g=np.random.default_rng(seed);best=[]
    while mind>.01:
        pts=[]
        for _ in range(tries):
            r=np.sqrt(g.uniform(rmin**2,rmax**2));a=g.uniform(0,2*np.pi);p=np.array([r*np.cos(a),r*np.sin(a)])
            if all(np.hypot(*(p-q))>mind for q in pts): pts.append(p)
            if len(pts)==n: return np.array(pts)
        mind*=.96
    return np.array(pts)
M={}
LIFT={}
def mats():
    M.clear()
    M['cheese']=mat('queso',sss=.45,sss_r=(1,.75,.45),sss_scale=.03,coat='coat',coat_r=.10,bump=.10,bump_scale=60)
    M['dry']=mat('seco',sss=.30,sss_r=(1,.8,.55),sss_scale=.02,coat='coat',coat_r=.2,bump=.35,bump_scale=130)
    M['pep']=mat('pepperoni',sss=.12,sss_r=(1,.25,.12),sss_scale=.02,coat='coat',coat_r=.10,bump=.25,bump_scale=110)
    M['leaf']=mat('hoja',sss=.18,sss_r=(.35,1,.12),sss_scale=.012,coat='coat',coat_r=.22,bump=.08,bump_scale=120)
    M['onion']=mat('cebolla',sss=.55,sss_r=(1,.40,.12),sss_scale=.024,coat='coat',coat_r=.10,bump=.05,bump_scale=60)
    M['oil']=mat('aceite',coat=1,coat_r=.03,alpha=True)
    M['herb']=mat('oregano',bump=.2,bump_scale=200)
    return M
def off(P,seed): return P+np.array([seed*.37,seed*.71,0],np.float32)

def mozzarella(b,H,only=None):
    pts=spread(11,.62,21,.30);out=[]
    for i,c in enumerate(pts):
        g=np.random.default_rng(900+i)
        if not b:
            rx=g.uniform(.118,.150);P,D,k=blob(c,(rx,rx*g.uniform(.66,.90),g.uniform(.027,.036)),H,31+i,.13,2.0,.85,sink=.1,fold=.10)
            q=off(P,i);n=fbm(q,18,3,3);fib=fbm(q*[1,3.2,1],15,3,8);P[...,2]+=(.0050*fib+.0022*fbm(q,40,2,9))*(D[...,2]>0)
            C=mixc(hexc('#FDFAF2'),hexc('#F0E8D6'),np.clip(.35+.6*n+.5*fib,0,1));C=mixc(C,hexc('#F3C9B4'),ss(.25,-.55,D[...,2])*.7);out.append(add(P,C,.30+.10*n,M['cheese'],f'p{i:02d}',.55))
        else:
            rad=g.uniform(.160,.205);P,V,p=puddle(c,rad,H,31+i,T=.019,lobes=.30);q=off(p,i);n=fbm(q,6,4,3);n2=fbm(q,24,3,9)
            C=mixc(hexc('#F8ECCB'),hexc('#F0D69A'),np.clip(.35+.7*n+.25*n2,0,1))
            C=mixc(C,hexc('#DE8A3C'),ss(.74,1.0,V+.13*n2)*.72)                     # borde teñido por la salsa
            sp=spread(9,rad*.72,50+i,rad*.34)+c;sp=np.c_[sp,np.zeros(len(sp))];pw=(p+np.stack([fbm(q,14,3,60),fbm(q,14,3,61),0*n],-1)*.030).astype(np.float32)
            d,ii=worley(pw,sp,3);rr=g.uniform(.010,.040,9);sx=g.uniform(.35,1.1,9);br=sum(sx[ii[...,j]]*np.exp(-(d[...,j]/rr[ii[...,j]])**2) for j in range(3))
            C=mixc(C,hexc('#D9963F'),np.clip(br*1.0,0,.92));C=mixc(C,hexc('#8A4315'),ss(.62,1.25,br+.18*n2)*.85)
            out.append(add(P,C,.30+.14*n2+.12*np.clip(br,0,1),M['cheese'],f'p{i:02d}',.55))
    return out
def disc_mesh(c,r,th,H,seed,cup=0,tilt=0,wob=.03,n=(160,60),hz=0):
    u=np.linspace(0,2*np.pi,n[0],endpoint=False);nt=int(n[1]*.72);t=np.linspace(0,1,nt);side=np.linspace(0,1,n[1]-nt+1)[1:]
    ring=np.stack([np.cos(u),np.sin(u),0*u],-1);k=1+wob*fbm(ring+seed,1.3,3,seed%40)*1.6
    rr=np.concatenate([t**.85*.985,1+.015*np.sin(side*np.pi)])[None,:]*r*k[:,None];zz=np.concatenate([np.full(nt,1.),1-side])[None,:]*th
    ph=np.random.default_rng(seed).uniform(0,2*np.pi);q=rr/r
    w=1+.35*np.cos(2*(u-ph))[:,None]+.18*np.cos(3*(u+ph))[:,None];z=zz+cup*w*np.clip(q,0,1)**3.2+tilt*rr*np.cos(u-ph)[:,None]
    x=rr*np.cos(u)[:,None]+c[0];y=rr*np.sin(u)[:,None]+c[1];h0=H(x,y);z=z+(.45*h0+.55*np.median(h0))+hz
    return np.stack([x,y,z],-1).astype(np.float32),np.clip(q,0,1.02)*np.ones((n[0],1)),np.concatenate([np.zeros(nt),side])[None,:]*np.ones((n[0],1))
def pepperoni(b,H,only=None):
    pts=spread(22,.665,5,.262);out=[]
    for i,c in enumerate(pts):
        g=np.random.default_rng(300+i);r=g.uniform(.118,.130)*(.90 if b else 1)
        P,q,sd=disc_mesh(c,r,.017 if not b else .015,H,400+i,cup=(.034*g.uniform(.6,1.4) if b else .004),tilt=g.uniform(-.06,.06),hz=.004+.003*g.random())
        o=off(P*[1,1,0],i*3+1);n=fbm(o,12,4,3);n2=fbm(o,34,3,5)
        gp=g.uniform(-1,1,(110,2))*r+c;gp=np.c_[gp,0*gp[:,0]];d,ii=worley((P*[1,1,0]+np.stack([fbm(o,34,3,7),fbm(o,34,3,8),0*n],-1)*.020).astype(np.float32),gp,1);d=d.reshape(P.shape[:2]);ii=ii.reshape(P.shape[:2]);fr=(.0018+.0105*g.power(.5,110)**1.8)[ii]
        fat=1-ss(.6,1.25,d/fr);P[...,2]-=fat*.0010*(sd==0);P[...,2]+=(sd==0)*(n2*.0016)
        if not b:
            C=mixc(hexc('#A8281A'),hexc('#7E1610'),np.clip(.5+.7*n,0,1));C=mixc(C,hexc('#DB9079'),fat*.62);C=mixc(C,hexc('#6A110C'),ss(.90,1,q)*.7);P[...,2]+=LIFT.get('pepperoni',0);out.append(add(P,C,.40+.12*n2,M['pep'],f'p{i:02d}',.28))
        else:
            C=mixc(hexc('#9C2A12'),hexc('#6A1509'),np.clip(.5+.7*n,0,1));C=mixc(C,hexc('#D9702F'),fat*.75)
            ed=ss(.62,1.0,q+.14*n+.10*n2);C=mixc(C,hexc('#3E0F08'),ed*.80);C=mixc(C,hexc('#140A07'),ss(.86,1.03,q+.12*n2+.10*n)*.88)
            P[...,2]+=LIFT.get('pepperoni',0);pool=1-ss(.30,.72,q+.18*n);C=mixc(C,hexc('#C5400F'),pool*.42);out.append(add(P,C,.42-.22*pool+.12*n2,M['pep'],f'p{i:02d}',np.clip(.30+.75*pool,0,1)))
    return out
def leaf(c,L,W,H,rot,seed,b=0,hz=.012,n=(150,90)):
    u=np.linspace(0,1,n[0]);v=np.linspace(-1,1,n[1]);U,V=np.meshgrid(u,v,indexing='ij');g=np.random.default_rng(seed)
    w=np.sin(np.pi*np.clip(U,0,1)**.70)**.72*(1-.20*U)+1e-3;edge=1+.012*np.sin(U*25+V*3)*np.abs(V)**6
    bend=g.uniform(-.18,.18);x=(U-.5)*L;y=V*w*W*edge*.5+bend*L*(U-.5)**2
    a=np.abs(V);ph=U*5.4-a**1.25*1.75+g.uniform(0,1);vein=np.exp(-((ph-np.round(ph))/.055)**2)*ss(0,.10,a)*(1-ss(.55,.98,a));mid=np.exp(-(V*w/.032)**2)
    puff=np.abs(np.cos((ph-np.floor(ph)-.5)*np.pi))**.6*np.clip(np.sin(np.pi*a**.72),0,1)
    q=np.stack([x*3+seed,y*3,0*x],-1);n1=fbm(q,2.6,3,seed%30);n2=fbm(q,30,3,seed%30+4)
    curl=g.uniform(.6,1.1)*(1.6 if b else 1);z=.034*np.sin(np.pi*U)*L/.36+puff*.0085*(1 if not b else .8)-vein*.0010-mid*.0085-(a**2.4)*w*W*.13*curl+.030*np.abs(V)*w*g.uniform(-.2,.5)-.05*(U-.55).clip(0)**2*curl+n1*.010+n2*.0008
    if b: z=z*.62+.018*fbm(q,5.2,3,seed%30+9)
    X=x*np.cos(rot)-y*np.sin(rot)+c[0];Y=x*np.sin(rot)+y*np.cos(rot)+c[1];h=H(X,Y);Z=np.maximum(z+hz,.0025)+.35*h+.65*np.median(h)
    P=np.stack([X,Y,np.maximum(Z,h+.002)],-1).astype(np.float32)
    if not b:
        tn=g.uniform(0,1);C=mixc(mixc(hexc('#44782A'),hexc('#2F6020'),tn),hexc('#234C17'),np.clip(.45+.9*n1+.25*n2,0,1));C=mixc(C,hexc('#5B8F3A'),puff*.38);C=mixc(C,hexc('#93B565'),np.clip(vein*.34+mid*.62,0,.75));C=mixc(C,hexc('#6E7F33'),ss(.35,.9,fbm(q,7,3,seed%30+11))*.35);rough=.50+.10*n2;co=.20
    else:
        C=mixc(hexc('#2C4317'),hexc('#1A2A0E'),np.clip(.5+.8*n1+.2*n2,0,1));C=mixc(C,hexc('#5C6A2C'),np.clip(vein*.30+mid*.50,0,.7));e=np.clip(a**3+ss(.80,1,U)+ss(.12,0,U),0,1);C=mixc(C,hexc('#17100A'),ss(.55,1.1,e+.5*n1+.2*n2)*.9);rough=.46+.14*n2;co=.30
    return P,C,rough,co
def basil(b,H,only=None):
    pts=np.array([[-.02,.10],[.30,.34],[-.36,.36],[.44,-.10],[-.46,-.12],[.18,-.42],[-.22,-.46],[.03,.60]]);out=[]
    for i,c in enumerate(pts):
        g=np.random.default_rng(700+i);L=g.uniform(.30,.385)*(.86 if b else 1);P,C,r,co=leaf(c,L,L*g.uniform(.70,.80)*(.86 if b else 1),H,g.uniform(0,2*np.pi),700+i,b)
        out.append(add(P,C,r,M['leaf'],f'p{i:02d}',co,wrap=False))
    return out
def gorgonzola(b,H,only=None):
    pts=spread(24,.65,61,.215)[0::2];out=[]
    for i,c in enumerate(pts):
        g=np.random.default_rng(1200+i)
        if not b:
            r=g.uniform(.070,.096);P,D,k=blob(c,(r,r*g.uniform(.7,.95),r*.46),H,80+i,.17,3.0,.62,sink=.12);q=off(P,i);n=fbm(q,14,4,3);P[...,2]+=(.0045*fbm(q,24,3,6)-.004*ss(.6,.95,ridged(q,13,3,9)))*(D[...,2]>0)
            v=ss(.40,.74,ridged(q,7,2,23)*.9+.30*n);C=mixc(hexc('#F8F1DC'),hexc('#EADFBF'),np.clip(.5+.7*n,0,1));C=mixc(C,hexc('#4F7276'),v*.92);C=mixc(C,hexc('#1E343C'),ss(.60,1,v+.3*n)*.75);out.append(add(P,C,.46+.12*n,M['cheese'],f'p{i:02d}',.18))
        else:
            r=g.uniform(.125,.160);P,V,p=puddle(c,r,H,80+i,T=.015,lobes=.42);q=off(p,i);n=fbm(q,9,4,3);n2=fbm(q,30,3,4);v=ss(.44,.78,ridged(q,8,2,23)*.9+.30*n)*(1-ss(.8,1,V))
            C=mixc(hexc('#F0DDAE'),hexc('#DDB872'),np.clip(.4+.8*n,0,1));C=mixc(C,hexc('#D08438'),ss(.78,1,V+.12*n2)*.7);C=mixc(C,hexc('#4C6560'),v*.90);C=mixc(C,hexc('#1E2C2D'),ss(.6,1,v+.2*n2)*.7);C=mixc(C,hexc('#A35A1E'),ss(.35,.8,fbm(q,11,3,31))*.7);out.append(add(P,C,.32+.14*n2,M['cheese'],f'p{i:02d}',.45))
    return out
def cabra(b,H,only=None):
    pts=spread(24,.65,61,.215)[1::2];out=[]
    for i,c in enumerate(pts):
        g=np.random.default_rng(1500+i);r=g.uniform(.060,.100);parts=[]
        k=int(g.integers(3,6))
        for j in range(k):
            rr=r*(1 if j==0 else g.uniform(.22,.52));a=g.uniform(0,6.283);cc=c+(0 if j==0 else 1)*np.array([np.cos(a),np.sin(a)])*r*g.uniform(.95,1.35)
            P,D,kk=blob(cc,(rr,rr*g.uniform(.72,.95),rr*(.44 if not b else .34)+.004),H,150+i*7+j,.24,4.2,.35,n=(110,70) if j==0 else (60,40),sink=.10)
            q=off(P,i+j);n=fbm(q,20,4,3);n2=fbm(q,52,3,5);cr=ridged(q,16,3,9);up=ss(-.2,.6,D[...,2]);P[...,2]+=(n*.0050+n2*.0026-ss(.62,.92,cr)*.0045)*up
            C=mixc(hexc('#FEFCF6'),hexc('#F3EDDF'),np.clip(.35+.7*n+.3*n2,0,1))
            if b:
                t=np.clip(ss(-.25,.75,n*.9+.4*n2+.25)*up,0,1);C=mixc(C,hexc('#F3DDB0'),.45+0*n);C=mixc(C,hexc('#DFA14C'),t*.62);C=mixc(C,hexc('#93501B'),ss(.45,1.05,n*1.1+.5*n2+.28)*up*.80);C=mixc(C,hexc('#4A230E'),ss(.75,1.15,n*1.1+.5*n2+.2)*up*.6)
            parts.append((P,C,(.62 if not b else .5)+.1*n2))
        V=[];F=[];Cc=[];Rr=[];o=0
        for P,C,ro in parts: V.append(P.reshape(-1,3));F.append(grid_faces(P.shape[0],P.shape[1],wrap_u=True)+o);Cc.append(C.reshape(-1,3));Rr.append(np.broadcast_to(ro,P.shape[:2]).ravel());o+=P.shape[0]*P.shape[1]
        V=np.concatenate(V);out.append(mesh(f'p{i:02d}',V,np.concatenate(F),np.clip(np.concatenate(Cc),0,1),np.clip(np.concatenate(Rr),.05,1),{'coat':np.full(len(V),.0 if not b else .12,np.float32)},M['dry']))
    return out
def parmesano(b,H,only=None):
    pts=spread(30,.68,91,.17);out=[]
    for i,c in enumerate(pts):
        g=np.random.default_rng(1800+i);L=g.uniform(.075,.150);W=L*g.uniform(.40,.72);u=np.linspace(0,1,90);v=np.linspace(-1,1,44);U,V=np.meshgrid(u,v,indexing='ij');s=np.stack([U*2.2+i*3.1,V*0+(V>0)*5,0*U],-1)
        w=(.35+.65*np.sin(np.pi*U)**.5)*(1+.62*fbm(s,2.6,4,i%20,gain=.65));x=(U-.5)*L*(1+.10*fbm(np.stack([V*1.5+i,0*V,0*V],-1),2,2,4));y=V*w*W*.5;r=g.uniform(0,6.28);X=x*np.cos(r)-y*np.sin(r)+c[0];Y=x*np.sin(r)+y*np.cos(r)+c[1];h=H(X,Y)
        o=np.stack([X+i*.3,Y,0*X],-1);n=fbm(o,18,4,3);n2=fbm(o,60,2,5)
        if not b: z=h*.3+np.median(h)*.7+.010+.022*g.uniform(.2,1)*(2*U-1)**2*(1 if i%3 else -.4)+.012*g.uniform(-1,1)*V+.004*n;C=mixc(hexc('#FAF0CF'),hexc('#F0DCA6'),np.clip(.45+.8*n+.3*n2,0,1));C=mixc(C,hexc('#FFFBEA'),ss(.2,.7,n2)*.6);rg=.52;co=.08
        else: z=h+.0075+.0030*n+.0012*n2;e=ss(.55,1,np.maximum(np.abs(V),np.abs(2*U-1))+.25*n);C=mixc(hexc('#F0C76C'),hexc('#DD9C3A'),np.clip(.5+.8*n,0,1));C=mixc(C,hexc('#9C5417'),e*.72);rg=.36;co=.35
        out.append(add(np.stack([X,Y,np.maximum(z,h+.004)],-1).astype(np.float32),C,rg+.1*n2,M['dry'],f'p{i:02d}',co,wrap=False))
    return out
def tube(path,rad,flat=.45,nseg=10):
    p=np.asarray(path,np.float32);t=np.gradient(p,axis=0);t/=np.linalg.norm(t,axis=1,keepdims=True)+1e-9;up=np.array([0,0,1.]);s=np.cross(t,up);s/=np.linalg.norm(s,axis=1,keepdims=True)+1e-9;n=np.cross(s,t)
    a=np.linspace(0,2*np.pi,nseg,endpoint=False);rad=np.asarray(rad)[:,None,None];return p[:,None]+s[:,None]*np.cos(a)[None,:,None]*rad+n[:,None]*np.sin(a)[None,:,None]*rad*flat
def onion_strands(c,k,spreadr,H,seed,b,L=(.20,.42),rad=(.012,.021),lift=.030):
    """tiras anchas y planas de cebolla caramelizada: arcos en grupos casi paralelos, torcidos y vencidos por su peso"""
    g=np.random.default_rng(seed);out=[];ns=16;ang=np.linspace(0,2*np.pi,ns,endpoint=False);ca,sa=np.cos(ang),np.sin(ang)
    for j in range(k):
        if j%4==0: ga=g.uniform(0,6.283);go=g.normal(0,spreadr,2)*.60;gk=g.uniform(2.6,5.2)*g.choice([-1,1])
        m=60;l=g.uniform(*L);s=np.linspace(0,1,m);wig=fbm(np.stack([s*1.6+j,0*s+seed,0*s],-1),1.0,2,j%20);kap=gk*g.uniform(.8,1.25);a=ga+g.normal(0,.22)+kap*l*(s-.5)+wig*.75
        dx=np.cumsum(np.cos(a))*l/m;dy=np.cumsum(np.sin(a))*l/m;pe=(j%4-1.5)*.030;x=dx-dx.mean()+c[0]+go[0]-np.sin(ga)*pe+g.normal(0,.010);y=dy-dy.mean()+c[1]+go[1]+np.cos(ga)*pe+g.normal(0,.010)
        r=g.uniform(*rad)*(.30+.70*np.sin(np.pi*np.clip(s*.96+.02,0,1))**.38)*(1+.16*wig);lay=g.uniform(0,1);z=H(x,y)+.007+lift*lay*(.35+.65*np.sin(s*np.pi))
        p=np.stack([x,y,z],-1).astype(np.float32);t=np.gradient(p,axis=0);t/=np.linalg.norm(t,axis=1,keepdims=True)+1e-9;sd=np.cross(t,[0,0,1.]);sd/=np.linalg.norm(sd,axis=1,keepdims=True)+1e-9;up=np.cross(sd,t)
        ph=(g.normal(0,.55)+1.5*fbm(np.stack([s*1.3+9+j,0*s+seed,0*s],-1),1.0,2,(j+3)%20))[:,None,None];S=sd[:,None]*np.cos(ph)+up[:,None]*np.sin(ph);N=-sd[:,None]*np.sin(ph)+up[:,None]*np.cos(ph);R=r[:,None,None];rz=.0042*(1+.25*np.sin(ca*9+j))[None,:,None]
        P=p[:,None]+S*ca[None,:,None]*R+N*(sa[None,:,None]*rz*1.0+(ca**2)[None,:,None]*R*g.uniform(-.32,.32));hz=H(P[...,0],P[...,1])+.0025;P[...,2]=np.maximum(P[...,2],hz+.0012*(sa[None]+1))
        tone=g.beta(1.6,2.2);n=fbm(P+j,13,3,j%20);ve=.5+.5*np.sin(ca*15+j)[None,:]
        C=mixc(hexc('#EC9A48'),hexc('#963A10'),np.clip(tone*1.25+.55*n,0,1));C=mixc(C,hexc('#F0B878'),(ve*ss(.75,.0,tone))*.28);C=mixc(C,hexc('#64240A'),(np.abs(ca)[None,:]**7)*.55+0*n);C=mixc(C,hexc('#4E1C08'),ss(.25,.95,n+.45*tone)*.60)
        if b: C=mixc(C,hexc('#9A4C14'),.28+0*n);C=mixc(C,hexc('#2C1308'),ss(.55,1.15,np.abs(2*s-1)[:,None]*.78+.55*n+.35*(tone-.4))*.88)
        out.append((P.astype(np.float32),C,.26+.12*n))
    return out
def joinadd(parts,m,name,coat):
    V=[];F=[];C=[];Rr=[];o=0
    for P,c,r in parts: V.append(P.reshape(-1,3));F.append(grid_faces(P.shape[0],P.shape[1],wrap_v=True)+o);C.append(np.broadcast_to(c,P.shape).reshape(-1,3));Rr.append(np.broadcast_to(r,P.shape[:2]).ravel());o+=P.shape[0]*P.shape[1]
    V=np.concatenate(V);return mesh(name,V,np.concatenate(F),np.clip(np.concatenate(C),0,1),np.clip(np.concatenate(Rr),.05,1),{'coat':np.full(len(V),coat,np.float32)},m)
def cebolla(b,H,only=None):
    pts=spread(12,.60,111,.27);return [joinadd(onion_strands(c,17,.150,H,2100+i,b,L=(.22,.44),rad=(.0120,.0205),lift=.036),M['onion'],f'p{i:02d}',.85) for i,c in enumerate(pts)]
def oregano(b,H,only=None):
    g=np.random.default_rng(5);n=620;r=np.sqrt(g.uniform(0,.60,n));a=g.uniform(0,6.283,n);V=[];F=[];C=[];o=0
    for i in range(n):
        s=g.uniform(.006,.017);k=5;an=np.sort(g.uniform(0,6.283,k));e=np.stack([np.cos(an)*s,np.sin(an)*s*g.uniform(.35,.8),g.uniform(-.3,.5,k)*s],-1);t=g.uniform(0,6.283);x=e[:,0]*np.cos(t)-e[:,1]*np.sin(t)+r[i]*np.cos(a[i]);y=e[:,0]*np.sin(t)+e[:,1]*np.cos(t)+r[i]*np.sin(a[i])
        V.append(np.stack([x,y,e[:,2]],-1));c=mixc(hexc('#7D8446'),hexc('#4A4E22'),g.random()) if not b else mixc(hexc('#5A5526'),hexc('#231B0D'),g.random());C.append(np.repeat(c[None],k,0));F+=[[o,o+j,o+j+1] for j in range(1,k-1)];o+=k
    V=np.concatenate(V);V[:,2]+=H(V[:,0],V[:,1])+.006;return [mesh('p00',V,F,np.concatenate(C),.8,None,M['herb'],smooth=False)]
def film(mask,H,T,col,rough=.12,amax=.7,res=900,ext=.95):
    """líquido como película con transparencia según el espesor"""
    g=np.linspace(-ext,ext,res);X,Y=np.meshgrid(g,g,indexing='ij');p=np.stack([X,Y,0*X],-1).astype(np.float32);m=mask(p);z=H(X,Y)+T*m**.6+.0015
    ok=m>.012;idx=-np.ones(m.size,int);keep=ok.ravel();idx[keep]=np.arange(keep.sum());F=grid_faces(res,res);F=F[(idx[F]>=0).all(1)]
    P=np.stack([X,Y,z],-1).reshape(-1,3)[keep];C=col(p,m).reshape(-1,3)[keep];al=(ss(.0,.35,m)*amax).ravel()[keep]
    return mesh('p00',P,idx[F],C,rough,{'coat':np.ones(len(P),np.float32),'alpha':al},M['oil'])
def path_mask(path,rad,seed):
    pts=np.asarray(path,np.float32);pts=np.c_[pts,np.zeros(len(pts))];t=cKDTree(pts)
    def f(p):
        q=(p+np.stack([fbm(p,9,3,seed),fbm(p,9,3,seed+1),0*p[...,0]],-1)*.018).reshape(-1,3);d,i=t.query(q,workers=-1);w=rad*(1+.45*np.interp(i,np.arange(len(pts)),noise(pts*[1,1,0]+3,6,seed+2)));return (1-(d/w)**2).clip(0,1).reshape(p.shape[:-1])
    return f
def drizzle(turns,rmax,seed,amp=.05,n=1600):
    s=np.linspace(0,1,n);r=rmax*(1-.92*s);a=s*turns*2*np.pi;p=np.stack([r*np.cos(a),r*np.sin(a),0*s],-1);w=np.stack([fbm(np.stack([s*turns*2,0*s,0*s],-1),1,3,seed),fbm(np.stack([s*turns*2,0*s+4,0*s],-1),1,3,seed+1)],-1);return p[:,:2]+w*amp*2
def miel(b,H,only=None):
    m=path_mask(drizzle(5.2,.70,12,.07),.0112,31);c1,c2=(hexc('#FBC13A'),hexc('#DE8A12')) if not b else (hexc('#F0A526'),hexc('#B8620C'))
    def col(p,mm): C=mixc(c1,c2,np.clip(mm*.8+.25*fbm(p,12,3,7),0,1));return C
    return [film(m,H,.0125,col,.06,.66)]
def aji(b,H,only=None):
    g=np.random.default_rng(8);k=34;r=np.sqrt(g.uniform(.004,.50,k));a=g.uniform(0,6.283,k);c=np.stack([r*np.cos(a),r*np.sin(a),0*r],-1);rad=.012+.062*g.power(.6,k)**1.6;t=cKDTree(c);dz=path_mask(drizzle(2.4,.60,40,.09),.0095,51)
    def m(p):
        q=(p+np.stack([fbm(p,8,3,13),fbm(p,8,3,14),0*p[...,0]],-1)*.030).reshape(-1,3);d,i=t.query(q,k=2,workers=-1);v=(1-(d/rad[i])**2).clip(0,1).max(1).reshape(p.shape[:-1]);return np.maximum(v**.7,dz(p)*.8)
    def col(p,mm): return mixc(hexc('#E8650F'),hexc('#B8280A'),np.clip(mm*.9+.2*fbm(p,14,2,7),0,1))
    o=[film(m,H,.0085,col,.05,.74)]
    n=70;V=[];F=[];C=[];oo=0
    for i in range(n):
        j=g.integers(k);x0=c[j,0]+g.normal(0,rad[j]*.7);y0=c[j,1]+g.normal(0,rad[j]*.7);s=g.uniform(.006,.014);an=np.sort(g.uniform(0,6.283,5));e=np.stack([x0+np.cos(an)*s,y0+np.sin(an)*s*.6,g.uniform(0,.5,5)*s],-1);seed=g.random()<.35
        V.append(e);C.append(np.repeat((hexc('#E9C877') if seed else mixc(hexc('#B3170A'),hexc('#6B0D06'),g.random()))[None],5,0));F+=[[oo,oo+q,oo+q+1] for q in (1,2,3)];oo+=5
    V=np.concatenate(V);V[:,2]+=H(V[:,0],V[:,1])+.009;o.append(mesh('flk',V,F,np.concatenate(C),.35,None,M['herb'],smooth=False));return o
TOPS=dict(mozzarella=mozzarella,gorgonzola=gorgonzola,cabra=cabra,parmesano=parmesano,cebolla=cebolla,pepperoni=pepperoni,albahaca=basil,oregano=oregano,aji=aji,miel=miel)
