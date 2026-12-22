# Protocolo de mapeo `dense`: diseño (aprobado el 2026-11-27; piloto en `PILOT.md`)

`sparse24` (las 24 poses actuales) no se toca. `dense` cambia **solo** las
poses de mapeo. Todo lo demás es igual que en sparse24:

- los parámetros del fork: `max_depth` 10, `depth_sample_rate` 100, peso α,
  `cs` 0,05;
- los prompts A/B, la regla de meta, el runner, Nav2 y el provider;
- la captura por teleport con settle de 3 s y la misma regla de aceptación
  de frames.

## Poses: grilla genérica de cobertura

**Cómo se generan.** Con `tools/analysis/dense_pose_design.py`. Dos
entradas:

- La ocupación de las colisiones del warehouse. Se genera con el generador
  estándar de Isaac (`isaacsim.asset.gen.omap`, consultas PhysX) mediante
  `tools/analysis/isaac_occupancy_map.py` sobre `chair_I0`, que tiene el
  layout B; el layout A está contenido en él. El robot se desactiva en la
  capa de sesión, en memoria; el USD no se modifica. Se usan cuatro cortes
  a z = 0,08 / 0,20 / 0,35 / 0,50 m, celda 5 cm.
- Las huellas de los oclusores de **todas** las escenas, extraídas con
  `tools/analysis/scene_occluders.py`. Son cubos visuales sin colisión,
  así que PhysX no los ve. Se usan los 41 con zmin < 1 m.

**Reglas.** Las mismas para las 59 escenas:

| Parámetro | Valor | Motivo |
|---|---|---|
| Retícula | cuadrada, **paso 2,0 m**, alineada al bbox del warehouse | Ningún punto del suelo libre queda a más de 1,41 m de una posición |
| Orientaciones | **6** yaws: 0°, 60°, …, 300° | El HFOV de la cámara es 60,0° (fx = 1108,5, 1280 px), así que 6 cubren 360° sin huecos |
| Holgura | ≥ 0,50 m a cualquier celda ocupada o huella de oclusor | Radio circunscrito del Jackal (0,33 m) + 0,17 m, para no teletransportar dentro de geometría |
| Conectividad | Solo posiciones conectadas por espacio libre con el spawn | Evita bolsillos aislados |
| Resultado | **116 posiciones × 6 = 696 frames** | Área libre alcanzable: 477 m² |

**Archivos.** Propuesta de poses:
`proposed_vlmaps_mapping_positions_dense.yaml` (D0001–D0696, mismo
formato que `vlmaps_mapping_positions.yaml`). Vista previa:
`grid_preview_2.0.png`.

**Qué no influyó en la grilla.** La selección usa solo la ocupación y los
oclusores. El GT de los objetos no entra.

### Información (no usada para elegir)

La fracción de objetos a ≤ 4 m de algún frame se midió como distancia 3D
de la cámara al bbox del GT, sin test de oclusión. Las instancias objetivo
son 16, es decir, las instancias esperadas de P1–P4 de los 10 objetos.

| Mapeo | Objetivos a ≤ 4 m | A ≤ 4 m y dentro del HFOV del frame |
|---|---|---|
| sparse24 | 14/16 | 6/16 |
| dense, paso 2,0 m | 16/16 (distancia mínima 0,7–2,3 m) | 16/16 |
| dense, paso 1,5 m | 16/16 | 16/16 |

Detalle por instancia: `design_report.txt`.

## Estimación de costos

Base: lo medido en sparse24 en esta máquina (RTX 3090).

- **Captura:** 3,26 s por pose (teleport + settle 3 s + captura), más
  unos 55 s de arranque de Isaac y readiness.
- **Build:** 1,3 frames/s, más unos 14 s fijos.
- **Disco:** 4,62 MB por frame (RGB PNG + depth `.npy` float32).
- **Mapa:** 80k vóxeles de 512 floats con 24 frames (248 MB). El tamaño
  denso se estimó por el área de superficie visible a ≤ 10 m: suelo ~477 m²,
  paredes ~350 m² visibles y objetos, lo que da 300–450k vóxeles.

### Por escena

| Paso | Paso 2,0 m (696 frames), propuesto | Paso 1,5 m (1362 frames) | sparse24 (24 frames), referencia |
|---|---|---|---|
| Captura | ~39 min | ~75 min | 2,6 min |
| Build | ~10 min | ~19 min | 0,6 min |
| localize A (+B) | < 1 min | < 1 min | 8 s |
| eval_vlmaps A (+B si difiere) | ~6 (+5) min | igual | igual |
| VRAM, pico | captura ~4,5 GB (Isaac 3,4); build ~7,2 GB (LSeg 6,3, no depende del nº de frames); localize ~1 GB; eval como en sparse24 | igual | igual |
| RAM del build | ~7–8 GB | ~8–9 GB | 5,6 GB |
| Disco: dataset | 3,2 GB | 6,3 GB | 0,11 GB |
| Disco: mapa | ~0,7–1,0 GB | ~0,8–1,1 GB | 0,25 GB |

### Total para 59 escenas

extinguisher_O20 sigue excluida. Las 8 escenas con `base_link` desplazado
se incluyen: las poses dense no interpenetran geometría y su evaluación no
se ve afectada (ver `../eval_start_pose/README.md`).

| | Paso 2,0 m | Paso 1,5 m |
|---|---|---|
| Captura | ~38 h | ~74 h |
| Build | ~10 h | ~19 h |
| localize | < 1 h | < 1 h |
| eval A (59) + B (30 escenas donde B ≠ A) | ~6 h + ~3 h | igual |
| **Total** | **~57 h** (unos 2,5 días, reanudable) | ~100 h |
| Disco | ~230–250 GB (hay 1,2 TB libres) | ~430–450 GB |

El piloto (boxes_I0 + electrical_panel_I0, con capture, build, localize
A/B y eval A/B) tarda unas 2 h.

CLIPSeg no mapea, así que `eval_clipseg` no se repite para dense.

## Separación total de sparse24 (por implementar, tras el OK)

| | sparse24 (sin cambios) | dense |
|---|---|---|
| Poses | `evaluation/config/vlmaps_mapping_positions.yaml` | `evaluation/config/vlmaps_mapping_positions_dense.yaml` (la propuesta, copiada al aprobarse) |
| Datasets y mapas | `~/vlmaps_data_benchmark/<escena>` | `~/vlmaps_data_benchmark_dense/<escena>` |
| state, logs, frames, métricas | `evaluation/automation/{state.csv,logs,frames,metrics.csv}` | `evaluation/automation/dense/{state.csv,logs,frames,metrics.csv}` |
| Targets | `evaluation/vlmaps_targets/{A,B}` | `evaluation/vlmaps_targets_dense/{A,B}` |
| Resultados | `evaluation/vlmaps_results/` | `evaluation/vlmaps_results_dense/`, con la columna `mapping_protocol = dense` |

Para el análisis conjunto se genera un CSV **nuevo** con
`mapping_protocol = sparse24 | dense`. Los CSV existentes de sparse24 no se
reescriben.

Cambios de código, todos con valores por defecto que dejan sparse24
idéntico:

- `orchestrate.py --mapping-protocol sparse24|dense`, con sparse24 por
  defecto.
- `capture_step.py --positions-file/--expected-samples`.
- `vlmaps_localize.py --data-root`.
- Un wrapper de build que reproduce `build_vlmaps_scene_map.sh` del fork
  con el dataset como argumento (ese script tiene
  `~/vlmaps_data_benchmark/<escena>` fijo). Mismos comandos y mismos
  overrides de Hydra.
- `aggregate_vlmaps_results.py --mapping-protocol`.

No se toca ningún componente prohibido.
