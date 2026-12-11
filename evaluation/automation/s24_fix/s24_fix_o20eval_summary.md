# Repetición S24 con run tag (mapa del tag)

- Inicio: 2026-12-10 20:47:48 KST
- Término: 2026-12-10 20:53:26 KST
- Corte configurado: 08:45
- Motivo de término: cola completa

## Fases

| Fase | exit | min | hechos | pendientes | fallidos | reintentados |
|---|---|---|---|---|---|---|
| o20_s24_eval_A | 0 | 5.5 | 1 | 0 | 0 | 1 |

## Fallos técnicos reintentados

- o20_s24_eval_A: extinguisher_O20 eval_vlmaps_A: 3 intentos, estado done; csv in ~/indoor/evaluation/vlmaps_results_upstream_post_o20_as_provided/A/extinguisher/O20/csv

## Fallidos

- ninguno

## Pendientes (quedan en state.csv para retomar)

- ninguno

## Procesos al terminar

- Detenidos por la cola: Isaac ninguno, contenedores ninguno
- Tras la limpieza: Isaac ninguno, contenedores indoor_* ninguno

## Nota

- Antes del arreglo, la localización sparse24 no recibía --data-root y con run tag usaba el mapa sin tag de ~/vlmaps_data_benchmark: extinguisher_O20 falló (no hay mapa sin tag) y lightfix localizó sobre el mapa con la luz original (NO_SEMANTIC_VOXELS en los 4 localize).
- Salidas anteriores de lightfix S24 archivadas en evaluation/automation/lightfix/upstream_post/sparse24_wrongmap_20261210/ y evaluation/vlmaps_results_upstream_post_lightfix_wrongmap_20261210/ y evaluation/vlmaps_targets_upstream_post_lightfix_wrongmap_20261210/.
- La evaluación sparse24 tampoco pasaba mapping_world_odom_file y usaba el de evaluation/automation/frames/ (sin tag): extinguisher_O20 falló (exit=5, no existe) y se repite con o20_s24_eval_A tras el arreglo; lightfix usó la transformada de la captura sin tag, que difiere de la de lightfix en ~1 mm y 0.0001° (no se repite).
