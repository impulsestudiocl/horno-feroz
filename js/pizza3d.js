/* La pizza como relieve en WebGL.
   Recibe tres lienzos (cruda, horneada y altura) y una cámara. Desde arriba se ve idéntica al render;
   dentro del horno el relieve recibe la luz del fuego, se dora por zonas y burbujea. */
import { clamp, lerp } from './util.js';
import { BORDE } from './borde.js';

const EXT = 1.15; // el lienzo cubre [-1.15, 1.15] radios de pizza
const ALTO = 0.3; // altura máxima codificada en el mapa

const VS = `#version 300 es
precision highp float;
in vec2 a; uniform sampler2D uAlt; uniform mat4 uM; uniform float uP,uT,uGiro,uSube,uPlano; out vec2 v; out float vh; out vec3 vw;
vec2 rot(vec2 p,float g){float c=cos(g),s=sin(g);return vec2(c*p.x-s*p.y,s*p.x+c*p.y);}
void main(){ v=a*.5+.5; vec2 t=vec2(v.x,1.-v.y); vec4 h=texture(uAlt,t);
  float bub=sin(uT*7.+a.x*23.)*sin(uT*5.3+a.y*19.)*.010*smoothstep(.25,.5,uP)*smoothstep(1.,.8,uP)*smoothstep(.80,.55,length(a)*${EXT});
  float z=mix(h.r,h.g,smoothstep(.0,.75,uP))*${ALTO.toFixed(2)}*uPlano+bub; vh=z;
  vec3 p=vec3(rot(a*${EXT.toFixed(2)},uGiro),z+uSube); vw=p; gl_Position=uM*vec4(p,1.); }`;

const FS = `#version 300 es
precision highp float;
in vec2 v; in float vh; in vec3 vw; out vec4 o;
uniform sampler2D uCruda,uHorn,uAlt; uniform float uP,uFuego,uT,uGiro,uFlama,uPlano2; uniform vec3 uLuz;
float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float ruido(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y);}
float H(vec2 t){vec4 h=texture(uAlt,t);return mix(h.r,h.g,smoothstep(0.,.75,uP))*${ALTO.toFixed(2)};}
void main(){
  vec2 t=vec2(v.x,1.-v.y); vec2 q=v*2.-1.;
  float n=ruido(v*9.)*.55+ruido(v*23.)*.30+ruido(v*61.)*.15;
  float d=clamp((uP*1.55-n*.55),0.,1.); d=d*d*(3.-2.*d);
  float mov=smoothstep(.15,.45,uP)*smoothstep(1.,.75,uP);
  vec2 w=(vec2(ruido(v*14.+uT*.9),ruido(v*14.+7.-uT*.8))-.5)*.010*mov;
  // en las paredes del borde el relieve estira la imagen: ahí se toma el color de más adentro y borroso
  float e0=1./300.; vec2 gr=vec2(H(t+vec2(e0,0))-H(t-vec2(e0,0)),H(t+vec2(0,e0))-H(t-vec2(0,e0)))/(2.*e0*2.3);
  float emp=smoothstep(1.1,3.2,length(gr))*uPlano2; vec2 ad=-normalize(q+1e-4)*vec2(1.,-1.)*.0; float sesgo=emp*3.6;
  vec4 a=texture(uCruda,t+w+ad,sesgo),b=texture(uHorn,t+w+ad,sesgo); vec4 c=mix(a,b,d);
  if(c.a<.02) discard;
  if(uPlano2>.01&&c.a<.45) discard;
  if(uFuego>.001){
    vec3 base=pow(c.rgb/max(c.a,.001),vec3(2.2)); float e=1./420.;
    vec3 N=normalize(vec3(-(H(t+vec2(e,0))-H(t-vec2(e,0)))/(2.*e*2.3),(H(t+vec2(0,e))-H(t-vec2(0,e)))/(2.*e*2.3),1.));
    float cg=cos(-uGiro),sg=sin(-uGiro); vec3 lw=uLuz-vw; float dist=length(lw); lw/=dist; vec3 L=vec3(cg*lw.x-sg*lw.y,sg*lw.x+cg*lw.y,lw.z);
    float dif=max(0.,dot(N,L)*.82+.18); float som=1.; vec2 dir=vec2(L.x,-L.y)/2.3; float h0=vh+.006;
    for(int i=1;i<=9;i++){ float s=float(i)*.030; float hh=H(t+dir*s); som=min(som,1.-clamp((hh-(h0+L.z*s))*16.,0.,1.)*.72);}
    vec3 V=normalize(vec3(0.,-.72,.66)); V=vec3(cg*V.x-sg*V.y,sg*V.x+cg*V.y,V.z); float esp=pow(max(dot(N,normalize(L+V)),0.),46.)*som;
    float at=uFlama*5.6/(dist*dist+.6);
    vec3 luz=vec3(1.,.50,.20)*dif*som*at*2.25+vec3(.30,.135,.060)*(.55+.45*N.z)+vec3(.20,.17,.15)*max(0.,dot(N,vec3(0.,-.5,.85)))*.55;
    vec3 x=base*luz+vec3(1.,.62,.30)*esp*at*.26; x=x*(1.+x*.18)/(1.+x*.72)*1.18;
    c.rgb=mix(c.rgb,pow(clamp(x,0.,1.),vec3(1./2.2))*c.a,uFuego);
  }
  o=c;
}`;
/* El costado de la masa: una franja que baja en curva desde el contorno hasta la piedra. */
const VS3 = `#version 300 es
precision highp float;
in vec2 a; in vec4 b; in float c; uniform mat4 uM; uniform float uP,uGiro,uSube,uPlano; out vec2 vd; out float vr,vs; out vec3 vw,vn;
vec2 rot(vec2 p,float g){float c=cos(g),s=sin(g);return vec2(c*p.x-s*p.y,s*p.x+c*p.y);}
void main(){ float k=smoothstep(0.,.75,uP),r=mix(b.x,b.z,k),z=mix(b.y,b.w,k)*uPlano,f=c*1.5708; vs=c; vr=r; vd=a;
  vec2 g=rot(a,uGiro); vec3 p=vec3(g*(r-.002-.085*(1.-cos(f))),z*(1.-sin(f))-.003+uSube); float fn=mix(-.85,1.5,c); vn=vec3(g*cos(fn),-sin(fn)); vw=p; gl_Position=uM*vec4(p,1.); }`;
const FS3 = `#version 300 es
precision highp float;
in vec2 vd; in float vr,vs; in vec3 vw,vn; out vec4 o; uniform sampler2D uCruda,uHorn; uniform float uP,uFuego,uFlama; uniform vec3 uLuz;
vec3 tex(sampler2D s,float r){vec2 p=vd*r/${EXT.toFixed(2)}*.5+.5;vec4 c=texture(s,vec2(p.x,1.-p.y),1.);return c.rgb/max(c.a,.01);}
void main(){ float r=vr-.028-vs*.090; vec3 c=mix(tex(uCruda,r),tex(uHorn,r),smoothstep(.1,.9,uP)); vec3 N=normalize(vn);
  float ao=1.-.62*vs; vec3 plana=c*ao;
  vec3 base=pow(c,vec3(2.2)),lw=uLuz-vw; float d=length(lw); lw/=d; float at=uFlama*5.6/(d*d+.6),dif=max(0.,dot(N,lw)*.82+.18);
  vec3 luz=vec3(1.,.50,.20)*dif*at*2.25*ao+vec3(.30,.135,.060)*(.62+.38*N.z)*ao+vec3(.20,.17,.15)*max(0.,dot(N,vec3(0.,-.5,.85)))*.55+vec3(.42,.17,.05)*uFlama*.55*(.35+.65*vs);
  vec3 x=base*luz; x=x*(1.+x*.18)/(1.+x*.72)*1.18; o=vec4(mix(plana,pow(clamp(x,0.,1.),vec3(1./2.2)),uFuego),1.); }`;
const VS2 = `#version 300 es
in vec2 a; uniform mat4 uM; uniform vec2 uOff; uniform float uR; out vec2 v; void main(){v=a;gl_Position=uM*vec4(a*uR+uOff,.004,1.);}`;
const FS2 = `#version 300 es
precision highp float; in vec2 v; uniform float uA,uB; out vec4 o; void main(){float r=length(v);float s=smoothstep(1.,uB,r)*uA;o=vec4(0.,0.,0.,s);}`;

const mul = (a, b) => {
  const o = new Float32Array(16);
  for (let c = 0; c < 4; c++)
    for (let r = 0; r < 4; r++) {
      let s = 0;
      for (let k = 0; k < 4; k++) s += a[k * 4 + r] * b[c * 4 + k];
      o[c * 4 + r] = s;
    }
  return o;
};

export class Pizza3D {
  constructor(lienzo) {
    this.cv = lienzo;
    const gl = (this.gl = lienzo.getContext('webgl2', {
      alpha: true,
      antialias: true,
      premultipliedAlpha: true,
      powerPreference: 'high-performance'
    }));
    if (!gl) throw new Error('sin WebGL2');
    this.montar();
    this.tam(1, 1, 1);
    lienzo.addEventListener('webglcontextlost', e => e.preventDefault());
    lienzo.addEventListener('webglcontextrestored', () => {
      this.montar();
      if (this.ult) this.texturas(...this.ult);
      this.alRestaurar?.();
    });
  }
  prog(v, f) {
    const gl = this.gl,
      p = gl.createProgram();
    for (const [t, s] of [
      [gl.VERTEX_SHADER, v],
      [gl.FRAGMENT_SHADER, f]
    ]) {
      const h = gl.createShader(t);
      gl.shaderSource(h, s);
      gl.compileShader(h);
      if (!gl.getShaderParameter(h, gl.COMPILE_STATUS) && !gl.isContextLost()) throw new Error(gl.getShaderInfoLog(h));
      gl.attachShader(p, h);
    }
    gl.bindAttribLocation(p, 0, 'a');
    gl.bindAttribLocation(p, 1, 'b');
    gl.bindAttribLocation(p, 2, 'c');
    gl.linkProgram(p);
    const u = {},
      n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS) || 0;
    for (let i = 0; i < n; i++) {
      const k = gl.getActiveUniform(p, i).name;
      u[k] = gl.getUniformLocation(p, k);
    }
    return { p, u };
  }
  montar() {
    const gl = this.gl;
    this.P = this.prog(VS, FS);
    this.S = this.prog(VS2, FS2);
    this.L = this.prog(VS3, FS3);
    this.costado();
    const n = 260,
      V = new Float32Array((n + 1) * (n + 1) * 2),
      I = new Uint32Array(n * n * 6);
    let k = 0;
    for (let j = 0; j <= n; j++)
      for (let i = 0; i <= n; i++) {
        V[k++] = (i / n) * 2 - 1;
        V[k++] = (j / n) * 2 - 1;
      }
    k = 0;
    for (let j = n - 1; j >= 0; j--)
      for (let i = 0; i < n; i++) {
        const a = j * (n + 1) + i;
        I.set([a, a + 1, a + n + 2, a, a + n + 2, a + n + 1], k);
        k += 6;
      }
    this.ni = I.length;
    this.vao = gl.createVertexArray();
    gl.bindVertexArray(this.vao);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, V, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, I, gl.STATIC_DRAW);
    this.vao2 = gl.createVertexArray();
    gl.bindVertexArray(this.vao2);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    this.tx = [0, 1, 2].map(i => {
      const t = gl.createTexture();
      gl.activeTexture(gl.TEXTURE0 + i);
      gl.bindTexture(gl.TEXTURE_2D, t);
      for (const [a, b] of [
        [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE],
        [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE],
        [gl.TEXTURE_MIN_FILTER, i < 2 ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR],
        [gl.TEXTURE_MAG_FILTER, gl.LINEAR]
      ])
        gl.texParameteri(gl.TEXTURE_2D, a, b);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4));
      return t;
    });
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.depthFunc(gl.LEQUAL);
  }
  costado() {
    const gl = this.gl,
      A = BORDE.r0.length,
      F = 10,
      V = [],
      I = [];
    for (let i = 0; i <= A; i++) {
      const k = i % A,
        g = (k / A) * 2 * Math.PI;
      for (let j = 0; j <= F; j++)
        V.push(Math.cos(g), Math.sin(g), BORDE.r0[k], BORDE.z0[k], BORDE.r1[k], BORDE.z1[k], j / F);
    }
    for (let i = 0; i < A; i++)
      for (let j = 0; j < F; j++) {
        const q = i * (F + 1) + j;
        I.push(q, q + 1, q + F + 1, q + 1, q + F + 2, q + F + 1);
      }
    this.vao3 = gl.createVertexArray();
    gl.bindVertexArray(this.vao3);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(V), gl.STATIC_DRAW);
    [2, 4, 1].reduce((o, n, i) => {
      gl.enableVertexAttribArray(i);
      gl.vertexAttribPointer(i, n, gl.FLOAT, false, 28, o);
      return o + n * 4;
    }, 0);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(I), gl.STATIC_DRAW);
    this.nl = I.length;
    gl.bindVertexArray(null);
  }
  tam(w, h, dpr) {
    this.w = w;
    this.h = h;
    const W = Math.round(w * dpr),
      H = Math.round(h * dpr);
    if (this.cv.width !== W || this.cv.height !== H) {
      this.cv.width = W;
      this.cv.height = H;
    }
    this.gl.viewport(0, 0, W, H);
  }
  textura(i, c) {
    const gl = this.gl;
    gl.activeTexture(gl.TEXTURE0 + i);
    gl.bindTexture(gl.TEXTURE_2D, this.tx[i]);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, i < 2);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, c);
    if (i < 2) gl.generateMipmap(gl.TEXTURE_2D);
  }
  texturas(a, b, h) {
    this.ult = [a, b, h];
    this.textura(0, a);
    this.textura(1, b);
    this.textura(2, h);
  }
  /* cam: { elev, dist, cabeceo, foco (px), px, py (dónde cae la pizza en pantalla), lado } */
  matriz(cam) {
    const ce = Math.cos(cam.elev),
      se = Math.sin(cam.elev),
      C = [cam.lado || 0, -cam.dist * ce, cam.dist * se];
    const cp = Math.cos(cam.cabeceo),
      sp = Math.sin(cam.cabeceo),
      f = [0, cp, -sp],
      r = [1, 0, 0],
      u = [0, sp, cp],
      d = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
    const V = new Float32Array([
      r[0],
      u[0],
      -f[0],
      0,
      r[1],
      u[1],
      -f[1],
      0,
      r[2],
      u[2],
      -f[2],
      0,
      -d(r, C),
      -d(u, C),
      d(f, C),
      1
    ]);
    const W = this.w,
      H = this.h,
      zc = -d(f, C),
      ox = (cam.foco * -d(r, C)) / zc,
      oy = (cam.foco * -d(u, C)) / zc; // proyección del centro de la pizza
    const cx = cam.px - ox,
      cy = cam.py + oy,
      n = cam.dist * 0.25,
      g = cam.dist * 4;
    const P = new Float32Array([
      (2 * cam.foco) / W,
      0,
      0,
      0,
      0,
      (2 * cam.foco) / H,
      0,
      0,
      1 - (2 * cx) / W,
      (2 * cy) / H - 1,
      (g + n) / (n - g),
      -1,
      0,
      0,
      (2 * g * n) / (n - g),
      0
    ]);
    return mul(P, V);
  }
  dibuja(e) {
    const gl = this.gl;
    if (gl.isContextLost()) return;
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    if (e.alfa === 0) return;
    const M = this.matriz(e.cam);
    if (e.sombra)
      for (const s of e.sombra) {
        gl.disable(gl.DEPTH_TEST);
        gl.useProgram(this.S.p);
        gl.uniformMatrix4fv(this.S.u.uM, false, M);
        gl.uniform2f(this.S.u.uOff, s.x, s.y);
        gl.uniform1f(this.S.u.uR, s.r);
        gl.uniform1f(this.S.u.uA, s.a);
        gl.uniform1f(this.S.u.uB, s.b);
        gl.bindVertexArray(this.vao2);
        gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      }
    gl.enable(gl.DEPTH_TEST);
    if ((e.plano ?? 1) > 0.01) {
      const { p, u } = this.L;
      gl.useProgram(p);
      gl.uniformMatrix4fv(u.uM, false, M);
      gl.uniform1i(u.uCruda, 0);
      gl.uniform1i(u.uHorn, 1);
      gl.uniform1f(u.uP, e.p || 0);
      gl.uniform1f(u.uGiro, e.giro || 0);
      gl.uniform1f(u.uSube, e.sube || 0);
      gl.uniform1f(u.uPlano, e.plano ?? 1);
      gl.uniform1f(u.uFuego, e.fuego || 0);
      gl.uniform1f(u.uFlama, e.flama ?? 1);
      gl.uniform3fv(u.uLuz, e.luz || [-1.85, 2.2, 1.35]);
      gl.bindVertexArray(this.vao3);
      gl.drawElements(gl.TRIANGLES, this.nl, gl.UNSIGNED_SHORT, 0);
    }
    const { p, u } = this.P;
    gl.useProgram(p);
    gl.uniformMatrix4fv(u.uM, false, M);
    gl.uniform1i(u.uCruda, 0);
    gl.uniform1i(u.uHorn, 1);
    gl.uniform1i(u.uAlt, 2);
    gl.uniform1f(u.uP, e.p || 0);
    gl.uniform1f(u.uT, e.t || 0);
    gl.uniform1f(u.uGiro, e.giro || 0);
    gl.uniform1f(u.uSube, e.sube || 0);
    gl.uniform1f(u.uPlano, e.plano ?? 1);
    gl.uniform1f(u.uPlano2, e.plano ?? 1);
    gl.uniform1f(u.uFuego, e.fuego || 0);
    gl.uniform1f(u.uFlama, e.flama ?? 1);
    gl.uniform3fv(u.uLuz, e.luz || [-1.85, 2.2, 1.35]);
    gl.bindVertexArray(this.vao);
    gl.drawElements(gl.TRIANGLES, this.ni, gl.UNSIGNED_INT, 0);
  }
}
/* Mezcla dos cámaras: el tamaño y la distancia se interpolan en escala logarítmica para que el viaje sea parejo. */
export function mezclaCam(a, b, t) {
  const L = (x, y) => Math.exp(lerp(Math.log(x), Math.log(y), t));
  return {
    elev: lerp(a.elev, b.elev, t),
    cabeceo: lerp(a.cabeceo, b.cabeceo, t),
    dist: L(a.dist, b.dist),
    foco: L(a.foco, b.foco),
    px: lerp(a.px, b.px, t),
    py: lerp(a.py, b.py, t),
    lado: lerp(a.lado || 0, b.lado || 0, clamp(t))
  };
}
