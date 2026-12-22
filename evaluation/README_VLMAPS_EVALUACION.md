# Evaluación de los VLMaps y obtención de métricas

Continuación de [README_VLMAPS_60_MAPS.md](README_VLMAPS_60_MAPS.md). Aquel
documento llega hasta `vlmaps_cam.h5df`. Este cubre lo que sigue:

```text
vlmaps_cam.h5df
       ↓
consulta del objeto (localize)  →  YAML con el objetivo
       ↓
evaluación: 4 episodios P1-P4 (Isaac + Nav2 + runner)  →  CSV del runner
       ↓
agregación de todas las escenas  →  un CSV por método
       ↓
métricas y tablas del paper
```

La instalación desde cero está en [docs/REPLICATION.md](../docs/REPLICATION.md)
y el detalle técnico en [docs/AUTOMATION.md](../docs/AUTOMATION.md).

---

# 1. Dónde se usa Docker

`README_VLMAPS_60_MAPS.md` describe el flujo manual original, que supone ROS 2
Jazzy instalado en el sistema (`source /opt/ros/jazzy/setup.bash`). La máquina
de las corridas de referencia es Ubuntu 22.04 sin Jazzy, así que ahí **todo lo
de ROS corre en Docker**:

| Pieza | Dónde corre |
|---|---|
| Isaac Sim 5.1 (`~/iniciar_isaac_jazzy.sh`) | Host |
| Captura, Nav2, provider de VLMaps, CLIPSeg, runner | Contenedor `indoor-ros-jazzy` (`docker/ros_jazzy/run.sh`) |
| Construcción y consulta del VLMap | Host, entorno conda `vlmaps` (con GPU) |
| Orquestador (`tools/orchestrator/orchestrate.py`) | Host, Python del sistema. Lanza Isaac, Docker y conda por ti |

## Diferencias con la captura manual

El orquestador **no** llama a `tools/capture_vlmaps_scenario.sh`. Hace la misma
captura (mismas 24 poses, mismo recorder y `mapping_pose_runner`) dentro del
contenedor, y además:

- guarda la transformación World←odom de la sesión de mapeo
  (`evaluation/automation/frames/<escena>_mapping_world_odom.yaml`). **La
  evaluación la necesita**, y el script manual no la genera. Un mapa capturado
  solo con el script manual no se puede evaluar con este flujo;
- abre una copia del USD sin el payload del rover y acepta desplazamientos de
  hasta 0,5 m respecto a la pose nominal (REPLICATION.md, 8.1 a 8.3).

Por eso, para escenas nuevas, captura con el orquestador. Para construir mapas
sí usa `~/vlmaps_ws/vlmaps/tools/build_vlmaps_scene_map.sh` (sparse24).

## Cómo se mueve el robot durante la captura

No navega. Son **24 teletransportes a poses fijas** (M001 a M024), con una
imagen RGB-D por pose: pausa → teleport → play → 3 s de espera → captura.

| Poses | Origen |
|---|---|
| M001–M004 | P1–P4 de `boxes` |
| M005–M008 | P1–P4 de `cargo_vehicle` |
| M009–M012 | P1–P4 de `cylindrical_container` |
| M013–M016 | P1–P4 de `electrical_panel` |
| M017–M020 | P1–P4 de `extinguisher` |
| M021–M024 | P1–P4 de `multitarget` |

## Imágenes por mapa: sparse24 y dense

| Mapeo | Imágenes RGB-D por mapa | Poses |
|---|---|---|
| `sparse24` | 24 | Las de la tabla anterior, una orientación por pose |
| `dense` | 696 | Grilla genérica de 2 m (116 puntos × 6 orientaciones), elegida sin usar la posición de los objetos |

Cambian la cantidad y la ubicación de las poses; la captura y los parámetros de
construcción del mapa son los mismos. Los protocolos A y B usan el mismo mapa.

La navegación real (Nav2 conduciendo el robot) ocurre solo en la evaluación.

## Escenas disponibles

La lista de casillas de `README_VLMAPS_60_MAPS.md` refleja el avance en el
momento en que se escribió. Hay USD para **59 de las 60 escenas**, y las de
oclusión disponibles tienen oclusores. La única que falta es
`extinguisher_O20`. Total: 59 escenas × 4 posiciones = **236 episodios**.

---

# 2. Comprobaciones antes de empezar

```bash
nvidia-smi                                   # debe listar la GPU
docker run --rm --gpus all ubuntu nvidia-smi # la GPU dentro de Docker
docker image inspect indoor-ros-jazzy >/dev/null && echo "IMAGEN OK"
~/miniconda3/envs/vlmaps/bin/python -c "import torch; print(torch.cuda.is_available())"
```

Si `nvidia-smi` dice `Driver/library version mismatch`, una actualización
automática cambió el driver y **hay que reiniciar la máquina**. Las corridas de
referencia usaron el driver 580.178.04; anota la versión si es otra.

Antes de lanzar nada: cierra cualquier Isaac y cualquier nodo ROS 2 que tengas
abierto en el dominio 0.

---

# 3. Variantes y protocolos

| Opción | Valores | Significado |
|---|---|---|
| `--mapping-protocol` | `sparse24` (por defecto), `dense` | Con qué poses se capturó el mapa |
| `--postprocess` | `upstream_post`, `merge2m` (por defecto), `fov` | Cómo se elige el objetivo a partir del mapa |
| Protocolo de consulta | `A`, `B` | Texto con el que se consulta |

- **`upstream_post`** es la variante principal de VLMaps (la fiel al método
  publicado). Hay que pedirla con `--postprocess upstream_post`.
- **`merge2m`** es la fusión a 2 m del script `localize_vlmaps_target.py`. Se
  conserva como histórico y para la ablación.
- **`fov`** es `upstream_post` limitado, en cada episodio, a lo que ve la cámara
  en el primer frame. El mapa es el mismo (no se construye con una sola imagen).
  En las 59 escenas solo se corrió con `dense`, para la ablación.
- **A** usa el prompt exacto de CLIPSeg. **B** usa el nombre corto:

| Objeto | Consulta A | Consulta B |
|---|---|---|
| boxes | large stack of pink plastic crates on the bottom shelf | box |
| cargo_vehicle | yellow forklift | forklift |
| door | wood door | door |
| drinks_machine | vending machine fridge | vending machine |
| computer | office computer monitor screen | computer monitor |
| chair, cylindrical_container, electrical_panel, extinguisher, medical_bag | nombre del objeto | igual que A |

---

# 4. Ruta automática (recomendada)

Todo desde `~/indoor`, con el Python del sistema (`conda deactivate`).

## Una escena

```bash
cd ~/indoor

python3 tools/orchestrator/orchestrate.py \
  --scenarios boxes_I0 \
  --postprocess upstream_post \
  --steps localize_A,localize_B,eval_vlmaps_A,eval_vlmaps_B \
  --dry-run          # quitar para ejecutar
```

**El orquestador salta lo que ya está `done` y nunca sobrescribe.** En la
máquina de referencia las 59 escenas ya están evaluadas, así que `--dry-run`
mostrará `skip:done`. Para repetir una escena allí sin tocar los resultados,
usa la ruta manual (sección 5). Para rehacer todo desde cero, usa un clon en
una máquina nueva (REPLICATION.md, sección 3).

## Todas las escenas (máquina nueva)

Requiere antes los mapas: `--steps capture,build` (con `--mapping-protocol
dense` para el denso).

```bash
O=tools/orchestrator/orchestrate.py
B=boxes,cargo_vehicle,computer,door,drinks_machine

# VLMaps upstream_post, sparse24 y dense
for m in sparse24 dense; do
  python3 $O --postprocess upstream_post --mapping-protocol $m \
    --scenarios all --steps localize_A,eval_vlmaps_A
  python3 $O --postprocess upstream_post --mapping-protocol $m \
    --scenarios $B --steps localize_B,eval_vlmaps_B
done

# CLIPSeg, sobre los mismos episodios (no usa mapa)
python3 $O --scenarios all --steps eval_clipseg
```

Las evaluaciones van siempre en serie, nunca en paralelo. Tiempos aproximados:
`upstream_post` sparse24 7 h, dense 8 h, CLIPSeg 8 h (sin contar captura ni
build). Las variantes `merge2m` y `fov` están en REPLICATION.md, 7.2 a 7.4b.

Si algo queda `failed`, repite el mismo comando con `--retry-failed`.

## Dónde queda cada cosa

| Qué | Ruta (upstream_post; para dense añade `_dense` donde corresponde) |
|---|---|
| Objetivos de la consulta | `evaluation/vlmaps_targets_upstream_post/<A\|B>/<escena>.yaml` |
| CSV del runner | `evaluation/vlmaps_results_upstream_post/<A\|B>/<objeto>/<condición>/csv/` |
| Estado, tiempos y logs | `evaluation/automation/upstream_post/<sparse24\|dense>/` |
| CSV de CLIPSeg | `evaluation/clipseg_rerun_results/<objeto>/<condición>/csv/` |

El runner escribe además una copia en `evaluation/automated_runs/`. Para
quitar las copias idénticas:

```bash
python3 tools/orchestrator/tidy_automated_runs.py          # muestra
python3 tools/orchestrator/tidy_automated_runs.py --apply  # quita
```

---

# 5. Ruta manual: una escena, viendo Isaac

Sirve para entender el proceso o repetir una escena. Usa los mismos programas
y parámetros que el orquestador.

> Estado al 2026-12-04: el paso 1 se probó (boxes_I0, B: 849 vóxeles y 9
> instancias, igual que la corrida de referencia) y los argumentos del launch
> se comprobaron. Los pasos 2 a 5 aún no se han ejecutado completos. Si un paso
> falla, compara con el log del mismo paso del orquestador.

Los pasos van **en orden y todos son necesarios**: el paso 5 solo lee el CSV
que escribe el runner del paso 4.

El ejemplo es `boxes_I0`, protocolo B, `upstream_post`, `sparse24`. Los
resultados van a una carpeta nueva, `evaluation/manual_runs/`, para no
mezclarse con los de referencia.

## Paso 1 — Consultar el mapa (sin Isaac)

```bash
mkdir -p ~/indoor/evaluation/manual_runs
OUT=~/indoor/evaluation/manual_runs/boxes_I0_B.yaml
test -e "$OUT" && echo "YA EXISTE: usa otro nombre"

cd ~/vlmaps_ws/vlmaps
OPENCV_FOR_THREADS_NUM=1 PYTHONPATH="$PWD" \
~/miniconda3/envs/vlmaps/bin/python \
  ~/indoor/tools/orchestrator/vlmaps_localize_upstream.py \
  --scenario boxes_I0 \
  --query box \
  --positions-file ~/indoor/evaluation/automation/upstream_post/sparse24/frames/boxes_I0_positions_mapodom.yaml \
  --output "$OUT"
```

El YAML debe tener `positive_voxels` mayor que 0 y una entrada en `episodes`
por posición. Con 0 vóxeles, los 4 episodios saldrán `NO_DETECTION`: es un
resultado válido, no un error.

Cambios según la variante:

| Caso | Cambio |
|---|---|
| `merge2m` | script `vlmaps_localize.py`; posiciones en `evaluation/automation/frames/` |
| `dense` | añadir `--data-root ~/vlmaps_data_benchmark_dense`; posiciones en `evaluation/automation/upstream_post/dense/frames/` (`merge2m`: `evaluation/automation/dense/frames/`) |

## Paso 2 — Isaac Sim (terminal 1)

```bash
cd ~/indoor
python3 -c "import sys; sys.path.insert(0,'tools/orchestrator'); import scenes; print(scenes.parse_scenarios('boxes_I0')[0].usd)"

conda deactivate 2>/dev/null || true
~/iniciar_isaac_jazzy.sh
```

*File → Open* con la ruta impresa, esperar a que cargue y presionar **Play**.
Una instancia nueva de Isaac por escena.

## Paso 3 — Nav2, provider y navigator (terminal 2)

```bash
cd ~/indoor
CONTAINER_NAME=vlmaps_eval docker/ros_jazzy/run.sh \
  ros2 launch semantic_nav_benchmark_launch vlmaps_eval.launch.py \
  object_name:=boxes condition:=I0 \
  targets_file:=$HOME/indoor/evaluation/manual_runs/boxes_I0_B.yaml \
  start_runner:=false
```

Para `dense`, añadir
`mapping_world_odom_file:=$HOME/indoor/evaluation/automation/dense/frames/boxes_I0_mapping_world_odom.yaml`.

Esperar a que Nav2 quede activo: mensaje `Managed nodes are active` de
`lifecycle_manager_navigation`.

## Paso 4 — Runner: los 4 episodios (terminal 3)

Se ejecuta dentro del mismo contenedor:

```bash
docker exec -it vlmaps_eval /entrypoint.sh \
  ros2 run semantic_nav_evaluation evaluation_runner --ros-args \
  -p use_sim_time:=true \
  -p scenario:=boxes_I0_manual_B \
  -p object_name:=boxes \
  -p condition:=I0 \
  -p position_filter:=ALL \
  -p positions_file:=$HOME/indoor/evaluation/config/boxes_positions.yaml \
  -p ground_truth_file:=$HOME/indoor/evaluation/config/boxes_ground_truth.yaml
```

`position_filter:=P1` ejecuta una sola posición. El runner hace todo solo; no
muevas el robot. Dura unos 5 minutos.

## Paso 5 — Ver el resultado

Cuando el runner del paso 4 termina, imprime
`Resultados: .../evaluation/automated_runs/boxes_I0_manual_B_<fecha>.csv`.
Si esa línea no apareció, no hay CSV y este paso no tiene nada que leer.

Mueve el CSV a tu carpeta y resúmelo:

```bash
cd ~/indoor
ls evaluation/automated_runs/boxes_I0_manual_B_*.csv || echo "Falta el paso 4"
mv evaluation/automated_runs/boxes_I0_manual_B_*.csv evaluation/manual_runs/

python3 - evaluation/manual_runs/boxes_I0_manual_B_*.csv <<'PY'
import csv, sys
rows = list(csv.DictReader(open(sys.argv[-1])))
det = [r for r in rows if r['detection_success'] == '1']
per = [r for r in det if r['target_correct'] == '1']
e2e = [r for r in per if r['goal_region_reached'] == '1']
for r in rows:
    print(r['position_id'], r['detection_success'], r['target_correct'] or '-',
          r['navigation_status'], r['goal_region_reached'])
n = len(rows)
print(f'deteccion {len(det)}/{n}  percepcion {len(per)}/{n}  e2e {len(e2e)}/{n}')
PY
```

Al terminar: `Ctrl+C` en la terminal 2 y cerrar Isaac.

---

# 6. Qué pasa en cada episodio

```text
pausa → teleport del robot a Pk → limpiar costmaps → play → 3 s
→ reset del objetivo → el provider publica el objetivo de VLMaps
→ el navigator envía la meta a Nav2 → el robot navega
→ el runner compara con el ground truth y escribe la fila
```

Con CLIPSeg es igual, salvo que el objetivo lo producen `clipseg_node` y
`semantic_localizer` a partir de la cámara en vivo.

---

# 7. Métricas

| Métrica | Definición (columnas del CSV) |
|---|---|
| Detección | `detection_success = 1` |
| Percepción correcta | detección y `target_correct = 1` |
| Éxito E2E estricto | percepción correcta y `goal_region_reached = 1` |
| Distancia al bbox | distancia 2D de la posición final del robot al bbox del objeto esperado, en episodios que navegaron |

Las tasas llevan intervalo de Wilson al 95 %. CLIPSeg y VLMaps se comparan con
McNemar exacto sobre los mismos episodios (objeto, condición, posición).

---

# 8. Obtener las métricas y las tablas

Se corre cuando las evaluaciones están `done`. No necesita Isaac ni ROS.

```bash
cd ~/indoor

# 1. Un CSV por método con las 236 filas
python3 tools/analysis/aggregate_vlmaps_results.py --protocol clipseg_rerun
for pp in upstream_post fov; do for m in sparse24 dense; do
  python3 tools/analysis/aggregate_vlmaps_results.py \
    --postprocess $pp --mapping-protocol $m --protocol A
  python3 tools/analysis/aggregate_vlmaps_results.py \
    --postprocess $pp --mapping-protocol $m --protocol B --b-reuse-a
done; done
for m in sparse24 dense; do   # merge2m, para la ablación
  python3 tools/analysis/aggregate_vlmaps_results.py --mapping-protocol $m --protocol A
  python3 tools/analysis/aggregate_vlmaps_results.py --mapping-protocol $m --protocol B --b-reuse-a
done

# 2. Costos: tiempos, VRAM, RAM y disco
for m in sparse24 dense; do
  python3 tools/analysis/compute_metrics.py --mapping-protocol $m
  for pp in upstream_post fov; do
    python3 tools/analysis/compute_metrics.py --postprocess $pp --mapping-protocol $m
  done
done

# 3. Tabla principal
python3 tools/analysis/paper_tables.py --variant upstream_post --with-fov \
  --out-dir evaluation/paper_tables_upstream_post

# 4. Ablación, diagnóstico 2D, asimetrías
python3 tools/analysis/paper_tables_extra.py \
  --out-dir evaluation/paper_tables_upstream_post
```

`fov` sparse24 solo se corrió en las 10 escenas I0, así que su agregado queda
con 40 episodios y no entra en las tablas. El diagnóstico 2D del paso 4 usa
entradas ya generadas; cómo regenerarlas está en REPLICATION.md, sección 10.

Para probar sin sobrescribir las tablas existentes, cambia `--out-dir` por una
carpeta nueva.

## Salidas

| Archivo | Contenido |
|---|---|
| `evaluation/paper_tables_upstream_post/paper_tables.md` / `.tex` | CLIPSeg frente a VLMaps por condición, Wilson, McNemar, distancia al bbox, costos |
| `.../paper_tables_extra.md` / `.tex` | Ablación, 2D por objeto, asimetrías |
| `.../paired_episodes.csv` | Una fila por episodio pareado |
| `.../cost_table.csv` | Costos |

Los episodios sueltos de la ruta manual (`evaluation/manual_runs/`) **no entran**
en estas tablas: la agregación solo lee las carpetas de resultados de la
sección 4.

---

# 9. Problemas frecuentes

| Síntoma | Qué hacer |
|---|---|
| `Driver/library version mismatch` | Reiniciar la máquina |
| `localize` falla con `text_tokens referenced before assignment` | No hay GPU visible; revisar la sección 2 |
| `localize` muere con `Segmentation fault` | Falta `OPENCV_FOR_THREADS_NUM=1` |
| El robot no se mueve en la evaluación | El payload del rover no se resolvió (REPLICATION.md, 8.1) |
| Nav2 no termina de activarse | Cerrar todo y volver a lanzar (REPLICATION.md, 8.4) |
| El orquestador dice `skip:done` | Ya está evaluado; ver sección 4 |
