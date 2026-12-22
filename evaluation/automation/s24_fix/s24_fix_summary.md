# Repetición S24 con run tag (mapa del tag)

- Inicio: 2026-12-10 20:18:07 KST
- Término: 2026-12-10 20:46:30 KST
- Corte configurado: 08:45
- Motivo de término: cola completa

## Fases

| Fase | exit | min | hechos | pendientes | fallidos | reintentados |
|---|---|---|---|---|---|---|
| o20_s24_A | 0 | 12.1 | 1 | 0 | 1 | 2 |
| lightfix_s24_A | 0 | 10.8 | 4 | 0 | 0 | 0 |
| lightfix_s24_B | 0 | 5.4 | 2 | 0 | 0 | 0 |

## Fallos técnicos reintentados

- o20_s24_A: extinguisher_O20 localize_A: 3 intentos, estado done; query='extinguisher' NO_SEMANTIC_VOXELS
- o20_s24_A: extinguisher_O20 eval_vlmaps_A: 2 intentos, estado failed; eval_step.py exit=5

## Fallidos

- o20_s24_A: extinguisher_O20 eval_vlmaps_A: eval_step.py exit=5

## Pendientes (quedan en state.csv para retomar)

- ninguno

## Procesos al terminar

- Detenidos por la cola: Isaac ninguno, contenedores ninguno
- Tras la limpieza: Isaac ninguno, contenedores indoor_* ninguno

## Nota

- Antes del arreglo, la localización sparse24 no recibía --data-root y con run tag usaba el mapa sin tag de ~/vlmaps_data_benchmark: extinguisher_O20 falló (no hay mapa sin tag) y lightfix localizó sobre el mapa con la luz original (NO_SEMANTIC_VOXELS en los 4 localize).
- Salidas anteriores de lightfix S24 archivadas en evaluation/automation/lightfix/upstream_post/sparse24_wrongmap_20261210/ y evaluation/vlmaps_results_upstream_post_lightfix_wrongmap_20261210/ y evaluation/vlmaps_targets_upstream_post_lightfix_wrongmap_20261210/.
