# Fallas de captura en M006: diagnóstico del payload `./rover/graphs_diff_drive.usd`

**Fecha:** 2026-11-26. **Escena de prueba:** drinks_machine_I0. Se usan el mismo `capture_step.py`, las mismas poses (`vlmaps_mapping_positions.yaml`) y la misma tolerancia de 0,15 m que en la captura del benchmark.
Script: `tools/orchestrator/diag_capture_usd.py`. Datasets de diagnóstico: `~/vlmaps_data_diagnostics/{unresolved,resolved}/`.

| Caso | USD | Payload | Error de M001–M005 | Error de M006 | Resultado |
|---|---|---|---|---|---|
| `unresolved` | copia del snapshot fuera de `scene/` | no resuelve (`Could not open asset`) | 0,000 m | **0,146 m** | 24/24 frames, dataset válido |
| `resolved` | snapshot en `scene/` (symlink `rover`) | resuelve | 0,002 m | **0,364 m** | aborta en M006 |

## Qué contiene el payload

Solo un OmniGraph: `on_playback_tick`, un suscriptor ROS 2 de Twist, `DifferentialController` y dos `IsaacArticulationController` sobre las ruedas. No define física, colisiones ni la articulación.

El USD de escena hace un override de `execIn` de los controladores de articulación, que pasan de `ros2_subscribe_twist` a `on_playback_tick`. Con el payload resuelto, las ruedas reciben una consigna de velocidad en cada paso de simulación. Sin él, las juntas quedan sin controlador.

## Causa

En las cinco familias (chair, computer, door, drinks_machine, medical_bag), el USD contiene `SM_DrinksMachine_01` en (7,57; 8,57). Al teletransportarse a M006 (6,84; 8,07), el robot interpenetra la máquina y la física lo expulsa.

- **Sin el grafo**, como en las capturas del autor: la expulsión es pequeña (0,146 m, con un giro de unos 35°) y pasa la tolerancia por 4 mm.
- **Con el grafo**: la expulsión es de unos 0,36 m y la captura aborta.
- **Coherencia con el inventario del autor:** computer_O80 quedó con 5 de 24 frames, es decir, falló justo en M006.

## Frame M006 sin payload

World←odom de los otros 23 frames es constante con precisión submilimétrica. El chequeo marca inconsistente solo a M006 (4,47 m / 35°) porque usa la pose nominal, y el robot no está en ella.

Componiendo el World←odom constante con el TF odom→base_link de ese frame se obtiene la pose (6,800; 7,929; yaw −93,1°), y el runner midió (6,801; 7,929). El frame es geométricamente correcto; solo cambia el punto de vista (−93° en lugar de −128°).
