# Automatización del benchmark VLMaps vs CLIPSeg

Este documento explica cómo ejecutar sin intervención manual el baseline
VLMaps sobre los mismos episodios con que se evaluó CLIPSeg
(`evaluation/benchmark_clipseg_results/benchmark_clipseg_results.csv`), y
cómo volver a correr CLIPSeg en la misma máquina.

El pipeline usa el mismo Nav2, el mismo `evaluation_runner` y los mismos
criterios de éxito. No se modifican `clipseg_ros`, `semantic_localizer`,
`semantic_navigator`, `evaluation_runner`, `nav2_params.yaml` ni los USD de
escena.

## 0. Estado actual y cómo continuar (actualizado el 2026-11-30)

Esta sección es el punto de entrada para una sesión nueva. El resto del
documento explica cada pieza en detalle.

### Ramas y commits

Rama `vlmaps-automation`, un commit por fase. En la rama pública `vlmaps-benchmark` todo va en un solo commit; los hashes de esta tabla son los del historial detallado de la rama de trabajo, que se conserva aparte:

| Commit | Contenido |
|---|---|
| `253efe7` | Fase 2: contenedor ROS 2 Jazzy (Nav2, CLIPSeg) |
| `09edca5` | Fase 3: entorno conda `vlmaps` (fork fijado) |
| `c312c48` | Fase 1: launcher de Isaac Sim 5.1 con bridge Jazzy interno |
| `55c750a` | Fase 4: orquestador |
| `1e84521` | Fase 5: `vlmaps_goal_provider`, launches, piloto boxes_I0 |
| `0fffcdd` | Fase 6.1: protocolos A/B, meta al punto más cercano, captura y build de 29 escenas |
| `33f934d` | Fase 6.2: eval A/B y rerun de CLIPSeg en 29 escenas, latencia, análisis |
| `45cf1a1` | Fase 6.3: regla de aceptación de captura, 30 escenas más, diagnósticos de justicia del baseline |
| `a3d7e1f` | Fase 6.4: override del robot en la captura, recaptura de 8 escenas, protocolo `dense` y piloto |
| `f63acd8` | Logs por intento, atribución de instancias de boxes_I0 dense B, definición de `dense_I0` |
| "phase 6 part 5" | Fase 6.5: sparse24 completo (59 escenas), `dense_I0` (10 escenas I0) y su reporte |
| `b1531f0`, `797bb6e` | `docs/REPLICATION.md` (incluye host Ubuntu 24.04), `prepare_fresh_run.sh`, parche del fork, `paper_tables.py` |
| "phase 6 part 6" | Fase 6.6: dense completo (59 escenas), instancias de chair y door, tablas finales del paper |


### Hecho

**Protocolo de mapeo `sparse24`**, es decir, las 24 poses fijas del autor
(`vlmaps_mapping_positions.yaml`):

- **Capture y build: 59 de 59 escenas** (extinguisher_O20 excluida).
  - Las 29 primeras: boxes, cargo_vehicle, cylindrical_container y
    electrical_panel × 6 condiciones, y extinguisher I0, I25, I50, O50 y
    O80.
  - Las 30 de chair, computer, door, drinks_machine y medical_bag.
  - 8 de ellas (chair_I50, computer_I25, computer_I50, computer_O80,
    door_I50, drinks_machine_I25, drinks_machine_I50, medical_bag_I50) se
    rechazaron primero porque su USD guarda `base_link` en P1. El
    2026-11-27 se recapturaron con el override del robot solo para la
    captura (sección 4, `capture`) y la misma regla. Pasaron todas al
    primer intento, con M006 a 0,146 m como las otras 22.
- **localize_A, eval_vlmaps_A y eval_clipseg (rerun de CLIPSeg): 59 de
  59 escenas** (236 episodios por método). Las 30 de chair, computer,
  door, drinks_machine y medical_bag se corrieron el 2026-11-27/28.
- **localize_B y eval_vlmaps_B:** las 30 escenas donde B difiere de A
  (boxes, cargo_vehicle, computer, door, drinks_machine). En las otras, B
  reutiliza A.
- **Análisis:** `evaluation/vlmaps_results/analysis/` (tasas con Wilson,
  McNemar, E2E, distancia final al bbox) y
  `evaluation/vlmaps_results/compute_metrics*.csv`.
- **Protocolo de mapeo `dense`, subconjunto `dense_I0` (las 10 escenas
  I0): completo** (capture, build, localize A/B, eval A/B). Reporte por
  objeto, sparse24 frente a dense, con costo:
  `evaluation/automation/diagnostics/dense_design/DENSE_I0.md`. En I0, el
  E2E de VLMaps A pasa de 2/40 a 9/40 (p = 0,065) y el de B de 3/40 a 9/40;
  CLIPSeg rerun hace 30/40. Las 49 escenas dense restantes costarían unas
  47 h y 207 GB.
- **Diagnósticos de justicia del baseline:**
  `evaluation/automation/diagnostics/vlmaps_baseline_fairness.md`. Cubre la
  cobertura del objetivo, la indexación con vocabulario, las diferencias
  entre el fork y VLMaps publicado, la luminancia I0/I25/I50 y la
  exposición, que está fija (autoexposición desactivada).

### Pendiente, en este orden

1. ~~¿El `base_link` desplazado de las 8 escenas afecta a la evaluación?~~
   **Resuelto el 2026-11-27: no.** Esos USD se guardaron con el robot ya
   en P1. Tras el teleport del runner, el robot queda en la pose nominal
   (0 mm; 3 mm al congelar World←odom, igual que en la I0). Detalle en
   `evaluation/automation/diagnostics/eval_start_pose/README.md`. Allí
   también está la propuesta, no aplicada, de override para la captura.
2. **Protocolo de mapeo `dense`**, además de `sparse24`, que no se toca.
   Lo único que cambia son las poses de mapeo: una grilla genérica de
   posiciones libres con N orientaciones, iguales para las 59 escenas. Se
   necesita el OK del usuario sobre el diseño y la estimación antes del
   piloto (boxes_I0 y electrical_panel_I0), y otro OK antes de la corrida
   completa. El diseño propuesto (paso 2,0 m × 6 yaws, 696 frames,
   ~57 h para 59 escenas) está en
   `evaluation/automation/diagnostics/dense_design/DESIGN.md`. Diseño
   aprobado el 2026-11-27. **Piloto hecho** (boxes_I0 y
   electrical_panel_I0; reporte en `dense_design/PILOT.md`): A sigue con 0
   vóxeles en las dos; en boxes B, target_correct baja de 4/4 a 1/4; la
   feature dentro del bbox deja de ser ~0, pero LSeg sigue etiquetando el
   panel como "wall". Costo medido: ~49 min por escena de capture + build,
   ~4,15 GB, unas 54 h para las 57 restantes. En boxes B, las instancias
   equivocadas son otra pila real de cajas KLT sobre un carro, del mismo
   prim `KLT_Bins` (`diagnostics/vlmaps_instances/boxes_I0_dense_B/`).
   **Decisión del 2026-11-27:** no correr dense completo; correr primero
   el subconjunto `dense_I0`, definido a priori (sección 4b). **Hecho el
   2026-11-28** (`dense_design/DENSE_I0.md`). El 2026-11-28 el usuario aprobó
   correr dense en las **49 escenas restantes**, sin cambiar ningún
   parámetro (tampoco la fusión de componentes). **Hecho el 2026-11-30**
   (del 28 a las 10:26 al 30 a las 09:40, 47,2 h; log
   `evaluation/automation/logs/dense_49.log`).
   - Las 49 capturas se aceptaron al primer intento, con 39,2 min de media.
   - Dos evals fallaron una vez por causas transitorias ya conocidas (Nav2
     sin activar en boxes_I50 B; timeout de servicio del runner en
     electrical_panel_O50 A) y pasaron en el segundo intento de la misma
     corrida.
   - Instancias de chair y door inspeccionadas
     (`diagnostics/vlmaps_instances/{chair,door}_I0_{dense,sparse24}_B/`):
     la pared este de ladrillo también es positiva y une los dos objetos en
     una sola instancia.
   - Tablas finales en `evaluation/paper_tables/`
     (`tools/analysis/paper_tables.py`).

   Todo va con separación total: carpetas propias,
   `state` propio y la columna `mapping_protocol` en los CSV.
3. ~~localize A/B, eval A/B y rerun de CLIPSeg de las 30 escenas nuevas de
   sparse24~~ **Hecho el 2026-11-28.** Log:
   `evaluation/automation/logs/sparse24_30_and_dense_I0.log`. Un solo paso
   falló (eval_clipseg de medical_bag_O50, sección 6) y pasó con
   `--retry-failed`.
4. ~~`docs/REPLICATION.md`~~ **Escrita el 2026-11-28**: guía para replicar
   todo desde cero en otra máquina. En un clon nuevo, primero
   `tools/replication/prepare_fresh_run.sh` aparta los resultados de
   referencia que trae el repo. El parche de rutas locales del fork está en
   `tools/vlmaps_env/jackal-local-paths.patch`.

5. **Revisión de equidad (2026-12-02), sin tocar ningún resultado
   existente.** Todo lo nuevo va en carpetas aparte. Reporte completo en
   `evaluation/paper_tables_postprocess_I0/FAIRNESS_REVIEW.md`.
   - **Variantes de post-proceso de la consulta**, en las 10 escenas I0,
     con sparse24 y dense y protocolos A y B:
     - `upstream_post`: las funciones del fork `get_pos`,
       `filter_small_objects`, `select_nearest_obj` y el punto más cercano
       del contorno, sin el merge a 2,0 m.
     - `fov`: `upstream_post` restringido a los vóxeles visibles en el
       primer frame del episodio. Las reglas se fijaron antes de correr,
       en `automation/upstream_post/FOV_PROTOCOL.md`.
     - `--postprocess {merge2m,upstream_post,fov}` en el orquestador;
       `state` en `automation/<pp>/<mapeo>/`.
     - Tablas por objeto en `paper_tables_postprocess_I0/`
       (`tools/analysis/compare_postprocess_I0.py`).
     - **Decisión del usuario (2026-12-02):**
       - `upstream_post` pasa a ser el VLMaps principal. Se corre en las
         59 escenas, con sparse24 y dense, A y B.
       - `merge2m` se conserva como resultado histórico.
       - `fov` solo con dense en las 59 escenas: antes, la sonda con
         `--depth-pass`; las reglas de FOV_PROTOCOL.md no cambian.
       - Todo en serie, con un commit por etapa.
       - Tablas del paper en `evaluation/paper_tables_upstream_post/`
         (`paper_tables.py --variant upstream_post` y
         `paper_tables_extra.py`).
       - Los CSV de `automated_runs/` se dejan solo en su carpeta
         (`tidy_automated_runs.py`).
       - Comandos en `docs/REPLICATION.md` §7.4b y §10.
   - **Regla común de `target_correct`:** `tools/analysis/common_target_rule.py`,
     con salida en `paper_tables_common_rule/` (236 episodios) y en
     `paper_tables_postprocess_I0/common_rule/` (I0 con las variantes).
   - **Test 2D de LSeg frente a CLIPSeg con GT exacto:**
     - `tools/orchestrator/dense_pose_render.py` re-renderiza en Isaac
       vistas del mapeo dense;
     - después se corren `tools/analysis/lseg_2d_probe.py lseg|compose` y
       `container/clipseg_2d_probe.py`;
     - salida en `automation/diagnostics/lseg_2d_exact/`.
   - **Visibilidad del objeto en el primer frame:**
     `tools/orchestrator/start_frame_visibility.py` (con
     `--label-unlabelled`) y `tools/analysis/start_frame_visibility_table.py`.
   - **Hallazgo:** chair, computer, door, drinks_machine y medical_bag no
     tienen etiqueta semántica en su USD.
     - `/instance_segmentation` no los ve, y los campos `mask_*` del
       runner quedan vacíos para ellos también en CLIPSeg.
     - Para los diagnósticos se etiquetan en memoria
       (`tools/orchestrator/isaac_label_prims.py`); el USD nunca se guarda.
       Las sesiones de eval no lo usan.

### Decisiones tomadas y por qué

| Decisión | Por qué |
|---|---|
| extinguisher_O20 excluida (`MISSING_SCENE`) | No hay USD. Queda así hasta que el autor lo envíe |
| Protocolo A = prompt exacto de CLIPSeg; B = nombre corto fijo (tabla en la sección 4), sin probar ni ajustar nombres por objeto | A da igualdad de entrada lingüística y B es el uso nativo de VLMaps. Ajustar nombres sería sobreajustar |
| Meta VLMaps = punto más cercano de la instancia, con standoff 0,8 m y la regla standoff + 0,05 | Es fiel a `get_nearest_pos` del VLMaps publicado y usa el mismo criterio de llegada que `semantic_localizer` |
| World←odom guardado por episodio; distancia final al bbox del GT para los dos métodos | `goal_region_reached` se mide contra la meta de cada método, no contra el objeto |
| CLIPSeg_rerun es la referencia justa (misma máquina y stack); el CSV del autor se conserva como referencia | Hay variabilidad entre entornos, así que la comparación se hace en la misma máquina |
| Captura con una copia byte a byte del USD (payload `./rover/` sin resolver) y regla de aceptación por frame (World←odom con la pose real, desplazamiento < 0,5 m, inclinación < 10°), sin reintentos con otros parámetros | Reproduce las capturas del autor y fija el criterio antes de lanzar. Las 29 escenas ya capturadas se quedan como estaban |
| La indexación con vocabulario (mp3dcat + nombres B) **no** es corrida oficial; queda solo como verificación en el informe de justicia | Con estos mapas no rescata ninguna detección: el cuello de botella es la cobertura del mapeo |
| `sparse24` se conserva intacto y se añade `dense` como protocolo de mapeo aparte | Para aislar el efecto de las poses de mapeo, con el resto igual |
| No se corrigen las escenas de iluminación (por ejemplo, cargo_vehicle_I50 = I25 y electrical_panel_I25 = I0 en luz) | Fuera de alcance por ahora |

### Reglas que siguen vigentes

- No se modifican `clipseg_ros`, `semantic_localizer`, `semantic_navigator`,
  `evaluation_runner`, `nav2_params.yaml` ni los USD de escena. El código
  nuevo va en archivos nuevos.
- No se tocan Isaac Sim 6.1, el ROS del sistema ni `~/.cache/ov` y
  `~/.local/share/ov`.
- Ningún comando con `sudo` sin OK explícito.
- Nunca se sobrescribe un dataset, un mapa, un archivo de targets ni un
  resultado.

## 1. Componentes

| Componente | Dónde | Qué hace |
|---|---|---|
| Isaac Sim 5.1.0 | host, `~/isaacsim_5.1` | Simulación; una instancia nueva por escena |
| `~/iniciar_isaac_jazzy.sh` | host (copia en `tools/isaac/`) | Lanzador: bridge Jazzy interno, `sim_control`, GPU 0, cachés aisladas |
| `indoor-ros-jazzy` | Docker (Ubuntu 24.04) | ROS 2 Jazzy, Nav2, CLIPSeg, workspace `~/indoor` |
| Entorno conda `vlmaps` | host, `~/miniconda3/envs/vlmaps` | Construcción del mapa y consultas VLMaps (fork fijado) |
| `tools/orchestrator/` | host | Orquestador: pasos, estado, logs, reintentos y métricas |
| `src/vlmaps_goal_provider` | contenedor | Sustituye a CLIPSeg + `semantic_localizer` para VLMaps |
| `src/semantic_nav_benchmark_launch` | contenedor | `clipseg_eval.launch.py` y `vlmaps_eval.launch.py` |

## 2. Instalación (una sola vez)

```bash
# Contenedor ROS 2 Jazzy
cd ~/indoor
docker build -t indoor-ros-jazzy \
  --build-arg USER_NAME=$(id -un) --build-arg USER_UID=$(id -u) \
  --build-arg USER_GID=$(id -g) -f docker/ros_jazzy/Dockerfile .
docker/ros_jazzy/run.sh colcon build --symlink-install

# Entorno VLMaps (fork en ~/vlmaps_ws/vlmaps, commit bd5bb23 + rutas locales)
git clone -b jackal-vlmaps-benchmark \
  https://github.com/juanfranciscosm/vlmaps.git ~/vlmaps_ws/vlmaps
bash tools/vlmaps_env/install_vlmaps_env.sh

# Isaac Sim 5.1.0
mkdir -p ~/isaacsim_5.1 && cd ~/isaacsim_5.1 \
  && unzip ~/Downloads/isaac-sim-standalone-5.1.0-linux-x86_64.zip
cp ~/indoor/tools/isaac/iniciar_isaac_jazzy.sh ~/
```

`post_install.sh` **no** se ejecuta completo: su segunda parte reescribe
`~/.local/share/applications/IsaacSim.desktop`, que pertenece a la
instalación 6.1. Solo se crea el symlink `extension_examples`.

## 3. Uso del orquestador

```bash
cd ~/indoor

# Ver qué se ejecutaría
python3 tools/orchestrator/orchestrate.py --scenarios all --dry-run

# Piloto (protocolos A y B sobre el mismo mapa)
python3 tools/orchestrator/orchestrate.py --scenarios boxes_I0 \
  --steps capture,build,localize_A,localize_B,eval_vlmaps_A,eval_vlmaps_B

# Todo VLMaps
python3 tools/orchestrator/orchestrate.py --scenarios all \
  --steps capture,build,localize_A,localize_B,eval_vlmaps_A,eval_vlmaps_B

# Repetir CLIPSeg en esta máquina
python3 tools/orchestrator/orchestrate.py --scenarios boxes_I0 \
  --steps eval_clipseg
```

`--scenarios` acepta `all`, una lista (`boxes_I0,chair_O50`), un objeto
(`boxes`) o una condición (`O50`). Otras opciones:

- `--retry-failed`: reintenta los pasos que quedaron en `failed`.
- `--gui`: abre Isaac con ventana (depuración).
- `--position-filter P1`: pasa `position_filter` al runner.

La ejecución recorre **paso por paso, no escena por escena**: primero todas
las capturas (con Isaac), luego todos los builds (sin Isaac), luego las
consultas y al final las evaluaciones. Así nunca se construye un mapa con
Isaac corriendo y las mediciones no se contaminan.

### Estado, logs y reanudación

- `evaluation/automation/state.csv`: una fila por (escena, paso) con estado
  (`running`, `done`, `failed`, `skipped`), intentos, tiempos, USD y md5,
  ruta del log y detalle. Al reanudar se omite lo que está `done`.
- `evaluation/automation/logs/<escena>/<paso>.log`: un log por escena y
  paso, más los logs de Isaac, del stack, del runner y del recorder.
  - Desde el 2026-11-27, cada intento escribe su propio log del runner,
    `<etiqueta>_runner_attempt_<n>.log`, y su propio log del recorder,
    `<escena>_recorder_attempt_<n>.log`. Nunca se sobrescriben, y eval A y
    eval B ya no comparten log.
  - Los logs de Isaac, del stack y de cada paso se van acumulando entre
    intentos.
  - `<n>` es el contador acumulado de intentos de `state.csv` (desde el
    2026-11-28), así que un `--retry-failed` en otra invocación no repite
    nombres.
  - Los logs anteriores a esa fecha usan los nombres viejos
    (`<escena>_<método>_runner.log`), que guardaban solo el último intento.
- `evaluation/automation/metrics.csv`: tiempos y picos de recursos por
  paso.
- `evaluation/automation/resources/<escena>_<paso>.csv`: muestreo a 1 Hz.
- Cada paso tiene un timeout (`tools/orchestrator/config.py`) y un solo
  reintento. Si un intento de captura falla, se borra **solo** el
  directorio incompleto que ese mismo intento creó (README_VLMAPS §19).
  Nunca se sobrescribe un dataset, un mapa ni un archivo de objetivos que
  ya existan.

## 4. Pasos

### `capture`

1. Abre Isaac en una instancia nueva, sin ventana (`isaac_boot.py`: abre el
   USD, espera la carga de los assets de S3 y le da Play).
2. Dentro del contenedor espera readiness: `/clock` avanzando, `/rgb` y
   `/depth` publicando, los 3 servicios de `simulation_interfaces` y TF
   `odom->base_link` y `odom->Camera` válidos.
3. `tools/orchestrator/container/capture_step.py` replica
   `tools/capture_vlmaps_scenario.sh` sin el `read` interactivo: lanza
   `vlmaps_dataset_recorder` (`capture_mode:=trigger`, `global_frame:=odom`,
   `camera_frame:=Camera`, `sync_slop_s:=0.10`) y `mapping_pose_runner`
   (`--settle-time 3.0 --capture-timeout 10.0`, las 24 poses de
   `vlmaps_mapping_positions.yaml`), y luego hace la misma validación de
   24 muestras y max dt. El dataset va a `~/vlmaps_data_benchmark/<escena>`
   y nunca se sobrescribe.
4. Mide World←odom en cada uno de los 24 frames con dos métodos
   independientes (pose nominal Mxxx con el TF `odom->base_link` en el
   instante del frame, y pose de cámara de `poses.txt` con el extrínseco
   `base_link->Camera`) y lo guarda en
   `evaluation/automation/frames/<escena>_mapping_world_odom.yaml`. Si la
   relación no es constante (más de 5 cm o 1°), el orquestador se detiene.

**Selección del USD.** Igual que `capture_vlmaps_scenario.sh`: siempre el
snapshot `evaluation/benchmark_clipseg_results/<obj>/<cond>/scene/*.usd`
cuando existe, y `src/isaac_indoor/.../isaac_description/` solo para las 7
escenas sin snapshot. Los snapshots hacen payload de
`./rover/graphs_diff_drive.usd` (el grafo diff-drive del Jackal), que solo
existe en `src/`. Para que se resuelva sin tocar los USD, cada carpeta
`scene/` tiene un symlink relativo
`rover -> ../../../../../src/isaac_indoor/isaac_description/isaac_description/rover`
(53 en total). Se verificó que con el snapshot de `boxes_I25` el robot
navega con Nav2 (P1: 9,96 m recorridos, `SUCCEEDED`). `state.csv` registra
la ruta y el md5 del USD de cada paso.

Diferencias snapshot/`src/` relevantes (para el autor): `electrical_panel_I25`
(luz), `electrical_panel_O50` y `O80` y `extinguisher_O50` (posición de los
oclusores) y `extinguisher_I0` (`src/` tiene oclusores). En las demás solo
cambia la pose inicial del Jackal, que no afecta porque se teletransporta.

**Fallas en M006 (chair, computer, door, drinks_machine, medical_bag).**
En esas cinco familias el USD incluye `SM_DrinksMachine_01` en (7,57; 8,57).
El teleport a M006 (6,84; 8,07) deja al robot interpenetrándola, y la física
lo expulsa:

- Con el payload `./rover/graphs_diff_drive.usd` resuelto, la expulsión es
  de unos 0,36 m y la captura aborta por la tolerancia de 0,15 m del
  script. Pasó en 30 escenas.
- Sin el payload, como en las capturas del autor, la expulsión es de
  0,146 m (con unos 35° de giro) y la captura pasa.

El payload solo contiene el OmniGraph de conducción. No toca física,
colisiones ni la articulación, pero hace que los controladores de
articulación corran en cada tick. El diagnóstico está en
`evaluation/automation/diagnostics/payload/README.md` y se hizo con
`tools/orchestrator/diag_capture_usd.py`.

**Política de captura (decidida el 2026-11-27).** Se aplica a toda captura
hecha desde esa fecha, es decir, a esas 30 escenas. Las 29 escenas ya
capturadas se dejan como están: todas tienen ≤ 2 mm de error de pose y
World←odom constante.

- **USD sin payload.** La captura abre una copia byte a byte del USD de la
  escena en `evaluation/automation/runtime/capture_usd/<escena>/` (md5
  comprobado), fuera de `scene/`. Así `./rover/graphs_diff_drive.usd` no se
  resuelve, como en las capturas del autor: la captura solo teletransporta y
  no necesita el drive graph. El orquestador exige que el log de Isaac de
  ese intento contenga `Could not open asset` para ese payload; si no, la
  escena falla. La única referencia relativa de esos USD es ese payload
  (verificado con `pxr.Sdf`). Las evaluaciones siguen usando el USD original
  con el payload resuelto.
- **Regla de aceptación por frame**, fijada antes de lanzar e igual para
  todas las escenas (`config.CAPTURE_*`, `capture_step.py --pose-source
  actual`). Durante la captura se consulta `/get_entity_state` a 5 Hz, y en
  cada incremento de `saved_frame_count` se guarda la pose real del robot.
  Un frame se acepta si cumple las tres condiciones:
  1. World←odom, calculado con la pose **real**, coincide con la mediana de
     la escena (≤ 5 cm, ≤ 1°) por los dos métodos, base_link y cámara;
  2. el desplazamiento en xy respecto a la pose nominal Mxxx es menor de
     0,5 m;
  3. la inclinación es menor de 10° (el robot no está volcado).

  `mapping_pose_runner` recibe `--pose-tolerance 0.5`, un argumento propio
  que ya tenía, para que su chequeo de 0,15 m no aborte antes. El
  desplazamiento real de cada pose queda en
  `frames/<escena>_mapping_world_odom.yaml` y en `_poses.csv`, y el máximo,
  en `metrics.csv` (`max_pose_displacement_m`).
- **Escena rechazada.** Si un frame no cumple, la escena se marca como
  fallida **sin reintento** (`NoRetry`), y el dataset y los frames se mueven
  a `~/vlmaps_data_rejected/<escena>_<stamp>/`, sin borrarlos y sin
  construir mapa. Un fallo de infraestructura, como el segfault de Isaac al
  arrancar, se reintenta una vez con los mismos parámetros.
- **Resultado de la corrida del 2026-11-27 (30 escenas).** 22 escenas se
  aceptaron, y en todas M006 quedó a 0,146 m y +35,0° de la pose nominal,
  sin inclinación. Las otras 8 (chair_I50, computer_I25, computer_I50,
  computer_O80, door_I50, drinks_machine_I25, drinks_machine_I50 y
  medical_bag_I50) se rechazaron por la condición 2: en M006 la física
  expulsa al robot a (8,865, 9,092), al otro lado de SM_DrinksMachine_01,
  2,268 m de la pose nominal. En esa corrida, el aborto de
  `mapping_pose_runner` por superar `--pose-tolerance` se trató como un
  fallo de infraestructura. Por eso hubo un segundo intento con los mismos
  parámetros, que dio exactamente el mismo desplazamiento, y el dataset
  parcial (frames M001–M005) se borró. Desde entonces, `step_capture`
  reconoce ese aborto (`M0xx pose error too large`) como rechazo por la
  regla: `NoRetry` y el dataset parcial se mueve a `vlmaps_data_rejected`.
  Esas 8 escenas quedan `failed` en `state.csv` y no tienen mapa.
  Lo que separa exactamente a esas 8 de las 22 aceptadas está en el propio
  USD (comprobado con `pxr.Sdf`; no se modificó nada): solo en ellas
  `/World/jackal_basic/base_link` tiene un `xformOp` local distinto de cero,
  translate (2,794; −7,611; 0,053) y orient con yaw de 36,7°, con velocidades
  0. Es decir, se guardaron con el robot ya movido. En las 22 aceptadas,
  base_link está en el origen local. `jackal_basic` está igual en todas, en
  (2,926; 14,13; 0,01).
- **Override del robot, solo para la captura (decidido el 2026-11-27).**
  Esos 8 USD se guardaron tras teletransportar el robot a P1
  (`diagnostics/eval_start_pose/README.md`). Para **capturar** esas 8
  escenas, en sparse24 y en dense, se usa otra copia runtime, en
  `runtime/capture_usd/<escena>_robot_override/`, hecha así:
  1. se parte de la copia byte a byte;
  2. `tools/orchestrator/usd_capture_override.py` pone cada atributo
     autorado del subárbol `/World/jackal_basic` al valor que tiene en la
     I0 de su familia;
  3. la herramienta verifica que la copia difiere del original **solo** en
     esos atributos y que el robot queda idéntico al de la I0, y si no,
     falla.

  En la práctica cambian 4 atributos de `base_link`: `xformOp:translate`,
  `xformOp:orient`, `physics:velocity` y `physics:angularVelocity`. **La
  luz (RectLight) y los oclusores no cambian**, se quedan como en el USD de
  la escena; los únicos otros cambios frente a la I0 son los nombres de los
  RenderProduct. El informe queda en `override_report.json` junto a la
  copia, y el log de captura registra la ruta y el md5 de la copia usada.
  El payload sigue sin resolverse y la regla de aceptación es la misma. La
  **evaluación** sigue con el USD original, porque se verificó que no le
  afecta. Lista de escenas: `config.CAPTURE_ROBOT_OVERRIDE_SCENES`.

### `build`

`~/vlmaps_ws/vlmaps/tools/build_vlmaps_scene_map.sh <escena>`, con un
entorno limpio (sin el `PYTHONPATH` de ROS) y Isaac cerrado.

### `localize_A` / `localize_B`

Dos protocolos de consulta sobre **el mismo mapa** de cada escena, con
resultados separados. Quedaron fijados a priori y no se ajustan por objeto
(`evaluation/config/vlmaps_protocols.yaml`):

- **A:** el prompt exacto de CLIPSeg (`benchmark_prompts.txt`).
- **B:** el nombre de categoría corto, es decir, el sustantivo núcleo del
  prompt de CLIPSeg, sin color, material ni ubicación.

| Objeto | A (prompt de CLIPSeg) | B (categoría corta) |
|---|---|---|
| boxes | large stack of pink plastic crates on the bottom shelf | box |
| cargo_vehicle | yellow forklift | forklift |
| door | wood door | door |
| drinks_machine | vending machine fridge | vending machine |
| computer | office computer monitor screen | computer monitor |
| cylindrical_container | cylindrical container | igual que A |
| electrical_panel | electrical panel | igual que A |
| extinguisher | extinguisher | igual que A |
| medical_bag | medical bag | igual que A |
| chair | chair | igual que A |

1. Lleva P1–P4 de `<obj>_positions.yaml` (Isaac World) al odom del mapeo
   y escribe `evaluation/automation/frames/<escena>_positions_mapodom.yaml`.
2. Ejecuta `tools/orchestrator/vlmaps_localize.py` en el entorno `vlmaps`.
   Reproduce paso a paso el `main()` de `tools/localize_vlmaps_target.py`
   del fork llamando a sus mismas funciones sin modificarlas
   (`load_config`, `connected_components`, `merge_components`,
   `select_nearest_instance`, `make_goal`), así que `target`, la instancia
   elegida y la meta original salen idénticos al script del fork. Además
   exporta, para cada instancia elegida, sus celdas 2D (`points_xy`, una
   por celda del mapa, en el odom del mapeo), que el provider necesita
   para la meta al punto más cercano (sección 5), y los tiempos de cada
   fase (carga del mapa, inicialización de CLIP, `index_map` y clustering).
   El paso fija `OPENCV_FOR_THREADS_NUM=1`. OpenCV 4.1.2 (la versión que
   fija el fork) hace segfault en la versión paralela de
   `cv2.connectedComponentsWithStats` con los 20 hilos de esta máquina.
   Se reprodujo de forma aislada con la máscara de `box` en `boxes_I0`
   (`evaluation/automation/diagnostics/opencv412_cc_segfault_binary.npy`):
   falla con 20 hilos y funciona con 8 o menos. Con un hilo se usa el
   algoritmo secuencial de referencia, con las mismas componentes.
3. Escribe `evaluation/vlmaps_targets/<A|B>/<escena>.yaml` (con creación
   exclusiva, nunca sobrescribe). Si no hay vóxeles semánticos, escribe el
   archivo con `positive_voxels: 0` y `episodes: {}`, y el runner
   registrará `NO_DETECTION`.

**Protocolo B en objetos con el mismo prompt** (cylindrical_container,
electrical_panel, extinguisher, medical_bag, chair). No se corre aparte:
`aggregate_vlmaps_results.py --protocol B --b-reuse-a` usa las filas de A,
cuyos targets son idénticos por construcción. Esas filas conservan el
`scenario` de A, así que en el CSV se ve que son reutilizadas.

**Resultado de las consultas.** En las 29 escenas con mapa, A da 0 vóxeles.
En B, "box" da entre 92 y 1107 vóxeles y "forklift" da 0. Dentro del bbox
del GT, VLMaps (`argmax([query, "other"])`) prefiere "other". El análisis
de márgenes está en
`evaluation/automation/diagnostics/vlmaps_query_margins.md`, hecho con
`tools/analysis/vlmaps_query_margins.py` y solo con las consultas fijas.

El `boxes_I0.yaml` original del autor está en
`evaluation/vlmaps_targets/author_legacy/` y el del primer piloto (regla
del centro) en `evaluation/vlmaps_targets/pilot_v1/`.

### `eval_vlmaps` / `eval_clipseg`

Isaac nuevo y, dentro del contenedor:

1. `ros2 launch semantic_nav_benchmark_launch <método>_eval.launch.py start_runner:=false`.
2. Espera a que Nav2 esté `active`, existan `/navigate_to_pose`,
   `reset_target`, `set_parameters` del navigator y los servicios de
   costmap y, para CLIPSeg, a que `clipseg_node` ya publique máscaras.
3. Lanza `evaluation_runner` con `use_sim_time`, `scenario`, `object_name`,
   `condition`, `positions_file` y `ground_truth_file`.
4. Copia el CSV a `evaluation/vlmaps_results/<A|B>/<obj>/<cond>/csv/` o a
   `evaluation/clipseg_rerun_results/<obj>/<cond>/csv/`. Junto a él deja:
   - `<csv>_world_odom.csv`: el World←odom que el runner congeló en cada
     episodio, leído de su línea `Transformación GT congelada`. Es el mismo
     para los dos métodos.
   - Solo VLMaps: `<csv>_provider.csv`, el registro por episodio del
     provider (World←odom del episodio y del mapeo, pose del robot, target,
     punto de aproximación, meta y estado).
   - Solo CLIPSeg: `<label>_<stamp>_latency.csv` y `_latency_summary.csv`,
     generados por `container/clipseg_latency_probe.py`. Es una sonda
     pasiva: `clipseg_node` copia el header de `/rgb` a `/clipseg/mask`, y
     la sonda empareja cada máscara con su imagen por stamp y mide el tiempo
     de pared entre ambas llegadas. Lee solo el stamp CDR (`raw=True`) y no
     deserializa imágenes. No modifica `clipseg_ros`.

## 4b. Protocolos de mapeo: `sparse24` y `dense`

`--mapping-protocol` del orquestador (por defecto `sparse24`) elige las
poses de mapeo. Lo único que cambia entre protocolos son esas poses. Se
mantienen iguales:

- los parámetros del fork (`max_depth` 10, `depth_sample_rate` 100, α,
  `cs` 0,05);
- los prompts A/B;
- la regla de meta, el runner y Nav2;
- la regla de aceptación de captura, con el settle de 3 s.

| | `sparse24` (por defecto) | `dense` |
|---|---|---|
| Poses | `evaluation/config/vlmaps_mapping_positions.yaml` (24, M001–M024) | `evaluation/config/vlmaps_mapping_positions_dense.yaml` (696, D0001–D0696): grilla genérica de 2,0 m × 6 yaws, igual para las 59 escenas. Diseño en `diagnostics/dense_design/DESIGN.md` |
| Datasets y mapas | `~/vlmaps_data_benchmark/<escena>` | `~/vlmaps_data_benchmark_dense/<escena>` |
| state, logs, frames, métricas, resources, runtime | `evaluation/automation/…` | `evaluation/automation/dense/…` |
| Targets | `evaluation/vlmaps_targets/{A,B}` | `evaluation/vlmaps_targets_dense/{A,B}` |
| Resultados | `evaluation/vlmaps_results/{A,B}/…` | `evaluation/vlmaps_results_dense/{A,B}/…`, etiqueta del runner `<escena>_vlmaps_dense_<P>` |
| Agregado | `benchmark_vlmaps_results_<P>.csv` (sin cambios) | `benchmark_vlmaps_results_dense_<P>.csv`, con la columna `mapping_protocol = dense` |
| Build | `build_vlmaps_scene_map.sh` del fork | `tools/orchestrator/vlmaps_build_dataset.sh`: mismos comandos y overrides, con el dataset como argumento (el script del fork tiene la ruta fija) |
| `eval_clipseg` | sí | no existe: CLIPSeg no mapea |

Con `sparse24`, todos los comandos y rutas quedan exactamente como antes.
Se comprobó que el agregado A/B es idéntico byte a byte.

```bash
python3 tools/orchestrator/orchestrate.py --mapping-protocol dense \
  --scenarios boxes_I0,electrical_panel_I0 \
  --steps capture,build,localize_A,eval_vlmaps_A
python3 tools/analysis/aggregate_vlmaps_results.py --mapping-protocol dense --protocol A
python3 tools/analysis/compute_metrics.py --mapping-protocol dense
```

El agregador nunca lee `evaluation/automated_runs/`, la carpeta de salida
por defecto del runner.

### Subconjunto `dense_I0` (definido a priori el 2026-11-27)

**Qué es.** Antes de decidir si se corre dense en las 59 escenas, se corre
en un subconjunto fijado **antes de ver ningún resultado** de esas escenas:
**todas las escenas I0**, una por objeto, los 10 objetos.

- boxes_I0 y electrical_panel_I0 vienen del piloto.
- Las otras 8 son cargo_vehicle, cylindrical_container, extinguisher,
  chair, computer, door, drinks_machine y medical_bag.

**Pasos.** capture, build, localize A y eval A en todas. localize B y eval B
solo donde la consulta B difiere de la A: boxes, cargo_vehicle, computer,
door y drinks_machine.

**Por qué este subconjunto.** El criterio es la condición, no el
resultado: I0 es la condición base, sin oclusión y con iluminación
nominal. No se eligieron escenas por cómo les fue con sparse24.

**Cómo se decide.** El reporte de `dense_I0` compara sparse24 y dense por
objeto en:

- vóxeles dentro del bbox del GT y su norma;
- etiqueta ganadora;
- target_correct y E2E;
- distancia final al bbox;
- costo.

Con eso se decide si se corre el resto de condiciones (I25, I50, O20, O50
y O80). Los resultados de `dense_I0` se reportan siempre como subconjunto,
nunca como si fueran el benchmark completo.

## 5. `vlmaps_goal_provider`

Ofrece hacia el runner y el navigator la misma interfaz que
`semantic_localizer`:

| Interfaz | Tipo | Frame |
|---|---|---|
| `/semantic_object/goal_pose` | `PoseStamped`, 2 Hz | `odom` |
| `/semantic_object/point_odom_stable` | `PointStamped`, 2 Hz | `odom` |
| `/semantic_object/reset_target` | `Trigger` | |

**Identificación del episodio.** El runner llama `reset_target` en cada
episodio justo después del teletransporte y del settle de 3 s. En ese
momento el provider lee la pose World del robot (`/get_entity_state`) y la
asocia a la Pk más cercana (tolerancia 0,3 m). No hace falta tocar el
runner.

**Frames.** Mediciones en `boxes_I0`:

- **Mapeo:** World←odom es constante en los 24 keyframes (desviación
  máxima 4,3 mm y 0,015°, con ambos métodos). Los teletransportes de
  `mapping_pose_runner` no cambian odom, así que el mapa queda bien
  registrado en el odom de la captura.
- **Evaluación:** entre episodios el robot conduce y el odom deriva.
  World←odom cambió hasta 0,45 m y 6° entre P1 y P4 (CLIPSeg, CHECKPOINT
  A). Por eso el odom del mapeo y el de cada episodio son frames distintos.
- El TF `world->odom` que publica Isaac es la identidad, así que capturar
  con `global_frame:=world` solo renombraría odom y no lo resuelve.

El provider calcula World←odom_eval con el mismo método que
`capture_world_odom_transform` del runner y publica:

```text
p_eval = (World←odom_eval)⁻¹ · (World←odom_map) · p_map
```

Supuesto: VLMaps recibe la pose del robot respecto a su mapa
(localización conocida), que es lo estándar en VLMaps.

**Meta: punto más cercano del objeto** (`goal_mode=nearest_point`, el
valor por defecto). El VLMaps publicado navega al punto del objeto más
cercano al robot, no a su centro: `lang_robot.move_to_object` llama a
`map.get_nearest_pos`, que elige el objeto y devuelve el punto de su
contorno más cercano a la pose actual. El provider replica eso:

1. Lleva las celdas 2D de la instancia elegida (`points_xy`) al odom del
   episodio.
2. Toma la más cercana a la posición real del robot (mediana del TF
   `odom->base_link`). Es el punto de aproximación `q`. El punto más
   cercano de una región a un punto exterior siempre cae en su contorno,
   así que coincide con lo que da `get_nearest_pos`.
3. Calcula `goal = q − 0,8 · unit(q − robot)`, con yaw mirando a `q`, con la
   misma regla de `semantic_localizer`: si el robot ya está a 0,85 m o
   menos (`standoff + 0,05 m`) de `q`, se publica solo el punto y no la
   meta. El runner registra entonces `NO_DETECTION` tras su timeout, igual
   que con CLIPSeg.

El **target** que se publica (`point_odom_stable`, del que el runner saca el
error de localización y `target_correct`) sigue siendo la **mediana** de la
instancia. La regla de la meta solo cambia hacia dónde navega el robot.

Justificación: es fiel al VLMaps publicado. En el primer piloto, la meta
calculada desde la mediana quedaba entre 0,02 y 0,33 m de la cara de la
estantería, dentro de la inflación de Nav2. NavFn (`tolerance` 0,5)
planeaba entonces hasta un punto libre cercano y `goal_region_reached`
salía 0 aunque el robot terminaba tan cerca del objeto como con CLIPSeg.
`goal_mode=center` conserva la regla anterior, solo para diagnóstico.

**Sin detección.** Si el YAML no tiene el episodio, el provider no publica
nada y el runner registra `NO_DETECTION` tras su timeout de 40 s.

**Corrección semántica.** `target_correct` se calcula en
`evaluate_multi_instance_target` a partir del punto 3D contra el bbox del
GT, no de la máscara, así que sirve igual para VLMaps. Los campos `mask_*`
quedan vacíos porque VLMaps no publica `/semantic_object/selected_mask`.

## 6. Resultados y análisis

```bash
# Un CSV por protocolo, con las mismas columnas que
# benchmark_clipseg_results.csv (se verifica por código)
python3 tools/analysis/aggregate_vlmaps_results.py --protocol A
python3 tools/analysis/aggregate_vlmaps_results.py --protocol B --b-reuse-a
# Rerun de CLIPSeg en esta máquina (mismas escenas, mismo stack)
python3 tools/analysis/aggregate_vlmaps_results.py --protocol clipseg_rerun

# Wilson 95 % y McNemar exacta pareada, global y por condición, con
# éxito E2E y distancia final al bbox; Markdown + LaTeX
python3 tools/analysis/compare_clipseg_vlmaps.py \
  --method CLIPSeg_autor evaluation/benchmark_clipseg_results/benchmark_clipseg_results.csv \
  --method CLIPSeg_rerun evaluation/clipseg_rerun_results/benchmark_clipseg_rerun_results.csv \
  --method VLMaps_A evaluation/vlmaps_results/benchmark_vlmaps_results_A.csv \
  --method VLMaps_B evaluation/vlmaps_results/benchmark_vlmaps_results_B.csv \
  --world-odom CLIPSeg_rerun 'evaluation/clipseg_rerun_results/*/*/csv/*_world_odom.csv' \
  --world-odom VLMaps_A 'evaluation/vlmaps_results/A/*/*/csv/*.csv' \
  --world-odom VLMaps_B 'evaluation/vlmaps_results/B/*/*/csv/*.csv' \
  --out-dir evaluation/vlmaps_results/analysis

# Distancia final del robot al bbox del GT (los dos métodos)
python3 tools/analysis/final_distance_to_bbox.py \
  --run CLIPSeg_autor evaluation/benchmark_clipseg_results/benchmark_clipseg_results.csv \
  --run CLIPSeg_rerun 'evaluation/clipseg_rerun_results/*/*/csv/*_clipseg_rerun_*.csv' \
  --run VLMaps_A 'evaluation/vlmaps_results/A/*/*/csv/*_vlmaps_A_*.csv' \
  --run VLMaps_B 'evaluation/vlmaps_results/B/*/*/csv/*_vlmaps_B_*.csv' \
  --out evaluation/vlmaps_results/analysis/final_distance_to_bbox.csv
```

**Referencia CLIPSeg.** El par justo es CLIPSeg_rerun vs VLMaps: misma
máquina, mismo Isaac 5.1 y mismo stack. El CSV del autor se mantiene como
referencia. En las 236 parejas, la detección coincide (4 frente a 5
discordantes, McNemar p = 1), pero el rerun tiene más objetivos correctos
(20 frente a 5 discordantes, p = 0,004):
en los episodios discordantes los targets 3D son distintos, es decir,
variabilidad entre corridas o entornos, no un cambio de criterio.

**Fallos transitorios del stack.** En electrical_panel_I50 (eval_clipseg),
dos intentos quedaron con Nav2 sin activar: una respuesta de
`change_state` se perdió en DDS (`failed to send response ... (timeout)`) y
el lifecycle_manager esperó indefinidamente. El tercer intento
(`--retry-failed`) terminó bien. Esa advertencia aparece en unos 30 logs de stack más
que sí se recuperaron.

**medical_bag_O50, eval_clipseg (2026-11-27).** Los dos intentos de la
corrida fallaron por causas distintas, ambas transitorias:

- intento 1: Isaac terminó con segfault (code −11) durante el arranque,
  como ya había pasado en dos capturas;
- intento 2: el mismo caso que electrical_panel_I50, la respuesta de
  `change_state` de `smoother_server` perdida en DDS.

Ninguno llegó a lanzar el runner, por eso no hay log del runner de esos
intentos. El intento 3 (`--retry-failed`, 2026-11-28) terminó bien; su log
es `medical_bag_O50_clipseg_rerun_runner_attempt_3.log`.

**CSV vacío en electrical_panel_I0, dense, eval A, intento 1.** El runner
terminó a los 32,3 s con solo la cabecera, y el reintento automático dio
las 4 filas. El log del runner de ese intento se perdió al sobrescribirse;
desde entonces cada intento tiene el suyo. Lo que sí quedó:

- En el log de Isaac, el teleport a P1 y el Play se hicieron bien
  (`Successfully set state`, `onResume`) y no hubo errores.
- El provider nunca recibió `reset_target`.

El runner no pasó, por lo tanto, de la preparación de P1. La duración
encaja con 3 s de settle más el timeout de 30 s reales con el que el runner
espera un TF estable `odom→base_link` (`evaluation_runner.py`,
`wall_timeout_s = 30.0`). Al vencer, lanza RuntimeError y el proceso sale
sin escribir filas. Es la causa más probable, pero sin el log no está
confirmada. Es el único caso entre todos los logs de eval.

**`goal_region_reached` se mide contra la meta de cada método**, no contra
el objeto. Es el criterio del runner: la posición final está a 0,25 m o
menos de la meta que publicó el localizador (CLIPSeg) o el provider
(VLMaps). Como las dos reglas de meta difieren (CLIPSeg: standoff desde el
punto 3D detectado; VLMaps: standoff desde el punto de la instancia más
cercano al robot), el E2E se reporta junto a la distancia final al bbox del
GT.

**Distancia final al bbox.** La posición final del robot (en el odom del
episodio) se lleva a World con el World←odom congelado por el runner y se
mide su distancia 2D al bbox de la instancia esperada (0 si está dentro).
En nuestras corridas el World←odom sale del sidecar `_world_odom.csv`. En
el CSV del autor, que no tiene logs, se deriva de la propia fila: la meta
del localizador apunta del robot (en Pk, conocida en World) al target, y el
target está en odom y en World. Validado contra los valores registrados en
CHECKPOINT A: error de 3 mm y 0,01° como máximo. Los episodios
`NO_DETECTION` no se mueven, así que se usa Pk.

## 7. Medición de costos

`tools/orchestrator/resource_monitor.py` corre en el host durante cada
paso (captura, build, localize y evaluaciones, con el mismo método para
VLMaps y CLIPSeg). A 1 Hz lee:

- `nvidia-smi --query-compute-apps` (VRAM por PID de host; los procesos del
  contenedor se ven con su PID de host);
- la VRAM total usada;
- el RSS de psutil por grupo de procesos (Isaac, `clipseg_node`,
  `semantic_localizer`, `vlmaps_goal_provider`, recorder,
  `mapping_pose_runner`, `create_map.py` y `vlmaps_localize.py`).

Las muestras van a `evaluation/automation/resources/<escena>_<paso>.csv` y
los picos y tiempos a `evaluation/automation/metrics.csv`
(`capture_wall_s`, `capture_step_wall_s`, `dataset_size_bytes`,
`build_wall_s`, `map_size_bytes`, `localize_wall_s`, `query_*_s` y
`eval_wall_s`). `tools/analysis/compute_metrics.py` los resume por escena en
`evaluation/vlmaps_results/compute_metrics.csv` (solo pasos `done`; los
intentos fallidos se excluyen). Un muestreo a 1 Hz puede perder picos de
menos de 1 s. La latencia de CLIPSeg (`/rgb` → `/clipseg/mask`) la mide
la sonda de `eval_clipseg` y queda en `metrics.csv` como
`clipseg_latency_*_ms` y `clipseg_mask_rate_hz`.

## 8. Desviaciones respecto al entorno del autor

| Tema | Autor | Aquí | Motivo |
|---|---|---|---|
| SO / ROS | Ubuntu 24.04, Jazzy nativo | Ubuntu 22.04 + contenedor Jazzy | Máquina distinta |
| GPU de render | `activeGpu=1` | `activeGpu=0` | Una sola GPU |
| Isaac sin GUI | GUI manual | `--no-window` + `isaac_boot.py` | Automatización (misma app y mismo `.kit`) |
| `simulation_interfaces` | extensión activada en la GUI | `--enable isaacsim.ros2.sim_control` | Igual, por línea de comandos |
| Cachés de Isaac | por defecto | `--portable-root` + `XDG_*` a `~/isaacsim_5.1_portable` | No tocar las cachés de 6.1 |
| CLIPSeg | `.venv` en el repo | `/opt/clipseg_venv` en la imagen; torch 2.5.1+cu124, transformers 4.57 | transformers 5 no acepta torch 2.5 |
| VLMaps | `~/anaconda3` | `~/miniconda3`; sin habitat-sim ni HLoc; `sentry-sdk<2` | No se importan; compatibilidad con wandb 0.13.7 |
| Rutas del fork | `/home/robotica-cidis/...` | `${oc.env:HOME}/...` (rama local `jackal-local-paths`) | Portabilidad |
| Posiciones en `localize` | World (error de frames) | odom del mapeo | Instancia más cercana y meta en el frame del mapa |
| Prompt VLMaps | `box` (ejemplo del autor) | protocolos A (prompt de CLIPSeg) y B (categoría corta) | Igualdad de entrada lingüística (A) y uso nativo de VLMaps (B) |
| Hilos de OpenCV en `localize` | por defecto | `OPENCV_FOR_THREADS_NUM=1` | Segfault de OpenCV 4.1.2 con 20 hilos |
| Payload del rover | — | symlink `scene/rover` en cada carpeta de snapshot | El payload relativo `./rover/` solo existe en `src/` |
| Captura | `capture_vlmaps_scenario.sh` interactivo | réplica en Python sin `read`, mismos parámetros y validación | Automatización |
| Meta VLMaps | del YAML (centro, start en World) | punto más cercano de la instancia al robot, con standoff 0,8 m y la regla de `semantic_localizer` | Fiel a `get_nearest_pos` del VLMaps publicado |

## 9. Corrida definitiva (2026-12-09)

Checklist "corrida definitiva del benchmark". Todo va en salidas separadas;
las corridas anteriores no se tocan.

- **Etiqueta de corrida** (`--run-tag`): `final` (CLIPSeg) o `lightfix`
  (VLMaps en las 2 escenas corregidas). Re-enlaza estado, logs, datasets,
  targets y resultados: `evaluation/automation/<tag>/...`,
  `evaluation/clipseg_final_results/`, `~/vlmaps_data_benchmark[_dense]_lightfix/`,
  `evaluation/vlmaps_*_lightfix/`, `~/vlmaps_data_diagnostics/start_frames_lightfix/`.
- **Umbral por parámetro**: `--clipseg-threshold 0.50` pasa `threshold:=0.50`
  al launch de CLIPSeg; `benchmark_prompts.yaml` no cambia (documenta la
  corrida anterior).
- **Copias runtime de USD** (`tools/orchestrator/build_runtime_usds.py`,
  verificadas por `usd_runtime_variant.py`; manifest y diferencias en
  `evaluation/automation/runtime_usd/`). Cada copia difiere del original solo
  en lo indicado y lleva un symlink `rover` para que el payload relativo
  resuelva igual:
  - `labels/`: etiqueta semántica `class` (los mismos specs que
    `add_labels`) en las entidades GT de chair, computer, door,
    drinks_machine y medical_bag, para que `mask_iou` exista en los 10
    objetos;
  - `lightfix/`: RectLight principal de `electrical_panel_I25` a 3750 y de
    `cargo_vehicle_I50` a 2500, como el resto de I25 / I50.
- **Metadatos por corrida**: `<label>_<stamp>_meta.json` junto al CSV del runner
  (umbral, prompt, USD abierto y su md5, original, commit, driver, Isaac).
  El CSV del runner no cambia de formato: `mask_iou`,
  `localization_error_3d_center_m` y `localization_error_3d_bbox_m` ya
  estaban; el umbral sale del metadato. El IoU se calcula sobre la última
  máscara válida antes de habilitar Nav2 (primer objetivo estable).
- **Overlays** (`--overlays`, `container/overlay_recorder.py`, solo
  suscriptor): por episodio, RGB + `/clipseg/overlay` + máscara seleccionada
  al primer objetivo estable y la vista final, en
  `evaluation/automation/final/overlays/` (no se versionan).
- **Corte horario** (`--deadline HH:MM`): no empieza un paso si su duración
  estimada (percentil 90 de los `state.csv` anteriores) termina después; lo
  pendiente queda en `state.csv`.
- **Cola de la noche**: `tools/orchestrator/night_queue.py` (fases a, b, c;
  `--dry-run` muestra el plan) y resumen en
  `evaluation/automation/final/night1_summary.md`.
- **Recursos** (`tools/orchestrator/resource_bench.py`): latencia por frame de
  LSeg y de CLIPSeg (5 frames de calentamiento, 5 pasadas sobre los 24 frames
  de boxes_I0), VRAM pico, y 1 + 5 builds S24 y 5 builds Dense sobre copias
  nuevas del dataset, sin Isaac corriendo.
- **Comparación de corridas**: `tools/analysis/compare_clipseg_runs.py`.
