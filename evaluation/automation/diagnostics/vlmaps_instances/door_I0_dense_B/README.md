# door_I0, protocolo B (`door`): ¿qué hay bajo cada instancia? (2026-11-30)

Esta carpeta cubre **dense**. sparse24 está en `../door_I0_sparse24_B/` y
se resume al final.

En A (`wood door`) el objetivo es correcto en 2 de 4 episodios en los dos
mapeos; en B, en 0 de 4.

## Método

Es el mismo de `../boxes_I0_dense_B/` y `../chair_I0_dense_B/`:

- Reproducción en CPU de la localización del fork, con
  `vlmaps_instance_attribution.py`.
- Desglose de la instancia elegida, con `vlmaps_instance_breakdown.py`.
- Prims de la capa raíz de `warehouse_door_I0.usd`, en `root_prims.yaml` y
  `scene_layer_prims.yaml`. Los props son los mismos que en chair_I0, todos
  junto a la pared este (x = 9,41).
- Las dos puertas del GT (`SM_DoorA_Door` con y de 4,8 a 5,8, y
  `SM_DoorA_Door_01` con y de 11,7 a 12,6) son paneles delgados en
  x = 7,24–7,30, separados 5,9 m.

| | CPU | localize |
|---|---|---|
| Vóxeles positivos | 7127 | 7117 |
| Componentes / instancias | 433 / 6 | 433 / 6 |

## Resultado (dense)

| Instancia | Vóxeles | Elegida en | Extensión World | Qué hay |
|---|---|---|---|---|
| 0 | 606 | – | x de −10,4 a −8,8; y de 12,5 a 16,1; z hasta 3,25 | Pared oeste: ladrillo, un pilar y una tubería (falso positivo). Imagen: `instance_0_frame_000609.png` |
| 1 | 29 | – | (−9,1; −2,8) | Pared oeste (falso positivo). |
| 2 | 1337 | – | x de −10,4 a −8,8; y de −12,2 a −7,1 | Pared oeste, mitad sur: ladrillo y un pilar (falso positivo). Imagen: `instance_2_frame_000075.png` |
| 3 | 3600 | **P1–P4** | x de 4,8 a 9,45; y de 1,3 a 16,4; z hasta 3,4 | **Las dos puertas, fusionadas con toda la pared este, el suelo y la máquina de bebidas.** Detalle abajo. Imagen: `instance_3_frame_000474.png` |
| 4 | 1554 | – | x de 7,1 a 9,45; y de −12,2 a −0,9 | Pared este, mitad sur, sin puertas (falso positivo). |
| 5 | 1 | – | (2,05; −11,2) | Suelo. |

Desglose de la instancia 3 (`selected_breakdown.csv`):

| Etiqueta | Vóxeles | % |
|---|---|---|
| Pared este y pilares (x ≥ 9,0) | 1941 | 53,9 |
| **GT `SM_DoorA_Door`** | 604 | 16,8 |
| Suelo (z ≤ 0,1) | 567 | 15,8 |
| **GT `SM_DoorA_Door_01`** | 209 | 5,8 |
| `SM_DrinksMachine_01`: el frente de la máquina | 195 | 5,4 |
| Sillas, maletines, otros | 84 | 2,3 |

**Punto objetivo** (`selected_targets_world.csv`): (8,06; 7,34; 1,25) en
World, igual en los 4 episodios.

- Está a 1,75 m del bbox de `SM_DoorA_Door` y a 4,38 m del de
  `SM_DoorA_Door_01`.
- Cae en la pared, entre la puerta sur y la máquina de bebidas.

**Imagen** (`instance_3_frame_000474.png`, vista frontal de la pared este):
los vóxeles rojos cubren las dos puertas, el ladrillo blanco por encima y
entre ellas, los dos pilares y la parte superior de la máquina de bebidas.

## Por qué

Es el mismo mecanismo que en chair:

1. `door` contra "other" marca toda la pared de ladrillo.
   - Más de la mitad de la instancia es pared.
   - Hay 3 instancias más que son solo pared, sin ninguna puerta
     (0, 2 y 4).
2. La pared es continua: en y de 1,3 a 16,4, el hueco mayor es de 1,0 m.
   Por eso la fusión transitiva a 2,0 m une las dos puertas en una sola
   instancia de 15 m.
3. La mediana de esa instancia cae en la pared, entre las puertas. La meta
   está a 0,8 m de ese punto. El robot llega a la meta (goal_region 4/4),
   pero termina a 2,55 m (mediana) del bbox.

**Por qué A acierta 2/4.**

- Con `wood door` hay la mitad de positivos: 3443 en dense, frente a 7117
  con `door`.
- En dense los 4 episodios eligen una instancia cuya mediana cae en
  (7,49; 5,93), a unos 0,2 m de la puerta sur.
- Cuenta como correcta en P1 y P2. En P3 y P4 el runner espera la otra
  puerta.
- No desglosé esa instancia de A.

## sparse24 (`../door_I0_sparse24_B/`)

| Instancia | Vóxeles | Elegida en | Contenido |
|---|---|---|---|
| 0 (única) | 2489 | P1–P4 | Pared este 55,8 %, GT `SM_DoorA_Door` 18,4 %, suelo 17,7 %, maletín `SM_MedicalBag_01a` 5,3 %, GT `SM_DoorA_Door_01` 1,4 %. x de 4,0 a 9,45; y de 2,6 a 14,3. Punto objetivo (8,58; 4,33), a 1,38 m de `SM_DoorA_Door`. |

## Alcance

Solo inspeccioné I0. En dense B, door acierta el objetivo 0/4 en las 6
condiciones, siempre con 5 a 7 instancias y 5000 a 7100 positivos. Es
consistente con el mismo mecanismo, pero no lo atribuí vóxel a vóxel.
