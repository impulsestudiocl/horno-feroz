"""Fuego 3D: fluido incompresible con coordenada de reacción (combustión), flotabilidad y vorticidad. Proyección con la cámara del horno."""
import numpy as np,numba as nb,time,sys,os
from numba import njit,prange
from scipy.fft import dctn,idctn
nb.set_num_threads(4)
@njit(parallel=True,fastmath=True)
def samp(f,x,y,z):
    nx,ny,nz=f.shape;o=np.empty(x.shape,np.float32)
    for i in prange(x.shape[0]):
        for j in range(x.shape[1]):
            for k in range(x.shape[2]):
                a=min(max(x[i,j,k],0.),nx-1.001);b=min(max(y[i,j,k],0.),ny-1.001);c=min(max(z[i,j,k],0.),nz-1.001)
                i0=int(a);j0=int(b);k0=int(c);fx=a-i0;fy=b-j0;fz=c-k0
                c00=f[i0,j0,k0]*(1-fx)+f[i0+1,j0,k0]*fx;c10=f[i0,j0+1,k0]*(1-fx)+f[i0+1,j0+1,k0]*fx;c01=f[i0,j0,k0+1]*(1-fx)+f[i0+1,j0,k0+1]*fx;c11=f[i0,j0+1,k0+1]*(1-fx)+f[i0+1,j0+1,k0+1]*fx
                o[i,j,k]=(c00*(1-fy)+c10*fy)*(1-fz)+(c01*(1-fy)+c11*fy)*fz
    return o
@njit(parallel=True,fastmath=True)
def adv(f,u,v,w,dt,mac):
    nx,ny,nz=f.shape;fw=np.empty_like(f);o=np.empty_like(f)
    def tri(g,a,b,c):
        a=min(max(a,0.),nx-1.001);b=min(max(b,0.),ny-1.001);c=min(max(c,0.),nz-1.001);i0=int(a);j0=int(b);k0=int(c);fx=a-i0;fy=b-j0;fz=c-k0
        p=(g[i0,j0,k0],g[i0+1,j0,k0],g[i0,j0+1,k0],g[i0+1,j0+1,k0],g[i0,j0,k0+1],g[i0+1,j0,k0+1],g[i0,j0+1,k0+1],g[i0+1,j0+1,k0+1])
        r=((p[0]*(1-fx)+p[1]*fx)*(1-fy)+(p[2]*(1-fx)+p[3]*fx)*fy)*(1-fz)+((p[4]*(1-fx)+p[5]*fx)*(1-fy)+(p[6]*(1-fx)+p[7]*fx)*fy)*fz
        return r,min(p),max(p)
    for i in prange(nx):
        for j in range(ny):
            for k in range(nz): fw[i,j,k]=tri(f,i-dt*u[i,j,k],j-dt*v[i,j,k],k-dt*w[i,j,k])[0]
    if not mac: return fw
    for i in prange(nx):
        for j in range(ny):
            for k in range(nz):
                bk=tri(fw,i+dt*u[i,j,k],j+dt*v[i,j,k],k+dt*w[i,j,k])[0];_,lo,hi=tri(f,i-dt*u[i,j,k],j-dt*v[i,j,k],k-dt*w[i,j,k])
                o[i,j,k]=min(max(fw[i,j,k]+.5*(f[i,j,k]-bk),lo),hi)
    return o
@njit(parallel=True,fastmath=True)
def curl_conf(u,v,w,eps,fx,fy,fz):
    nx,ny,nz=u.shape;m=np.zeros_like(u);cx=np.zeros_like(u);cy=np.zeros_like(u);cz=np.zeros_like(u)
    for i in prange(1,nx-1):
        for j in range(1,ny-1):
            for k in range(1,nz-1):
                a=.5*((w[i,j+1,k]-w[i,j-1,k])-(v[i,j,k+1]-v[i,j,k-1]));b=.5*((u[i,j,k+1]-u[i,j,k-1])-(w[i+1,j,k]-w[i-1,j,k]));c=.5*((v[i+1,j,k]-v[i-1,j,k])-(u[i,j+1,k]-u[i,j-1,k]))
                cx[i,j,k]=a;cy[i,j,k]=b;cz[i,j,k]=c;m[i,j,k]=(a*a+b*b+c*c)**.5
    for i in prange(1,nx-1):
        for j in range(1,ny-1):
            for k in range(1,nz-1):
                gx=.5*(m[i+1,j,k]-m[i-1,j,k]);gy=.5*(m[i,j+1,k]-m[i,j-1,k]);gz=.5*(m[i,j,k+1]-m[i,j,k-1]);l=(gx*gx+gy*gy+gz*gz)**.5+1e-5;gx/=l;gy/=l;gz/=l
                fx[i,j,k]=eps*(gy*cz[i,j,k]-gz*cy[i,j,k]);fy[i,j,k]=eps*(gz*cx[i,j,k]-gx*cz[i,j,k]);fz[i,j,k]=eps*(gx*cy[i,j,k]-gy*cx[i,j,k])
def simulate(N,frames,out,pre=70,sub=2):
    nx,ny,nz=N;g=np.random.default_rng(2);u=np.zeros(N,np.float32);v=u.copy();w=u.copy();Y=u.copy()
    X,Yy,Z=np.meshgrid(np.arange(nx),np.arange(ny),np.arange(nz),indexing='ij');h=nx/112.
    lam=[2*(np.cos(np.pi*np.arange(n)/n)-1) for n in N];L=lam[0][:,None,None]+lam[1][None,:,None]+lam[2][None,None,:];L[0,0,0]=1;L=L.astype(np.float32)
    logs=[((.34,.52,.075),(.17,.05,.022),.45,1.),((.64,.44,.07),(.17,.05,.022),-.40,.95),((.50,.58,.145),(.13,.05,.02),.15,.85)]
    src=np.zeros(N,np.float32)
    for (cx,cy,cz),(rx,ry,rz),a,s in logs:
        dx=X/nx-cx;dy=(Yy/ny-cy)*ny/nx;dz=(Z/nz-cz)*nz/nx;ex=dx*np.cos(a)+dy*np.sin(a);ey=-dx*np.sin(a)+dy*np.cos(a);src=np.maximum(src,s*np.clip(1.6*(1-((ex/rx)**2+(ey/ry)**2+(dz/(rz*2.2))**2)),0,1))
    K=[(g.normal(0,1,3)*np.array([9,9,5]),g.uniform(0,6.28),g.uniform(2,6)) for _ in range(10)]
    damp=np.clip((nz*.97-Z)/(nz*.16),0,1).astype(np.float32);fx=np.zeros(N,np.float32);fy=fx.copy();fz=fx.copy();dt=1.;rate=float(os.environ.get('RATE',.0078))/h;bu=float(os.environ.get('BU',.20))*h
    os.makedirs(out,exist_ok=True);t0=time.time()
    ex=np.stack([X/nx,Yy/nx,Z/nx],-1).astype(np.float32)
    for f in range(-pre,frames):
        for q in range(sub):
            t=(f*sub+q)*.055;n=sum(np.sin(ex@k.astype(np.float32)+p+t*s) for k,p,s in K)/3.2
            S=src*np.clip(.62+.62*n,0,1.0);Y=np.maximum(Y,S.astype(np.float32))
            T=np.where(Y>0,np.clip(Y*3.2,0,1)*(1.05-.35*Y),0).astype(np.float32)
            curl_conf(u,v,w,float(os.environ.get('VO',.10))*h**.5,fx,fy,fz);u+=dt*fx;v+=dt*fy;w+=dt*(fz+bu*T);u*=.996;v*=.996;w*=.997;w=w*damp+(1-damp)*w*.85;Y=(Y*(.965+.035*damp)).astype(np.float32)
            div=np.zeros(N,np.float32);div[1:-1]+=.5*(u[2:]-u[:-2]);div[:,1:-1]+=.5*(v[:,2:]-v[:,:-2]);div[:,:,1:-1]+=.5*(w[:,:,2:]-w[:,:,:-2])
            div-=(.045*(Y>.15)*(Y<.85)).astype(np.float32)
            P=idctn(dctn(div,type=2,workers=4)/L,type=2,workers=4).astype(np.float32);u[1:-1]-=.5*(P[2:]-P[:-2]);v[:,1:-1]-=.5*(P[:,2:]-P[:,:-2]);w[:,:,1:-1]-=.5*(P[:,:,2:]-P[:,:,:-2])
            u[0]=u[-1]=0;v[:,0]=v[:,-1]=0;w[:,:,0]=0
            nu=adv(u,u,v,w,dt,True);nv=adv(v,u,v,w,dt,True);nw=adv(w,u,v,w,dt,True);Y=adv(Y,u,v,w,dt,True);u,v,w=nu,nv,nw
            Y=np.maximum(Y-rate,0)
        if f>=0: np.save(f'{out}/{f:03d}.npy',(Y*255).astype(np.uint8))
        if f%20==0: print('f',f,round(time.time()-t0),float(np.abs(w).max()),float((Y>0).mean()),flush=True)
@njit(parallel=True,fastmath=True)
def march(Y,H,W,ox,oy,oz,dx,dy,dz,steps,ds):
    """integra emisión a lo largo de cada rayo; devuelve profundidad óptica de llama"""
    nx,ny,nz=Y.shape;I=np.zeros((H,W),np.float32)
    for i in prange(H):
        for j in range(W):
            s=0.
            for k in range(steps):
                a=ox[i,j]+dx[i,j]*k*ds;b=oy[i,j]+dy[i,j]*k*ds;c=oz[i,j]+dz[i,j]*k*ds
                if a<0 or b<0 or c<0 or a>nx-1.01 or b>ny-1.01 or c>nz-1.01: continue
                i0=int(a);j0=int(b);k0=int(c);fx=a-i0;fy=b-j0;fz=c-k0
                y=(((Y[i0,j0,k0]*(1-fx)+Y[i0+1,j0,k0]*fx)*(1-fy)+(Y[i0,j0+1,k0]*(1-fx)+Y[i0+1,j0+1,k0]*fx)*fy)*(1-fz)+((Y[i0,j0,k0+1]*(1-fx)+Y[i0+1,j0,k0+1]*fx)*(1-fy)+(Y[i0,j0+1,k0+1]*(1-fx)+Y[i0+1,j0+1,k0+1]*fx)*fy)*fz)
                if y>.012:
                    e=min(1.,(y-.012)/.16);e=e*e*(3-2*e);s+=e*(.25+1.0*y)
            I[i,j]=s*ds
    return I
def tone(I,ex=1.):
    I=I*ex;R=1-np.exp(-I*.150);G=(1-np.exp(-(I**1.35)*.0165))*.80;B=(1-np.exp(-(I**1.9)*.00095))*.42;return np.stack([R,G,B],-1)
if __name__=='__main__':
    r=int(sys.argv[2]);simulate((r,int(r*.8),int(r*1.75)),int(sys.argv[3]),sys.argv[1],pre=int(sys.argv[4]))
