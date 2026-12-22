# ¿Afecta el `base_link` desplazado de 8 USD a la evaluación? (2026-11-27)

**Escenas afectadas.** chair_I50, computer_I25, computer_I50, computer_O80,
door_I50, drinks_machine_I25, drinks_machine_I50 y medical_bag_I50. Son las
mismas 8 que fallaron la captura en M006.

**Qué se corrió.** Con `tools/analysis/eval_start_pose_diag.py` se hizo la
evaluación CLIPSeg normal (`eval_step.py`, mismo launch, runner sin
modificar) solo para P1 de **computer_I50**, y como control para P1 de
**computer_I0**. En paralelo, un logger pasivo
(`eval_start_pose_logger.py`) consultó la pose World real de
`/World/jackal_basic/base_link` a 10 Hz con `/get_entity_state`.

**Dónde están las salidas.** En este directorio: `<escena>/*_actual_pose.csv`
(muestras), `*_summary.yaml`, el CSV del runner y su `_world_odom.csv`.

## Resultado

| | computer_I50 | computer_I0 (control) |
|---|---|---|
| Pose al arrancar Isaac, antes del teleport | (1,288; 6,190), yaw 4,93° = **P1 de computer** | (2,925; 14,131), yaw −31,80° = spawn |
| Tras el teleport del runner a P1 | 0,000 m, 0,00° de la nominal | 0,000 m, 0,00° |
| Al congelar World←odom | 0,003 m, 0,00° | 0,003 m, 0,00° |
| Inclinación | 0,0° | 0,0° |
| World←odom congelado | (1,292; 6,190; 4,93°) | (2,929; 14,130; −31,80°) |
| `base_odom` en P1 | (−0,003; 0,000; 0,00°) | (2,792; −7,613; 36,73°) |
| Episodio | detección 1, target_correct 1, SUCCEEDED, goal 1, error 3D 0,134 m, 19,8 s | detección 1, target_correct 1, SUCCEEDED, goal 1, error 3D 0,157 m, 21,5 s |

## Lectura

- **El USD se guardó con el robot en P1.** La diferencia de transform de
  `base_link` frente a la I0 de su familia es translate (2,794; −7,611;
  0,053) y yaw +36,7° en el frame local de `jackal_basic`. En la I0 es la
  identidad. Compuesta con `jackal_basic` (2,926; 14,13; yaw −31,8°), da
  exactamente P1 de computer.

  Además coincide con la pose odom del robot en P1 en la I0, que es
  (2,792; −7,613; 36,73°). Es decir, el autor guardó esos USD tras
  teletransportar el robot a P1. Ese es el único cambio de esas escenas
  frente a las demás de su familia, aparte de la luz o los oclusores, y
  también se ponen a 0 las velocidades guardadas.
- **En la evaluación no arranca desplazado.** El teleport del runner deja
  el robot en la pose nominal (0 mm) y, al congelar World←odom, el error es
  de 3 mm, igual que en el control. Lo único que cambia es el origen de
  odom: en la I50 es P1 y en la I0 es el spawn. El runner calcula World←odom
  en cada episodio a partir de la pose nominal y el TF, así que lo absorbe.
  Los dos episodios dan el mismo resultado.
- **No hace falta override para la evaluación.**

## Propuesta para la captura (no aplicada)

Solo es relevante si se quiere recuperar la captura sparse24 de esas 8
escenas, que la regla rechazó. Hoy no hay ningún cambio pendiente.

- **Qué haría.** Una copia runtime del USD en
  `evaluation/automation/runtime/capture_usd/<escena>/` con un sublayer o
  override de session que deje `/World/jackal_basic/base_link` como en la
  I0 de la familia: `xformOp:translate = (0, 0, 0)`,
  `xformOp:orient = (1, 0, 0, 0)` y las velocidades guardadas de la I0.
  Los originales no se tocan.
- **Por qué.** Con eso, el estado inicial sería el de las 22 escenas
  aceptadas, donde M006 queda a 0,146 m.
- **Qué cambiaría en el proceso.** Sería un cambio de parámetros respecto a
  la corrida que se rechazó, así que requiere una decisión explícita.
