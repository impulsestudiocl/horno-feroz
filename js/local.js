/* Horario y zona de reparto. El mapa es una pizza: el borde es el límite de los 5 km. */
import { HORARIO, REPARTO, ahoraSantiago, hora, pesos } from './datos.js';
import { $, clamp } from './util.js';
import { CAPAS } from './capas.js';

const R = 400,
  C = 500,
  km = R / REPARTO.km; // px por kilómetro
const n1 = x => x.toFixed(1),
  U = R / 0.8,
  L = U * 2.3; // la pizza horneada, a escala: el borde inflado empieza en los 5 km

function mapa() {
  // dos avenidas se cruzan en el local; el resto son calles paralelas
  const calle = (g, o, w) => {
    const a = (g * Math.PI) / 180,
      dx = Math.cos(a),
      dy = Math.sin(a),
      l = Math.sqrt(Math.max(0, 384 * 384 - o * o)),
      x = C - dy * o,
      y = C + dx * o;
    return `<path d="M${n1(x - dx * l)} ${n1(y - dy * l)}L${n1(x + dx * l)} ${n1(y + dy * l)}" stroke-width="${w}"/>`;
  };
  const calles = [
    [-22, 0, 15],
    [68, 0, 11],
    [-22, 88, 5],
    [-22, -96, 7],
    [-22, 190, 7],
    [-22, -205, 5],
    [-22, 285, 4],
    [-22, -300, 4],
    [68, 104, 6],
    [68, -112, 5],
    [68, 214, 5],
    [68, -222, 7],
    [68, 312, 4],
    [68, -318, 4]
  ]
    .map(x => calle(...x))
    .join('');
  const anillo = k =>
    `<circle cx="${C}" cy="${C}" r="${k * km}" fill="none" stroke="#F7EFE2" stroke-width="3" stroke-dasharray=".1 12" stroke-linecap="round"/><g transform="translate(${C} ${C + k * km})"><rect x="-35" y="-18" width="70" height="36" rx="3" fill="#1E1A17"/><text y="8" text-anchor="middle" font-size="23" font-weight="700" fill="#F7EFE2">${k} km</text></g>`;
  const h = CAPAS.albahaca.h,
    e = L / 1280,
    hojas = `<image href="img/capas/albahaca-horneada.webp" x="${n1(C - L / 2 + h[0] * e)}" y="${n1(C - L / 2 + h[1] * e)}" width="${n1(h[2] * e)}" height="${n1(h[3] * e)}"/>`;
  return `<svg viewBox="0 0 1000 1000" role="img" aria-label="Mapa de reparto: 5 kilómetros alrededor de Calle Las Encinas 845"><defs><path id="lasEncinas" d="M${C + 112} ${n1(C - 112 * 0.404 - 15)}l270 -109"/></defs>
  <image class="masa" href="img/capas/base-horneada.webp" x="${C - L / 2}" y="${C - L / 2}" width="${L}" height="${L}"/>
  <g fill="none" stroke="#FBF0DA" stroke-linecap="round" class="calles">${calles}</g>${hojas}${[1, 3, 5].map(anillo).join('')}
  <text font-size="25" font-weight="700" fill="#F7EFE2" class="calle-nombre"><textPath href="#lasEncinas">Calle Las Encinas</textPath></text>
  </svg><svg class="zona__ruta" viewBox="0 0 1000 1000" aria-hidden="true"><path id="ruta" d="" fill="none" stroke="#1E1A17" stroke-width="9" stroke-linecap="round" stroke-dasharray=".1 17"/><circle id="punto" r="0" fill="#1E1A17" stroke="#F7EFE2" stroke-width="4"/>
  <image href="img/emblema-240.webp" x="${C - 56}" y="${C - 56}" width="112" height="112"/></svg><div class="zona__dato" id="zonaDato" role="status"></div>`;
}

export function iniciaLocal() {
  const { dia } = ahoraSantiago(),
    D = ['Domingo', 'Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado'];
  $('#semana').innerHTML = [1, 2, 3, 4, 5, 6, 0]
    .map(
      d =>
        `<li${d === dia ? ' class="hoy"' : ''}><span>${D[d]}${d === dia ? ', hoy' : ''}</span><span>${HORARIO.cerrado.includes(d) ? 'Cerrado' : `${hora(HORARIO.abre)} a ${hora(HORARIO.cierra)}`}</span></li>`
    )
    .join('');
  const chico = matchMedia('(max-width:900px),(max-aspect-ratio:1/1)'),
    z = $('#zona');
  z.innerHTML = mapa();
  const svg = $('svg', z),
    dato = $('#zonaDato'),
    ruta = $('#ruta'),
    punto = $('#punto');
  const marca = (x, y) => {
    // coordenadas del mapa
    const dx = x - C,
      dy = y - C,
      k = Math.hypot(dx, dy) / km,
      e = svg.clientWidth / 1000,
      dentro = k <= REPARTO.km;
    if (k > 6.2) return fuera();
    ruta.setAttribute(
      'd',
      `M${C} ${C}Q${n1(C + dx * 0.5 - dy * 0.16)} ${n1(C + dy * 0.5 + dx * 0.16)} ${n1(x)} ${n1(y)}`
    );
    ruta.setAttribute('stroke', dentro ? '#1E1A17' : '#0000');
    punto.setAttribute('cx', x);
    punto.setAttribute('cy', y);
    punto.setAttribute('r', 12);
    dato.innerHTML = `${k.toFixed(1).replace('.', ',')} km<br>${chico.matches ? ': ' : ''}${dentro ? `llegamos en ${Math.round(clamp(22 + k * 4.5, 25, 45) / 5) * 5} min por ${pesos(REPARTO.precio)}` : 'fuera del radio, solo retiro'}`;
    dato.style.left = clamp(x * e, dato.offsetWidth / 2 - 8, svg.clientWidth - dato.offsetWidth / 2 + 8) + 'px';
    dato.style.top = Math.max(y * e, dato.offsetHeight + 4) + 'px';
    dato.classList.add('va');
  };
  const fuera = () => {
    dato.classList.remove('va');
    ruta.setAttribute('d', '');
    punto.setAttribute('r', 0);
  };
  const mueve = e => {
    const r = svg.getBoundingClientRect();
    marca(((e.clientX - r.left) / r.width) * 1000, ((e.clientY - r.top) / r.height) * 1000);
  };
  z.addEventListener('pointermove', mueve);
  z.addEventListener('pointerdown', mueve);
  z.addEventListener('pointerleave', e => {
    if (e.pointerType === 'mouse') muestra();
  });
  const muestra = () => {
    if (chico.matches) {
      fuera();
      dato.textContent = 'Toca el mapa y te decimos cuánto demora';
    } else marca(742, 690);
  };
  requestAnimationFrame(muestra);
  chico.addEventListener('change', muestra);
  let an = 0;
  new ResizeObserver(() => {
    if (z.clientWidth !== an) {
      an = z.clientWidth;
      muestra();
    }
  }).observe(z);
}
