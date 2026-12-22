# Subconjunto `dense_I0`: sparse24 frente a dense, por objeto (2026-11-28)

**Qué es.** Las 10 escenas I0, una por objeto, fijadas a priori el
2026-11-27 (`docs/AUTOMATION.md`, sección 4b). Es un **subconjunto**: no
sustituye al benchmark completo.

- boxes_I0 y electrical_panel_I0 vienen del piloto (`PILOT.md`).
- Las otras 8 se corrieron el 2026-11-28.
- Todo lo que no es el mapeo es igual en los dos protocolos: parámetros del
  fork, prompts, regla de meta, runner y Nav2.
- localize B y eval B solo donde B ≠ A (boxes, cargo_vehicle, computer,
  door y drinks_machine). En los demás objetos B reutiliza A.

**Ejecución.** Las 8 capturas se aceptaron al primer intento con la regla
de siempre. Ningún paso de dense_I0 falló.

**Fuentes.**

- Tablas generadas: `evaluation/vlmaps_results_dense/analysis/dense_I0_tables.md`
  y `dense_I0_per_object.csv`, con `tools/analysis/dense_I0_report.py`.
- Cobertura: `../vlmaps_coverage/coverage_I0_{sparse24,dense}.csv`.
- Etiquetas: `../vlmaps_vocabulary/bbox_labels_I0_{sparse24,dense}[_A].csv`.
- Distancias: `evaluation/vlmaps_results_dense/analysis/final_distance_to_bbox_I0.csv`.
- Costos: `evaluation/vlmaps_results{,_dense}/compute_metrics.csv`.

## Tabla por objeto

Cada celda es **sparse24 → dense**. Hay 4 episodios por fila (P1–P4).

- **Vóxeles, norma y etiqueta** se miden dentro del bbox del GT y no
  dependen de la consulta. Por eso solo aparecen en la fila A.
- **Objetos con dos instancias en el GT:** se suman los vóxeles. La norma
  y la etiqueta se dan por instancia, separadas por "/".
- **Norma:** "≈0" significa menos de 10⁻³; la feature está prácticamente
  vacía.
- **Etiqueta ganadora:** argmax con el vocabulario completo más "other".
  Es solo diagnóstico.
- **Positivos:** vóxeles positivos de [consulta, other] en todo el mapa; entre
  paréntesis, los que caen dentro del bbox.
- **Distancia:** mediana de la distancia final 2D al bbox de la instancia
  esperada, en los episodios que navegaron.

| Objeto | Prot. (consulta) | Vóxeles en bbox | Norma mediana | Etiqueta ganadora en el bbox | Positivos (en bbox) | target_correct | E2E | Dist. final al bbox (m) |
|---|---|---|---|---|---|---|---|---|
| boxes | A (prompt CLIPSeg) | 697 → 1994 | 7,1 → 13,8 | box 39 % → other 58 % | 0 → 0 | 0 → 0 | 0 → 0 | – |
| | B (`box`) | | | | 849 (275) → 2014 (382) | **4 → 1** | **3 → 0** | 1,37 → 4,28 |
| cargo_vehicle | A (`yellow forklift`) | 2851 → 20710 | ≈0 / ≈0 → 14,0 / 13,4 | wall 75 % / other 60 % → other 75 % / other 86 % | 0 → 0 | 0 → 0 | 0 → 0 | – |
| | B (`forklift`) | | | | 0 → 107 (0) | 0 → 0 | 0 → 0 | – → 16,76 |
| chair | A = B (`chair`) | 360 → 900 | ≈0 / ≈0 → 14,2 / 14,2 | wall 40 % / other 44 % → **chair 70 % / chair 82 %** | 864 (109) → 3730 (697) | 0 → 0 | 0 → 0 | 1,97 → 1,86 |
| computer | A (`office computer monitor screen`) | 417 → 642 | ≈0 / 7,1 → 13,9 / 13,8 | chair 38 % / wall 74 % → wall 64 % / tv_monitor 39 % | 0 → 0 | 0 → 0 | 0 → 0 | – |
| | B (`computer monitor`) | | | | 0 → 140 (12) | **0 → 2** | **0 → 2** | – → 0,67 |
| cylindrical_container | A = B | 452 → 976 | ≈0 / ≈0 → 13,6 / 13,8 | shelving 66 % / 56 % → wall 40 % / 49 % | 0 → 0 | 0 → 0 | 0 → 0 | – |
| door | A (`wood door`) | 1431 → 2128 | 7,1 / ≈0 → 14,1 / 14,1 | wall 49 % / 93 % → wall 50 % / 51 % | 2974 (752) → 3443 (557) | 2 → 2 | 2 → 2 | 2,83 → 2,03 |
| | B (`door`) | | | | 2487 (479) → 7117 (779) | 0 → 0 | 0 → 0 | 3,40 → 2,55 |
| drinks_machine | A (`vending machine fridge`) | 1906 → 4069 | ≈0 → 14,1 | wall 55 % → wall 50 % | 21 (0) → 276 (233) | **0 → 3** | **0 → 3** | 2,57 → 0,91 |
| | B (`vending machine`) | | | | 19 (0) → 60 (29) | **0 → 3** | **0 → 3** | 2,41 → 0,83 |
| electrical_panel | A = B | 402 → 751 | ≈0 → 14,3 | wall 100 % → wall 100 % | 0 → 0 | 0 → 0 | 0 → 0 | – |
| extinguisher | A = B | 78 → 116 | 7,5 → 14,3 | wall 62 % → other 73 % | 0 → 0 | 0 → 0 | 0 → 0 | – |
| medical_bag | A = B | 465 → 1418 | 6,7 / ≈0 → 13,5 / 13,6 | door 80 % / wall 71 % → floor 37 % / **medical bag 42 %** | 283 (36) → 667 (362) | **0 → 4** | **0 → 4** | 4,90 → 1,50 |

### Totales en las 10 escenas I0 (40 episodios)

B incluye las filas que reutilizan A. La prueba es McNemar exacta, pareada
por episodio.

| | Detección | target_correct | E2E, % [Wilson 95 %] | McNemar (sparse24 frente a dense) |
|---|---|---|---|---|
| VLMaps A, sparse24 | 16 | 2 | 2/40 = 5,0 % [1,4; 16,5] | |
| VLMaps A, dense | 16 | 9 | 9/40 = **22,5 %** [12,3; 37,5] | 2 frente a 9 discordantes, p = 0,065 |
| VLMaps B, sparse24 | 20 | 4 | 3/40 = 7,5 % [2,6; 19,9] | |
| VLMaps B, dense | 28 | 10 | 9/40 = **22,5 %** [12,3; 37,5] | 3 frente a 9 discordantes, p = 0,15 |
| CLIPSeg rerun (referencia) | 38 | 35 | 30/40 = **75,0 %** [59,8; 85,8] | Frente a VLMaps A dense: 23 frente a 2, p ≈ 2·10⁻⁵ |

## Lectura

1. **El mapeo denso resuelve la cobertura en los 10 objetos.**
   - Los frames que ven el bbox pasan de 3–10 a 98–156.
   - La norma de la feature pasa de ≈0 en al menos una instancia de 8 de
     los 10 objetos a 13,4–14,3 en todos.
   - En dense no queda ningún objeto con el bbox sin observar.
2. **Las ganancias se concentran en tres objetos:**
   - drinks_machine: A y B pasan de 0/4 a 3/4.
   - medical_bag: de 0/4 a 4/4.
   - computer B: de 0/4 a 2/4.
   - En los tres, el mapa denso pone positivos *dentro* del bbox, cosa que
     sparse24 no hacía (0 → 233; 36 → 362; 0 → 12).
3. **Una pérdida: boxes B (E2E de 3/4 a 0/4).**
   - La causa es otra pila real de cajas KLT sobre un carro, del mismo prim
     `KLT_Bins`, que en dense queda más cerca del robot.
   - Detalle en `../vlmaps_instances/boxes_I0_dense_B/`.
4. **En 6 de 10 objetos el prompt A sigue con 0 positivos, aun con
   features pobladas:** boxes, cargo_vehicle, computer,
   cylindrical_container, electrical_panel y extinguisher.
   - Dentro del bbox ganan "wall", "other" o "shelving".
   - El cuello de botella en estos objetos es la segmentación abierta de
     LSeg, no el mapeo.
5. **Hay positivos pero el objetivo es incorrecto en chair (A) y door (B),
   en los dos mapeos.**
   - **chair:** dense etiqueta las dos sillas como "chair" (70 % y 82 %).
     Aun así, la instancia elegida tiene su punto objetivo en (8,27; 9,39)
     de World. Ese punto cae entre las dos sillas, a 1,9 m y 2,2 m de sus
     bbox, fuera de los dos.
   - **door B:** el punto cae en (8,06; 7,34), entre las dos puertas.
   - En ambos casos la fusión de componentes a 2,0 m del fork junta en una
     sola instancia el objeto con otros vóxeles positivos, y el punto
     objetivo cae entre medias.
   - Inspección del 2026-11-30 (`../vlmaps_instances/chair_I0_dense_B/` y
     `door_I0_dense_B/`): [consulta, other] marca también la pared de
     ladrillo este, que es el 45 % de la instancia de chair y el 54 % de la
     de door. Esa pared es casi continua y une las dos sillas, o las dos
     puertas, en una sola instancia de 10–15 m. Su mediana cae en la pared,
     entre los dos objetos. En sparse24 pasa lo mismo.
   - **cargo_vehicle B dense:** sus 107 positivos están en (−10,3; 10,8),
     en la zona del rack del lado oeste, a 14–19 m de los dos montacargas.
     Es un falso positivo.
6. **La brecha con CLIPSeg se mantiene.** Incluso con dense, VLMaps llega
   al 22,5 % de E2E en I0, frente al 75 % del rerun de CLIPSeg con el mismo
   stack, y la diferencia es significativa (p ≈ 2·10⁻⁵).
   - La mejora de dense sobre sparse24 (de 5,0 % a 22,5 % en A) no es
     significativa con 40 episodios (p = 0,065).
   - Esa mejora viene de 2 o 3 objetos.

## Costo (RTX 3090, 31 GB de RAM)

Por escena; los tiempos son medias de las 10 escenas I0:

| Paso | sparse24 | dense | Factor |
|---|---|---|---|
| Captura (paso completo, con Isaac) | 2,7 min | 39,3 min | ×14,7 |
| Build | 0,7 min (máx. 2,1) | 9,4 min | ×13 |
| localize (consulta: carga, CLIP, index_map, clustering) | 4,1 s | 4,3 s | ≈ |
| eval_vlmaps A (4 episodios) | 5,5 min | 5,2 min | ≈ |
| Disco: dataset + mapa | 0,11 + 0,25 GB | 3,20 + 1,02 GB | ×12 |
| RAM pico del build | 5,6 GB | 7,1 GB (máx. 7,7) | ×1,3 |
| VRAM pico del build (proceso; GPU total) | 6,3 GB; 7,3 GB | 6,3 GB; 7,4 GB | = |
| RAM / VRAM pico de la consulta | 2,7 / 0,8 GB | 3,6 / 1,1 GB | ×1,3 |
| VRAM pico de Isaac en la captura | 3,5 GB | 3,5 GB | = |

**Total de dense_I0 (10 escenas):**

- Tiempo: unas 9,6 h. Captura 6,6 h, build 1,6 h, localize 2 min, eval A
  52 min y eval B 34 min.
- Disco: 42 GB.
- En sparse24, las mismas escenas costaron 1,9 h y 3,6 GB.

**El resto, si se decide correrlo:**

- Son 49 escenas: I25, I50, O20, O50 y O80. extinguisher_O20 sigue
  excluida.
- Tiempo: captura 49 × 39,3 min = 32,1 h; build 49 × 9,4 min = 7,7 h; eval
  A 49 × 5,2 min = 4,3 h; eval B 25 × 6,8 min = 2,8 h; localize 0,2 h.
  **Unas 47 h**, sin contar los reintentos esporádicos. Es reanudable.
- Disco: **unos 207 GB** más. Hoy hay 1,2 TB libres.
