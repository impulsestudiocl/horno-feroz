/* La carta: cuatro pizzas que ruedan al ritmo del scroll. */
import { CARTA, pesos } from './datos.js';
import { $, $$, clamp, ss, quieto } from './util.js';
import { traer } from './mesa.js';

const sec = $('#carta'),
  fijo = $('#cartaFijo'),
  N = CARTA.length;
const rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)),
  mez = (a, b, t) =>
    `rgb(${rgb(a)
      .map((v, i) => Math.round(v + (rgb(b)[i] - v) * t))
      .join(' ')})`;
let ruedas,
  platos,
  botones,
  actual = -1,
  tick = false,
  W = 1,
  d = 1;

export function iniciaCarta() {
  fijo.innerHTML =
    CARTA.map(
      (c, i) =>
        `<article class="plato" data-i="${i}" aria-label="${c.nombre.join(' ')}"><h2>${c.nombre.map(n => `<span><b>${n}</b></span>`).join('')}</h2></article>`
    ).join('') +
    `<div class="indice" role="group" aria-label="Pizzas de la carta">${CARTA.map((c, i) => `<button type="button" data-ir="${i}">${c.nombre.join(' ')}</button>`).join('')}</div>` +
    CARTA.map(
      c =>
        `<div class="rueda" aria-hidden="true"><img src="img/carta/${c.id}.webp" width="1480" height="1480" alt="" loading="lazy" draggable="false"></div>`
    ).join('') +
    CARTA.map(
      (c, i) =>
        `<div class="plato plato--pie" data-i="${i}"><div class="plato__pie"><p>${c.texto}</p><p class="plato__precio">${pesos(c.precio)}</p><button class="boton" type="button" data-trae="${c.id}">Armarla en la mesa</button></div></div>`
    ).join('');
  ruedas = $$('.rueda', fijo);
  platos = $$('.plato', fijo);
  botones = $$('[data-ir]', fijo);
  fijo.addEventListener('click', e => {
    const t = e.target.closest('[data-trae]'),
      g = e.target.closest('[data-ir]');
    if (t) traer(t.dataset.trae);
    if (g) {
      const r = sec.getBoundingClientRect(),
        largo = sec.offsetHeight - innerHeight;
      scrollTo({
        top: scrollY + r.top + largo * (+g.dataset.ir / (N - 1)),
        behavior: quieto.matches ? 'auto' : 'smooth'
      });
    }
  });
  const pide = () => {
    if (!tick) {
      tick = true;
      requestAnimationFrame(pinta);
    }
  };
  const mide = () => {
    W = fijo.clientWidth;
    d = ruedas[0].offsetWidth;
    pide();
  };
  addEventListener('scroll', pide, { passive: true });
  new ResizeObserver(mide).observe(fijo);
  mide();
}

function pinta() {
  tick = false;
  const r = sec.getBoundingClientRect();
  if (r.bottom < -200 || r.top > innerHeight * 1.5) return;
  const largo = sec.offsetHeight - innerHeight,
    p = clamp(-r.top / largo) * (N - 1),
    i = Math.min(N - 2, Math.floor(p)),
    f = p - i;
  // la pizza queda casi quieta mientras se lee y rueda entre una y otra
  const q = i + f * 0.05 + ss(0.26, 0.78, f) * 0.95,
    ancho = W * 0.5 + d * 0.95,
    entra = Math.max(0, r.top / innerHeight);
  ruedas.forEach((el, k) => {
    const x = (k - q) * ancho + (k === 0 ? entra * ancho * 0.7 : 0),
      ver = Math.abs(x) < W * 0.75 + d;
    el.style.visibility = ver ? 'visible' : 'hidden';
    if (!ver) return;
    el.style.transform = `translate3d(${x.toFixed(1)}px,0,0)`;
    el.firstChild.style.transform = quieto.matches ? 'none' : `rotate(${(x / (d * 0.46)).toFixed(4)}rad)`;
  });
  const m = clamp(q, 0, N - 1),
    a = Math.floor(Math.min(m, N - 1.001)),
    t = ss(0.25, 0.75, m - a);
  fijo.style.setProperty('--fondo', mez(CARTA[a].fondo, CARTA[a + 1].fondo, t));
  const v = Math.round(m);
  fijo.style.setProperty('--tinta', CARTA[v].tinta);
  sec.dataset.tinta = CARTA[v].tinta;
  const quieta = Math.abs(m - v) < 0.16;
  platos.forEach(e => e.classList.contains('plato--pie') && e.classList.toggle('va', quieta && +e.dataset.i === v));
  if (v !== actual) {
    actual = v;
    platos.forEach(e => e.classList.contains('plato--pie') || e.classList.toggle('va', +e.dataset.i === v));
    botones.forEach((b, k) => b.setAttribute('aria-current', k === v));
  }
}
