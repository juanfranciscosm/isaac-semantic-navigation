# Opción 1: escenas con oclusor corregido (occfix)

- Inicio: 2026-12-11 07:53:03 KST
- Término: 2026-12-11 15:33:47 KST
- Corte configurado: none
- Motivo de término: cola completa

## Fases

| Fase | exit | min | hechos | pendientes | fallidos | reintentados |
|---|---|---|---|---|---|---|
| s24_capture_build | 0 | 19.0 | 12 | 0 | 0 | 0 |
| dense_capture_build | 0 | 288.7 | 12 | 0 | 0 | 0 |
| start_frames | 0 | 0.0 | – | – | – | – |
| clipseg | 0 | 51.0 | 6 | 0 | 0 | 1 |
| s24_A | 0 | 33.8 | 12 | 0 | 0 | 0 |
| dense_A | 0 | 34.2 | 12 | 0 | 0 | 0 |
| fov_A | 0 | 34.0 | 12 | 0 | 0 | 0 |

## Fallos técnicos reintentados

- clipseg: extinguisher_O50 eval_clipseg: 2 intentos, estado done; csv in ~/indoor/evaluation/clipseg_occfix_results/extinguisher/O50/csv

## Fallidos

- ninguno

## Pendientes (quedan en state.csv para retomar)

- ninguno

## Procesos al terminar

- Detenidos por la cola: Isaac ninguno, contenedores ninguno
- Tras la limpieza: Isaac ninguno, contenedores indoor_* ninguno

## Nota

- Copias runtime occfix (tools/orchestrator/occfix.py, regla única; evaluation/automation/runtime_usd/occfix/), idénticas byte a byte a src/.../warehouse_<escena>_occfix.usd (README_occfix.md). Aprobado por el autor 2026-12-11; electrical_panel con la altura de la caja del panel, sin el conducto (O20, O50 y O80).
- Protocolo B = A (same_as_a) en los tres objetos.
- La sonda del primer frame se hizo antes de lanzar la cola (verificación de rango) con las mismas copias; la fase start_frames la omite escena a escena.
