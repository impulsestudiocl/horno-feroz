/* La escena principal. Fases: cerrada → armar → horno → lista → despacho */
import { BASE, TOPPINGS, CARTA, REPARTO, HORARIO, pesos, ahoraSantiago, hora, estadoLocal } from './datos.js';
import { $, $$, clamp, lerp, ss, suave, salir, espera, anima, imagen, quieto } from './util.js';
import { Pizza3D, mezclaCam } from './pizza3d.js';
import { Masa } from './masa.js';
import { CAPAS } from './capas.js';
import { LLAMA } from './llama.js';
import { sonido } from './sonido.js';

const el = $('#mesa'),
  tapa = $('#tapa'),
  gt = tapa.getContext('2d'),
  cvV = $('#vapor'),
  gv = cvV.getContext('2d'),
  video = $('#video'),
  fuego = $('#fuego'),
  caja = $('#caja'),
  cerrada = $('#cerrada'),
  potes = $('#potes'),
  comanda = $('#comanda'),
  aviso = $('#aviso');
const FRAMES = 26,
  G = { U: 200, cx: 0, cy: 0 };
let W = 1,
  H = 1,
  dpr = 1,
  fase = 'cerrada',
  cuadro = 0,
  lid = [],
  pizza,
  masa,
  corriendo = false,
  visible = true,
  ocupado = false,
  fantasma = null,
  base = 'roja';
const E = { t: 0, p: 0, giro: 0, sube: 0, vapor: 0, ver: 0, tapaVer: 1, aleja: 0 };
const alto = () => W < 901 || W / H < 1,
  vertical = () => W / H < 0.8;

/* ---------- geometría ---------- */
function meta(f = fase) {
  if (alto()) {
    if (f === 'armar') {
      const y1 = potes.offsetTop + 4,
        y0 = 58,
        h = y1 - y0;
      const U = Math.min(W * 0.93, h * 0.9) / 2.42;
      return { U, cx: W / 2, cy: y0 + h / 2 + U * 0.06 };
    }
    const U = Math.min(W * 0.9, H * (f === 'cerrada' ? 0.46 : 0.5)) / 2.42;
    return f === 'cerrada' ? { U, cx: W / 2, cy: H * 0.59 } : { U, cx: W / 2, cy: H * 0.405 };
  }
  if (f === 'armar') return { U: Math.min(H * 0.615, W * 0.4) / 2.42, cx: W * 0.488, cy: H * 0.585 };
  if (f === 'lista' || f === 'despacho') return { U: Math.min(H * 0.64, W * 0.42) / 2.42, cx: W * 0.6, cy: H * 0.6 };
  return { U: Math.min(H * 0.72, W * 0.44) / 2.42, cx: W * 0.5, cy: H * 0.535 };
}
function aplica(g) {
  Object.assign(G, g);
  el.style.setProperty('--U', G.U.toFixed(2) + 'px');
  el.style.setProperty('--cx', G.cx.toFixed(1) + 'px');
  el.style.setProperty('--cy', G.cy.toFixed(1) + 'px');
  pide();
}
function viaja(f, ms = 900) {
  const a = { ...G },
    b = meta(f);
  return anima(ms, k => aplica({ U: lerp(a.U, b.U, k), cx: lerp(a.cx, b.cx, k), cy: lerp(a.cy, b.cy, k) }));
}
function mide() {
  const r = el.getBoundingClientRect();
  W = r.width;
  H = r.height;
  dpr = Math.min(devicePixelRatio || 1, 2, Math.sqrt(5.2e6 / (W * H)));
  for (const c of [tapa]) {
    c.width = Math.round(W * dpr);
    c.height = Math.round(H * dpr);
  }
  cvV.width = Math.round(W / 2);
  cvV.height = Math.round(H / 2);
  pizza?.tam(W, H, dpr);
  aplica(meta());
  eligeVideo();
}
const camMesa = () => ({
  elev: Math.PI / 2,
  cabeceo: Math.PI / 2,
  dist: 9,
  foco: G.U * 9,
  px: G.cx,
  py: G.cy,
  lado: 0
});
/* La misma cámara con la que se renderizó el horno, para que la pizza calce con el piso. */
const VISTA = {
  ancha: { w: 1920, h: 1200, lente: 33, dx: 0, pz: [0.42, -0.6] },
  alta: { w: 960, h: 1920, lente: 33, dx: -0.03, pz: [-0.1, -0.85] }
};
function camHorno() {
  const v = VISTA[vertical() ? 'alta' : 'ancha'],
    k = Math.max(W / v.w, H / v.h),
    m = Math.max(v.w, v.h),
    foco = (v.lente / 36) * m * k,
    y = 4.55 + v.pz[1],
    z = 3.15,
    cab = Math.atan2(2.73, 4.83),
    lado = -v.pz[0];
  const f = [Math.cos(cab), -Math.sin(cab)],
    u = [Math.sin(cab), Math.cos(cab)],
    prof = f[0] * y - f[1] * z,
    oy = (foco * (u[0] * y - u[1] * z)) / prof,
    ox = (foco * v.pz[0]) / prof;
  return {
    elev: Math.atan2(z, y),
    dist: Math.hypot(y, z),
    cabeceo: cab,
    foco,
    lado,
    px: W / 2 - v.dx * m * k + ox,
    py: H / 2 - oy,
    luz: [-1.55 - v.pz[0], 1.35 - v.pz[1], 1.35]
  };
}

/* ---------- dibujo ---------- */
function pide() {
  if (!corriendo && visible) {
    corriendo = true;
    requestAnimationFrame(bucle);
  }
}
function bucle(t) {
  corriendo = false;
  if (!visible) return;
  let sigue = false;
  gt.setTransform(dpr, 0, 0, dpr, 0, 0);
  gt.clearRect(0, 0, W, H);
  if (fase !== 'cerrada' || ocupado) {
    const im = lid[cuadro];
    if (im && E.tapaVer > 0.01) {
      gt.globalAlpha = E.tapaVer;
      const q = (1 - E.aleja * 0.25) * G.U; // la tapa acompaña a la caja cuando la mesa se aleja
      gt.drawImage(im, G.cx - 1.85 * q, G.cy + E.aleja * 0.22 * H - 2.72 * q, 3.7 * q, 4.3 * q);
      gt.globalAlpha = 1;
    }
    if (masa?.vuelo(gt, G.cx, G.cy, G.U, t)) sigue = true;
    if (fantasma) {
      arrastre(t);
      sigue = true;
    }
  }
  if (masa?.b && pizza) {
    if (masa.sucio && masa.componer()) pizza.texturas(masa.cruda, masa.horneada, masa.altura);
    if (fase !== 'cerrada' || ocupado) {
      const h = camHorno(),
        k = E.t,
        cam = k > 0 ? mezclaCam(camMesa(), h, k) : camMesa(),
        f = video.duration ? LLAMA[Math.floor((video.currentTime / video.duration) * LLAMA.length) % LLAMA.length] : 1;
      pizza.dibuja({
        cam,
        p: E.p,
        giro: E.giro,
        sube: E.sube,
        t: t / 1000,
        fuego: ss(0.12, 0.75, k),
        flama: f,
        luz: h.luz,
        plano: ss(0, 0.5, k),
        alfa: E.ver,
        sombra: [
          {
            x: lerp(0.05, 0.2, k) + E.sube * 0.35,
            y: lerp(-0.07, -0.17, k) - E.sube * 0.35,
            r: 1.13 + E.sube * 0.3,
            a: lerp(0.5, 0.8, k) * (1 - E.sube * 0.55),
            b: lerp(0.8, 0.7, k) - E.sube * 0.35
          }
        ]
      });
    } else pizza.dibuja({ alfa: 0 });
  }
  if (E.vapor > 0.01 || humos.length) {
    vapor(t);
    sigue = true;
  } else if (gv.canvas._lleno) {
    gv.clearRect(0, 0, cvV.width, cvV.height);
    gv.canvas._lleno = false;
  }
  if (sigue || fase === 'horno') pide();
}

/* ---------- vapor ---------- */
const humos = [];
let nube,
  tv = 0;
function vapor(t) {
  if (!nube) {
    nube = document.createElement('canvas');
    nube.width = nube.height = 200;
    const g = nube.getContext('2d');
    for (let i = 0; i < 26; i++) {
      const a = Math.random() * 6.28,
        r = Math.random() * 52,
        x = 100 + r * Math.cos(a),
        y = 100 + r * Math.sin(a),
        q = 18 + Math.random() * 30,
        d = g.createRadialGradient(x, y, 0, x, y, q);
      d.addColorStop(0, 'rgba(255,248,238,.13)');
      d.addColorStop(1, 'rgba(255,248,238,0)');
      g.fillStyle = d;
      g.fillRect(0, 0, 200, 200);
    }
  }
  if (E.vapor > 0.1 && t - tv > 150 && humos.length < 20) {
    tv = t;
    const a = Math.random() * 6.28,
      r = Math.random() * 0.7;
    humos.push({
      x: r * Math.cos(a),
      y: r * Math.sin(a),
      t0: t,
      d: 2600 + Math.random() * 1600,
      g: Math.random() * 6,
      v: (Math.random() - 0.5) * 0.8,
      s: 0.7 + Math.random() * 0.6
    });
  }
  gv.clearRect(0, 0, cvV.width, cvV.height);
  gv.canvas._lleno = true;
  for (let i = humos.length; i--; ) {
    const h = humos[i],
      k = (t - h.t0) / h.d;
    if (k >= 1) {
      humos.splice(i, 1);
      continue;
    }
    const U = G.U / 2,
      z = U * h.s * (0.7 + k * 1.5);
    gv.save();
    gv.globalAlpha = Math.sin(Math.PI * k) * 0.62 * Math.max(E.vapor, 0.25);
    gv.translate(G.cx / 2 + (h.x + Math.sin(k * 4 + h.g) * 0.1) * U, G.cy / 2 + h.y * U - k * U * 1.0);
    gv.rotate(h.g + h.v * k);
    gv.drawImage(nube, -z / 2, -z / 2, z, z);
    gv.restore();
  }
}

/* ---------- ingredientes ---------- */
const centro = b => {
  const r = b.getBoundingClientRect(),
    m = el.getBoundingClientRect();
  return { x: r.left - m.left + r.width / 2, y: r.top - m.top + r.height * 0.42, r: r.width * 0.42 };
};
const boton = id => $(`.pote[data-id="${id}"]`);
function armaPotes() {
  const giros = [-2.2, 1.6, 1.1, -1.4, -0.8, 2.3, -1.9, 0.9, 1.7, -1.2];
  potes.innerHTML = TOPPINGS.map(
    (t, i) =>
      `<button class="pote" type="button" data-id="${t.id}" aria-pressed="false" aria-label="${t.largo}, ${pesos(t.precio)}" style="--i:${i};--g:${giros[i]}deg"><img src="img/mesa/${t.id}.webp" width="480" height="480" alt="" loading="lazy" draggable="false"><span class="ok"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5 10 18 19.5 6.5"/></svg></span><span class="cinta">${t.corto || t.nombre} <b>${pesos(t.precio)}</b></span></button>`
  ).join('');
  $$('.pote').forEach(b => {
    let p = null,
      evita = false;
    const id = b.dataset.id;
    b.addEventListener('pointerdown', e => {
      if (fase !== 'armar' || e.button) return;
      p = { x: e.clientX, y: e.clientY, id: e.pointerId };
      evita = false;
      masa.cargar(id);
    });
    b.addEventListener('pointermove', e => {
      if (!p || e.pointerId !== p.id) return;
      const dx = e.clientX - p.x,
        dy = e.clientY - p.y,
        m = el.getBoundingClientRect();
      if (!fantasma) {
        const listo = e.pointerType === 'mouse' ? Math.hypot(dx, dy) > 7 : -dy > 9 && Math.abs(dy) > Math.abs(dx);
        if (!listo || masa.tiene(id)) return;
        try {
          b.setPointerCapture(p.id);
        } catch {}
        fantasma = {
          id,
          x: e.clientX - m.left,
          y: e.clientY - m.top,
          px: e.clientX - m.left,
          py: e.clientY - m.top,
          vx: 0,
          vy: 0,
          k: 0
        };
        evita = true;
        el.style.cursor = 'grabbing';
        pide();
      }
      fantasma.x = e.clientX - m.left;
      fantasma.y = e.clientY - m.top;
    });
    const suelta = e => {
      if (!p) return;
      p = null;
      if (!fantasma) return;
      const f = fantasma;
      fantasma = null;
      el.style.cursor = '';
      pide();
      const u = (f.px - G.cx) / G.U,
        v = -(f.py - G.cy) / G.U;
      if (e.type === 'pointerup' && Math.hypot(u, v) < 1.12) agrega(id, { x: f.px, y: f.py, r: G.U * 0.35, u, v });
    };
    b.addEventListener('pointerup', suelta);
    b.addEventListener('pointercancel', suelta);
    b.addEventListener('click', e => {
      if (evita) {
        evita = false;
        return;
      }
      if (fase !== 'armar') return;
      masa.tiene(id) ? saca(id) : agrega(id, centro(b));
    });
  });
}
function arrastre() {
  const f = fantasma,
    im = masa.img[f.id],
    C = CAPAS[f.id],
    T = TOPPINGS.find(t => t.id === f.id);
  f.vx = (f.vx + (f.x - f.px) * 0.2) * 0.66;
  f.vy = (f.vy + (f.y - f.py) * 0.2) * 0.66;
  f.px += f.vx;
  f.py += f.vy;
  f.k = Math.min(1, f.k + 0.09);
  const s = salir(f.k),
    inc = clamp(f.vx * 0.02, -0.5, 0.5);
  gt.save();
  gt.globalAlpha = 0.32 * s;
  gt.fillStyle = '#000';
  gt.filter = 'blur(10px)';
  gt.beginPath();
  gt.ellipse(f.px + G.U * 0.12, f.py + G.U * 0.26, G.U * 0.3, G.U * 0.25, 0, 0, 7);
  gt.fill();
  gt.restore();
  gt.save();
  gt.translate(f.px, f.py);
  gt.rotate(inc);
  if (T.liquido || T.polvo || !im?.listo) {
    const b = $('img', boton(f.id)),
      z = G.U * (T.polvo ? 0.62 : 0.95) * s;
    if (b.complete) gt.drawImage(b, -z / 2, -z / 2, z, z);
  } else {
    const n = Math.min(C.p.length, 6),
      e = ((G.U * 2.3) / C.res) * 1.08;
    for (let i = 0; i < n; i++) {
      const p = C.p[i],
        a = i * 2.4,
        r = G.U * 0.135 * Math.sqrt(i) * s,
        w = p[2] * e,
        h = p[3] * e;
      gt.save();
      gt.translate(Math.cos(a) * r - f.vx * i * 0.5, Math.sin(a) * r - f.vy * i * 0.5);
      gt.rotate(i * 1.7);
      gt.drawImage(im.cruda, p[0], p[1], p[2], p[3], -w / 2, -h / 2, w, h);
      gt.restore();
    }
  }
  gt.restore();
}
async function agrega(id, desde) {
  if (masa.tiene(id)) return;
  const T = TOPPINGS.find(t => t.id === id);
  boton(id).setAttribute('aria-pressed', 'true');
  renglon(id, true);
  const p = masa.poner(id, desde);
  pide();
  total();
  di(`${T.largo}, agregado. Total ${pesos(precio())}.`);
  setTimeout(() => sonido.golpe(170, 0.16), 380);
  try {
    await p;
  } catch {
    boton(id).setAttribute('aria-pressed', 'false');
    renglon(id, false);
    total();
    di(`No se pudo cargar ${T.largo.toLowerCase()}. Revisa tu conexión y tócalo de nuevo.`);
  }
  pide();
}
function saca(id) {
  masa.devolver(id, centro(boton(id)));
  boton(id).setAttribute('aria-pressed', 'false');
  renglon(id, false);
  total();
  di(`${TOPPINGS.find(t => t.id === id).largo}, fuera.`);
  pide();
}
const di = t => (aviso.textContent = t);

/* ---------- comanda ---------- */
const entrega = () => comanda.elements.entrega.value;
const precio = (con = masa.orden) => BASE + con.reduce((s, id) => s + TOPPINGS.find(t => t.id === id).precio, 0);
const receta = () =>
  CARTA.find(c => c.base === base && c.con.length === masa.orden.length && c.con.every(x => masa.orden.includes(x)));
const nombre = () => receta()?.nombre.join(' ') || 'a mi gusto';
function renglon(id, si) {
  const ul = $('#renglones'),
    li = $(`[data-r="${id}"]:not(.fuera)`, ul);
  if (!si) {
    if (li) {
      li.classList.add('fuera');
      setTimeout(() => li.remove(), 800);
    }
    return;
  }
  if (li) return;
  const T = TOPPINGS.find(t => t.id === id),
    n = document.createElement('li');
  n.dataset.r = id;
  n.innerHTML = `<span>${T.nombre}</span><span>${T.precio.toLocaleString('es-CL')}</span>`;
  ul.append(n);
  ul.scrollTop = ul.scrollHeight;
}
let nomAntes = '',
  totAntes = BASE;
function total() {
  const t = precio() + (entrega() === 'reparto' ? REPARTO.precio : 0),
    o = $('#total'),
    a = totAntes;
  totAntes = t;
  anima(420, k => (o.textContent = pesos(Math.round(lerp(a, t, k) / 100) * 100)), salir).then(
    () => (o.textContent = pesos(totAntes))
  );
  const n = nombre();
  if (n !== nomAntes) {
    nomAntes = n;
    const e = $('#nombre');
    e.textContent = n;
    e.style.fontSize = n.length > 15 ? '25px' : '';
    e.animate?.([{ clipPath: 'inset(0 100% 0 0)' }, { clipPath: 'inset(0 0 0 0)' }], {
      duration: 600,
      easing: 'steps(18)'
    });
    if (receta()) di(`Eso es una ${n}, de la carta.`);
  }
}

/* ---------- recorrido ---------- */
function cambia(f) {
  fase = f;
  el.dataset.fase = f;
  pide();
}
const cargaTapa = () =>
  Promise.all(
    Array.from({ length: FRAMES }, (_, i) =>
      imagen(
        `img/caja/tapa-${String(i).padStart(2, '0')}${Math.min(innerWidth, innerHeight) < 700 ? '-m' : ''}.webp`
      ).then(im => (lid[i] = im))
    )
  );
let listo;
const prepara = () =>
  (listo ||= Promise.all([masa.cargarBases(), cargaTapa()]).then(() => {
    if (pizza && fase === 'cerrada' && masa.componer()) {
      pizza.texturas(masa.cruda, masa.horneada, masa.altura);
      pizza.dibuja({ alfa: 0 });
    }
  }));
const mueveTapa = (a, b, ms, ease) =>
  anima(
    ms,
    k => {
      cuadro = Math.round(clamp(lerp(a, b, k), 0, FRAMES - 1));
      pide();
    },
    ease
  );

async function abrir() {
  if (ocupado || fase !== 'cerrada') return;
  ocupado = true;
  const b = $('#abrir');
  b.textContent = 'Abriendo…';
  try {
    await prepara();
  } catch {
    b.textContent = 'Reintentar';
    listo = null;
    ocupado = false;
    return;
  }
  E.ver = 1;
  E.tapaVer = 1;
  E.p = 0;
  cuadro = 0;
  pide();
  await espera(40);
  cerrada.hidden = true;
  $('#bandeja').style.visibility = '';
  sonido.golpe(110, 0.25);
  const m = mueveTapa(0, 25, 1150, k => (k < 1 ? 1 - Math.pow(1 - k, 3) * Math.cos(k * 5.2) : 1));
  await espera(260);
  cambia('armar');
  viaja('armar', 1100);
  await m;
  ocupado = false;
  b.textContent = 'Abrir la caja';
  TOPPINGS.forEach((t, i) => setTimeout(() => masa.cargar(t.id).catch(() => {}), 200 + i * 60));
  eligeVideo(true);
  boton('mozzarella').focus({ preventScroll: true });
}

function eligeVideo(carga) {
  const v = vertical() ? 'alta' : 'ancha';
  if (video.dataset.v !== v) {
    video.dataset.v = v;
    video.poster = `video/horno-${v}.webp`;
    if (video.src || carga) video.src = `video/horno-${v}.mp4`;
  } else if (carga && !video.src) video.src = `video/horno-${v}.mp4`;
  if (carga) {
    video.preload = 'auto';
  }
}

async function hornear() {
  if (ocupado || fase !== 'armar') return;
  ocupado = true;
  comanda.classList.remove('abierta');
  while (masa.volando.length) await espera(60);
  await Promise.all(masa.orden.map(id => masa.cargar(id)));
  masa.sucio = true;
  eligeVideo(true);
  video.play().catch(() => {});
  fuego.style.visibility = 'visible';
  cambia('horno');
  reloj(90);
  sonido.horno(true);
  di('Tu pizza entró al horno.');
  const marco = k => {
    E.t = k;
    E.sube = Math.sin(Math.PI * Math.min(1, k * 1.05)) * 0.42;
    const f = ss(0.1, 0.62, k);
    fuego.style.opacity = f;
    $('video', fuego).style.transform = `scale(${lerp(1.35, 1, ss(0.1, 1, k))})`;
    caja.style.opacity = 1 - ss(0.05, 0.42, k);
    caja.style.transform = `translate(var(--cx),var(--cy)) translateY(${k * 0.22 * H}px) scale(${1 - k * 0.25})`;
    $('.piedra').style.transform = `scale(${1 + k * 0.3}) translateY(${k * 9}%)`;
    E.tapaVer = 1 - ss(0.05, 0.42, k);
    E.aleja = k;
    pide();
  };
  await anima(1700, marco);
  sonido.golpe(80, 0.3);
  const g0 = E.giro;
  await anima(
    quieto.matches ? 200 : 9400,
    (_, k) => {
      E.p = k;
      reloj(Math.round(90 * (1 - k)));
      E.giro = g0 + Math.PI * (suave(clamp((k - 0.36) / 0.085)) + suave(clamp((k - 0.7) / 0.085)));
      E.sube = 0.05 * (Math.sin(Math.PI * clamp((k - 0.36) / 0.085)) + Math.sin(Math.PI * clamp((k - 0.7) / 0.085)));
    },
    k => k
  );
  reloj(0);
  await espera(450);
  E.p = 1;
  E.giro = 0;
  caja.style.opacity = 0;
  const d = meta('lista');
  aplica(d);
  cuadro = 25;
  cambia('sale');
  sonido.horno(false);
  await anima(1700, k => marco(1 - k));
  fuego.style.visibility = 'hidden';
  video.pause();
  caja.style.transform = '';
  E.t = 0;
  E.sube = 0;
  sonido.golpe(120, 0.3);
  E.vapor = 1;
  cambia('lista');
  const r = receta();
  $('#salidaTitulo').textContent = 'Recién salida.';
  $('#salidaTexto').textContent =
    `${r ? r.nombre.join(' ') : 'Tu pizza'}, ${pesos(precio())}. Déjala respirar un minuto antes de cortarla.`;
  $('#cerrar').textContent = 'Cerrar la caja';
  muestra(true);
  ocupado = false;
}
const reloj = s => ($('#reloj b').textContent = s);
function muestra(si) {
  const s = $('#salida');
  s.hidden = !si;
  if (si) {
    s.style.animation = 'none';
    s.offsetWidth;
    s.style.animation = '';
    $('#salidaTitulo').focus({ preventScroll: true });
  }
}

function horaEntrega() {
  const { min } = ahoraSantiago(),
    e = estadoLocal(),
    dom = entrega() === 'reparto',
    t = REPARTO.retiroMin + (dom ? 25 : 0);
  const cuando = e.abierto
    ? `a las ${hora(Math.min(min + t, HORARIO.cierra + 30))}`
    : `${e.texto.replace('Abrimos ', '').replace(/ a las.*/, '')} a las ${hora(HORARIO.abre + t)}`;
  return { dom, cuando };
}
async function cerrar() {
  if (ocupado) return;
  if (fase === 'despacho') return mensaje();
  ocupado = true;
  muestra(false);
  E.vapor = 0;
  await mueveTapa(25, 0, 900, k => k * k * (2.4 - 1.4 * k));
  sonido.golpe(95, 0.4);
  cerrada.hidden = false;
  cerrada.disabled = true;
  E.ver = 0;
  E.tapaVer = 0;
  E.aleja = 0;
  cambia('despacho');
  $('img', cerrada).animate?.([{ transform: 'scale(1.018)' }, { transform: 'scale(1)' }], {
    duration: 420,
    easing: 'cubic-bezier(.16,1,.3,1)'
  });
  const { dom, cuando } = horaEntrega();
  $('#salidaTitulo').textContent = dom ? 'Va en camino.' : 'Lista para llevar.';
  $('#salidaTexto').textContent = dom
    ? `Llega ${cuando}, a menos de 5 km del local. Total con reparto: ${pesos(precio() + REPARTO.precio)}.`
    : `Retírala ${cuando} en Calle Las Encinas 845, Local 2. Total: ${pesos(precio())}.`;
  $('#cerrar').textContent = 'Enviar pedido';
  muestra(true);
  ocupado = false;
}
function mensaje() {
  const { dom, cuando } = horaEntrega(),
    L = masa.orden.map(id => TOPPINGS.find(t => t.id === id).nombre);
  $('#burbuja').textContent =
    `Hola, Horno Feroz. Quiero una pizza ${nombre()}.\n\nBase: ${base === 'roja' ? 'salsa San Marzano' : 'crema blanca'}\nCon: ${L.length ? L.join(', ').toLowerCase() : 'nada más'}\n${dom ? 'Reparto' : 'Retiro'} ${cuando}\nTotal: ${pesos(precio() + (dom ? REPARTO.precio : 0))}`;
  $('#mensaje').showModal();
}
async function reinicia(seguir) {
  if (ocupado) return;
  muestra(false);
  E.vapor = 0;
  E.p = 0;
  E.giro = 0;
  masa.vaciar();
  base = 'roja';
  comanda.reset();
  $('#renglones').innerHTML = '';
  $$('.pote').forEach(b => b.setAttribute('aria-pressed', 'false'));
  total();
  if (fase === 'despacho') {
    cerrada.disabled = false;
    fase = 'cerrada';
    await abrir();
  } else {
    cambia('armar');
    viaja('armar');
  }
}
/* Trae una receta de la carta a la mesa */
export async function traer(id) {
  const c = CARTA.find(x => x.id === id);
  el.scrollIntoView({ behavior: quieto.matches ? 'auto' : 'smooth' });
  await espera(quieto.matches ? 50 : 650);
  while (ocupado) await espera(120);
  if (fase === 'cerrada') {
    await abrir();
    await espera(300);
  } else await reinicia();
  if (fase !== 'armar') return;
  pon(c.base);
  for (const t of c.con) {
    agrega(t, centro(boton(t)));
    await espera(520);
  }
}
function pon(b) {
  base = b;
  comanda.elements.base.value = b;
  masa.base = b;
  masa.sucio = true;
  total();
  pide();
}

export function iniciaMesa() {
  try {
    pizza = new Pizza3D($('#pizza'));
    pizza.alRestaurar = pide;
  } catch (e) {
    console.warn(e);
  }
  masa = new Masa(1280);
  armaPotes();
  mide();
  $('#bandeja').style.visibility = 'hidden';
  total();
  new ResizeObserver(() => mide()).observe(el);
  new IntersectionObserver(
    ([e]) => {
      visible = e.isIntersecting;
      if (visible) pide();
      if (fase === 'horno') visible ? video.play().catch(() => {}) : 0;
    },
    { threshold: 0 }
  ).observe(el);
  $('#abrir').addEventListener('click', abrir);
  cerrada.addEventListener('click', abrir);
  $('#hornear').addEventListener('click', hornear);
  $('#cerrar').addEventListener('click', cerrar);
  $('#otra').addEventListener('click', () => reinicia());
  $('#asa').addEventListener('click', () => {
    const a = comanda.classList.toggle('abierta');
    $('#asa').setAttribute('aria-expanded', a);
    $('#asa span').textContent = a ? 'Ocultar comanda' : 'Ver comanda';
  });
  comanda.addEventListener('submit', e => e.preventDefault());
  comanda.addEventListener('change', e => {
    if (e.target.name === 'base') pon(e.target.value);
    total();
  });
  // la mesa se mueve apenas con el cursor
  if (matchMedia('(hover:hover)').matches && !quieto.matches)
    el.addEventListener('pointermove', e => {
      if (fase !== 'cerrada') return;
      const x = e.clientX / W - 0.5,
        y = e.clientY / H - 0.5;
      $('.piedra').style.transform = `translate(${-x * 10}px,${-y * 8}px)`;
      $('.utileria').style.transform = `translate(${-x * 22}px,${-y * 16}px)`;
    });
  const ya = () => prepara().catch(() => (listo = null));
  document.readyState === 'complete' ? ya() : addEventListener('load', ya);
  window.__mesa = {
    E,
    G,
    masa,
    abrir,
    hornear,
    cerrar,
    get fase() {
      return fase;
    }
  };
}
