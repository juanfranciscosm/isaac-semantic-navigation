## Mapeo: dentro del bbox del GT (independiente de la consulta)

| Objeto | Instancias GT | Frames que ven el bbox (s24 → dense) | Vóxeles en el bbox (s24 → dense) | Norma mediana (s24 → dense) | Etiqueta ganadora s24 | Etiqueta ganadora dense |
|---|---|---|---|---|---|---|
| boxes | BottomShelfPinkCrates | 10 → 128 | 697 → 1994 | 7.11 → 13.80 | box 39% | other 58% |
| cargo_vehicle | Forklift+Forklift_01 | 4+10 → 156+149 | 2851 → 20710 | 2.9e-33/1.7e-11 → 14.00/13.40 | wall 75% / other 60% | other 75% / other 86% |
| chair | SM_Chair+SM_Chair_01 | 4+6 → 113+112 | 360 → 900 | 2.6e-07/1.2e-07 → 14.20/14.20 | wall 40% / other 44% | chair 70% / chair 82% |
| computer | SM_Computer_02b+SM_Computer_02b_01 | 5+6 → 109+111 | 417 → 642 | 2.9e-05/7.12 → 13.90/13.80 | chair 38% / wall 74% | wall 64% / tv_monitor 39% |
| cylindrical_container | SM_BarelPlastic_A_01+SM_BarelPlastic_A_03 | 8+8 → 102+101 | 452 → 976 | 1.5e-29/2.7e-16 → 13.60/13.80 | shelving 66% / shelving 56% | wall 40% / wall 49% |
| door | SM_DoorA_Door+SM_DoorA_Door_01 | 4+4 → 109+101 | 1431 → 2128 | 7.13/7.3e-07 → 14.10/14.10 | wall 49% / wall 93% | wall 50% / wall 51% |
| drinks_machine | SM_DrinksMachine_01 | 5 → 128 | 1906 → 4069 | 6.9e-13 → 14.10 | wall 55% | wall 50% |
| electrical_panel | SM_FuseBox_24 | 6 → 106 | 402 → 751 | 6.3e-16 → 14.30 | wall 100% | wall 100% |
| extinguisher | SM_FireExtinguisher_24 | 7 → 98 | 78 → 116 | 7.52 → 14.30 | wall 62% | other 73% |
| medical_bag | SM_MedicalBag_01a+SM_MedicalBag_01a_01 | 3+4 → 120+111 | 465 → 1418 | 6.74/7.6e-05 → 13.50/13.60 | door 80% / wall 71% | floor 37% / medical bag 42% |

## Localización y navegación (4 episodios por fila)

| Objeto | Prot. | Consulta | Mapeo | Positivos (en bbox) | Instancias | Detección | target_correct | goal_region | E2E | Dist. final al bbox, mediana (n) |
|---|---|---|---|---|---|---|---|---|---|---|
| boxes | A | large stack of pink plastic crates on the bottom shelf | sparse24 | 0 (0) | 0 | 0/4 | 0/4 | 0/4 | **0/4** | – (0) |
| boxes | A | large stack of pink plastic crates on the bottom shelf | dense | 0 (0) | 0 | 0/4 | 0/4 | 0/4 | **0/4** | – (0) |
| boxes | B | box | sparse24 | 849 (275) | 1 | 4/4 | 4/4 | 3/4 | **3/4** | 1.37 (4) |
| boxes | B | box | dense | 2014 (382) | 3 | 4/4 | 1/4 | 3/4 | **0/4** | 4.28 (4) |
| cargo_vehicle | A | yellow forklift | sparse24 | 0 (0) | 0 | 0/4 | 0/4 | 0/4 | **0/4** | – (0) |
| cargo_vehicle | A | yellow forklift | dense | 0 (0) | 0 | 0/4 | 0/4 | 0/4 | **0/4** | – (0) |
| cargo_vehicle | B | forklift | sparse24 | 0 (0) | 0 | 0/4 | 0/4 | 0/4 | **0/4** | – (0) |
| cargo_vehicle | B | forklift | dense | 107 (0) | 1 | 4/4 | 0/4 | 0/4 | **0/4** | 16.76 (4) |
| chair | A | chair | sparse24 | 864 (109) | 2 | 4/4 | 0/4 | 4/4 | **0/4** | 1.97 (4) |
| chair | A | chair | dense | 3730 (697) | 3 | 4/4 | 0/4 | 4/4 | **0/4** | 1.86 (4) |
| computer | A | office computer monitor screen | sparse24 | 0 (0) | 0 | 0/4 | 0/4 | 0/4 | **0/4** | – (0) |
| computer | A | office computer monitor screen | dense | 0 (0) | 0 | 0/4 | 0/4 | 0/4 | **0/4** | – (0) |
| computer | B | computer monitor | sparse24 | 0 (0) | 0 | 0/4 | 0/4 | 0/4 | **0/4** | – (0) |
| computer | B | computer monitor | dense | 140 (12) | 2 | 4/4 | 2/4 | 4/4 | **2/4** | 0.67 (4) |
| cylindrical_container | A | cylindrical container | sparse24 | 0 (0) | 0 | 0/4 | 0/4 | 0/4 | **0/4** | – (0) |
| cylindrical_container | A | cylindrical container | dense | 0 (0) | 0 | 0/4 | 0/4 | 0/4 | **0/4** | – (0) |
| door | A | wood door | sparse24 | 2974 (752) | 3 | 4/4 | 2/4 | 4/4 | **2/4** | 2.83 (4) |
| door | A | wood door | dense | 3443 (557) | 4 | 4/4 | 2/4 | 4/4 | **2/4** | 2.03 (4) |
| door | B | door | sparse24 | 2487 (479) | 1 | 4/4 | 0/4 | 4/4 | **0/4** | 3.40 (4) |
| door | B | door | dense | 7117 (779) | 6 | 4/4 | 0/4 | 4/4 | **0/4** | 2.55 (4) |
| drinks_machine | A | vending machine fridge | sparse24 | 21 (0) | 1 | 4/4 | 0/4 | 4/4 | **0/4** | 2.57 (4) |
| drinks_machine | A | vending machine fridge | dense | 276 (233) | 3 | 4/4 | 3/4 | 4/4 | **3/4** | 0.91 (4) |
| drinks_machine | B | vending machine | sparse24 | 19 (0) | 1 | 4/4 | 0/4 | 4/4 | **0/4** | 2.41 (4) |
| drinks_machine | B | vending machine | dense | 60 (29) | 2 | 4/4 | 3/4 | 4/4 | **3/4** | 0.83 (4) |
| electrical_panel | A | electrical panel | sparse24 | 0 (0) | 0 | 0/4 | 0/4 | 0/4 | **0/4** | – (0) |
| electrical_panel | A | electrical panel | dense | 0 (0) | 0 | 0/4 | 0/4 | 0/4 | **0/4** | – (0) |
| extinguisher | A | extinguisher | sparse24 | 0 (0) | 0 | 0/4 | 0/4 | 0/4 | **0/4** | – (0) |
| extinguisher | A | extinguisher | dense | 0 (0) | 0 | 0/4 | 0/4 | 0/4 | **0/4** | – (0) |
| medical_bag | A | medical bag | sparse24 | 283 (36) | 1 | 4/4 | 0/4 | 4/4 | **0/4** | 4.90 (4) |
| medical_bag | A | medical bag | dense | 667 (362) | 2 | 4/4 | 4/4 | 4/4 | **4/4** | 1.50 (4) |

| Total | Prot. | Mapeo | Episodios | Detección | target_correct | goal_region | E2E |
|---|---|---|---|---|---|---|---|
| | A | dense | 40 | 16 | 9 | 16 | **9** |
| | A | sparse24 | 40 | 16 | 2 | 16 | **2** |
| | B | dense | 20 | 20 | 6 | 15 | **5** |
| | B | sparse24 | 20 | 12 | 4 | 11 | **3** |

## Costo por escena (I0)

| Objeto | Captura min (s24 → dense) | Build min (s24 → dense) | Dataset GB (s24 → dense) | Mapa GB (s24 → dense) | VRAM build MiB (s24 → dense) | RAM build MiB (s24 → dense) | localize A s (s24 → dense) | eval A min (s24 → dense) |
|---|---|---|---|---|---|---|---|---|
| boxes | 2.6 → 39.3 | 2.1 → 9.7 | 0.11 → 3.19 | 0.25 → 1.00 | 6344 → 6344 | 5478 → 6340 | 7.8 → 8.7 | 5.4 → 5.9 |
| cargo_vehicle | 2.6 → 39.2 | 0.5 → 9.2 | 0.11 → 3.19 | 0.24 → 0.98 | 6344 → 6344 | 5638 → 7164 | 7.6 → 8.5 | 5.7 → 5.8 |
| chair | 2.8 → 39.3 | 0.6 → 9.5 | 0.11 → 3.20 | 0.25 → 1.06 | 6344 → 6344 | 5775 → 7216 | 7.7 → 8.2 | 5.1 → 3.9 |
| computer | 2.7 → 39.4 | 0.5 → 9.6 | 0.11 → 3.20 | 0.25 → 1.06 | 6344 → 6344 | 5524 → 7395 | 7.6 → 8.0 | 5.9 → 6.0 |
| cylindrical_container | 2.6 → 39.3 | 0.5 → 9.3 | 0.11 → 3.19 | 0.26 → 1.05 | 6344 → 6344 | 5703 → 7735 | 7.6 → 8.0 | 5.8 → 5.8 |
| door | 2.7 → 39.3 | 0.5 → 9.5 | 0.11 → 3.20 | 0.25 → 1.06 | 6344 → 6344 | 5462 → 7109 | 7.7 → 8.2 | 3.6 → 4.0 |
| drinks_machine | 2.7 → 39.3 | 0.5 → 9.4 | 0.11 → 3.20 | 0.25 → 1.06 | 6344 → 6344 | 5552 → 7325 | 8.9 → 8.1 | 4.7 → 5.2 |
| electrical_panel | 2.7 → 39.2 | 0.5 → 9.4 | 0.11 → 3.19 | 0.23 → 0.92 | 6344 → 6344 | 5706 → 7029 | 7.6 → 7.9 | 5.6 → 5.6 |
| extinguisher | 2.6 → 39.2 | 0.5 → 9.4 | 0.11 → 3.19 | 0.25 → 1.00 | 6344 → 6344 | 5543 → 7038 | 7.6 → 8.0 | 5.8 → 5.8 |
| medical_bag | 2.7 → 39.3 | 0.5 → 9.3 | 0.11 → 3.20 | 0.25 → 1.06 | 6344 → 6344 | 5794 → 7131 | 9.2 → 8.1 | 7.0 → 4.4 |
| **Suma 10 escenas** | 26.8 → 392.9 | 7.0 → 94.4 | 1.1 → 32.0 | 2.5 → 10.2 | | | | |
