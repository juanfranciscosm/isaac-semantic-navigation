# extinguisher_O20 tal como lo entregó el autor (o20_as_provided)

- Inicio: 2026-12-10 18:56:44 KST
- Término: 2026-12-10 20:07:39 KST
- Corte configurado: 08:45
- Motivo de término: cola completa

## Fases

| Fase | exit | min | hechos | pendientes | fallidos | reintentados |
|---|---|---|---|---|---|---|
| s24_capture_build | 0 | 3.3 | 2 | 0 | 0 | 0 |
| dense_capture_build | 0 | 48.4 | 2 | 0 | 0 | 0 |
| start_frames | 0 | 1.3 | – | – | – | – |
| clipseg | 0 | 6.4 | 1 | 0 | 0 | 0 |
| s24_A | 0 | 0.1 | 0 | 1 | 1 | 1 |
| dense_A | 0 | 5.8 | 2 | 0 | 0 | 0 |
| fov_A | 0 | 5.6 | 2 | 0 | 0 | 0 |

## Fallos técnicos reintentados

- s24_A: extinguisher_O20 localize_A: 2 intentos, estado failed; vlmaps_localize.py exit=1

## Fallidos

- s24_A: extinguisher_O20 localize_A: vlmaps_localize.py exit=1

## Pendientes (quedan en state.csv para retomar)

- s24_A: extinguisher_O20 eval_vlmaps_A (pendiente)

## Procesos al terminar

- Detenidos por la cola: Isaac ninguno, contenedores ninguno
- Tras la limpieza: Isaac ninguno, contenedores indoor_* ninguno

## Nota

- USD original del autor (origin/main 9ee5198, md5 61547ee35bb23dbcc516231fc0de33d1). Su oclusor efectivo (xformOp:transform; translate/scale con valores de O80 fuera de xformOpOrder) es la misma caja que el del extinguisher_O50 usado en las corridas (alto 0.185 m), ver evaluation/automation/diagnostics/occlusion_panel/.
- Protocolo B: extinguisher es same_as_a, B reutiliza A.
