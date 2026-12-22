# ¿Es justo el baseline VLMaps? Diagnóstico (2026-11-27)

Solo diagnóstico: no se lanzó ningún localize ni eval oficial y no se modificó
ninguna escena ni ningún mapa. Escenas: las 29 con mapa oficial (boxes,
cargo_vehicle, cylindrical_container y electrical_panel × 6, y extinguisher
I0, I25, I50, O50, O80).

## a) Cobertura del objetivo en los 24 frames y en el mapa

Script: `tools/analysis/vlmaps_coverage.py` (CPU). Salida:
`vlmaps_coverage/coverage.csv`.

Los datasets no guardan segmentación de instancias. Por eso se reproyecta
**cada** píxel de profundidad, con la misma geometría del builder
(`depth2pc`, `cvt_pose_vec2tf`, intrínsecos de `vlmaps_jackal.yaml`), a World
con el World←odom del mapeo. Un píxel "ve" la instancia si su punto 3D cae
dentro del bbox del GT, con 2 cm de margen y el suelo excluido. Así se miden
superficies visibles: las partes ocultas no cuentan.

Columnas de la tabla:

- **Frames**: frames con al menos un píxel en la instancia a ≤ 10 m, que es
  el `max_depth` de fusión del fork. Entre paréntesis, a cualquier
  distancia.
- **Muestras fusionadas**: píxeles / 100. El builder fusiona un 1 % de
  píxeles aleatorios por frame (`depth_sample_rate` 100).
- **α**: peso ConceptFusion, exp(−d²/1,2), a la distancia mediana.

| Escena (rango en las 6 condiciones) | Instancia (posiciones) | Frames ≤10 m (todos) | Píxeles | Muestras fusionadas | Distancia mín. / mediana (m) | α a la mediana | Vóxeles del mapa en el bbox | Norma del feature (mediana) |
|---|---|---|---|---|---|---|---|---|
| boxes | BottomShelfPinkCrates (P1–P4) | 7 (10) | 156k–177k | 1563–1770 | 3,8 / 5,5–5,6 | 4e-12–1e-11 | 639–711 | 6,6–7,2 |
| cargo_vehicle | Forklift (P1, P2) | **1** (4) | 37k–45k | 373–452 | 9,0 / 9,6–9,8 | ~1e-35 | 288–382 | ~1e-32 |
| cargo_vehicle | Forklift_01 (P3, P4) | 5–6 (9–10) | 44k–456k (cae con la oclusión) | 438–4557 | 2,2–5,9 / 7,2–7,8 | 1e-19–1e-23 | 1496–2574 | 1e-11–1e-17 |
| cylindrical_container | SM_BarelPlastic_A_03 (P1–P3) | 5–6 (8–9) | 46k–47k | 456–470 | 6,2–6,7 / 9,0 | ~1e-30 | 239–267 | ~3e-16 (O50: 0,2) |
| cylindrical_container | SM_BarelPlastic_A_01 (P4) | 5 (8) | 37k–38k | 373–379 | 7,3 / 9,3 | ~1e-31 | 198–236 | 1e-19–1e-30 |
| electrical_panel | SM_FuseBox_24 (P1–P4) | 4 (6) | 73k–84k | 728–839 | 6,5–6,6 / 8,4–8,5 | ~1e-26 | 389–433 | 1e-12–1e-16 |
| extinguisher | SM_FireExtinguisher_24 (P1–P4) | 4 (7) | 16k–19k | 156–192 | 4,8–4,9 / 6,8 | ~3e-17 | 74–94 | 7,0–8,2 |

Lectura:

- **Hay vóxeles en el bbox en todas las escenas.** El objetivo está en el
  mapa, pero en tres familias de forma muy pobre. El caso extremo es
  cargo_vehicle P1/P2: Forklift entra en **un solo** frame a ≤ 10 m, a
  9–10 m, con unas 370 muestras fusionadas.
- **Vóxeles vistos una sola vez.** En boxes y extinguisher la norma mediana
  del feature es la de un feature LSeg normal (~7). Eso significa que la
  mayoría de sus vóxeles tiene varias observaciones promediadas. En
  cargo_vehicle, cylindrical_container y electrical_panel la norma es de
  1e-11 a 1e-33. Esos vóxeles se vieron una sola vez, de lejos, y el builder
  los guarda como feat·α (comportamiento del VLMaps publicado).

  Esta escala no cambia el argmax, que es invariante a escalas positivas.
  Pero indica que cada vóxel depende de **una** observación LSeg a 7–10 m,
  donde el objeto ocupa pocos píxeles en la imagen redimensionada a 520 px.
- **Causa principal: el trayecto de mapeo.** Son 24 poses fijas, iguales
  para todas las escenas, que no se acercan a estos objetos. Las
  condiciones de luz casi no cambian la cobertura geométrica, como era de
  esperar. La oclusión O20–O80 la reduce en cargo_vehicle Forklift_01, de
  456k a 44k píxeles.

## b) Indexación estándar con vocabulario (mp3dcat + protocolo B)

> **Decisión (2026-11-27): no entra como corrida oficial.** Queda solo como
> verificación.

Cómo se corrió:

- **Comando:** `tools/analysis/vlmaps_vocabulary_diag.py run|report`, que
  llama a `vlmaps_localize.py --vocabulary`.
- **Vocabulario:** `evaluation/config/vlmaps_vocabulary.yaml`, fijo e igual
  para todas las escenas. Son mp3dcat[1:-1] (38 categorías) más los nombres
  B que faltaban (box, forklift, computer monitor, cylindrical container,
  vending machine, electrical panel, extinguisher, medical bag; chair y door
  ya estaban): 46 categorías + "other".
- **Indexación:** `init_categories(vocab)` y argmax, como el VLMaps
  publicado.
- **Consulta:** el nombre B. El mapa, las posiciones, el clustering y la
  selección de instancia son los mismos que en localize_A/B.
- **Salidas:** `vlmaps_vocabulary/targets/*.yaml`,
  `vocabulary_episodes.csv` y `vocabulary_summary.md`.

Además, `tools/analysis/vlmaps_vocabulary_labels.py` lista qué categoría
gana el argmax en los vóxeles que caen dentro del bbox del GT
(`bbox_labels.csv`).

### Por objeto

| Objeto (consulta) | Escenas | Vóxeles positivos: vocabulario (A / B) | Episodios con target | Target dentro del bbox esperado + margen (instancia GT más cercana = esperada) | Distancia 2D / 3D al bbox esperado |
|---|---|---|---|---|---|
| boxes ("box") | 6 | I0 834 (B 849), I25 694 (738), I50 447 (554), O20 1004 (1107), O50 309 (317), O80 92 (92). A: 0 en todas | 24/24 | 14/24 (24/24) | 0 m en 22/24. I50 P1/P3: 1,72 m (ver abajo). En 3D, O50 0,33 m y O80 1,88 m: el target está por encima del bbox, igual que en B |
| cargo_vehicle ("forklift") | 6 | 0 en todas (A 0, B 0) | 0/24 | – | – |
| cylindrical_container ("cylindrical container") | 6 | 0 (A = B 0) | 0/24 | – | – |
| electrical_panel ("electrical panel") | 6 | 0 (A = B 0) | 0/24 | – | – |
| extinguisher ("extinguisher") | 5 | 0 (A = B 0) | 0/20 | – | – |

### Qué gana el argmax dentro del bbox del GT

El rango de la consulta va de 0 (la mejor) a 46.

| Objeto / instancia | Vóxeles en el bbox | Etiquetas ganadoras con vocabulario | Rango mediano de la consulta | Positivos [consulta, other] en el bbox |
|---|---|---|---|---|
| boxes / BottomShelfPinkCrates | 639–711 | I0–O20: box 23–40 %, other 20–45 %, wall 27–32 %. O50/O80: other 54–56 %, wall 33 %, box 0–1 % | 1 (O50/O80: 2) | 0–303 (los mismos vóxeles que gana "box" con vocabulario) |
| cargo_vehicle / Forklift (P1, P2) | 288–382 | wall 75–99 %, other | 46 (último) | 0 |
| cargo_vehicle / Forklift_01 (P3, P4) | 1496–2574 | other 48–60 % y wall 39–52 % (I0–O20); wall 97–98 % (O50/O80) | 34–46 | 0 |
| cylindrical_container / barriles | 198–267 | shelving 48–71 %, wall 21–50 %, table hasta 12 % | 33–34 | 0 |
| electrical_panel / SM_FuseBox_24 | 389–433 | wall 94–100 % | 19–21 | 0 |
| extinguisher / SM_FireExtinguisher_24 | 74–94 | wall 59–68 %, other 32–41 % | 34 | 0 |

En todo el mapa ganan wall (~44 %), other (~37 %), floor (~15 %) y
shelving (~3 %), en todas las escenas.

### Lectura

1. **El vocabulario no rescata ninguna detección.** En las 4 familias con
   0 vóxeles bajo A y B, la consulta tampoco gana ningún vóxel del mapa con
   vocabulario. Dentro del bbox queda muy por detrás de wall, other o
   shelving. Los features de esos vóxeles no se parecen al objeto. Así que
   el cuello de botella está en el mapa (cobertura y distancia, apartado
   a), no en la regla de indexación.
2. **En boxes, el vocabulario da casi el mismo conjunto que B**: entre 0 y
   21 % menos vóxeles, porque algunos pasan a "shelving" o "wall". El único
   cambio de resultado es boxes_I50: la máscara se parte en dos (443 + 4
   vóxeles), y para P1/P3 la selección por cercanía elige la isla de 4
   vóxeles, a 1,72 m del bbox. Con B era una sola instancia de 554 vóxeles.
   El `get_pos` publicado (closing + gaussian) habría eliminado esa isla.
   Es un efecto del post-proceso del fork, que no filtra por tamaño, no del
   vocabulario.
3. **Para la decisión.** Como corrida oficial, el protocolo con vocabulario
   daría el mismo resultado que B en 4 de 5 objetos (0 detecciones) y uno
   igual o ligeramente peor en boxes. El VLMaps publicado sí usa esa
   indexación, así que es defendible como "configuración estándar". Pero
   con este mapa no cambiaría las conclusiones. Lo que sí podría cambiarlas
   es el trayecto de mapeo (apartado c).

## c) Otras diferencias entre el fork y el VLMaps publicado

Se compararon `vlmaps/map/vlmap_builder_cam.py`, `vlmap.py`,
`utils/index_utils.py` y `map_utils` del fork con
`vlmaps/vlmaps@master`, que es la versión publicada, con su configuración
para `habitat_lang_robot`.

| Aspecto | VLMaps publicado | Fork (este benchmark) | Efecto esperado en la detección |
|---|---|---|---|
| Trayecto de mapeo | Trayectoria densa de Habitat (miles de frames, el robot recorre la escena) | 24 poses estáticas fijas | **El más importante.** Los objetos lejos de las poses se ven en 1–6 frames y a 7–10 m (ver a) |
| `depth_sample_rate` | 100 | 100 (igual) | El mismo submuestreo, el 1 % de píxeles por frame. Con 24 frames se nota mucho más que con miles |
| `max_depth` de fusión | Builder de cámara: 10 m en la pre-pasada de extensión, **100 m** en la fusión. Builder de base móvil: 6 m | 10 m en la fusión | Descarta puntos a más de 10 m. En cargo_vehicle P1/P2 eso deja 1 frame en vez de 4. Comparado con el valor de base móvil (6 m), el fork es más permisivo |
| Peso de fusión | ConceptFusion α = exp(−d²/1,2), primera observación guardada como feat·α | Igual | Igual. Como se explica en a), en vóxeles vistos una vez la norma cae a 1e-11–1e-33 |
| Salto por α en float32 | No existe | Salta α ≤ float32 tiny | No se activa a ≤ 10 m (α(10 m) ≈ 1e-36 > 1,2e-38). Sin efecto |
| Indexación | `init_categories(mp3dcat[1:-1])` (38 categorías) + argmax sobre el vocabulario | `with_init_cat=False`: argmax sobre [consulta, "other"] | Con dos clases, cualquier vóxel algo más parecido a la consulta que a "other" es positivo. Con vocabulario, la consulta compite con 45 categorías. Ver b) |
| Umbrales de score | Ninguno (solo argmax) | Ninguno | Igual |
| Post-proceso de la máscara | `get_pos`: máscara 2D, `binary_closing(3)`, `gaussian(σ=0,8) > 0,5`, dilatación y contornos. Elimina celdas aisladas y objetos de pocas celdas | Componentes conexas 8-vecinas en xy, **sin filtro de tamaño**, fusión a 2 m y centro por mediana | El fork es **más permisivo**: no descarta detecciones pequeñas, que es lo que necesitan los objetos lejanos. Sí admite más falsos positivos dispersos |
| LSeg | Redimensiona a lado largo 520 (crop 480), checkpoint `demo_e200` | Igual; las imágenes son de 1280×720 con los intrínsecos del Jackal | Igual. A 520 px, un objeto a 9 m ocupa muy pocos píxeles de feature |
| Elección de la meta | Navegación con el mapa del método | Punto más cercano del objeto a 0,8 m (standoff + 0,05), decidido para ambos métodos | Mismo criterio para los dos métodos |

En resumen, la diferencia que más pesa no está en el código de VLMaps sino
en el **mapeo**: 24 poses fijas frente a una trayectoria densa. Las demás
diferencias o no tienen efecto o hacen al fork más permisivo (sin filtro de
tamaño, max_depth 10 frente a 6). La excepción es max_depth 10 frente a 100
del builder de cámara, que descarta observaciones a más de 10 m, algo que en
cargo_vehicle P1/P2 sí importa.

## Luminancia de los datasets (I0, I25, I50)

Script: `tools/analysis/dataset_luminance.py`. Salida: `luminance/`.
Luminancia media en escala de grises (PIL 'L', ITU-R 601, 0–255) de los 24
frames RGB. La razón se calcula respecto a I0 del mismo objeto, también
frame a frame con la misma pose Mxxx.

| Objeto | I0 (n) | I25 (n) | I50 (n) | I25/I0 | I50/I0 | I25/I0 por frame (mediana [mín, máx]) | I50/I0 por frame (mediana [mín, máx]) |
|---|---|---|---|---|---|---|---|
| boxes | 127.1 (24) | 111.1 (24) | 89.6 (24) | 0.874 | 0.705 | 0.866 [0.841, 0.902] | 0.686 [0.642, 0.760] |
| cargo_vehicle | 127.2 (24) | 111.3 (24) | 111.3 (24) | 0.875 | 0.875 | 0.866 [0.840, 0.901] | 0.865 [0.840, 0.902] |
| chair | 118.4 (24) | 103.1 (24) | – | 0.871 | – | 0.864 [0.793, 0.902] | – |
| computer | 118.4 (24) | – | – | – | – | – | – |
| cylindrical_container | 127.1 (24) | 111.1 (24) | 90.1 (24) | 0.874 | 0.709 | 0.862 [0.842, 0.902] | 0.686 [0.648, 0.761] |
| door | 118.4 (24) | 103.3 (24) | – | 0.872 | – | 0.865 [0.808, 0.902] | – |
| drinks_machine | 118.4 (24) | – | – | – | – | – | – |
| electrical_panel | 127.3 (24) | 127.2 (24) | 90.4 (24) | 0.999 | 0.710 | 0.999 [0.988, 1.004] | 0.687 [0.644, 0.763] |
| extinguisher | 126.9 (24) | 111.1 (24) | 90.0 (24) | 0.876 | 0.710 | 0.867 [0.841, 0.902] | 0.690 [0.644, 0.760] |
| medical_bag | 118.4 (24) | 103.3 (24) | – | 0.872 | – | 0.866 [0.807, 0.903] | – |

"–": escena sin dataset (rechazada por la regla de captura, ver docs/AUTOMATION.md).

Sobrescrituras de luz en los USD, leídas con `pxr.Sdf` (no se modificó
nada):

- Todos los I25 tienen `RectLight` 5000 → 3750 (×0,75). Los I50 la bajan a
  2500 (×0,5).
- boxes además baja en la misma proporción las 16 RectLight de las lámparas
  y la DistantLight.
- Excepciones:
  - **electrical_panel_I25 no sobrescribe nada**, así que su razón es
    0,999, como esperabas.
  - **cargo_vehicle_I50 tiene la misma `RectLight` 3750 que I25**, así que
    su razón es 0,875, igual que la de I25.

Las razones encajan con una exposición fija. 0,75^(1/2,2) = 0,877 (medido:
0,871–0,876) y 0,5^(1/2,2) = 0,730 (medido: 0,705–0,710; la curva del
tonemapper no es exactamente gamma 2,2). Con exposición automática, las
razones tenderían a 1.

Nota: los I0 de chair, computer, door, drinks_machine y medical_bag
(118,4) son más oscuros que los de las otras familias (~127). No es
exposición: esas escenas tienen objetos oscuros junto a la pared, como la
máquina, la silla, el monitor y la puerta, visibles en los frames
000020–000023, y en ellas M006, desplazado 0,146 m y girado 35°, deja la
cámara frente a la pantalla del monitor (luminancia 21,5).

## Exposición automática y tonemapping

**No hay exposición automática.** Lo verifiqué de dos formas, sin cambiar
nada.

1. **En tiempo de ejecución.** Se abrió Isaac 5.1 headless con la misma app
   y el mismo launcher que la captura, se cargaron
   `warehouse_boxes_I0.usd` y `warehouse_electrical_panel_I25.usd` sin
   Play, y se leyeron los ajustes carb y los atributos de las cámaras. El
   script de solo lectura fue `tools/analysis/isaac_render_settings_probe.py`. Salida:
   `luminance/runtime_render_settings_*.json`. Las dos escenas dan valores
   idénticos:

   | Ajuste | Valor |
   |---|---|
   | `/rtx/post/histogram/enabled` (autoexposición) | **False** |
   | `/rtx/post/tonemap/op` | 6 (ACES) |
   | `filmIso` / `cameraShutter` / `fNumber` | 100 / 50 / 5,0, exposición fija |
   | `exposureKey` / `whitepoint` / `enableSrgbToGamma` | 0,25 / (1, 1, 1) / True |
   | `/rtx/rendermode` | RaytracedLighting |
   | Cámara `/World/jackal_basic/base_link/Camera` | `exposure` = 0, `fStop` = 0, sin apiSchemas |

2. **En los archivos.** Ningún USD tiene claves de exposición, histograma o
   tonemap en `customLayerData` (`renderSettings` solo tiene
   `rtx:sectionPlane:plane`). Ningún `.kit` de la app activa el histograma.
   El RenderProduct del viewport solo tiene `invertToneMap = True`.

Con exposición fija y tonemapper ACES, bajar la `RectLight` principal a
×0,75 y ×0,5 da razones de luminancia de 0,87 y 0,70, coherentes con lo
medido. Los datasets de I25 e I50 son, por tanto, realmente más oscuros,
salvo electrical_panel_I25 y cargo_vehicle_I50 por sus USD.
