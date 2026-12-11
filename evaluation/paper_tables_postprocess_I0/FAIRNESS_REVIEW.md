# Revisión de equidad VLMaps frente a CLIPSeg (2026-12-02)

No se modificó ningún resultado existente. Las variantes y los diagnósticos
nuevos tienen carpetas propias.

## 1. Post-proceso fiel al VLMaps publicado (`upstream_post`)

### Qué cambia

`upstream_post` usa las funciones del fork sin reescribirlas:

- `VLMap.get_pos`: máscara 3D, `pool_3d_label_to_2d`, `binary_closing(3)`,
  `gaussian(0,8) > 0,5`, `binary_dilation` y `get_segment_islands_pos`;
- `filter_small_objects`;
- `select_nearest_obj`;
- meta = punto más cercano del contorno más un standoff de 0,8 m.

El target es el centro de la isla, con z igual a la mediana de sus vóxeles.
La puntuación de A y B (consulta contra "other") es la misma que en la
corrida principal (`merge2m`); solo cambia el post-proceso.

Código: `tools/orchestrator/vlmaps_localize_upstream.py`; en el
orquestador, `--postprocess upstream_post`.

### Resultados en las 10 escenas I0

Celdas: det/tc/E2E sobre 40 episodios (regla del runner). La tabla por
objeto está en `postprocess_I0.md` y el detalle por episodio en
`postprocess_I0_episodes.csv`.

| mapeo · protocolo | merge2m | upstream_post | fov (punto 5) |
|---|---|---|---|
| sparse24 A | 16/2/2 | 12/3/3 | 11/4/4 |
| sparse24 B | 20/4/3 | 16/6/6 | 15/7/7 |
| dense A | 16/9/9 | 16/12/11 | 16/13/12 |
| dense B | 28/10/9 | 28/12/8 | 21/13/11 |

Como referencia, CLIPSeg (rerun, mismo stack) hace 38/35/30 en las mismas
40.

### Por objeto: qué mueve el cambio

- **chair (sparse24, A y B): tc 0 → 1.** Al no unir a 2 m, el fragmento
  de la pared este deja de arrastrar la mediana.
- **door:**
  - sparse24 A: 2 → 0;
  - dense A: 2 → 4;
  - dense B: 0 → 1.
  - La pared de ladrillo sigue siendo positiva. Sin merge, la isla más
    cercana a veces es la puerta y a veces la pared.
- **medical_bag (sparse24, A y B): tc 0 → 2.** Antes el merge unía la
  bolsa a otros fragmentos, y el centro caía fuera.
- **drinks_machine:**
  - **sparse24: det 4 → 0.** Solo hay entre 19 y 21 vóxeles positivos,
    así que todas las islas caen en `filter_small_objects` (≤ 10 celdas).
    Es el comportamiento del VLMaps publicado.
  - **dense B: tc 3 → 4, pero E2E 3 → 0.** La isla es pequeña (14 celdas)
    en (6,64; −1,96), y las metas a 0,8 m caen junto a la máquina. El
    robot termina a 0,52; 2,16 (TIMEOUT); 0,79 (TIMEOUT) y 0,58 m
    (SUCCEEDED_OUTSIDE_GOAL_REGION) de la meta, con una tolerancia de
    0,25 m. Es un efecto de navegación y colocación de la meta, no de
    percepción.
- **boxes:**
  - sparse24 B: tc 4 → 3;
  - dense B: E2E 0 → 1.
- **drinks_machine (dense A): tc 3 → 4**, con el mismo E2E.
- Los demás objetos no cambian, porque ya tenían 0 vóxeles positivos o el
  mismo resultado.

### Por qué la revisión de fidelidad anterior no detectó el merge a 2,0 m

`automation/diagnostics/vlmaps_baseline_fairness.md`, sección c
(2026-11-27), sí lista la diferencia: "Componentes conexas 8-vecinas en
xy, sin filtro de tamaño, fusión a 2 m y centro por mediana". Pero:

1. **Se juzgó solo por su efecto en la detección.** La conclusión fue "el
   fork es más permisivo", porque no hay filtro de tamaño y no se descartan
   detecciones pequeñas. No se analizó el efecto del merge sobre la
   **posición** del target.
2. **Se trató como una regla compartida.** El merge a 2,0 m de
   `localize_vlmaps_target.py` (del autor, `merge_components`,
   `--merge-distance-m 2.0`) copia el `instance_merge_distance_m = 2.0` de
   `semantic_localizer`. Parecía un criterio común a los dos métodos. Pero
   en CLIPSeg se aplica a puntos 3D de **una sola vista**. En el mapa
   global de VLMaps se aplica a todo el plano, donde los fragmentos de la
   pared se encadenan de forma transitiva y desplazan la mediana metros
   lejos del objeto.
3. **Se revisó sobre las 29 primeras escenas, sin chair ni door**, que es
   donde el efecto es grande (pared de ladrillo positiva junto al objeto).
   Además, el plan reutilizaba el script del autor tal cual, sin auditarlo
   línea por línea contra `vlmap.py`.

## 2. Criterio de acierto (`target_correct`)

### Cómo lo calcula el runner

Es el mismo código para los dos métodos: `evaluation_runner.py`,
`evaluate_multi_instance_target`, línea 2011.

1. Toma el último `/semantic_object/point_odom_stable` recibido. CLIPSeg lo
   publica vía `semantic_localizer`; VLMaps, vía `vlmaps_goal_provider`.
2. Lo lleva a World con el World←odom que el runner congela en ese
   episodio.
3. Es correcto si (x, y) cae dentro del bbox XY de la **instancia
   esperada**, ± `target_margin_m`. La instancia esperada es la del GT más
   cercana a la pose de inicio, y el margen es 0,2 m en los 10 objetos. La
   z se ignora.

El runner no sabe qué método produjo el punto. `goal_region_reached` mide
la posición final del robot frente a la meta que envió cada método
(tolerancia 0,25 m) y tampoco depende del método.

### Comprobación

La regla, recalculada fuera de línea, reproduce el `target_correct` del CSV
en los 236 × 6 episodios con detección: 0 discrepancias. Como la regla ya
era común, no hacía falta corregir nada.

### Reglas alternativas

Aun así, se recalculó con cuatro reglas, todas con la misma tolerancia:
`runner`, `any2d`, `exp3d` y `any3d`. `any3d` = el punto 3D dentro del bbox
3D de cualquier instancia válida ± 0,2 m.

Global en 236 episodios, regla any3d:

| Métrica | CLIPSeg | S24 A | S24 B | Dense A | Dense B |
|---|---|---|---|---|---|
| Percepción | 72,5 | 9,3 | 16,1 | 17,4 | 17,8 |
| E2E | 59,7 | 8,1 | 13,1 | 16,5 | 16,5 |

McNemar p ≤ 1e-22 en todos los pares.

- Tablas: `../paper_tables_common_rule/common_rule.md`.
- I0 con `upstream_post` y `fov`: `common_rule/common_rule.md` en esta
  carpeta.

## 3. Test de LSeg en 2D con GT exacto

Detalle en `../automation/diagnostics/lseg_2d_exact/LSEG_2D.md`. Las
imágenes, con RGB, contorno GT, LSeg A/B/vocab y CLIPSeg, están en
`panels/`.

### Método

- Por objeto: 3 vistas del mapeo dense de la escena I0. Entre las 30 más
  cercanas con el bbox en el FOV, son las de ≥ 2000 px de GT y menor
  profundidad mediana.
- Se re-renderizaron en Isaac con la misma pose. La diferencia RGB media
  frente al frame dense guardado es de 1,7 a 11,8 sobre 255.
- El GT sale de `/instance_segmentation`. Los 5 objetos sin etiqueta en su
  USD se etiquetaron en memoria (ver la nota al final).
- LSeg píxel a píxel, con la misma inicialización que el builder:
  [consulta A, other], [nombre B, other] y mp3dcat + nombres. CLIPSeg con
  el prompt y el umbral del benchmark.

### Resultados

Recall: % de los píxeles GT del objeto etiquetados como el objeto, para
las 3 vistas. Entre corchetes, el valor ponderado por píxeles.

| objeto | LSeg A | LSeg B | LSeg vocab | CLIPSeg |
|---|---|---|---|---|
| boxes | 0 / 0 / 0 [0] | 0 / 17 / 0 [1] | 0 / 17 / 0 [1] | 0 / 0 / 98 [64] |
| cargo_vehicle | 0 / 0 / 0 [0] | 0 / 0 / 0 [0] | 0 / 0 / 0 [0] | 86 / 34 / 50 [60] |
| chair | 96 / 96 / 95 [96] | 96 / 96 / 95 [96] | 94 / 95 / 92 [94] | 79 / 74 / 15 [63] |
| computer | 0 / 0 / 0 [0] | 0 / 18 / 0 [8] | 0 / 0 / 0 [0] | 92 / 91 / 85 [89] |
| cylindrical_container | 0 / 0 / 0 [0] | 0 / 0 / 0 [0] | 0 / 0 / 0 [0] | 27 / 0 / 29 [17] |
| door | 0 / 94 / 0 [77] | 0 / 100 / 0 [82] | 0 / 100 / 0 [82] | 0 / 92 / 0 [75] |
| drinks_machine | 0 / 0 / 0 [0] | 0 / 0 / 0 [0] | 0 / 0 / 0 [0] | 37 / 0 / 0 [21] |
| electrical_panel | 0 / 0 / 0 [0] | 0 / 0 / 0 [0] | 0 / 0 / 0 [0] | 0 / 0 / 0 [0] |
| extinguisher | 0 / 0 / 0 [0] | 0 / 0 / 0 [0] | 0 / 0 / 0 [0] | 0 / 0 / 0 [0] |
| medical_bag | 0 / 2 / 29 [6] | 0 / 2 / 29 [6] | 0 / 0 / 18 [4] | 88 / 25 / 87 [66] |

### Lectura

- **LSeg no reconoce el objeto en 2D** en boxes, cargo_vehicle, computer,
  cylindrical_container, drinks_machine y medical_bag, y en las vistas
  parciales de door. Con el vocabulario cerrado:
  - el monitor sale como "tv_monitor" (85 % en la vista 540);
  - la bolsa médica sale como "box" (71–93 %);
  - la máquina de bebidas sale como "tv_monitor", "wall" o "shelving";
  - el resto sale como "wall" u "other".
- En esos objetos el cuello de botella es el **reconocimiento de LSeg**,
  no el pipeline de mapa. En chair y door (vista frontal) LSeg sí reconoce,
  con 94–100 %, y ahí el mapa también tiene vóxeles positivos. Los fallos
  de tc vienen del post-proceso y de la pared positiva (punto 1).
- **CLIPSeg**, con su prompt y umbral por objeto, reconoce en estas mismas
  vistas: boxes, cargo_vehicle, chair, computer y medical_bag.

### Salvedades

- La regla "las 3 más cercanas" escoge vistas de cerca y a menudo
  **parciales o en el borde de la imagen**: door 373 y 641, boxes 550,
  cylindrical_container y extinguisher en el borde superior.
- El GT de electrical_panel en estas vistas es sobre todo su conducto
  vertical, no la caja del panel.
- Estas vistas **no** son las del inicio del episodio. Por eso CLIPSeg da
  0 en electrical_panel o extinguisher aquí y aun así acierta en la eval
  (4/4 y 2/2 en I0).
- Para los 0 de LSeg esto no cambia la conclusión: también da 0 en las
  vistas frontales y completas (boxes 465, cargo_vehicle 219, computer 498,
  drinks_machine 498).

## 4. Asimetrías de diseño

### a) ¿El objeto es visible en el primer frame de cada P1–P4?

Instancia esperada visible (> 0 px de `/instance_segmentation`): **236/236
episodios**, en los 10 objetos y las 6 condiciones. Con ≥ 500 px son
232/236; las 4 que faltan son de extinguisher, que se ve pequeño.

- Tabla: `../paper_tables_common_rule/start_frame_visibility.md`.
- Imágenes: `../automation/diagnostics/start_frame_visibility/`.
- La medida es geométrica (segmentación), no fotométrica: en las
  condiciones oscuras el objeto está en el encuadre aunque esté poco
  iluminado.
- CLIPSeg percibe solo desde esa vista inicial: el robot no se mueve
  hasta que llega una meta. VLMaps usa en cambio el mapa construido antes.

### b) Ajustes por objeto

Para CLIPSeg, en `benchmark_prompts.yaml` (commit del autor `a565db0`):

| objeto | prompt | umbral |
|---|---|---|
| cargo_vehicle | yellow forklift | 0,50 |
| boxes | large stack of pink plastic crates on the bottom shelf | 0,50 |
| cylindrical_container | cylindrical container | 0,70 |
| electrical_panel | electrical panel | 0,70 |
| extinguisher | extinguisher | 0,70 |
| door | wood door | 0,70 |
| medical_bag | medical bag | 0,70 |
| drinks_machine | vending machine fridge | 0,70 |
| computer | office computer monitor screen | 0,70 |
| chair | chair | 0,70 |

De los 10 prompts, 5 son descriptivos y distintos del nombre de la clase
(yellow forklift, large stack of pink plastic crates…, wood door, vending
machine fridge, office computer monitor screen), y hay 2 umbrales bajados a
0,50. El repo registra los valores, pero no el
proceso de ajuste.

VLMaps **no tuvo un ajuste equivalente**:

- A hereda los prompts de CLIPSeg.
- B son nombres cortos fijados a priori el 2026-11-26, sin probar
  alternativas.
- No hay umbral: la decisión es argmax contra "other".
- Todos los parámetros de mapeo y de consulta son globales.
- Los 8 overrides de captura corrigen la colocación del robot, no ajustan
  la percepción.

## 5. Variante `fov`

Está montada sobre `upstream_post`. Las reglas se fijaron y commitearon
antes de correr, en `../automation/upstream_post/FOV_PROTOCOL.md`, con una
tolerancia de profundidad de 0,30 m; no hubo cambios después. Resultados
en la tabla del punto 1:

- **sparse24:** +1 tc/E2E en A y B (chair 1 → 2). medical_bag pierde la
  detección en P1, porque 0 vóxeles positivos son visibles desde allí.
- **dense A:** chair 0 → 2 y door 4 → 3.
- **dense B:**
  - det 28 → 21: cargo_vehicle tiene 0 vóxeles visibles en las 4
    posiciones y drinks_machine solo es visible en P1;
  - tc 12 → 13: boxes 1 → 3 y chair 0 → 2; drinks_machine 4 → 1.
- **Conclusión:** limitar VLMaps a lo que CLIPSeg ve al empezar mejora
  algo la selección de instancia (quita islas de pared lejanas), pero no
  acerca a VLMaps a CLIPSeg: en I0, el mejor E2E es 12/40 frente a 30/40.

## Nota: objetos sin etiqueta semántica

chair, computer, door, drinks_machine y medical_bag no tienen etiqueta
semántica en su USD. `/instance_segmentation` no tiene píxeles para ellos,
y los campos `mask_*` del runner (IoU, etc.) quedan vacíos para ellos
**también en el CSV de CLIPSeg**. `target_correct` no depende de eso.

Para los diagnósticos 3 y 4a, sus prims GT se etiquetaron **en memoria**
(`tools/orchestrator/isaac_label_prims.py`, `add_labels`). El USD nunca se
guarda y las sesiones de evaluación no usan ese script.
