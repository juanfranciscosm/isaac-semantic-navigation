# Test 2D: LSeg frente a CLIPSeg con GT exacto

Para cada objeto se toman 3 vistas del mapeo dense de la escena I0, re-renderizadas en Isaac con la misma pose. Son las vistas con al menos 2000 px de GT y menor profundidad mediana del objeto. El GT sale de `/instance_segmentation`, con las instancias del objeto etiquetadas en memoria cuando el USD no trae etiqueta.

Celdas: % de los píxeles GT del objeto etiquetados como el objeto, en las 3 vistas, separados por " / ". Entre corchetes, el recall ponderado por píxeles.

| objeto | LSeg A [consulta, other] | LSeg B [nombre corto, other] | LSeg mp3dcat + nombres | CLIPSeg (prompt y umbral) |
|---|---|---|---|---|
| boxes | 0 / 0 / 0 [0] | 0 / 17 / 0 [1] | 0 / 17 / 0 [1] | 0 / 0 / 98 [64] |
| cargo_vehicle | 0 / 0 / 0 [0] | 0 / 0 / 0 [0] | 0 / 0 / 0 [0] | 86 / 34 / 50 [60] |
| chair | 96 / 96 / 95 [96] | 96 / 96 / 95 [96] | 94 / 95 / 92 [94] | 79 / 74 / 15 [63] |
| computer | 0 / 0 / 0 [0] | 0 / 18 / 0 [8] | 0 / 0 / 0 [0] | 92 / 91 / 85 [89] |
| cylindrical_container | 0 / 0 / 0 [0] | 0 / 0 / 0 [0] | 0 / 0 / 0 [0] | 27 / 0 / 29 [17] |
| door | 0 / 94 / 0 [77] | 0 / 100 / 0 [82] | 0 / 100 / 0 [82] | 0 / 92 / 0 [75] |
| drinks_machine | 0 / 0 / 0 [0] | 0 / 0 / 0 [0] | 0 / 0 / 0 [0] | 37 / 0 / 0 [21] |
| electrical_panel | 0 / 0 / 0 [0] | 0 / 0 / 0 [0] | 0 / 0 / 0 [0] | 0 / 0 / 0 [0] |
| extinguisher | 0 / 0 / 0 [0] | 0 / 0 / 0 [0] | 0 / 0 / 0 [0] | 0 / 0 / 0 [0] |
| medical_bag | 0 / 2 / 29 [6] | 0 / 2 / 29 [6] | 0 / 0 / 18 [4] | 88 / 25 / 87 [66] |

## Detalle por vista

| objeto | frame | px GT | prof. mediana (m) | consulta A | consulta B | LSeg vocab: clases en el GT | CLIPSeg prompt (umbral) | p mediana CLIPSeg en GT |
|---|---|---|---|---|---|---|---|---|
| boxes | 550 | 125512 | 0.793 | large stack of pink plastic crates on the bottom shelf | box | other 76 %; board_panel 10 %; ceiling 6 % | large stack of pink plastic crates on the bottom shelf (0.5) | 0.034 |
| boxes | 604 | 12673 | 1.199 | large stack of pink plastic crates on the bottom shelf | box | other 83 %; box 17 % | large stack of pink plastic crates on the bottom shelf (0.5) | 0.075 |
| boxes | 465 | 261419 | 1.796 | large stack of pink plastic crates on the bottom shelf | box | other 100 %; wall 0 % | large stack of pink plastic crates on the bottom shelf (0.5) | 0.835 |
| cargo_vehicle | 219 | 554337 | 0.898 | yellow forklift | forklift | other 100 %; wall 0 %; box 0 % | yellow forklift (0.5) | 0.923 |
| cargo_vehicle | 251 | 357641 | 1.075 | yellow forklift | forklift | other 100 % | yellow forklift (0.5) | 0.096 |
| cargo_vehicle | 250 | 502340 | 1.229 | yellow forklift | forklift | other 100 % | yellow forklift (0.5) | 0.552 |
| chair | 456 | 133497 | 1.326 | chair | chair | chair 94 %; floor 3 %; table 2 % | chair (0.7) | 0.925 |
| chair | 540 | 151012 | 1.39 | chair | chair | chair 95 %; floor 2 %; other 2 % | chair (0.7) | 0.869 |
| chair | 503 | 83213 | 1.963 | chair | chair | chair 92 %; floor 6 %; wall 2 % | chair (0.7) | 0.116 |
| computer | 498 | 58917 | 1.49 | office computer monitor screen | computer monitor | other 53 %; wall 28 %; tv_monitor 19 % | office computer monitor screen (0.7) | 0.937 |
| computer | 540 | 97612 | 1.498 | office computer monitor screen | computer monitor | tv_monitor 85 %; table 6 %; other 6 % | office computer monitor screen (0.7) | 0.942 |
| computer | 499 | 69714 | 1.712 | office computer monitor screen | computer monitor | other 54 %; tv_monitor 25 %; wall 21 % | office computer monitor screen (0.7) | 0.93 |
| cylindrical_container | 387 | 14852 | 3.605 | cylindrical container | cylindrical container | other 79 %; wall 21 % | cylindrical container (0.7) | 0.572 |
| cylindrical_container | 429 | 13214 | 3.62 | cylindrical container | cylindrical container | wall 57 %; other 43 % | cylindrical container (0.7) | 0.358 |
| cylindrical_container | 339 | 8111 | 3.636 | cylindrical container | cylindrical container | wall 72 %; other 28 % | cylindrical container (0.7) | 0.646 |
| door | 373 | 16976 | 1.469 | wood door | door | wall 95 %; other 4 %; box 1 % | wood door (0.7) | 0.398 |
| door | 540 | 134971 | 1.988 | wood door | door | door 100 %; wall 0 %; other 0 % | wood door (0.7) | 0.956 |
| door | 641 | 13292 | 2.0 | wood door | door | wall 76 %; other 24 % | wood door (0.7) | 0.185 |
| drinks_machine | 498 | 427488 | 1.562 | vending machine fridge | vending machine | tv_monitor 59 %; wall 29 %; shelving 10 % | vending machine fridge (0.7) | 0.661 |
| drinks_machine | 456 | 86546 | 1.907 | vending machine fridge | vending machine | wall 99 %; floor 1 %; other 0 % | vending machine fridge (0.7) | 0.0 |
| drinks_machine | 457 | 249391 | 2.465 | vending machine fridge | vending machine | wall 49 %; shelving 34 %; other 11 % | vending machine fridge (0.7) | 0.095 |
| electrical_panel | 655 | 55200 | 0.903 | electrical panel | electrical panel | wall 90 %; other 10 %; floor 0 % | electrical panel (0.7) | 0.162 |
| electrical_panel | 662 | 42665 | 1.0 | electrical panel | electrical panel | other 65 %; wall 35 % | electrical panel (0.7) | 0.029 |
| electrical_panel | 648 | 18437 | 2.612 | electrical panel | electrical panel | wall 94 %; other 6 % | electrical panel (0.7) | 0.178 |
| extinguisher | 116 | 5866 | 3.399 | extinguisher | extinguisher | other 100 % | extinguisher (0.7) | 0.397 |
| extinguisher | 177 | 5381 | 3.586 | extinguisher | extinguisher | other 97 %; wall 3 % | extinguisher (0.7) | 0.518 |
| extinguisher | 55 | 2085 | 4.267 | extinguisher | extinguisher | wall 87 %; other 13 % | extinguisher (0.7) | 0.213 |
| medical_bag | 374 | 106099 | 0.595 | medical bag | medical bag | box 72 %; other 27 %; wall 1 % | medical bag (0.7) | 0.843 |
| medical_bag | 373 | 85912 | 0.656 | medical bag | medical bag | box 93 %; other 6 %; wall 1 % | medical bag (0.7) | 0.663 |
| medical_bag | 641 | 49781 | 1.308 | medical bag | medical bag | box 71 %; medical bag 18 %; other 10 % | medical bag (0.7) | 0.871 |
