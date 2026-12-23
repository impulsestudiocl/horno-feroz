"""Compone el video del horno: placas por grupo de luz + llama simulada + brillo."""
import sys,os,json,subprocess;sys.path.insert(0,'r3d');sys.path.insert(0,'.')
import numpy as np,cv2
from numba import njit,prange
from exr import layers
from flama import tone
FX,FY=-1.55,1.35;CAM=np.array([0,-4.55,3.15]);TGT=np.array([0,.28,.42]);RD=3.35
def basis():
    f=TGT-CAM;f=f/np.linalg.norm(f);r=np.cross(f,[0,0,1]);r/=np.linalg.norm(r);u=np.cross(r,f);return f,r,u
@njit(parallel=True,fastmath=True)
def ray(Y,H,W,cx,cy,foc,C,f,r,u,FX,FY,wx,wy,wz,ds,x0,x1,y0,y1):
    nx,ny,nz=Y.shape;I=np.zeros((H,W),np.float32)
    for i in prange(y0,y1):
        for j in range(x0,x1):
            a=(j+.5-cx)/foc;b=-(i+.5-cy)/foc;dx=f[0]+a*r[0]+b*u[0];dy=f[1]+a*r[1]+b*u[1];dz=f[2]+a*r[2]+b*u[2];l=(dx*dx+dy*dy+dz*dz)**.5;dx/=l;dy/=l;dz/=l;s=0.
            t=3.6+ds*((i*7+j*13)%17)/17.
            while t<9.5:
                x=C[0]+dx*t;y=C[1]+dy*t;z=C[2]+dz*t;t+=ds
                if z<0: break
                q=(x*x+y*y)/(RD*RD)+(z*z)/(RD*RD*.64)
                if q>1.: continue
                k=max(0.,z-.55);k=k**1.45*.62
                sx=(x-FX-.75*k)/wx+.5;sy=(y-FY+.66*k)/wy+.5;sz=(z*(1.+.10*z))/wz
                if sx<0 or sy<0 or sz<0 or sx>1 or sy>1 or sz>1: continue
                p0=sx*(nx-1.02);p1=sy*(ny-1.02);p2=sz*(nz-1.02);i0=int(p0);j0=int(p1);k0=int(p2);fx=p0-i0;fy=p1-j0;fz=p2-k0
                v=(((Y[i0,j0,k0]*(1-fx)+Y[i0+1,j0,k0]*fx)*(1-fy)+(Y[i0,j0+1,k0]*(1-fx)+Y[i0+1,j0+1,k0]*fx)*fy)*(1-fz)+((Y[i0,j0,k0+1]*(1-fx)+Y[i0+1,j0,k0+1]*fx)*(1-fy)+(Y[i0,j0+1,k0+1]*(1-fx)+Y[i0+1,j0+1,k0+1]*fx)*fy)*fz)
                if v>.012:
                    e=min(1.,(v-.012)/.15);e=e*e*(3-2*e);s+=e*(.25+1.0*v)*min(1.,(1.-q)*9.)
            I[i,j]=s*ds/wx*112*2.0
    return I
def film(x,ex): x=np.maximum(x*ex,0);x=x*(2.51*x+.03)/(x*(2.43*x+.59)+.14);return np.clip(x,0,1)
def main(vista,q,frames,out,W0,H0,lens,shx,shy):
    W,H=int(W0*q),int(H0*q);mx=max(W,H);foc=lens/36*mx;cx=W/2-shx*mx;cy=H/2+shy*mx;d=layers(f'{src}/placa_{vista}.exr');g=lambda n:d[(f'ViewLayer.{n}',f'ViewLayer.{n}')][...,:3].astype(np.float32)
    N=['izq','der','alto','boca','brasa'];LG={n:np.nan_to_num(g('Combined_'+n)) for n in N};C=np.nan_to_num(g('Combined'));bl=lambda a:cv2.GaussianBlur(a,(0,0),max(1.2,3.2*q));S=sum(bl(v) for v in LG.values())+1e-5;P={n:C*bl(LG[n])/S for n in N}
    for n in P:
        if P[n].shape[:2]!=(H,W): P[n]=cv2.resize(P[n],(W,H),interpolation=cv2.INTER_CUBIC)
    f,r,u=basis();wx,wy,wz=2.0,1.68,3.5;fr=frames;Ys=[np.load(f'{sim}/{i:03d}.npy') for i in fr];ny=Ys[0]
    e=np.array([[y[:y.shape[0]//2,:,:].mean(),y[y.shape[0]//2:].mean(),y[:,:,int(y.shape[2]*.45):].mean()] for y in Ys]);e/=e.mean(0)
    import scipy.ndimage as nd
    e=nd.gaussian_filter1d(e,1.1,axis=0,mode='wrap');e=np.clip(1+(e-1)*np.array([1.15,1.15,.75]),.45,1.8);return W,H,foc,cx,cy,f,r,u,wx,wy,wz,Ys,e,P
def frame(I,e,P,q,ex=float(os.environ.get('EX','.62'))):
    fl=tone(I,1.30);flh=(fl**1.0)*(1+2.4*np.clip(fl[...,1:2]-.35,0,1));L=(P['izq']*e[0]+P['der']*e[1]+P['alto']*e[2])*np.array([1.08,.86,.70],np.float32)+P['boca']*2.6+P['brasa']*(.5+.2*e[0]);x=film(L,ex);x=x**1.12;occ=1-.35*np.clip(I[...,None]/25,0,1);X=x*occ+flh*.92
    b=cv2.GaussianBlur(np.maximum(flh-.25,0),(0,0),26*q)*.30+cv2.GaussianBlur(np.maximum(flh-.2,0),(0,0),90*q)*.24;X=X+b*np.array([1,.52,.20]);X=X*(1+X/6.5)/(1+X*.55);X=X*1.18
    return np.clip(X,0,1)**(1/2.2)
if __name__=='__main__':
    vista,q,out,mode,src,sim=sys.argv[1],float(sys.argv[2]),sys.argv[3],sys.argv[4],sys.argv[5],sys.argv[6]
    from ast import literal_eval;import re
    V=literal_eval('{'+','.join(f"'{a}':{b}" for a,b in re.findall(r"(ancha|alta)=(\([^()]*\([^()]*\)\))",open('r3d/horno.py').read()))+'}')[vista];n=len([x for x in os.listdir(sim) if x.endswith('.npy')])
    fr=list(range(n)) if mode=='video' else [int(x) for x in mode.split(',')];A=main(vista,q,fr,out,V[0],V[1],V[2],*V[3]);W,H,foc,cx,cy,f,r,u,wx,wy,wz,Ys,e,P=A
    # hollín: la bóveda se pierde en negro hacia arriba
    import scipy.ndimage as nd
    ruido=sum(cv2.resize(np.random.default_rng(3+i).normal(0,1,(5*2**i,4*2**i)).astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC)*.55**i for i in range(5));jj,ii=np.meshgrid((np.arange(W)+.5-cx)/foc,-(np.arange(H)+.5-cy)/foc);D=f[None,None]+jj[...,None]*r+ii[...,None]*u;S_=np.array([1,1,1/.64]);aa=(D*D*S_).sum(-1);bb=(D*CAM*S_).sum(-1);cc=(CAM*CAM*S_).sum()-RD*RD;t_=(-bb+np.sqrt(np.maximum(bb*bb-aa*cc,0)))/aa;z_=CAM[2]+t_*D[...,2]
    if os.environ.get('ZV'): print('altura en la boveda',[(px_,py_,round(float(z_[py_,px_]),2)) for px_,py_ in eval(os.environ['ZV'])])
    t=np.clip((float(os.environ.get('ZT','1.62'))-z_+ruido*.07)/.62,0,1);HOL=(t*t*(3-2*t))[...,None].astype(np.float32)
    for n_ in P: P[n_]=P[n_]*HOL
    # zona que ocupa el fuego: solo ahí se trazan rayos
    c=4;b_=np.zeros((H//c,W//c),bool)
    for k in range(0,len(fr),9): b_|=ray(Ys[k].astype(np.float32)/255,H//c,W//c,cx/c,cy/c,foc/c,CAM,f,r,u,FX,FY,wx,wy,wz,.05,0,W//c,0,H//c)>1e-3
    yy,xx=np.where(b_);X0,X1,Y0,Y1=max(0,xx.min()*c-70),min(W,xx.max()*c+70),max(0,yy.min()*c-70),min(H,yy.max()*c+70);print('zona',X0,X1,Y0,Y1,'de',W,H,flush=True)
    def I_(k): return ray(Ys[k].astype(np.float32)/255,H,W,cx,cy,foc,CAM,f,r,u,FX,FY,wx,wy,wz,.018,X0,X1,Y0,Y1)
    if mode!='video': cv2.imwrite(out,np.concatenate([(frame(I_(k),e[k],P,q)*255).astype(np.uint8)[...,::-1] for k in range(len(fr))],1))
    else:
        K=20;M=n-K;pr=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-','-an','-c:v','libx264','-preset','slow','-crf',os.environ.get('CRF','23'),'-pix_fmt','yuv420p','-movflags','+faststart',out],stdin=subprocess.PIPE)
        g=np.random.default_rng(0)
        for k in range(M):
            I=I_(k);ee=e[k]
            if k<K: t=(k+.5)/K;t=t*t*(3-2*t);I=I*t+I_(M+k)*(1-t);ee=e[k]*t+e[M+k]*(1-t)
            F=frame(I,ee,P,q);F=F+g.normal(0,.006,F.shape[:2])[...,None];im=(np.clip(F,0,1)*255).astype(np.uint8)[...,::-1];pr.stdin.write(im.tobytes())
            if k==0: cv2.imwrite(out.replace('.mp4','.png'),im)
        pr.stdin.close();pr.wait();print('VIDEO',out,M)
