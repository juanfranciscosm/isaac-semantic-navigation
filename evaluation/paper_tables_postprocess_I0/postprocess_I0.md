# VLMaps I0: post-procesos de la consulta

Celdas: detección / target_correct / E2E sobre 4 episodios (P1-P4). Regla de target del runner. `-` = variante no corrida.

## sparse24 · protocolo A

| objeto | merge2m | upstream_post | fov |
|---|---|---|---|
| boxes | 0/0/0 | 0/0/0 | 0/0/0 |
| cargo_vehicle | 0/0/0 | 0/0/0 | 0/0/0 |
| chair | 4/0/0 | 4/1/1 | 4/2/2 |
| computer | 0/0/0 | 0/0/0 | 0/0/0 |
| cylindrical_container | 0/0/0 | 0/0/0 | 0/0/0 |
| door | 4/2/2 | 4/0/0 | 4/0/0 |
| drinks_machine | 4/0/0 | 0/0/0 | 0/0/0 |
| electrical_panel | 0/0/0 | 0/0/0 | 0/0/0 |
| extinguisher | 0/0/0 | 0/0/0 | 0/0/0 |
| medical_bag | 4/0/0 | 4/2/2 | 3/2/2 |
| **total** | **16/2/2** (n=40) | **12/3/3** (n=40) | **11/4/4** (n=40) |

## sparse24 · protocolo B

| objeto | merge2m | upstream_post | fov |
|---|---|---|---|
| boxes | 4/4/3 | 4/3/3 | 4/3/3 |
| cargo_vehicle | 0/0/0 | 0/0/0 | 0/0/0 |
| chair | 4/0/0 | 4/1/1 | 4/2/2 |
| computer | 0/0/0 | 0/0/0 | 0/0/0 |
| cylindrical_container | 0/0/0 | 0/0/0 | 0/0/0 |
| door | 4/0/0 | 4/0/0 | 4/0/0 |
| drinks_machine | 4/0/0 | 0/0/0 | 0/0/0 |
| electrical_panel | 0/0/0 | 0/0/0 | 0/0/0 |
| extinguisher | 0/0/0 | 0/0/0 | 0/0/0 |
| medical_bag | 4/0/0 | 4/2/2 | 3/2/2 |
| **total** | **20/4/3** (n=40) | **16/6/6** (n=40) | **15/7/7** (n=40) |

## dense · protocolo A

| objeto | merge2m | upstream_post | fov |
|---|---|---|---|
| boxes | 0/0/0 | 0/0/0 | 0/0/0 |
| cargo_vehicle | 0/0/0 | 0/0/0 | 0/0/0 |
| chair | 4/0/0 | 4/0/0 | 4/2/2 |
| computer | 0/0/0 | 0/0/0 | 0/0/0 |
| cylindrical_container | 0/0/0 | 0/0/0 | 0/0/0 |
| door | 4/2/2 | 4/4/4 | 4/3/3 |
| drinks_machine | 4/3/3 | 4/4/3 | 4/4/3 |
| electrical_panel | 0/0/0 | 0/0/0 | 0/0/0 |
| extinguisher | 0/0/0 | 0/0/0 | 0/0/0 |
| medical_bag | 4/4/4 | 4/4/4 | 4/4/4 |
| **total** | **16/9/9** (n=40) | **16/12/11** (n=40) | **16/13/12** (n=40) |

## dense · protocolo B

| objeto | merge2m | upstream_post | fov |
|---|---|---|---|
| boxes | 4/1/0 | 4/1/1 | 4/3/2 |
| cargo_vehicle | 4/0/0 | 4/0/0 | 0/0/0 |
| chair | 4/0/0 | 4/0/0 | 4/2/2 |
| computer | 4/2/2 | 4/2/2 | 4/2/2 |
| cylindrical_container | 0/0/0 | 0/0/0 | 0/0/0 |
| door | 4/0/0 | 4/1/1 | 4/1/1 |
| drinks_machine | 4/3/3 | 4/4/0 | 1/1/0 |
| electrical_panel | 0/0/0 | 0/0/0 | 0/0/0 |
| extinguisher | 0/0/0 | 0/0/0 | 0/0/0 |
| medical_bag | 4/4/4 | 4/4/4 | 4/4/4 |
| **total** | **28/10/9** (n=40) | **28/12/8** (n=40) | **21/13/11** (n=40) |

