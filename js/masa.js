/* Compone la pizza: mantiene los lienzos cruda / horneada / altura y anima los ingredientes que caen. */
import { TOPPINGS } from './datos.js';
import { imagen, clamp, lerp, ss, salir, quieto } from './util.js';
import { CAPAS } from './capas.js';

const lienzo = (n, w = n) => {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = n;
  return c;
};
const POR_ID = Object.fromEntries(TOPPINGS.map(t => [t.id, t]));

export class Masa {
  constructor(tam) {
    this.n = tam;
    this.base = 'roja';
    this.orden = [];
    this.volando = [];
    this.sucio = true;
    this.img = {};
    this.parcial = new Map();
    this.cruda = lienzo(tam);
    this.horneada = lienzo(tam);
    this.altura = lienzo(512);
    this.tmp = lienzo(tam);
  }
  async cargarBases() {
    const [a, b, c, d, h] = await Promise.all(
      ['base-cruda', 'base-horneada', 'blanca-cruda', 'blanca-horneada', 'base-altura'].map(n =>
        imagen(`img/capas/${n}.webp`)
      )
    );
    this.b = { roja: [a, b], blanca: [c, d], h };
    this.sucio = true;
  }
  cargar(id) {
    return (this.img[id] ||= Promise.all(['cruda', 'horneada', 'altura'].map(n => imagen(`img/capas/${id}-${n}.webp`)))
      .then(
        ([cruda, horneada, altura]) =>
          (this.img[id] = Object.assign(Promise.resolve(), { cruda, horneada, altura, listo: true }))
      )
      .catch(e => {
        delete this.img[id];
        throw e;
      }));
  }
  tiene(id) {
    return this.orden.includes(id);
  }
  /* dibuja las piezas crudas ya caídas */
  pinta(ctx, id, k) {
    const im = this.img[id],
      C = CAPAS[id],
      e = this.n / C.res;
    if (!im?.listo) return;
    if (POR_ID[id].liquido || POR_ID[id].polvo) {
      if (k >= 1) {
        const p = C.p[0];
        ctx.drawImage(im.cruda, p[0], p[1], p[2], p[3], p[4] * e, p[5] * e, p[2] * e, p[3] * e);
        return;
      }
      const t = this.tmp,
        g = t.getContext('2d');
      g.globalCompositeOperation = 'source-over';
      g.clearRect(0, 0, this.n, this.n);
      if (POR_ID[id].liquido) this.hilo(g, id, k);
      else this.lluvia(g, k);
      g.globalCompositeOperation = 'source-in';
      const p = C.p[0];
      g.drawImage(im.cruda, p[0], p[1], p[2], p[3], p[4] * e, p[5] * e, p[2] * e, p[3] * e);
      ctx.drawImage(t, 0, 0);
      return;
    }
    const caidas = this.parcial.get(id);
    C.p.forEach((p, i) => {
      if (!caidas || caidas.has(i))
        ctx.drawImage(im.cruda, p[0], p[1], p[2], p[3], p[4] * e, p[5] * e, p[2] * e, p[3] * e);
    });
  }
  /* máscara que avanza en espiral, como el chorro */
  hilo(g, id, k) {
    const n = this.n,
      v = id === 'miel' ? 5.2 : 2.4,
      r = id === 'miel' ? 0.7 : 0.72,
      U = n / 2.3;
    g.lineCap = g.lineJoin = 'round';
    g.lineWidth = U * (id === 'miel' ? 0.2 : 0.46);
    g.strokeStyle = '#000';
    g.beginPath();
    for (let i = 0, m = 420; i <= m * k; i++) {
      const s = i / m,
        q = r * (1 - 0.92 * s),
        a = s * v * 2 * Math.PI,
        x = n / 2 + q * Math.cos(a) * U,
        y = n / 2 - q * Math.sin(a) * U;
      i ? g.lineTo(x, y) : g.moveTo(x, y);
    }
    g.stroke();
  }
  punta(id, k) {
    const v = id === 'miel' ? 5.2 : 2.4,
      r = id === 'miel' ? 0.7 : 0.72,
      q = r * (1 - 0.92 * k),
      a = k * v * 2 * Math.PI;
    return [q * Math.cos(a), q * Math.sin(a)];
  }
  lluvia(g, k) {
    if (!this.granos) {
      let s = 7;
      const R = () => (s = (s * 16807) % 2147483647) / 2147483647;
      this.granos = Array.from({ length: 900 }, () => {
        const r = Math.sqrt(R()) * 0.84,
          a = R() * 6.283;
        return [r * Math.cos(a), r * Math.sin(a), R()];
      });
    }
    const U = this.n / 2.3;
    g.fillStyle = '#000';
    g.beginPath();
    for (const [x, y, t] of this.granos)
      if (t < k) {
        g.moveTo(this.n / 2 + x * U + U * 0.05, this.n / 2 - y * U);
        g.arc(this.n / 2 + x * U, this.n / 2 - y * U, U * 0.05, 0, 7);
      }
    g.fill();
  }
  componer() {
    if (!this.b) return false;
    this.sucio = false;
    const n = this.n,
      [bc, bh] = this.b[this.base];
    const c = this.cruda.getContext('2d'),
      h = this.horneada.getContext('2d'),
      a = this.altura.getContext('2d');
    c.clearRect(0, 0, n, n);
    c.drawImage(bc, 0, 0, n, n);
    for (const id of this.orden) this.pinta(c, id, this.avance?.[id] ?? 1);
    h.clearRect(0, 0, n, n);
    h.drawImage(bh, 0, 0, n, n);
    a.globalCompositeOperation = 'source-over';
    a.drawImage(this.b.h, 0, 0, 512, 512);
    a.globalCompositeOperation = 'lighten';
    const e = n / 1280;
    for (const id of this.orden) {
      const im = this.img[id];
      if (!im?.listo) continue;
      const q = CAPAS[id].h;
      h.drawImage(im.horneada, q[0] * e, q[1] * e, q[2] * e, q[3] * e);
      a.drawImage(im.altura, 0, 0, 512, 512);
    }
    return true;
  }
  /* agrega un ingrediente. desde: {x,y,r} en píxeles de pantalla; proy: convierte coordenadas de pizza a pantalla */
  async poner(id, desde, instantaneo) {
    if (this.tiene(id)) return;
    const T = POR_ID[id],
      corre = T.liquido || T.polvo,
      set = new Set();
    this.avance ||= {};
    this.orden.push(id);
    corre ? (this.avance[id] = 0) : this.parcial.set(id, set);
    try {
      await this.cargar(id);
    } catch (e) {
      this.quitar(id);
      throw e;
    }
    if (!this.tiene(id)) return;
    if (instantaneo || quieto.matches) {
      this.parcial.delete(id);
      delete this.avance[id];
      this.sucio = true;
      return;
    }
    if (corre) {
      const f = {
        id,
        tipo: T.liquido ? 'hilo' : 'lluvia',
        t0: performance.now() + (T.liquido ? 380 : 260),
        dur: T.liquido ? 1500 : 900,
        desde
      };
      this.volando.push(f);
      this.sucio = true;
      return new Promise(r => (f.fin = r));
    }
    const t0 = performance.now(),
      C = CAPAS[id];
    // caen primero las más cercanas a donde se soltó
    const ord = C.p
      .map((p, i) => {
        const u = ((p[4] + p[2] / 2) / C.res) * 2.3 - 1.15,
          v = 1.15 - ((p[5] + p[3] / 2) / C.res) * 2.3;
        return { i, u, v, d: Math.hypot(u - (desde.u ?? 0), v - (desde.v ?? 0)) + Math.random() * 0.25 };
      })
      .sort((a, b) => a.d - b.d);
    return new Promise(fin => {
      let faltan = ord.length;
      ord.forEach((o, k) =>
        this.volando.push({
          id,
          tipo: 'pieza',
          ...o,
          p: C.p[o.i],
          t0: t0 + k * Math.min(48, 620 / ord.length),
          dur: 430 + Math.random() * 130,
          desde,
          g: (Math.random() - 0.5) * 2.4,
          dx: Math.random() - 0.5,
          dy: Math.random() - 0.5,
          cae: () => {
            set.add(o.i);
            this.sucio = true;
            if (!--faltan) {
              this.parcial.delete(id);
              fin();
            }
          }
        })
      );
    });
  }
  /* las piezas vuelven al pote */
  devolver(id, hacia) {
    const C = CAPAS[id],
      T = POR_ID[id];
    if (!T.liquido && !T.polvo && !quieto.matches && this.img[id]?.listo) {
      this.quitar(id);
      const t0 = performance.now();
      C.p.forEach((p, i) =>
        this.volando.push({
          id,
          tipo: 'sale',
          p,
          u: ((p[4] + p[2] / 2) / C.res) * 2.3 - 1.15,
          v: 1.15 - ((p[5] + p[3] / 2) / C.res) * 2.3,
          t0: t0 + i * 14,
          dur: 380,
          hacia,
          g: (Math.random() - 0.5) * 2
        })
      );
    } else this.quitar(id);
  }
  quitar(id) {
    this.orden = this.orden.filter(x => x !== id);
    this.volando = this.volando.filter(f => f.id !== id);
    this.parcial.delete(id);
    if (this.avance) delete this.avance[id];
    this.sucio = true;
  }
  vaciar() {
    this.orden = [];
    this.volando = [];
    this.parcial.clear();
    this.avance = {};
    this.base = 'roja';
    this.sucio = true;
  }
  /* dibuja lo que va en el aire. U: px por radio, (cx,cy): centro de la pizza */
  vuelo(g, cx, cy, U, ahora) {
    if (!this.volando.length) return false;
    if (!this.mota) {
      const m = (this.mota = lienzo(64)),
        q = m.getContext('2d'),
        d = q.createRadialGradient(32, 32, 0, 32, 32, 32);
      d.addColorStop(0, 'rgba(0,0,0,.55)');
      d.addColorStop(0.45, 'rgba(0,0,0,.34)');
      d.addColorStop(1, 'rgba(0,0,0,0)');
      q.fillStyle = d;
      q.fillRect(0, 0, 64, 64);
    }
    for (const f of [...this.volando]) {
      const k = clamp((ahora - f.t0) / f.dur),
        im = this.img[f.id],
        C = CAPAS[f.id];
      if (ahora < f.t0 && f.tipo === 'pieza') continue;
      if (f.tipo === 'pieza') {
        const e = (U * 2.3) / C.res,
          p = f.p,
          x1 = cx + f.u * U,
          y1 = cy - f.v * U,
          x0 = f.desde.x + f.dx * f.desde.r,
          y0 = f.desde.y + f.dy * f.desde.r,
          q = 1 - Math.pow(1 - k, 1.7),
          arco = Math.sin(Math.PI * Math.min(1, k)),
          x = lerp(x0, x1, q),
          y = lerp(y0, y1, q) - arco * U * 0.34,
          z = 1 + arco * 0.42,
          w = p[2] * e,
          h = p[3] * e;
        const sw = w * (0.95 + arco * 0.5),
          sh = h * (0.95 + arco * 0.5);
        g.globalAlpha = 0.75 * Math.min(1, arco * 3) * (1 - arco * 0.45);
        g.drawImage(this.mota, x + arco * U * 0.15 - sw / 2, y + arco * U * 0.46 - sh / 2, sw, sh);
        g.globalAlpha = 1;
        g.save();
        g.translate(x, y);
        g.rotate(f.g * (1 - q));
        g.scale(z, z);
        g.drawImage(im.cruda, p[0], p[1], p[2], p[3], -w / 2, -h / 2, w, h);
        g.restore();
      } else if (f.tipo === 'sale') {
        const e = (U * 2.3) / C.res,
          p = f.p,
          q = k * k,
          x = lerp(cx + f.u * U, f.hacia.x, q),
          y = lerp(cy - f.v * U, f.hacia.y, q) - Math.sin(Math.PI * k) * U * 0.25,
          w = p[2] * e,
          h = p[3] * e;
        g.save();
        g.globalAlpha = 1 - ss(0.7, 1, k);
        g.translate(x, y);
        g.rotate(f.g * q);
        g.scale(1 - 0.3 * q, 1 - 0.3 * q);
        g.drawImage(im.cruda, p[0], p[1], p[2], p[3], -w / 2, -h / 2, w, h);
        g.restore();
      } else if (f.tipo === 'hilo') {
        this.avance[f.id] = k;
        this.sucio = true;
        if (k > 0 && k < 1) {
          const [u, v] = this.punta(f.id, k),
            x = cx + u * U,
            y = cy - v * U,
            c = f.id === 'miel' ? '#F2A51E' : '#D9480F',
            x2 = x + U * 0.1,
            y2 = y - U * 1.0;
          const s = g.createLinearGradient(x, y, x2, y2);
          s.addColorStop(0, c);
          s.addColorStop(0.75, c);
          s.addColorStop(1, c + '00');
          g.strokeStyle = s;
          g.lineCap = 'round';
          g.lineWidth = U * 0.03;
          g.beginPath();
          g.moveTo(x, y);
          g.quadraticCurveTo(x + U * 0.02, y - U * 0.5, x2, y2);
          g.stroke();
          g.strokeStyle = '#fff8';
          g.lineWidth = U * 0.007;
          g.beginPath();
          g.moveTo(x - U * 0.005, y - U * 0.04);
          g.quadraticCurveTo(x + U * 0.012, y - U * 0.5, x2, y2 + U * 0.2);
          g.stroke();
        }
      } else {
        this.avance[f.id] = k;
        this.sucio = true;
        if (k < 1) {
          g.fillStyle = '#5E6430';
          for (const [u, v, t] of this.granos || []) {
            const d = k - t;
            if (d < 0 && d > -0.22) {
              const s = -d / 0.22,
                x = cx + u * U + s * U * 0.06,
                y = cy - v * U - s * U * 0.7;
              g.globalAlpha = 1 - s * 0.5;
              g.fillRect(x, y, U * 0.016 * (1 + s), U * 0.009 * (1 + s));
            }
          }
          g.globalAlpha = 1;
        }
      }
      if (k >= 1) {
        this.volando.splice(this.volando.indexOf(f), 1);
        if (f.tipo === 'pieza') f.cae();
        else if (f.tipo !== 'sale') {
          this.avance[f.id] = 1;
          this.sucio = true;
          f.fin?.();
        }
      }
    }
    return true;
  }
}
