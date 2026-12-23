from core import *
R=1.0
class Dough:
    """Masa: superficie de revolución con borde irregular. baked=0 cruda, baked=1 horneada."""
    def __init__(s,baked,sauce=True,seed=3,nt=2400,nv=760):
        s.b=baked;s.sauce=sauce;s.seed=seed;s.nt=nt;s.nv=nv;s._build()
    def _build(s):
        b=s.b;nt,nv=s.nt,s.nv;th=np.linspace(0,2*np.pi,nt,endpoint=False).astype(np.float32)
        ring=np.stack([np.cos(th),np.sin(th),np.zeros_like(th)],-1)
        n1=fbm(ring,1.3,3,s.seed+1);n2=fbm(ring,3.4,3,s.seed+2);n3=fbm(ring,2.1,2,s.seed+3)
        Ro=R*(.985+.022*n1+.008*n2)
        w=(.205 if b else .185)*(1+.16*n3+.10*n2)
        h=(.165 if b else .098)*(1+(.30 if b else .10)*n2+(.16 if b else .06)*n1)
        if b: # burbujas grandes del borde
            g=np.random.default_rng(s.seed+50)
            for a in g.uniform(0,2*np.pi,9):
                d=np.angle(np.exp(1j*(th-a)));k=np.exp(-(d/g.uniform(.05,.13))**2);h=h+k*g.uniform(.02,.055);w=w+k*g.uniform(.01,.04)
        flat=.026 if b else .03
        nf=int(nv*.56);na=nv-nf
        t=np.linspace(0,1,nf)[None,:];ph=np.linspace(np.pi*.98,-np.pi*.42,na)[None,:]
        ri=(Ro-w)[:,None];r=np.concatenate([t**.8*ri*.999,(Ro-w/2)[:,None]+(w/2)[:,None]*np.cos(ph)],1)
        z=np.concatenate([np.full((nt,nf),flat),flat*.6+(h*.42)[:,None]+(h*.58)[:,None]*np.sin(ph)],1)
        z=np.maximum(z,0.0);k=nv/760
        r=gaussian_filter1d(r,9*k,axis=1,mode='nearest');z=gaussian_filter1d(z,11*k,axis=1,mode='nearest')
        r[:,0]=0
        P=np.stack([r*np.cos(th)[:,None],r*np.sin(th)[:,None],z],-1).astype(np.float32)
        N=normals_grid(P,True);N[:,:4]=(0,0,1);s_flip=np.sign(N[:,nf//2,2].mean());N*=s_flip
        rim=ss(-.05,.035,(r-ri));s.rimw=rim
        up=np.clip(N[...,2],0,1)
        # relieve
        d=rim*(fbm(P,4.2,3,s.seed+9)*(.020 if b else .010)+fbm(P,11,3,s.seed+12)*(.007 if b else .0035))
        g=np.random.default_rng(s.seed+77)
        if b:
            nb=190;a=g.uniform(0,2*np.pi,nb);iv=(g.beta(1.7,1.9,nb)*(na*.80)+nf*1.0).astype(int).clip(0,nv-1);ia=(a/(2*np.pi)*nt).astype(int)%nt
            c=P[ia,iv];rad=.018+.062*g.power(.55,nb)**2.0;amp=rad*g.uniform(.16,.42,nb)
            Pb=P+np.stack([noise(P,9,71),noise(P,9,72),noise(P,9,73)],-1)*.022
            dd,ii=worley(Pb,c,4);blis=np.zeros(P.shape[:2])
            for j in range(4):
                q=dd[...,j]/rad[ii[...,j]];blis=np.hypot(blis,(1-q*q).clip(0,1)**1.7*amp[ii[...,j]])
            d=d+rim*(blis+.0035*ridged(P,16,3,s.seed+74)-.0022*ss(.55,.9,ridged(P,7,4,s.seed+75)))
        else:
            nb=46;a=g.uniform(0,2*np.pi,nb);iv=(g.uniform(0,1,nb)*(na*.7)+nf).astype(int);ia=(a/(2*np.pi)*nt).astype(int)%nt
            c=P[ia,iv];rad=.016+.040*g.power(.6,nb)**2
            dd,ii=worley(P,c,1);q=dd[...,0]/rad[ii[...,0]] if ii.ndim==3 else dd/rad[ii]
            d=d+rim*(1-q*q).clip(0,1)**1.8*.010+rim*.0016*ridged(P,13,3,s.seed+74)
        d=d+(1-rim)*fbm(P,6,3,s.seed+20)*(.006 if b else .004)
        # salsa
        rr=r;edge=(Ro-w)[:,None]-.010+.028*fbm(P*[1,1,0],5,3,s.seed+30);sm=ss(0,.022,edge-rr)
        ang=th[:,None];warp=fbm(P*[1,1,0],2.4,3,s.seed+31)
        spiral=np.sin(rr*40-ang*1.0+warp*2.2+.5*noise(P*[1,1,0],7,s.seed+35))
        pulp=fbm(P*[1,1,0],17,3,s.seed+33);pulp2=noise(P*[1,1,0],38,s.seed+34)
        g2=np.random.default_rng(s.seed+99);npul=900;pr=np.sqrt(g2.uniform(0,.70,npul));pa=g2.uniform(0,2*np.pi,npul)
        pc=np.stack([pr*np.cos(pa),pr*np.sin(pa),np.zeros(npul)],-1);prad=.007+.030*g2.power(.5,npul)**2.2
        Pw=(P+np.stack([fbm(P,16,3,60),fbm(P,16,3,61),0*r],-1)*.034)*[1,1,0]
        dd,ii=worley(Pw,pc,2);ch=np.zeros(P.shape[:2])
        for j in range(2):
            q=dd[...,j]/prad[ii[...,j]];ch=np.maximum(ch,ss(1.05,.55,q)*prad[ii[...,j]]*.55)
        gr=ridged(P*[1,1,0],26,4,s.seed+36);gr2=fbm(P*[1,1,0],52,3,s.seed+37)
        sh=.008+(.0088*spiral*(.75+.5*warp)+pulp*.0050+gr*.0050+gr2*.0026+pulp2*.0014+ch*.42)*(1 if not b else .8)
        if not s.sauce: sh=.006+.0050*spiral*(.6+.4*warp)+pulp*.0030+(.0100*ss(.1,.6,fbm(P*[1,1,0],8,3,s.seed+38)) if b else 0)
        d=d+sm*sh
        P=P+N*d[...,None];P[...,2]=np.maximum(P[...,2],0)
        s.P=P;s.th=th;s.r=r;s.nf=nf;s.edge=np.asarray(Ro-w)
        # color
        n_a=fbm(P,3.2,4,s.seed+40);n_b=fbm(P,9,4,s.seed+41);n_c=fbm(P,28,3,s.seed+42)
        if b:
            cream=hexc('#EBCB92');gold=hexc('#D09347');toast=hexc('#9A5522');dark=hexc('#4A2411');char=hexc('#17100C')
            hh=ss(.05,.20,P[...,2]);crest=ss(.0,.022,blis);t1=np.clip(.30+.50*n_a+.34*n_b+.46*hh*up+.30*crest-.06,0,1);C=mixc(cream,gold,t1)
            C=mixc(C,toast,ss(.50,1.12,t1+.34*n_b+.16*n_c+.16*crest)*.90)
            C=mixc(C,hexc('#F2DDB4'),ss(.05,.75,n_c*.5-n_a*.7+.05)*.42*(1-hh*.6))
            # manchas de leopardo: campo suave de quemaduras, no discos
            ns=820;a=g.uniform(0,2*np.pi,ns);cl=fbm(np.stack([np.cos(a),np.sin(a),0*a],-1),1.9,3,s.seed+70)
            keep=cl+g.uniform(-.35,.35,ns)>-.30;a=a[keep];ns=len(a);iv=(nf+na*(.08+.66*g.beta(1.6,2.0,ns))).astype(int);ia=(a/(2*np.pi)*nt).astype(int)%nt
            c=P[ia,iv];rad=.0045+.036*g.power(.6,ns)**3.0;st=g.uniform(.55,1.25,ns)
            Pq=P+np.stack([fbm(P,20,3,81),fbm(P,20,3,82),fbm(P,20,3,83)],-1)*.020
            dd,ii=worley(Pq,c,7);sp=np.zeros(P.shape[:2]);halo=sp.copy()
            for j in range(7):
                q=dd[...,j]/rad[ii[...,j]];sp=sp+st[ii[...,j]]*np.exp(-q**2.6*.75);halo=halo+.8*np.exp(-(q/2.3)**2)
            sp=sp+.14*n_c*ss(.1,.5,sp);halo=np.clip(halo,0,1.3)
            C=mixc(C,toast,np.clip(halo*.62,0,.8)*rim);C=mixc(C,dark,ss(.22,.80,sp)*rim*.90);C=mixc(C,char,ss(.62,1.12,sp)*rim*.92)
            # cenicilla del fondo del horno
            fl=ss(.18,.62,fbm(P,7,4,s.seed+44)+.25*n_c)*rim*.34;C=mixc(C,hexc('#F3E6CF'),fl*(1-sp))
            rough=.62+.16*n_b;coat=np.zeros_like(rough)
            inner=hexc('#E3B876');C=mixc(C,mixc(inner,toast,ss(0,.7,n_b+.2)),(1-rim)*.85)
        else:
            C=mixc(hexc('#F2E3C6'),hexc('#E6D0A8'),np.clip(.5+.5*n_a+.2*n_b,0,1))
            pw=fbm(P,75,3,s.seed+45);fl=np.clip(ss(-.35,.75,fbm(P,4.0,5,s.seed+44)+.30*n_c+.55*pw*.6),0,1)*(.30+.70*up);C=mixc(C,hexc('#FBF7F0'),fl*.80)
            rough=.55+.35*fl;coat=np.zeros_like(rough)
        if s.sauce:
            if b: ca,cb,cc=hexc('#A32A0E'),hexc('#7A1608'),hexc('#CC5A1E')
            else: ca,cb,cc=hexc('#C6240F'),hexc('#98130A'),hexc('#DE4A20')
            tt=np.clip(.5+.55*pulp+.35*n_a,0,1);Sg=mixc(ca,cb,np.clip(ss(.35,.95,tt)*.55+ss(.1,-.9,spiral)*.35+ss(.2,.8,gr2)*.30,0,1));Sg=mixc(Sg,cc,ss(.45,1.1,1-tt+.30*spiral+.35*gr2)*.62)
            Sg=mixc(Sg,hexc('#D8391A') if not b else hexc('#B8350F'),ss(.003,.012,ch)*.50)
            if b: Sg=mixc(Sg,hexc('#4A0F07'),ss(.05,0,edge-rr)*.55+ss(.3,.75,n_b)*.25)
            thin=ss(.0,1,sm);C=mixc(C,Sg,thin)
            # semillas y orégano fino de la salsa
            nsd=95;sr=np.sqrt(g2.uniform(0,.66,nsd));sa=g2.uniform(0,2*np.pi,nsd);sc=np.stack([sr*np.cos(sa),sr*np.sin(sa),np.zeros(nsd)],-1)
            dd,ii=worley(P*[1,1,0],sc,1);dd=dd.reshape(P.shape[:2]);C=mixc(C,hexc('#E8B45A') if not b else hexc('#B97A30'),(1-ss(.0035,.0058,dd))*sm*.85)
            rough=rough*(1-sm)+sm*np.clip((.36 if not b else .40)+.20*n_b+.16*gr2-.10*ss(.002,.010,ch),.1,1);coat=sm*np.clip((.42 if not b else .34)+.55*pulp+.25*ss(.002,.01,ch),0,1)
        else:
            cr=mixc(hexc('#FBF3DE'),hexc('#F1E2BE'),np.clip(.5+.5*pulp+.3*n_b,0,1)) if not b else mixc(hexc('#F6E1AE'),hexc('#E7BE74'),np.clip(.45+.6*pulp+.4*n_b,0,1))
            if b:
                br=fbm(P*[1,1,0],8,3,s.seed+38);cr=mixc(cr,hexc('#D08B3C'),ss(-.12,.50,br+.22*n_c)*.80);cr=mixc(cr,hexc('#8A4817'),ss(.24,.72,br+.30*n_c)*.80);cr=mixc(cr,hexc('#3E1C0A'),ss(.50,.85,br+.30*n_c)*.6);cr=mixc(cr,hexc('#C98A44'),ss(.05,0,edge-rr)*.6)
            C=mixc(C,cr,sm);rough=rough*(1-sm)+sm*(.36+.15*n_b);coat=sm*.45
        s.C=np.clip(C,0,1);s.rough=np.clip(rough,.05,1);s.coat=coat
        # mapa de altura consultable
        s._tree=None
    def H(s,x,y):
        """altura de la superficie en (x,y)"""
        if s._tree is None:
            q=s.P[::6,:int(s.nf*1.55):3].reshape(-1,3);s._q=q;s._tree=cKDTree(q[:,:2])
        d,i=s._tree.query(np.stack([np.ravel(x),np.ravel(y)],-1),k=5,workers=-1);w=1/(d+1e-3);return ((s._q[i,2]*w).sum(1)/w.sum(1)).reshape(np.shape(x))
    def obj(s,material):
        F=grid_faces(s.nt,s.nv,wrap_u=True)
        return mesh('masa',s.P,F,s.C,s.rough,{'coat':s.coat},material)
def dough_mat(): return mat('masa',sss=.22,sss_r=(1,.45,.22),sss_scale=.022,coat='coat',coat_r=.12,bump=.22,bump_scale=95,bump_detail=8)

import os
def cached(b,sauce,q,cache):
    """Guarda la malla para no recalcularla en cada render."""
    f=f"{cache}/d_{int(b)}{int(sauce)}_{q}.npz"
    if not os.path.exists(f):
        d=Dough(b,sauce,nt=int(2400*q),nv=int(760*q));np.savez(f,P=d.P,C=d.C.astype(np.float32),rough=d.rough.astype(np.float32),coat=d.coat.astype(np.float32),nf=d.nf,edge=d.edge)
    z=np.load(f);d=Dough.__new__(Dough);d.P=z['P'];d.C=z['C'];d.rough=z['rough'];d.coat=z['coat'];d.nf=int(z['nf']);d.edge=z['edge'];d.nt,d.nv=d.P.shape[:2];d._tree=None;return d
