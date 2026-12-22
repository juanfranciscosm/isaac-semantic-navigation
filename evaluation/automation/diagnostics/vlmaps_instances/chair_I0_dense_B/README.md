# chair_I0, protocolo B (`chair`, igual a A): ¿qué hay bajo cada instancia? (2026-11-30)

chair es `same_as_a`: la consulta B es `chair`, la misma que A, y B
reutiliza los targets de A (`evaluation/vlmaps_targets*/A/chair_I0.yaml`).
Esta carpeta cubre **dense**. sparse24 está en `../chair_I0_sparse24_B/`
y se resume al final.

## Método

Es el mismo de `../boxes_I0_dense_B/`:

- `tools/analysis/vlmaps_instance_attribution.py` rehace en CPU la
  localización del fork, con la indexación [`chair`, other] y
  `connected_components` + `merge_components` a 2,0 m, para obtener
  **todas** las instancias.
- `tools/analysis/vlmaps_instance_breakdown.py` asigna una etiqueta a cada
  vóxel de la instancia elegida.

| | CPU | localize |
|---|---|---|
| Vóxeles positivos | 3734 | 3730 |
| Componentes / instancias | 266 / 3 | 265 / 3 |

La diferencia viene de CLIP en fp32 (CPU) frente a fp16 (GPU).

**Prims.**

- Capa raíz de `warehouse_chair_I0.usd`, leída con `pxr.Sdf`, sin componer
  el stage:
  - `scene_layer_prims.yaml` (de `usd_layer_prims.py`).
  - `root_prims.yaml`: la hoja de cada cadena, con huella de ±0,6 m
    alrededor del translate. Es una huella aproximada: el translate es el
    pivote del asset, no su centro.
- `warehouse_layer_prims.yaml`, copiado de boxes: prims del
  Simple_Warehouse. La pared este (`SM_WallA_6M17`, `SM_WallA_6M18` y los
  pilares `SM_PillarPartA_9M*`) está en x = 9,41.
- Todos los props de la escena están en una franja junto a esa pared, con
  x de 6 a 7,6 e y de 4 a 13:

  | Prim | Posición (y) |
  |---|---|
  | `SM_MedicalBag_01a` | 4,2 |
  | `SM_DoorA_Door` | 5,8 |
  | `SM_Computer_02b_01` | 5,9 |
  | `SM_Chair_01` | 7,2 |
  | `SM_DrinksMachine_01` | 8,6 |
  | `SM_Computer_02b` | 10,0 |
  | `SM_Chair` | 10,7 |
  | `SM_DoorA_Door_01` | 12,6 |
  | `SM_MedicalBag_01a_01` | 13,0 |

- Las dos sillas del GT están separadas 3,9 m en y.

## Resultado (dense)

| Instancia | Vóxeles | Elegida en | Extensión World | Qué hay |
|---|---|---|---|---|
| 0 | 3679 | **P1–P4** | x de 5,0 a 9,45; y de 4,3 a 13,9 | **Las dos sillas, fusionadas con la pared este, el suelo y los props vecinos.** Detalle abajo. Imagen: `instance_0_frame_000205.png` |
| 1 | 45 | – | (−7,2; −12,1), z = 0 | Suelo, en el extremo sur. |
| 2 | 10 | – | (8,2; −12,1), z = 0 | Suelo, en el extremo sur. |

Desglose de la instancia 0 (`selected_breakdown.csv`):

| Etiqueta | Vóxeles | % |
|---|---|---|
| Pared este (x ≥ 9,0) | 1640 | 44,6 |
| Suelo (z ≤ 0,1) | 647 | 17,6 |
| **GT `SM_Chair_01`** | 508 | 13,8 |
| Resto: altura de mueble entre los props (x de 6,6 a 7,6), sin prim asignable | 460 | 12,5 |
| **GT `SM_Chair`** | 373 | 10,1 |
| `SM_DrinksMachine_01`, puertas y computador | 49 | 1,3 |

**Punto objetivo** (`selected_targets_world.csv`): (8,27; 9,39; 0,60) en
World, igual en los 4 episodios.

- Está a 1,89 m del bbox de `SM_Chair` y a 2,15 m del de `SM_Chair_01`, en
  distancia 2D.
- Cae entre las dos sillas, a 1,1–1,2 m hacia la pared, junto a la máquina
  de bebidas.

## Por qué

1. **LSeg etiqueta bien las sillas.** En dense, el 24 % de la instancia
   (881 vóxeles) cae dentro de los dos bbox del GT. Con el vocabulario
   completo, "chair" gana en el 70 % y el 82 % de sus vóxeles
   (`DENSE_I0.md`).
2. **La consulta de dos clases [`chair`, other] también marca la pared
   este:** 1640 vóxeles de ladrillo, más que las dos sillas juntas.
3. **`merge_components` fusiona de forma transitiva.** Une dos componentes
   si sus centros están a ≤ 2,0 m (union-find). Los vóxeles de pared cubren
   casi sin cortes la franja de y = 4,3 a 13,9 a lo largo de x = 9,4 (el
   hueco mayor es de 0,6 m) y hacen de puente: la
   silla sur, la pared, la máquina de bebidas y la silla norte quedan en
   **una sola instancia** de 9,7 m de largo.
4. **El punto objetivo es la mediana de todos los vóxeles de la
   instancia.**
   - En y cae entre las dos sillas.
   - En x lo desplaza hacia la pared el 45 % de vóxeles de pared.
   - El resultado queda fuera de los dos bbox.

   La meta está 0,8 m antes de ese punto, sobre la recta desde el inicio. El
   robot llega a la meta, pero a 1,86 m (mediana) del bbox más cercano.

## sparse24 (`../chair_I0_sparse24_B/`)

| Instancia | Vóxeles | Elegida en | Contenido |
|---|---|---|---|
| 0 | 860 | P1, P2, P4 | El mismo patrón: pared este 41,5 %, suelo 9,5 %, GT `SM_Chair` 9,9 % y `SM_Chair_01` 4,1 %, más computador, puertas y máquina de bebidas (20 %). x de 5,5 a 9,45; y de 5,3 a 12,5. Punto objetivo (8,01; 8,62), a 1,37 m de `SM_Chair_01` y a 2,39 m de `SM_Chair`. |
| 1 | 5 | P3 | 5 vóxeles de pared en (9,43; 13,57). Desde P3 esa instancia queda más cerca que la 0. |

## Alcance

Solo inspeccioné I0. En las otras 5 condiciones, chair detecta 4/4 y
acierta el objetivo 0/4 en los dos mapeos. Las instancias elegidas son
también una o dos grandes; por ejemplo, en dense I25 hay 3567 positivos y
siempre se elige la instancia 0. Es consistente con el mismo mecanismo,
pero no las atribuí vóxel a vóxel.
