# Replicar el benchmark VLMaps vs CLIPSeg desde cero

Esta guía lleva de una máquina vacía a las tablas finales:

- **CLIPSeg:** el rerun sobre los mismos episodios.
- **VLMaps:** con los mapeos `sparse24` y `dense`, y los protocolos de
  consulta A y B.

Está escrita para alguien que no conoce Isaac Sim a fondo. Cada paso
termina con una comprobación; si no sale lo esperado, mira la sección 8
(problemas conocidos) antes de seguir.

El detalle técnico de cada pieza está en `docs/AUTOMATION.md`. Aquí solo
va lo necesario para replicar.

## 0. Qué se va a montar

Son tres entornos en la misma máquina, que se hablan por ROS 2 (DDS) en la
red local del host:

| Pieza | Dónde corre | Para qué |
|---|---|---|
| **Isaac Sim 5.1.0** | Host, `~/isaacsim_5.1` | El simulador: almacén, robot Jackal, cámara RGB-D y física |
| **Contenedor `indoor-ros-jazzy`** | Docker (Ubuntu 24.04 + ROS 2 Jazzy) | Nav2, CLIPSeg, el localizador y el runner de evaluación |
| **Entorno conda `vlmaps`** | Host (Python 3.8) | Construir los mapas VLMaps y consultarlos |
| **Orquestador** (`tools/orchestrator/`) | Host (Python 3 del sistema) | Lanza todo lo anterior escena por escena, sin intervención |

No hace falta abrir la interfaz de Isaac. El orquestador lanza una instancia
nueva de Isaac sin ventana por cada escena y paso, carga el USD, le da Play,
hace el trabajo y la cierra.

**Las rutas están fijas:** el repo debe quedar en `~/indoor`, el fork de
VLMaps en `~/vlmaps_ws/vlmaps` e Isaac en `~/isaacsim_5.1`.

## 1. Requisitos

### Hardware (el de la corrida de referencia)

| | Referencia | Mínimo razonable |
|---|---|---|
| GPU | 1× RTX 3090, 24 GB | NVIDIA RTX con ≥ 12 GB. El pico medido es 7,7 GB en el build de VLMaps; Isaac usa unos 3,5 GB |
| RAM | 31 GB | 32 GB. El build denso llega a 7,7 GB e Isaac a 6,2 GB, aunque nunca corren a la vez |
| Disco libre | 1,2 TB | **~330 GB** para todo (detalle abajo) |
| CPU | 20 hilos | 8 o más |

| Concepto | Disco |
|---|---|
| Isaac Sim | 17 GB |
| Imagen Docker | 14 GB |
| Entorno conda | 6 GB |
| Checkpoint de LSeg | 3,1 GB |
| Datos sparse24 (59 escenas) | 21 GB |
| Datos dense (59 escenas) | 250 GB |
| Caché de assets de Isaac | ~10 GB |

### Software

- Ubuntu 22.04 (la referencia) o 24.04, de 64 bits. En 24.04 (la máquina
  del autor) hay diferencias y comprobaciones extra: **sección 11**.
- Driver NVIDIA reciente. La referencia usa 580.178.04 (CUDA 13.0).
  Comprueba con `nvidia-smi`.
- `git`, `unzip`, `python3` con `python3-yaml` y `python3-psutil`. Es el
  Python del sistema; el orquestador no usa conda.
- Docker y NVIDIA Container Toolkit, con tu usuario en el grupo `docker`.
- **Miniconda instalado en `~/miniconda3`.** `localize` llama a
  `~/miniconda3/envs/vlmaps/bin/python` con esa ruta fija. Con Anaconda en
  otra ruta, ver 11.4.
- **Internet durante todas las corridas:** las escenas cargan sus assets
  (almacén, estanterías, cajas) desde el S3 público de NVIDIA cada vez
  que se abren. Isaac los guarda en caché.

### Lo que necesita `sudo` (una sola vez, hazlo tú a mano)

Ninguna otra parte de esta guía usa `sudo`.

```bash
# Paquetes del sistema
sudo apt install git unzip python3-yaml python3-psutil

# Docker: sigue la guía oficial de docs.docker.com para Ubuntu (o
# `sudo apt install docker.io`). Después:
sudo usermod -aG docker $USER      # cierra sesión y vuelve a entrar

# NVIDIA Container Toolkit: sigue la guía oficial de NVIDIA ("Installing
# the NVIDIA Container Toolkit"), incluido
sudo nvidia-ctk runtime configure --runtime=docker
sudo systemctl restart docker
```

**Comprobación:**

```bash
docker run --rm --gpus all ubuntu nvidia-smi
```

Debe mostrar tu GPU. Si dice `could not select device driver`, falta el
Container Toolkit.

## 2. Descargas manuales

| Qué | De dónde | Dónde dejarlo |
|---|---|---|
| Isaac Sim 5.1.0 standalone para Linux: `isaac-sim-standalone-5.1.0-linux-x86_64.zip` (8,2 GB) | Página oficial de descargas de Isaac Sim (documentación de NVIDIA Isaac Sim → *Installation* → *Download Isaac Sim*), versión **5.1.0**. No uses otra versión | `~/Downloads/` |
| Este repositorio, rama `vlmaps-benchmark` | `git clone` (paso 3) | `~/indoor` |
| Fork de VLMaps, rama `jackal-vlmaps-benchmark` | `git clone` (paso 5) | `~/vlmaps_ws/vlmaps` |

Lo que se descarga solo la primera vez que se usa:

- **Checkpoint de LSeg**, `demo_e200.ckpt` (3,1 GB, Google Drive). Lo baja
  el fork en el primer build. Si Google Drive lo bloquea, bájalo a mano
  (paso 5.4).
- **Pesos de CLIP ViT-B/32**: van a `~/.cache/clip/`, en la primera
  consulta.
- **Pesos de CLIPSeg** (`CIDAS/clipseg-rd64-refined`, Hugging Face): van a
  `~/.cache/indoor_docker/huggingface`, en el primer `eval_clipseg`.
- **Assets de las escenas** (S3 de NVIDIA): van a
  `~/isaacsim_5.1_portable/`, cada vez que se abre una escena nueva.

## 3. El repositorio

```bash
git clone -b vlmaps-benchmark \
  https://github.com/juanfranciscosm/isaac-semantic-navigation.git ~/indoor
cd ~/indoor
```

**Importante: aparta los resultados de referencia.**
- El repo trae las salidas de la corrida de referencia: los `state.csv`
  con todo en `done`, los objetivos de VLMaps y los CSV de resultados.
- Si se quedan ahí, el orquestador saltaría todos los pasos, y `localize`
  se negaría a sobrescribir los objetivos.
- El script de abajo los **mueve** (no los borra) a
  `~/indoor_reference_results/<commit>/`, para que después puedas
  comparar tus resultados con los de referencia.
- Se niega a correr si la máquina ya tiene datasets de VLMaps, así que no
  puede estropear una corrida existente.

```bash
bash tools/replication/prepare_fresh_run.sh           # muestra qué movería
bash tools/replication/prepare_fresh_run.sh --apply   # lo mueve
```

**Comprobación:**

```bash
python3 tools/orchestrator/orchestrate.py --scenarios boxes_I0 --dry-run
```

Todos los pasos deben salir como `run`. Si alguno dice `skip:done`, no se
movieron los resultados.

Los symlinks `evaluation/benchmark_clipseg_results/*/*/scene/rover` vienen
en el repo y hacen falta (sección 8.1). Comprueba que existen:

```bash
find evaluation/benchmark_clipseg_results -name rover -type l | wc -l   # 53
```

## 4. Isaac Sim 5.1

### 4.1 Instalar

```bash
mkdir -p ~/isaacsim_5.1 && cd ~/isaacsim_5.1
unzip ~/Downloads/isaac-sim-standalone-5.1.0-linux-x86_64.zip
ln -s exts/isaacsim.examples.interactive/isaacsim/examples/interactive extension_examples
cp ~/indoor/tools/isaac/iniciar_isaac_jazzy.sh ~/
chmod +x ~/iniciar_isaac_jazzy.sh
```

- **`post_install.sh`:** no hace falta ejecutarlo. Solo crea ese symlink y
  un acceso directo de escritorio.
- **Varias versiones de Isaac:** si ya tienes otra instalación (por ejemplo
  6.x), no pasa nada. El lanzador aísla la configuración y las cachés de
  la 5.1 en `~/isaacsim_5.1_portable/`.

Qué hace el lanzador (`~/iniciar_isaac_jazzy.sh`). No hay que tocarlo,
salvo `ISAAC_ACTIVE_GPU` si tu GPU de render no es la 0:

- usa las librerías **ROS 2 Jazzy** internas del bridge de Isaac, aunque el
  host tenga Humble o no tenga ROS;
- activa `isaacsim.ros2.sim_control`, que da los servicios
  `/get_entity_state`, `/set_entity_state` y `/set_simulation_state` que
  usan el runner y la captura;
- elige la GPU 0;
- aísla las cachés en `~/isaacsim_5.1_portable/`.

### 4.2 Primer arranque (con ventana, una sola vez)

```bash
~/iniciar_isaac_jazzy.sh
```

**El primer arranque tarda bastante** (puede llegar a 10–20 min) porque
compila los shaders. Los
siguientes tardan unos 30 s. Cuando se abra la ventana:

1. *File → Open* y abre
   `~/indoor/src/isaac_indoor/isaac_description/isaac_description/warehouse_boxes_I0.usd`.
2. Espera a que se vean el almacén y las estanterías, porque los assets
   bajan del S3. Pulsa **Play**: el robot debe quedarse quieto en el suelo.
3. Cierra Isaac.

**Comprobación:** el log más reciente de
`~/isaacsim_5.1_portable/logs/Kit/Isaac-Sim Full/5.1/` menciona `jazzy` y
no `humble`:

```bash
grep -ril jazzy ~/isaacsim_5.1_portable/logs | tail -1
```

## 5. Entorno VLMaps (conda)

### 5.1 Clonar el fork en el commit fijado

```bash
mkdir -p ~/vlmaps_ws
git clone -b jackal-vlmaps-benchmark \
  https://github.com/juanfranciscosm/vlmaps.git ~/vlmaps_ws/vlmaps
cd ~/vlmaps_ws/vlmaps
git checkout -b jackal-local-paths bd5bb23
git am ~/indoor/tools/vlmaps_env/jackal-local-paths.patch
```

El parche cambia dos cosas: las rutas `/home/robotica-cidis/...` del autor
pasan a `$HOME`, y el script de build encuentra miniconda o anaconda.

**Comprobación:**

```bash
git log --oneline -2
```

Debe mostrar `chore: replace author-specific absolute paths...` encima de
`bd5bb23`.

### 5.2 Crear el entorno

```bash
cd ~/indoor
bash tools/vlmaps_env/install_vlmaps_env.sh
```

Tarda de 10 a 30 minutos, según la conexión. Es normal que diga
`WARNING: torch-encoding no se pudo instalar`: ese paquete necesita `nvcc`
y no se usa.

**Comprobación:** al final imprime `torch 1.13.1+cu117 ... available True`
y `VLMap import OK`.

### 5.3 Rutas de trabajo

No hace falta hacer nada aquí. El orquestador crea solo
`~/vlmaps_data_benchmark` (datasets sparse24),
`~/vlmaps_data_benchmark_dense` (datasets dense) y `~/vlmaps_build_root`
(un symlink temporal del build).

### 5.4 Checkpoint de LSeg, solo si la descarga automática falla

El primer build intenta bajarlo de Google Drive. Si falla, por cuota o por
un HTML en vez del archivo:

1. Bájalo con el navegador desde
   `https://drive.google.com/uc?id=1ayk6NXURI_vIPlym16f_RG3ffxBWHxvb`.
2. Déjalo en `~/vlmaps_ws/vlmaps/vlmaps/lseg/checkpoints/demo_e200.ckpt`.
3. Comprueba el md5:

```bash
md5sum ~/vlmaps_ws/vlmaps/vlmaps/lseg/checkpoints/demo_e200.ckpt
# d2a6698a9904c1e7f76aa4a5ae797db2  (3 095 944 292 bytes)
```

## 6. Contenedor ROS 2 Jazzy

```bash
cd ~/indoor
docker build -t indoor-ros-jazzy \
  --build-arg USER_NAME=$(id -un) --build-arg USER_UID=$(id -u) \
  --build-arg USER_GID=$(id -g) -f docker/ros_jazzy/Dockerfile .
docker/ros_jazzy/run.sh colcon build --symlink-install
```

- **Duración:** el `docker build` tarda de 20 a 40 min, según la
  conexión, y deja una imagen de unos 14 GB.
- **Contenido:** Nav2, `simulation_interfaces` y un venv de CLIPSeg con
  torch 2.5.1+cu124 y transformers < 5.
- **`colcon build`:** compila el workspace dentro del contenedor, sobre
  `~/indoor` montado en la misma ruta. Las carpetas `build/`, `install/` y
  `log/` quedan en el repo y git las ignora.

**Comprobación (opcional, con Isaac):** arranca Isaac con ventana, abre una
escena y dale Play. En otra terminal:

```bash
docker/ros_jazzy/run.sh ros2 topic list
```

Deben aparecer `/clock`, `/rgb`, `/depth`, `/tf` y `/instance_segmentation`.

## 7. Correr el benchmark

Todos los comandos van desde `~/indoor` con el Python del sistema.
Conviene dejarlos corriendo en una sesión `tmux` o `screen`, porque son
horas.

### Cómo funciona el orquestador

- **`--scenarios`:** acepta `all`, una lista (`boxes_I0,chair_O50`), un
  objeto (`boxes`) o una condición (`O50`). `extinguisher_O20` no tiene USD
  y se salta sola (`MISSING_SCENE`), así que hay 59 escenas y 236
  episodios (P1–P4).
- **Orden de ejecución:** va **paso por paso**: primero todas las
  capturas, luego todos los builds, y así. Nunca construye un mapa con
  Isaac abierto.
- **Reanudación:** el estado queda en `evaluation/automation/state.csv`
  (dense: `evaluation/automation/dense/state.csv`). Si cortas con Ctrl-C o
  se reinicia la máquina, vuelve a lanzar **el mismo comando**: salta lo
  que ya está `done`.
- **Reintentos:** cada paso tiene un reintento automático. Lo que quede
  `failed` se reintenta con el mismo comando más `--retry-failed`
  (sección 8.4).
- **Nunca sobrescribe** un dataset, un mapa ni un objetivo.
- **Simulación de prueba:** `--dry-run` muestra qué haría sin hacer nada.

### 7.1 Piloto: una escena (recomendado antes de lo largo)

```bash
python3 tools/orchestrator/orchestrate.py --scenarios boxes_I0 \
  --steps capture,build,localize_A,localize_B,eval_vlmaps_A,eval_vlmaps_B,eval_clipseg
```

Unos 30 minutos. Compara con la referencia en
`evaluation/automation/state.csv`, columna `detail`:

| Paso | Referencia (boxes_I0) |
|---|---|
| capture | `dev_xy` del orden de milímetros (referencia: 0,004 m) y `dev_yaw` ≈ 0,02° |
| localize_A | `NO_SEMANTIC_VOXELS`: el prompt largo no da vóxeles |
| localize_B | `query='box' voxels≈849 instances=1` (puede variar unos pocos vóxeles) |
| eval_vlmaps_A | 4 × `NO_DETECTION` |
| eval_vlmaps_B | 4 detecciones con objetivo correcto; P3 no llega a la meta (E2E 3/4) |
| eval_clipseg | 4 detecciones, 3 objetivos correctos (P3 no), E2E 3/4 |

No esperes una coincidencia exacta: la física y el muestreo aleatorio del
build introducen pequeñas diferencias. Sí deben coincidir el orden de
magnitud y el resultado por episodio en casi todos los casos.

### 7.2 VLMaps con mapeo `sparse24` (24 poses fijas del autor)

```bash
# A: prompt exacto de CLIPSeg (las 59 escenas)
python3 tools/orchestrator/orchestrate.py --scenarios all \
  --steps capture,build,localize_A,eval_vlmaps_A

# B: nombre corto, solo donde difiere de A (en el resto B = A)
python3 tools/orchestrator/orchestrate.py \
  --scenarios boxes,cargo_vehicle,computer,door,drinks_machine \
  --steps localize_B,eval_vlmaps_B
```

| Paso | Tiempo |
|---|---|
| Captura | 59 × 2,7 min |
| Build | 59 × 0,6 min |
| eval A | 59 × 5,5 min |
| eval B | 30 × 4,7 min |
| **Total** | **unas 11 h** |

### 7.3 CLIPSeg (rerun en esta máquina, mismo stack)

```bash
python3 tools/orchestrator/orchestrate.py --scenarios all --steps eval_clipseg
```

Son 59 × 8 min, **unas 8 h**. No depende del mapeo de VLMaps: se corre una
sola vez.

### 7.4 VLMaps con mapeo `dense` (696 poses: grilla de 2 m × 6 orientaciones)

```bash
python3 tools/orchestrator/orchestrate.py --mapping-protocol dense --scenarios all \
  --steps capture,build,localize_A,eval_vlmaps_A
python3 tools/orchestrator/orchestrate.py --mapping-protocol dense \
  --scenarios boxes,cargo_vehicle,computer,door,drinks_machine \
  --steps localize_B,eval_vlmaps_B
```

| Paso | Tiempo |
|---|---|
| Captura | 59 × 39 min |
| Build | 59 × 9,5 min |
| eval A | 59 × 5,2 min |
| eval B | 30 × 6,8 min |
| **Total** | **unas 57 h** |

Ocupa unos 250 GB.

### 7.4b Post-proceso de la consulta: `upstream_post` (principal) y `fov`

Desde el 2026-12-02, **la variante principal de VLMaps es `upstream_post`**.
Usa las funciones del VLMaps publicado (`get_pos`, `filter_small_objects`,
isla más cercana, punto más cercano del contorno + 0,8 m), sin la fusión a
2 m del script del autor. `merge2m`, que es lo que corren los comandos de
7.2 y 7.4, queda como resultado histórico y como fila de la tabla de
ablación.

Las variantes reutilizan los mapas de 7.2 y 7.4 y solo repiten la consulta
y la eval, cada una con su propio estado en
`evaluation/automation/<variante>/<mapeo>/`. Lanza siempre una cosa a la
vez, nunca en paralelo: hay un solo Isaac por dominio ROS.

```bash
O=tools/orchestrator/orchestrate.py
B=boxes,cargo_vehicle,computer,door,drinks_machine

# upstream_post: sparse24 y dense, A en las 59 escenas, B donde difiere de A
for m in sparse24 dense; do
  python3 $O --postprocess upstream_post --mapping-protocol $m --scenarios all --steps localize_A,eval_vlmaps_A
  python3 $O --postprocess upstream_post --mapping-protocol $m --scenarios $B --steps localize_B,eval_vlmaps_B
done

# fov, solo con dense. Primero, el depth del primer frame de cada episodio
# (sesión de Isaac aparte, misma escena y misma secuencia de teleport que
# el runner):
#   - I0 lo guarda la pasada normal;
#   - las demás condiciones, --depth-pass.
# Los archivos van a ~/vlmaps_data_diagnostics/start_frames/ (236 depth.npz).
python3 tools/orchestrator/start_frame_visibility.py --scenarios all
python3 tools/orchestrator/start_frame_visibility.py --depth-pass --scenarios all
python3 $O --postprocess fov --mapping-protocol dense --scenarios all --steps localize_A,eval_vlmaps_A
python3 $O --postprocess fov --mapping-protocol dense --scenarios $B --steps localize_B,eval_vlmaps_B
```

Las reglas de `fov` (tolerancia de profundidad 0,30 m, etc.) están en
`evaluation/automation/upstream_post/FOV_PROTOCOL.md` y no se ajustan.

| Bloque | Tiempo |
|---|---|
| upstream_post, sparse24 (59 A + 30 B) | ≈ 7 h |
| upstream_post, dense (59 A + 30 B) | ≈ 8 h |
| Sonda del primer frame (59 escenas) | ≈ 1,5 h |
| fov, dense (59 A + 30 B) | ≈ 8 h |

Si una eval falla, usa `--retry-failed` (7.5); el estado está en
`evaluation/automation/<variante>/<mapeo>/state.csv`.

El runner siempre escribe su CSV en `evaluation/automated_runs/`, y el
orquestador lo copia a la carpeta de resultados de su paso. Para dejar cada
CSV solo en su carpeta:

```bash
python3 tools/orchestrator/tidy_automated_runs.py --apply
```

Solo quita los CSV de nuestras corridas que tienen una copia idéntica
(nombre y md5) en su carpeta. Los del autor no los toca.

### 7.5 Reintentar lo que haya fallado

Al terminar cada bloque, revisa si quedó algo `failed`:

```bash
grep -h ",failed," evaluation/automation/state.csv evaluation/automation/dense/state.csv
```

Si hay algo, repite el comando de ese bloque añadiendo `--retry-failed`. La
causa suele estar en `evaluation/automation[/dense]/logs/<escena>/<paso>.log`;
mira la sección 8. Una escena rechazada por la regla de captura (8.3) no se
reintenta: es un resultado.

## 8. Problemas conocidos y cómo se resolvieron

Todos están resueltos dentro del orquestador. Están aquí para que
reconozcas los síntomas.

### 8.1 Payload del rover (`./rover/graphs_diff_drive.usd`)

- **Síntoma:** en evaluación, el robot no se mueve aunque Nav2 le mande
  velocidades. En el log de Isaac aparece
  `Could not open asset ... rover/graphs_diff_drive.usd`.
- **Causa:** los USD de escena (`evaluation/benchmark_clipseg_results/*/*/scene/`)
  cargan el grafo de conducción del Jackal con una ruta relativa,
  `./rover/...`, que solo existe en `src/.../isaac_description/rover/`.
- **Solución:** cada carpeta `scene/` tiene un symlink
  `rover -> .../isaac_description/rover`. Son 53 y vienen en el repo. Si
  copias el repo sin conservar symlinks (por ejemplo, con un zip),
  recréalos.
- **En la captura es al revés, a propósito:** se abre una copia del USD
  fuera de `scene/`, así que el payload **no** se resuelve, como en las
  capturas del autor. La captura solo teletransporta el robot y no
  necesita el grafo. El orquestador exige ver ese `Could not open asset`
  en el log de la captura (ver 8.3).

### 8.2 `base_link` guardado fuera de su sitio (8 escenas)

- **Escenas afectadas:** chair_I50, computer_I25, computer_I50,
  computer_O80, door_I50, drinks_machine_I25, drinks_machine_I50 y
  medical_bag_I50. Sus USD se guardaron con el robot ya movido a P1:
  `/World/jackal_basic/base_link` tiene un desplazamiento local de unos
  (2,8; −7,6) m y un giro de 37°.
- **Síntoma:** sin corrección, la captura de esas escenas se rechaza en la
  pose M006.
- **Solución (automática):** solo para la captura se usa una copia del USD
  con los atributos del robot iguales a los de la I0 de su familia. Es
  `tools/orchestrator/usd_capture_override.py`, que verifica que no cambia
  nada más: ni la luz ni los oclusores. La lista de escenas está en
  `config.CAPTURE_ROBOT_OVERRIDE_SCENES`.
- **La evaluación usa el USD original:** el runner teletransporta el robot
  a Pk y se verificó que queda en la pose correcta.
- **Ojo:** el override usa `~/isaacsim_5.1/python.sh` y la ruta
  `extscache/omni.usd.libs-1.0.1+69cbf6ad...` de `config.ISAAC_USD_LIBS`.
  Si tu zip trae otro hash, corrige esa línea.

### 8.3 Pose M006 y regla de aceptación de la captura

- **Causa:** en chair, computer, door, drinks_machine y medical_bag, la
  pose de mapeo M006 deja al robot dentro de la máquina expendedora, y la
  física lo expulsa unos 0,146 m con 35° de giro. Con el payload del rover
  resuelto, la expulsión es de 0,36 m y el script original abortaba.
- **Regla fijada para todas las escenas:** un frame se acepta si:
  - World←odom es constante (≤ 5 cm y ≤ 1°);
  - el desplazamiento respecto a la pose nominal es < 0,5 m;
  - la inclinación es < 10°.
- **Si una escena no cumple:** se rechaza sin reintento y su dataset se
  mueve a `~/vlmaps_data_rejected/`.
- **Esperado:** con 8.1 y 8.2 resueltos, no se rechaza ninguna. En la
  referencia, M006 queda a 0,146 m en esas familias. Las capturas dense
  no tienen M006, pero usan la misma regla.

### 8.4 DDS: Nav2 no termina de activarse

- **Síntoma:** un paso `eval_*` falla con `ERROR: el stack no quedó listo`.
  En `<escena>_<método>_stack.log` hay
  `failed to send response to /<nodo>/change_state (timeout)` y los nodos
  de Nav2 se quedan `inactive`.
- **Causa:** la respuesta de un servicio de lifecycle se pierde en Fast DDS
  y el `lifecycle_manager` espera para siempre. Es aleatorio; en la
  referencia pasó 3 veces en unos 170 arranques
  del stack.
- **Solución:** el reintento automático o `--retry-failed`. No hay que
  cambiar nada.

### 8.5 OpenCV con muchos hilos (segfault en `localize`)

- **Síntoma:** `localize_*` muere con `Segmentation fault`.
- **Causa:** OpenCV 4.1.2, la versión que fija el fork, falla en la
  versión paralela de `connectedComponentsWithStats` con muchos hilos (20
  en la referencia; funciona con 8 o menos).
- **Solución (automática):** el paso fija `OPENCV_FOR_THREADS_NUM=1`.
  Si corres a mano los scripts de diagnóstico de `tools/analysis/` en CPU
  (`CUDA_VISIBLE_DEVICES=`), usa además `OMP_NUM_THREADS=4`; los scripts
  llaman a `cv2.setNumThreads(0)`.

### 8.6 Otros que pueden aparecer

| Síntoma | Causa | Qué hacer |
|---|---|---|
| Isaac termina con `code=-11` al arrancar | Segfault esporádico de Isaac al iniciar | Nada: se reintenta solo |
| Isaac: `undefined symbol ..._get_type_hash` | El host tiene ROS Humble en `LD_LIBRARY_PATH` (por `~/.bashrc`) | El lanzador ya lo limpia; usa siempre `~/iniciar_isaac_jazzy.sh` |
| CSV de eval con solo la cabecera | El runner no vio un TF `odom→base_link` estable en 30 s | Reintento automático; pasó una vez en la referencia |
| `rosdep` aborta por `semantic_localizer/package.xml` | El e-mail del maintainer no es válido para rosdep | El Dockerfile ya lo excluye |
| CLIPSeg: `PyTorch was not found` | transformers ≥ 5 con torch 2.5 | El Dockerfile fija `transformers<5` |
| `import wandb` falla en el entorno vlmaps | sentry-sdk ≥ 2 | El instalador fija `sentry-sdk<2` |
| `vlmaps_vocabulary_labels.py` con `CUDA_VISIBLE_DEVICES=` falla en `text_tokens` | `get_text_feats` del fork no tiene rama CPU | Córrelo con la GPU visible |
| Muy lento la primera vez que se abre cada escena | Descarga de assets del S3 | Normal; luego queda en caché |

## 9. Dónde quedan los resultados

| Qué | Ruta |
|---|---|
| Estado, tiempos y logs por paso | `evaluation/automation/{state.csv,metrics.csv,logs/}` (dense: `evaluation/automation/dense/...`) |
| Datasets y mapas VLMaps | `~/vlmaps_data_benchmark/<escena>/` y `~/vlmaps_data_benchmark_dense/<escena>/` (`vlmap_cam/vlmaps_cam.h5df`) |
| Objetivos de VLMaps por escena | `evaluation/vlmaps_targets{,_dense}/{A,B}/<escena>.yaml` |
| CSV del runner por escena | `evaluation/vlmaps_results{,_dense}/{A,B}/<obj>/<cond>/csv/` y `evaluation/clipseg_rerun_results/<obj>/<cond>/csv/` |
| Variantes de post-proceso (`upstream_post`, `fov`) | `evaluation/vlmaps_{targets,results}_<variante>{,_dense}/` y `evaluation/automation/<variante>/<mapeo>/` |
| Depth del primer frame (entrada de `fov`) | `~/vlmaps_data_diagnostics/start_frames/` |
| Tablas del paper (upstream_post, ablación, 2D, asimetrías, costos) | `evaluation/paper_tables_upstream_post/` |
| Referencia del autor (CLIPSeg) | `evaluation/benchmark_clipseg_results/benchmark_clipseg_results.csv` (viene en el repo) |

## 10. Generar las tablas finales

Cuando todo esté `done`, corre en orden. Son segundos, CPU ligera.

```bash
cd ~/indoor

# 1. Un CSV por método, con las columnas del CSV de CLIPSeg del autor
python3 tools/analysis/aggregate_vlmaps_results.py --protocol A
python3 tools/analysis/aggregate_vlmaps_results.py --protocol B --b-reuse-a
python3 tools/analysis/aggregate_vlmaps_results.py --protocol A --mapping-protocol dense
python3 tools/analysis/aggregate_vlmaps_results.py --protocol B --b-reuse-a --mapping-protocol dense
python3 tools/analysis/aggregate_vlmaps_results.py --protocol clipseg_rerun

# 2. Costos por escena (tiempos, VRAM, RAM, disco)
python3 tools/analysis/compute_metrics.py
python3 tools/analysis/compute_metrics.py --mapping-protocol dense

# 3. Tablas del paper: CLIPSeg, VLMaps sparse24 y VLMaps dense por
#    condición; Wilson 95 %, McNemar pareada, distancia final al bbox y
#    costos. Markdown + LaTeX
python3 tools/analysis/paper_tables.py --out-dir evaluation/paper_tables
```

Las tablas de arriba son las de `merge2m` (históricas). Las del paper usan
`upstream_post` (7.4b):

```bash
# 4. Variantes: un CSV por variante, mapeo y protocolo
for pp in upstream_post fov; do for m in sparse24 dense; do
  python3 tools/analysis/aggregate_vlmaps_results.py --postprocess $pp --mapping-protocol $m --protocol A
  python3 tools/analysis/aggregate_vlmaps_results.py --postprocess $pp --mapping-protocol $m --protocol B --b-reuse-a
  python3 tools/analysis/compute_metrics.py --postprocess $pp --mapping-protocol $m
done; done
# (fov sparse24 solo tiene las 10 escenas I0; ese CSV queda con 40
#  episodios y no entra en las tablas)

# 5. Tabla principal: CLIPSeg (rerun) frente a VLMaps upstream_post,
#    sparse24 y dense, A y B, por condición. Incluye Wilson, McNemar,
#    distancia al bbox y costos
python3 tools/analysis/paper_tables.py --variant upstream_post --with-fov \
  --out-dir evaluation/paper_tables_upstream_post

# 6. Ablación merge2m / upstream_post / fov (dense), diagnóstico 2D LSeg
#    frente a CLIPSeg por objeto y asimetrías (ajuste por objeto de CLIPSeg)
python3 tools/analysis/paper_tables_extra.py \
  --out-dir evaluation/paper_tables_upstream_post
```

El diagnóstico 2D necesita antes sus entradas, que salen de una sesión de
Isaac y de los dos modelos:

```bash
python3 tools/orchestrator/dense_pose_render.py      # Isaac
(cd ~/vlmaps_ws/vlmaps && conda activate vlmaps && \
 python ~/indoor/tools/analysis/lseg_2d_probe.py lseg \
   --out-dir ~/indoor/evaluation/automation/diagnostics/lseg_2d_exact)
docker/ros_jazzy/run.sh /opt/clipseg_venv/bin/python \
  tools/orchestrator/container/clipseg_2d_probe.py \
  --out-dir evaluation/automation/diagnostics/lseg_2d_exact
python3 tools/analysis/lseg_2d_probe.py compose \
  --out-dir evaluation/automation/diagnostics/lseg_2d_exact
python3 tools/analysis/lseg_2d_table.py \
  --out-dir evaluation/automation/diagnostics/lseg_2d_exact
```

En 5 objetos (chair, computer, door, drinks_machine y medical_bag) el USD no
trae etiqueta semántica. `dense_pose_render.py` etiqueta sus prims GT solo
en memoria (`isaac_label_prims.py`), sin guardar el USD.

`--b-reuse-a` hace que, en los objetos donde B = A, el CSV de B use las
filas de A, que son idénticas por construcción.

Salida: `evaluation/paper_tables/paper_tables.md` y `paper_tables.tex`, más
los CSV intermedios.

### Comparar con la referencia

```bash
diff <(cut -d, -f1-8,13,26,35 ~/indoor_reference_results/*/evaluation/vlmaps_results/benchmark_vlmaps_results_A.csv) \
     <(cut -d, -f1-8,13,26,35 evaluation/vlmaps_results/benchmark_vlmaps_results_A.csv)
```

Las columnas de ese `diff` son: episodio, posición, escenario, objeto,
condición, inicio (x, y), detección, target_correct, navigation_status y
goal_region. Las distancias y los tiempos varían un poco entre corridas;
lo importante es que coincidan las tasas por condición de las tablas.

Cuánto puede variar CLIPSeg entre máquinas: la corrida del autor (su
máquina) y el rerun de referencia (otra máquina, mismo código, prompts y
episodios) coinciden en detección (4 frente a 5 episodios discordantes,
McNemar p = 1). En objetivos correctos el rerun acierta más (5 frente a 20
discordantes, p = 0,004), sobre todo en cylindrical_container,
electrical_panel y boxes, donde las máscaras de CLIPSeg salen algo distintas
y mueven el punto 3D cerca del borde de la caja del objeto. No se ha medido
la variabilidad entre dos corridas en la misma máquina.

## 11. Host Ubuntu 24.04 (la máquina del autor)

La corrida de referencia se hizo en un host Ubuntu 22.04. El autor usa
Ubuntu 24.04 con ROS 2 Jazzy instalado en el sistema. En ese host casi
todo es igual; esta sección dice qué cambia, qué no y qué comprobar de
más.

### 11.1 Resumen

| Tema | Host 22.04 (referencia) | Host 24.04 |
|---|---|---|
| Lanzador de Isaac (`~/iniciar_isaac_jazzy.sh`) | Fuerza las librerías Jazzy internas del bridge (Isaac cargaría Humble por defecto) | **Igual, sin cambios.** El bridge también usa sus librerías Jazzy internas (11.2) |
| Contenedor `indoor-ros-jazzy` | Necesario | **Sigue siendo necesario** para el orquestador (11.3) |
| ROS 2 Jazzy del sistema | No existe | Opcional; sirve para comprobaciones desde el host (11.7). El benchmark no lo usa |
| Python del host para el orquestador | 3.10 | 3.12. Mismos paquetes, instalados con `apt` (11.7) |
| Conda | `~/miniconda3` | `~/miniconda3` también. Si el autor usa `~/anaconda3`, ver 11.4 |
| Rutas `~/indoor`, `~/vlmaps_ws`, `~/vlmaps_data_benchmark`… | Vacías | **Probablemente ya existen con el trabajo del autor**: ver 11.5 antes de nada |
| GPU | Una (índice 0) | El autor usaba `activeGpu=1`; si hay dos GPU, ver 11.6 |
| Imagen Docker, entorno VLMaps, comandos del orquestador, tablas | — | Iguales: secciones 3–10 sin cambios |

### 11.2 El bridge de Isaac en 24.04: "Jazzy nativo" significa lo mismo que aquí

- **Por qué no puede usar el Jazzy del sistema:** Isaac Sim 5.1 trae su
  propio Python 3.11 (por eso los paquetes de `extscache` terminan en
  `cp311`). El `rclpy` de ROS 2 Jazzy del sistema está compilado para el
  Python 3.12 de Ubuntu 24.04, y Python 3.11 no puede cargarlo.
- **Lo que hace el bridge al arrancar:** primero busca el `rclpy` del
  sistema. Si no lo encuentra, carga el interno de Jazzy que trae
  `exts/isaacsim.ros2.bridge/jazzy/lib`. Es lo que pasa en la referencia y
  lo que debe pasar en 24.04.
- **El lanzador no cambia:**
  - fija `ROS_DISTRO=jazzy`;
  - quita `PYTHONPATH`;
  - quita `/opt/ros/...` de `LD_LIBRARY_PATH`, para que el Jazzy del
    sistema, si está cargado desde `~/.bashrc`, no se mezcle con el
    interno;
  - pone primero las librerías internas.

  En 24.04, forzar la distro es redundante, pero inofensivo, y deja las
  mismas librerías que en la referencia.
- **No hagas `source /opt/ros/jazzy/setup.bash` antes de lanzar Isaac.**
  El README del autor tampoco lo hace en su "Terminal 1".

**Comprobación:** después del primer arranque (4.2):

```bash
L="$(ls -t ~/isaacsim_5.1_portable/logs/Kit/Isaac-Sim\ Full/5.1/*.log | head -1)"
grep -E "Attempting to load internal rclpy for ROS Distro: jazzy|rclpy loaded" "$L"
grep -ci humble "$L"     # debe dar 0
```

Las dos primeras líneas deben aparecer, en ese orden.

### 11.3 ¿Hace falta el contenedor si el host ya tiene ROS 2 Jazzy?

**Sí, para el orquestador.**

- **Todo lo de ROS pasa por Docker:** cada paso de ROS (readiness,
  captura, Nav2, CLIPSeg, provider y runner) se lanza con
  `docker run indoor-ros-jazzy`, en `tools/orchestrator/ros_container.py`.
  El orquestador también lo usa para pararlo limpio (`docker kill -s INT`
  y `docker stop`).
- **No hay modo nativo:** usar el Jazzy del sistema exigiría cambiar ese
  código, y los resultados ya no saldrían del mismo entorno que la
  referencia.
- **No se pierde nada con el contenedor:** es Ubuntu 24.04 con ROS 2
  Jazzy de `apt`, es decir, la misma base que el host del autor. Además
  aísla el venv de CLIPSeg (`/opt/clipseg_venv`, con versiones fijadas)
  del Python del sistema.

**Qué sí puedes hacer con el Jazzy del sistema:**

- las comprobaciones de tópicos desde el host (11.7);
- el flujo manual del README (Terminales 1–6), en otro clon y fuera del
  benchmark.

**Qué no debes hacer:**

- **No compiles el clon del benchmark con el colcon del host.**
  `build/`, `install/` y `log/` de `~/indoor` los escribe el contenedor
  (montado en la misma ruta). Mezclar dos compilaciones en las mismas
  carpetas deja el workspace en un estado que nadie probó.
- **No dejes nodos ROS 2 del host corriendo durante el benchmark** (ver
  11.6, red y dominio).

### 11.4 Conda en `~/anaconda3`

El orquestador espera conda en `~/miniconda3`:

- `localize` usa `~/miniconda3/envs/vlmaps/bin/python`;
- los pasos del host añaden `~/miniconda3/bin` al `PATH`.

Los scripts de build activan `conda activate vlmaps` con ese nombre fijo.
Si tu conda está en `~/anaconda3`, tienes dos opciones:

- **Recomendado:** instala Miniconda en `~/miniconda3` (en la cuenta
  separada de 11.5) y crea allí el entorno con la sección 5.2.
- **Alternativa:** `ln -s ~/anaconda3 ~/miniconda3`. Solo si
  `~/miniconda3` no existe y si el entorno `vlmaps` que se va a crear no
  choca con uno tuyo (11.5).

El README del autor advierte que el Python de Anaconda (3.13) no sirve
para ROS. Por la misma razón, el orquestador debe correr con el Python del
sistema:

- ejecuta `conda deactivate` antes de lanzarlo, o usa `/usr/bin/python3`;
- en la cuenta del benchmark, `conda config --set auto_activate_base false`.

### 11.5 No pisar lo que ya existe en la máquina del autor

El benchmark usa rutas fijas bajo `$HOME`. En la máquina del autor es muy
probable que varias ya existan con su trabajo:

| Ruta | Qué pasaría |
|---|---|
| `~/indoor` (su clon de trabajo) | El benchmark necesita un clon nuevo en esa misma ruta |
| `~/vlmaps_ws/vlmaps` | Puede estar en otro commit o sin el parche (5.1) |
| `~/vlmaps_data_benchmark`, `~/vlmaps_build_root` | La captura falla porque el dataset ya existe (nunca sobrescribe) y `prepare_fresh_run.sh` se niega a correr |
| Entorno conda `vlmaps` | `install_vlmaps_env.sh` **reutiliza** un entorno existente con ese nombre y le cambia paquetes |
| `~/iniciar_isaac_jazzy.sh` | El `cp` de 4.1 lo sobrescribe |
| Isaac en `~/isaac-sim-standalone-5.1.0-linux-x86_64` | El orquestador busca `~/isaacsim_5.1` |

**Opción recomendada: una cuenta de Linux aparte** para el benchmark, por
ejemplo `bench`. Todas las rutas quedan bajo su `$HOME` y no se toca nada
del autor. Hace falta `sudo` una vez:

```bash
sudo adduser bench
sudo usermod -aG docker bench
```

Después, entra como `bench` (sesión nueva) y sigue la guía desde el paso 3,
con Miniconda en `/home/bench/miniconda3`.

**Isaac:** reutilizar la instalación del autor es posible, pero no es la
opción recomendada. Lo más simple es descomprimir el zip otra vez en
`/home/bench/isaacsim_5.1` (17 GB). Si se reutiliza:

- Haz `ln -s <instalación del autor> ~/isaacsim_5.1`, solo si es el mismo
  zip 5.1.0.
- La cuenta `bench` debe poder leer esa carpeta. Isaac escribe sus cachés
  y logs en `~/isaacsim_5.1_portable`, no en la instalación.
- Comprueba que existe la ruta que usa el override del robot (8.2):

  ```bash
  ls -d ~/isaacsim_5.1/extscache/omni.usd.libs-1.0.1+69cbf6ad*
  ```

**Alternativa, en la misma cuenta:** antes de empezar, renombra con `mv`
cada ruta de la tabla (por ejemplo `~/indoor` a `~/indoor_dev`). Renombra
también tu entorno conda: `conda rename -n vlmaps vlmaps_dev` (conda ≥ 23)
o clónalo y bórralo. Al terminar, deshaz los cambios. Es más propenso a
errores que la cuenta aparte.

En los dos casos, el primer arranque de Isaac vuelve a compilar shaders:
`~/isaacsim_5.1_portable` está vacío y no usa `~/.cache/ov`.

### 11.6 GPU, red y dominio ROS

#### Dos GPU (el autor usaba `--/renderer/activeGpu=1`)

- **Qué GPU usa cada pieza:**
  - Isaac renderiza en la GPU que indique `ISAAC_ACTIVE_GPU` (0 por
    defecto).
  - CLIPSeg (contenedor con `--gpus all`) y VLMaps (build y consulta)
    usan el dispositivo CUDA 0.
  - El orquestador no tiene opción para cambiar esto último sin tocar
    código.
- **Efecto en la medición de costos:**
  - La VRAM por proceso se mide bien: `nvidia-smi` por PID, en todas las
    GPU.
  - `gpu_total_used_peak_mib` lee **solo la primera GPU** de `nvidia-smi`.
  - Si Isaac y los modelos van en GPU distintas, los tiempos no son
    comparables con la referencia, que usó una sola GPU para todo.
- **Para costos comparables, pon todo en la misma GPU:**
  1. Mira el orden con `nvidia-smi -L`.
  2. Comprueba qué GPU ve CUDA como dispositivo 0. El orden de CUDA puede
     diferir del de `nvidia-smi`:

     ```bash
     ~/miniconda3/envs/vlmaps/bin/python -c "import torch; print(torch.cuda.get_device_name(0))"
     ```

  3. Lanza el orquestador con `ISAAC_ACTIVE_GPU=<índice de nvidia-smi de
     esa GPU>`.
  4. Anota en el reporte qué GPU se usó.
- **Si las dos GPU son iguales:** basta con que Isaac y CUDA 0 coincidan.
- **Para las tasas de acierto** (detección, objetivo, E2E) la GPU no
  importa.

#### Red y `ROS_DOMAIN_ID`

- **El dominio está fijo:** el contenedor corre con `--net=host` y
  `ROS_DOMAIN_ID=0`, igual que los Action Graphs de las escenas. Cambiar
  el dominio requeriría tocar los USD y el código; no está soportado.
- **Cualquier nodo ROS 2 en el dominio 0 entra en el grafo del
  benchmark,** ya sea en la misma máquina o en la misma red local:
  - las terminales manuales del README;
  - un `ros2 launch` olvidado;
  - en un laboratorio, otro PC o un Jackal real.

  Eso puede mezclar `/tf`, `/cmd_vel` o `/goal_pose`.
- **Antes de cada corrida larga:**
  - cierra todo lo de ROS 2 que hayas lanzado a mano;
  - si la red del laboratorio tiene otros equipos ROS 2 en el dominio 0,
    corre en una red sin ellos. Internet sigue siendo necesario por los
    assets del S3.

### 11.7 Comprobaciones adicionales en 24.04

Hazlas además de las de cada paso.

1. **Sistema y Python del host:**

   ```bash
   lsb_release -rs                      # 24.04
   which python3; python3 --version     # /usr/bin/python3, 3.12.x
   python3 -c "import yaml, psutil; print('ok')"
   ```

   - **Si falta algún paquete:** instálalo con
     `sudo apt install python3-yaml python3-psutil`. No uses
     `pip install` en el Python del sistema: Ubuntu 24.04 lo bloquea
     (PEP 668).
   - **Python 3.12:** el orquestador y los scripts de tablas solo usan la
     biblioteca estándar más `yaml` y `psutil`, y no importan módulos que
     Python 3.12 haya eliminado. Aun así, en la referencia corrieron con
     Python 3.10; el piloto (7.1) es la prueba real.

2. **Rutas libres:** debe salir vacío, o estás en la cuenta aparte de
   11.5:

   ```bash
   ls -d ~/indoor ~/vlmaps_ws ~/vlmaps_data_benchmark* ~/vlmaps_build_root \
         ~/iniciar_isaac_jazzy.sh 2>/dev/null
   conda env list | grep -w vlmaps
   ```

   Hazlo **antes** del paso 3.

3. **Conda en la ruta esperada,** después de 5.2:

   ```bash
   ls ~/miniconda3/envs/vlmaps/bin/python
   ```

4. **Bridge de Isaac:** las líneas de `rclpy` de 11.2, y `humble` 0.

5. **Tópicos vistos desde el Jazzy del sistema** (opcional; reemplaza la
   comprobación del paso 6). Con Isaac abierto con ventana, una escena
   cargada y Play:

   ```bash
   bash --norc -c 'source /opt/ros/jazzy/setup.bash
     export RMW_IMPLEMENTATION=rmw_fastrtps_cpp ROS_DOMAIN_ID=0
     ros2 topic list; timeout 5 ros2 topic hz /clock'
   ```

   - Deben aparecer `/clock`, `/rgb`, `/depth` y `/tf`, y `/clock` debe
     publicar.
   - Hazlo en una shell aparte y ciérrala después.
   - Si el host ve los tópicos y el contenedor no (paso 6), el problema
     está en Docker (`--net=host` o `--ipc=host`), no en Isaac.

6. **Grafo ROS limpio antes de cada corrida larga.** Con Isaac cerrado y
   sin el orquestador corriendo:

   ```bash
   bash --norc -c 'source /opt/ros/jazzy/setup.bash
     export RMW_IMPLEMENTATION=rmw_fastrtps_cpp ROS_DOMAIN_ID=0
     ros2 node list --no-daemon'
   ```

   Debe salir vacío. Si aparecen nodos, son del host o de otra máquina de
   la red (11.6).

7. **GPU:**
   - `docker run --rm --gpus all ubuntu nvidia-smi` debe ver la GPU;
   - si hay dos GPU, comprueba lo de 11.6 antes de medir costos.

8. **El piloto (7.1) es la comprobación decisiva.** Compara boxes_I0 con
   la tabla de referencia. Si coincide, el resto de la guía se aplica
   igual que en 22.04.
