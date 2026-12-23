/* Todo lo editable de la tienda: precios, recetas, horarios y textos cortos. */
export const BASE = 7200; // masa + salsa San Marzano o crema blanca

export const TOPPINGS = [
  { id: 'mozzarella', nombre: 'Mozzarella', largo: 'Mozzarella fior di latte', precio: 1500 },
  { id: 'pepperoni', nombre: 'Pepperoni', largo: 'Doble pepperoni artesanal', precio: 1900 },
  { id: 'albahaca', nombre: 'Albahaca', largo: 'Albahaca fresca', precio: 500 },
  { id: 'aji', nombre: 'Aceite de ají', largo: 'Aceite de ají', precio: 700, liquido: true },
  { id: 'cebolla', nombre: 'Cebolla', largo: 'Cebolla caramelizada', precio: 1500 },
  { id: 'oregano', nombre: 'Orégano', largo: 'Orégano seco', precio: 600, polvo: true },
  { id: 'gorgonzola', nombre: 'Gorgonzola', largo: 'Gorgonzola', precio: 1200 },
  { id: 'cabra', nombre: 'Queso de cabra', corto: 'Cabra', largo: 'Queso de cabra', precio: 1000 },
  { id: 'parmesano', nombre: 'Parmesano', largo: 'Parmesano 24 meses', precio: 1000 },
  { id: 'miel', nombre: 'Miel picante', largo: 'Miel picante', precio: 900, liquido: true }
];

/* La suma de base + ingredientes da exactamente el precio de la carta. */
export const CARTA = [
  {
    id: 'margarita',
    nombre: ['Margarita', 'Brava'],
    base: 'roja',
    con: ['mozzarella', 'albahaca', 'aji'],
    precio: 9900,
    texto: 'Salsa San Marzano, mozzarella fior di latte, albahaca y aceite de ají.',
    fondo: '#B52B2F',
    tinta: '#F7EFE2'
  },
  {
    id: 'pepperoni',
    nombre: ['Pepperoni', 'Carbonizado'],
    base: 'roja',
    con: ['mozzarella', 'pepperoni', 'miel'],
    precio: 11500,
    texto: 'Doble pepperoni artesanal, miel picante y bordes tostados a la leña.',
    fondo: '#1E1A17',
    tinta: '#F7EFE2'
  },
  {
    id: 'quesos',
    nombre: ['Cuatro Quesos', 'del Valle'],
    base: 'blanca',
    con: ['mozzarella', 'gorgonzola', 'parmesano', 'cabra'],
    precio: 11900,
    texto: 'Mozzarella, gorgonzola, parmesano 24 meses y queso de cabra.',
    fondo: '#E8912D',
    tinta: '#1E1A17'
  },
  {
    id: 'fugazzeta',
    nombre: ['Fugazzeta', 'Rellena'],
    base: 'blanca',
    con: ['mozzarella', 'cebolla', 'oregano'],
    precio: 10800,
    texto: 'Cebolla caramelizada, orégano seco y queso fundido al centro.',
    fondo: '#4B6B32',
    tinta: '#F7EFE2'
  }
];

export const REPARTO = { precio: 2200, km: 5, retiroMin: 20 };
export const HORARIO = { zona: 'America/Santiago', abre: 13 * 60, cierra: 23 * 60 + 30, cerrado: [1] }; // 1 = lunes

export const pesos = n => '$' + Math.round(n).toLocaleString('es-CL').replace(/,/g, '.');

/* Día (0 domingo) y minutos del día en Santiago, sin importar dónde esté el visitante. */
export function ahoraSantiago(d = new Date()) {
  const p = Object.fromEntries(
    new Intl.DateTimeFormat('en-US', {
      timeZone: HORARIO.zona,
      weekday: 'short',
      hour: '2-digit',
      minute: '2-digit',
      hourCycle: 'h23'
    })
      .formatToParts(d)
      .map(x => [x.type, x.value])
  );
  return { dia: ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].indexOf(p.weekday), min: +p.hour * 60 + +p.minute };
}
export const hora = m => `${String(Math.floor(m / 60) % 24).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`;
export function estadoLocal() {
  const { dia, min } = ahoraSantiago(),
    hoy = !HORARIO.cerrado.includes(dia);
  if (hoy && min >= HORARIO.abre && min < HORARIO.cierra)
    return { abierto: true, texto: `Abierto hasta las ${hora(HORARIO.cierra)}` };
  if (hoy && min < HORARIO.abre) return { abierto: false, texto: `Abrimos hoy a las ${hora(HORARIO.abre)}` };
  let k = 1;
  while (HORARIO.cerrado.includes((dia + k) % 7)) k++;
  return {
    abierto: false,
    texto: `Abrimos ${k === 1 ? 'mañana' : 'el ' + ['domingo', 'lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado'][(dia + k) % 7]} a las ${hora(HORARIO.abre)}`
  };
}
