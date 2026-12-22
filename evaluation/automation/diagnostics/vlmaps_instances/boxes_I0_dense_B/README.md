# boxes_I0, dense, protocolo B (`box`): ¿qué hay bajo cada instancia? (2026-11-27)

## Método

**Reproducción de la localización.** `tools/analysis/vlmaps_instance_attribution.py`
rehace en CPU la localización de `vlmaps_localize.py`: indexación
[`box`, other] y `connected_components` + `merge_components` del fork.
Así se obtienen las **3** instancias; el YAML de targets solo guarda las
seleccionadas.

| | CPU | localize |
|---|---|---|
| Vóxeles positivos | 2018 | 2014 |
| Componentes / instancias | 146 / 3 | 146 / 3 |

Los 4 vóxeles de diferencia vienen de CLIP en fp32 (CPU) frente a fp16
(GPU) y caen en la instancia 2. La instancia 1 tiene 381 vóxeles en ambos.

**Prims.**

- Sin componer el stage, para no resolver assets ni tocar la caché de
  Omniverse:
  - Capa raíz de la escena: `root_prims.yaml`.
  - `warehouse.usd` de Simple_Warehouse, la copia en la caché aislada de
    Isaac 5.1 (`~/isaacsim_5.1_portable/xdg_cache/...`), solo lectura.
  - Posiciones World de sus 452 prims con translate, compuestas con sus
    ancestros dentro de la capa, en `warehouse_layer_prims.yaml`
    (`tools/analysis/usd_layer_prims.py`). La escena coloca `warehouse.usd`
    en la identidad.
- El GT del objetivo apunta a `/World/Warehouse_Empty_small_realtime/KLT_Bins`.
  Su bbox (`BottomShelfPinkCrates`) cubre solo la pila del estante
  inferior.

**Imagen.** Para cada instancia se guarda el frame del dataset que ve más
vóxeles suyos (z-test con el depth, 10 cm), con los vóxeles en rojo y una
copia `_raw`.

## Resultado

| Instancia | Vóxeles | Elegida en | Centro World | Qué hay |
|---|---|---|---|---|
| 0 | 2 | – | (−0,28; 17,79; 3,0) | **Falso positivo en la pared:** `SM_WallA_3M13`, la pared norte, a z = 3 m. Nunca se elige. |
| 1 | 381 | **P1, P2, P4** | (−5,62; 13,73; 0,55) | **Un objeto real:** otra pila de cajas plásticas rosadas sobre un palé en un carro con ruedas, en el pasillo abierto. Prims: `SM_PushcartA_02_22`, encima `SM_PaletteA_360` (z = 0,36) y unas **38 cajas `/Root/KLT_Bins/SmallKLT_Visual_*`** (96, 118, 127–160), apiladas a z = 0,66–1,05. Son hijas del **mismo prim `KLT_Bins`** que el objetivo. El 100 % de los vóxeles está a ≤ 0,92 m del centro del carro, con z de 0,25 a 1,10 m; el 77 % está de la superficie del palé hacia arriba. Imagen: `instance_1_frame_000664.png` |
| 2 | 1635 | P3 | (−9,70; 10,11; 0,85) | **El objetivo más el resto del mismo rack.** 382 vóxeles (23 %) caen dentro del bbox del GT, sobre las cajas KLT del estante inferior. El resto se extiende 10,8 m a lo largo del rack (x de −10,4 a −8,7; y de 5,7 a 16,5): cajas KLT del estante medio, cajas de cartón (`SM_CardBoxA_02`, `SM_CardBoxC_01`, `SM_CardBoxD_02`), palés y vigas de estantes altos (528 vóxeles a más de 1,5 m) y algo de suelo (51). Imagen: `instance_2_frame_000308.png` |

## Lectura

El fallo de P1, P2 y P4 **no es un falso positivo de pared, estante o
suelo**:

- VLMaps encuentra, correctamente, otra pila de cajas rosadas del mismo
  asset, que en el GT no es el objetivo.
- Desde esas tres posiciones esa pila está más cerca que el estante, y la
  regla de elegir la instancia más cercana se queda con ella.

Con sparse24 no había positivos en esa pila: la única instancia era la del
rack.

**Contraste con CLIPSeg.** El prompt A de CLIPSeg ("large stack of pink
plastic crates on the bottom shelf") desambigua justamente por "on the
bottom shelf". El nombre corto `box` del protocolo B no puede hacerlo. En
el protocolo A, VLMaps da 0 vóxeles en los dos mapeos.

Los falsos positivos genuinos son pocos:

- los 2 vóxeles de pared;
- la parte de la instancia 2 sobre palés y estantes altos.

Esta última no cambia la selección, porque la instancia sigue cubriendo el
objetivo.
