# Piloto del protocolo `dense` (2026-11-27)

**Escenas:** boxes_I0 y electrical_panel_I0.

**Pasos:** capture, build, localize A y eval A en las dos escenas; localize B
y eval B en boxes_I0. En electrical_panel la consulta de B es la misma que la
de A, así que B reutiliza A.

**Configuración:** 696 poses (grilla de 2,0 m × 6 yaws). Todo lo demás es
igual que en sparse24: parámetros del fork, prompts, regla de meta, runner y
Nav2.

**Dónde están las salidas:**

- Estado y logs: `evaluation/automation/dense/{state.csv,logs/}`.
- Resultados:
  - CSV por escena: `evaluation/vlmaps_results_dense/{A,B}/...`.
  - Agregados: `evaluation/vlmaps_results_dense/benchmark_vlmaps_results_dense_{A,B}.csv`, con la columna `mapping_protocol = dense`.
  - Costos: `evaluation/vlmaps_results_dense/compute_metrics.csv`.
- Diagnósticos:
  - `../vlmaps_coverage/coverage_dense_pilot.csv`.
  - `../vlmaps_vocabulary/bbox_labels_dense_pilot.csv`.

## Ejecución

- **Capturas:** las dos se aceptaron al primer intento con la regla de
  siempre.
  - dev_xy 0,0006–0,0008 m, dev_yaw ≤ 0,005°.
  - Desplazamiento máximo de pose 0,001 m.
  - Payload sin resolver.
  - 696/696 frames.
- **eval A de electrical_panel:** el primer intento terminó a los 32 s con
  el CSV vacío (0 filas, solo cabecera). El reintento automático dio las 4
  filas.
  - El log del runner del intento 1 se sobrescribió con el reintento, así
    que la causa exacta no quedó registrada.
  - El log de Isaac de ese intento no muestra errores.
  - El CSV vacío se conserva (`..._20261127_070559.csv`). El agregador toma
    el más reciente.

## Resultados frente a sparse24

| Escena | Protocolo | Mapeo | Vóxeles positivos (instancias) | Detección | target_correct | SUCCEEDED | goal_region | E2E estricto |
|---|---|---|---|---|---|---|---|---|
| boxes_I0 | A | sparse24 | 0 | 0/4 | – | – | – | 0/4 |
| boxes_I0 | A | dense | 0 | 0/4 | – | – | – | 0/4 |
| boxes_I0 | B (`box`) | sparse24 | 849 (1) | 4/4 | 4/4 (error 0,33 m) | 4/4 | 3/4 | 3/4 |
| boxes_I0 | B (`box`) | dense | 2014 (3) | 4/4 | **1/4** (P3, 0,55 m) | 4/4 | 3/4 | **0/4** |
| electrical_panel_I0 | A = B | sparse24 | 0 | 0/4 | – | – | – | 0/4 |
| electrical_panel_I0 | A = B | dense | 0 | 0/4 | – | – | – | 0/4 |

**boxes_I0 B en dense:**

- P1, P2 y P4 eligen una instancia que no es la del GT. Está en World
  (−5,71; 13,73), a 3,7 m del bbox del GT, y es la más cercana al robot. El
  robot llega a esa meta, así que goal_region = 1, pero target_correct = 0.
- P3 elige la instancia correcta (0,55 m del centro), pero se queda a 0,63
  m de la meta. Ese mismo P3 tampoco llegaba a la meta en sparse24.
- Con un mapa 5 veces más grande (425k frente a 80k vóxeles), "box" aparece fuera del objeto, y la regla
  de elegir la instancia más cercana se va a esa instancia.

## Vóxeles dentro del bbox del GT

| | boxes_I0 sparse24 | boxes_I0 dense | electrical_panel_I0 sparse24 | electrical_panel_I0 dense |
|---|---|---|---|---|
| Vóxeles del mapa (total) | 80 023 | 425 433 | 79 161 | 407 073 |
| Frames que ven el bbox (con P1–P4 / cualquiera) | 7 / 10 | 58 / 128 | 4 / 6 | 38 / 106 |
| Píxeles del bbox | 156 k | 2,37 M | 73 k | 1,57 M |
| Distancia cámara–bbox, mínima / mediana | 3,77 / 5,62 m | 0,72 / 3,91 m | 6,62 / 8,50 m | 0,92 / 3,00 m |
| **Vóxeles dentro del bbox** | 697 | **1994** | 402 | **751** |
| Peso mediano del vóxel | 3,2·10⁻¹¹ | 3,0·10⁻² | 2,1·10⁻²⁵ | 3,1·10⁻³ |
| **Norma mediana de la feature** | 7,11 | **13,8** | 6,3·10⁻¹⁶ (≈ 0) | **14,3** |
| Etiqueta ganadora en el bbox (vocabulario, solo diagnóstico) | box 39 %, other 29 %, wall 28 % | other 58 %, wall 22 %, box 19 % | wall 100 % | wall 100 % |
| Positivos [consulta, other] en el bbox / en el mapa | 275 / 849 | 382 / 2014 | 0 / 0 | 0 / 0 |

**Lectura:**

- **El mapeo denso resuelve la cobertura.**
  - Los objetos se ven de cerca y desde muchos frames.
  - En electrical_panel, la feature del bbox deja de ser prácticamente cero
    (norma de 6·10⁻¹⁶ a 14,3).
- **No resuelve la etiqueta.**
  - En electrical_panel, LSeg clasifica el panel como "wall" en el 100 % de
    los vóxeles, aun con features bien pobladas.
  - En boxes, la fracción de "box" dentro del bbox baja y aparecen
    positivos fuera de él.
- **Conclusión:** en estas dos escenas, la limitación de VLMaps ya no está
  en el mapeo, sino en la segmentación abierta del modelo (LSeg) más la
  selección de instancia.

## Costos medidos (RTX 3090; media de las 2 escenas)

| Paso | dense medido | Estimación previa (dense) | sparse24, mismas escenas |
|---|---|---|---|
| Captura (paso completo) | **39,3 min** (2350–2361 s; 3,23 s por pose) | ~39 min | 2,6 min |
| Build | **9,6 min** (566–583 s) | ~10 min | 0,5–2,1 min |
| localize (consulta) | 4,1–4,4 s (paso: 8–11 s) | < 1 min | 3,9 s |
| eval_vlmaps A / B | 5,8 / 4,8 min | ~6 / ~5 min | 5,5 / 4,3 min |
| VRAM pico (GPU total) | captura 4,5 GB (Isaac 3,4); build 7,7 GB (proceso 6,3); localize 2,2 GB (proceso 0,9–1,2); eval 4,4 GB (Isaac 3,4) | captura ~4,5; build ~7,2 | captura 4,7–4,8; build proceso 6,3; localize proceso 0,8 |
| RAM pico | captura Isaac 6,2 GB; build 6,3–7,0 GB; localize 3,4–3,5 GB; eval Isaac 5,9 GB | build ~7–8 GB | build 5,5–5,7 GB; localize 2,6 GB |
| Disco: dataset | **3,19 GB** | 3,2 GB | 0,11 GB |
| Disco: mapa | **0,92–1,00 GB** | ~0,7–1,0 GB | 0,23–0,25 GB |

## Estimación total corregida

Faltan 57 escenas: son 59 sin las 2 del piloto, y extinguisher_O20 sigue
excluida.

| Paso | Cálculo | Tiempo |
|---|---|---|
| Captura | 57 × 39,3 min | 37,3 h |
| Build | 57 × 9,6 min | 9,1 h |
| localize A + B | 57 + 29 consultas × ~10 s | 0,2 h |
| eval A | 57 × 5,8 min | 5,5 h |
| eval B (solo donde B ≠ A) | 29 × 4,8 min | 2,3 h |
| **Total** | Más los reintentos esporádicos | **~54 h** (unos 2,3 días; reanudable) |

- **Disco:** 57 × 4,15 GB ≈ **237 GB** más; hoy hay 1,2 TB libres. Con el
  piloto, el protocolo dense ocupa unos 245 GB.
- **VRAM:** el build denso no cambia el pico del proceso (6,3 GB), porque
  depende de LSeg y no del número de frames.
- **Orden de ejecución:** se mantiene step-major. Nunca hay un build
  mientras Isaac está corriendo.
