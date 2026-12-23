# Horno Feroz, pizza a la leña

Sitio conceptual de Impulse Studio. La marca, la dirección y los precios son ficticios.

La portada es una mesa vista desde arriba: se abre la caja, se arrastran los ingredientes, la pizza entra al horno y sale horneada. No usa fotos de banco ni librerías: las imágenes son renders propios y el código es HTML, CSS y JavaScript sin compilar.

## Verlo en tu computador

Abrir `index.html` con doble clic no sirve, porque el navegador bloquea los módulos. Hace falta un servidor local:

```bash
python3 -m http.server 8000
```

Después entra a `http://localhost:8000`.

## Qué tocar para cambiar algo

| Quiero cambiar | Archivo |
| --- | --- |
| Precios, recetas, horario, colores de la carta | `js/datos.js` |
| Textos de la página | `index.html` |
| Colores y tipografías | arriba de `css/estilo.css`, en `:root` |

El precio de cada pizza de la carta es la base ($7.200) más sus ingredientes. Si cambias uno, revisa que la suma siga dando el precio publicado.

## Cómo está armado

| Archivo | Qué hace |
| --- | --- |
| `js/mesa.js` | El recorrido: cerrada, armar, horno, lista y despacho |
| `js/masa.js` | Junta las capas de la pizza y anima los ingredientes que caen |
| `js/pizza3d.js` | Dibuja la pizza en WebGL: relieve, luz del fuego y cambio de cruda a horneada |
| `js/carta.js` | Las cuatro pizzas que ruedan al bajar |
| `js/local.js` | Horario y mapa de reparto |
| `js/sonido.js` | Crepitar de la leña, generado por código. Parte apagado |
| `js/capas.js`, `js/llama.js`, `js/borde.js` | Generados. No se editan a mano |

**Por qué hay dos versiones de cada ingrediente.** Cada uno se renderizó crudo y horneado en la misma posición. En el horno, el código mezcla ambas imágenes por zonas, así la pizza se dora de a poco y no de golpe.

**Por qué calza con el horno.** La pizza se dibuja con la misma cámara virtual con la que se renderizó el horno (posición, inclinación y lente). Si cambias esos números en `mesa.js`, la pizza se despega del piso.

## Imágenes

`fuentes-3d/` tiene los programas de Blender que generan todo: masa, ingredientes, caja, potes, horno y fuego. `fuentes-3d/exporta.py` convierte los renders en los archivos de `img/`. Solo hacen falta para rehacer las imágenes; la página no los usa.

Las tipografías (Grenze, Cabin, Reenie Beanie y Covered By Your Grace) son de licencia libre OFL. Las licencias están en `fonts/licencias/`.
