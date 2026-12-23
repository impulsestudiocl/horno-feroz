import random,base64
# --- llamas de borde ---
def flames(L,hmin,hmax,wmin,wmax,seed,valley=.16):
    r=random.Random(seed);x=0;xs=[]
    while x<L: w=r.uniform(wmin,wmax);xs.append((x,min(L,x+w)));x+=w
    if xs[-1][1]-xs[-1][0]<wmin*.6: a=xs.pop();xs[-1]=(xs[-1][0],L)
    d=f"M0,0 L0,{hmin*valley:.1f} ";prev=hmin*valley
    for i,(a,b) in enumerate(xs):
        w=b-a;edge=min(1,(min(a,L-b)+60)/260);h=r.uniform(hmin,hmax)*(.55+.45*edge);lean=r.choice([-1,1])*r.uniform(.10,.42)*w;tx=a+w*.5+lean;v=h*r.uniform(valley*.7,valley*1.5)
        s=1 if lean>0 else -1
        # S: panza, cintura y punta enrulada
        d+=f"C{a+w*.02:.1f},{h*.42:.1f} {a+w*(.34-.20*s):.1f},{h*.50:.1f} {a+w*(.30+.10*s):.1f},{h*.70:.1f} S{tx-s*w*.10:.1f},{h*.92:.1f} {tx:.1f},{h:.1f} "
        d+=f"C{tx+s*w*.10:.1f},{h*.80:.1f} {a+w*(.86 if s>0 else .60):.1f},{h*.66:.1f} {a+w*(.80 if s>0 else .66):.1f},{h*.46:.1f} S{b-w*.10:.1f},{v*1.5:.1f} {b:.1f},{v:.1f} "
    return d+f"L{L},0 Z"
S=2048;logo='data:image/webp;base64,'+base64.b64encode(open('logo.webp','rb').read()).decode()
import math
T="M-.52,0 C-.58,.22 -.34,.34 -.31,.54 C-.29,.70 -.12,.79 .10,1.02 C.05,.80 .17,.72 .27,.55 C.39,.37 .55,.26 .52,0 Z"
def tongues():
    r=random.Random(4);out=[];n=9
    for k in range(4):
        for i in range(n):
            u=(i+.5)/n;x=u*S;big=(i%2==0);h=(372 if big else 270)*(1.0-.10*math.cos((u-.5)*math.pi))*r.uniform(.93,1.07);w=270 if big else 215;m=1 if (i<n/2) else -1
            if i==n//2: m=1 if k%2 else -1
            ang=(.5-u)*38
            out.append((k,x,h,w*m,ang))
    return out
def layer(scale,fill,stroke=''):
    g=''
    for k,x,h,w,a in tongues():
        g+=f'<g transform="rotate({90*k} {S/2} {S/2}) translate({x:.1f} {S+34}) rotate({-a:.1f}) scale({w*scale:.2f} {-h*(scale*.92+.08):.2f})"><path d="{T}" fill="{fill}" {stroke} vector-effect="non-scaling-stroke"/></g>'
    return g
frame=lambda c,w:f'<rect x="0" y="0" width="{S}" height="{S}" fill="none" stroke="{c}" stroke-width="{w}"/>'
svg=f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {S} {S}" width="{S}" height="{S}"><rect width="{S}" height="{S}" fill="#F7EFE2"/>
{layer(1,"#1E1A17",'stroke="#1E1A17" stroke-width="26" stroke-linejoin="round"')}{frame("#1E1A17",120)}{layer(1,"#B52B2F")}{frame("#B52B2F",84)}{layer(.64,"#E8912D")}{layer(.34,"#F6DFAE")}
<circle cx="{S/2}" cy="{S/2}" r="668" fill="#F7EFE2"/><image href="{logo}" x="{S/2-705}" y="{S/2-705}" width="1410" height="1410"/></svg>'''
open('tex/lid.html','w').write(f'<style>*{{margin:0}}</style>{svg}')
# interior de la tapa: texto anamórfico, se lee desde arriba
open('tex/inner.html','w').write("""<style>@font-face{font-family:G;src:url('../fonts/all/grenze.woff2')}*{margin:0}body{width:2048px;height:2048px;background:#CDA87E;position:relative;overflow:hidden}
p{position:absolute;left:0;width:2048px;text-align:center;font:900 300px/1 G;color:#2A1A10;transform-origin:50% 0;transform:scaleY(2.9);top:900px;letter-spacing:-.01em}</style><p>Ojo, quema.</p>""")
# papel antigrasa
import math
fl='M0,-22 C9,-10 15,-4 13,7 C12,16 6,20 0,20 C-7,20 -13,15 -13,6 C-13,-1 -8,-4 -6,-11 C-3,-7 -2,-5 -1,-3 C1,-9 1,-15 0,-22Z'
g=''
for j in range(18):
    for i in range(18):
        x=60+i*116+(58 if j%2 else 0);y=60+j*116;g+=f'<path transform="translate({x} {y}) rotate({(-14 if (i+j)%2 else 14)}) scale(1.15)" d="{fl}" fill="#B52B2F" opacity=".62"/>'
open('tex/paper.html','w').write(f'<style>*{{margin:0}}</style><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2048 2048" width="2048" height="2048"><rect width="2048" height="2048" fill="#F6EEDF"/>{g}</svg>')
