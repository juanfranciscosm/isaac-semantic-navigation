# CLIPSeg vs VLMaps: 236 episodios pareados (59 escenas)

`goal_region_reached` se mide contra la meta publicada por cada método (tolerancia 0,25 m), no contra el objeto. La distancia final al bbox del GT (2D, instancia esperada) compara dónde se detiene el robot.


## Detección (IC Wilson 95 %)

| Grupo | n | CLIPSeg_autor | CLIPSeg_rerun | VLMaps_A | VLMaps_B |
|---|---|---|---|---|---|
| Global | 236 | 84.3 % [79.1, 88.4] | 84.7 % [79.6, 88.8] | 35.6 % [29.8, 41.9] | 50.8 % [44.5, 57.2] |
| I0 | 40 | 95.0 % [83.5, 98.6] | 95.0 % [83.5, 98.6] | 40.0 % [26.3, 55.4] | 50.0 % [35.2, 64.8] |
| I25 | 40 | 95.0 % [83.5, 98.6] | 90.0 % [76.9, 96.0] | 40.0 % [26.3, 55.4] | 50.0 % [35.2, 64.8] |
| I50 | 40 | 92.5 % [80.1, 97.4] | 87.5 % [73.9, 94.5] | 40.0 % [26.3, 55.4] | 60.0 % [44.6, 73.7] |
| O20 | 36 | 97.2 % [85.8, 99.5] | 97.2 % [85.8, 99.5] | 44.4 % [29.5, 60.4] | 66.7 % [50.3, 79.8] |
| O50 | 40 | 72.5 % [57.2, 83.9] | 75.0 % [59.8, 85.8] | 30.0 % [18.1, 45.4] | 50.0 % [35.2, 64.8] |
| O80 | 40 | 55.0 % [39.8, 69.3] | 65.0 % [49.5, 77.9] | 20.0 % [10.5, 34.8] | 30.0 % [18.1, 45.4] |

### McNemar exacta, Detección

| Grupo | Par | solo 1.º | solo 2.º | p |
|---|---|---|---|---|
| Global | CLIPSeg_autor vs CLIPSeg_rerun | 4 | 5 | 1 |
| Global | CLIPSeg_autor vs VLMaps_A | 124 | 9 | 5.382e-27 |
| Global | CLIPSeg_autor vs VLMaps_B | 89 | 10 | 5.521e-17 |
| Global | CLIPSeg_rerun vs VLMaps_A | 126 | 10 | 1.059e-26 |
| Global | CLIPSeg_rerun vs VLMaps_B | 91 | 11 | 7.967e-17 |
| Global | VLMaps_A vs VLMaps_B | 0 | 36 | 2.91e-11 |
| I0 | CLIPSeg_autor vs CLIPSeg_rerun | 0 | 0 | 1 |
| I0 | CLIPSeg_autor vs VLMaps_A | 22 | 0 | 4.768e-07 |
| I0 | CLIPSeg_autor vs VLMaps_B | 18 | 0 | 7.629e-06 |
| I0 | CLIPSeg_rerun vs VLMaps_A | 22 | 0 | 4.768e-07 |
| I0 | CLIPSeg_rerun vs VLMaps_B | 18 | 0 | 7.629e-06 |
| I0 | VLMaps_A vs VLMaps_B | 0 | 4 | 0.125 |
| I25 | CLIPSeg_autor vs CLIPSeg_rerun | 2 | 0 | 0.5 |
| I25 | CLIPSeg_autor vs VLMaps_A | 22 | 0 | 4.768e-07 |
| I25 | CLIPSeg_autor vs VLMaps_B | 18 | 0 | 7.629e-06 |
| I25 | CLIPSeg_rerun vs VLMaps_A | 21 | 1 | 1.097e-05 |
| I25 | CLIPSeg_rerun vs VLMaps_B | 17 | 1 | 0.000145 |
| I25 | VLMaps_A vs VLMaps_B | 0 | 4 | 0.125 |
| I50 | CLIPSeg_autor vs CLIPSeg_rerun | 2 | 0 | 0.5 |
| I50 | CLIPSeg_autor vs VLMaps_A | 21 | 0 | 9.537e-07 |
| I50 | CLIPSeg_autor vs VLMaps_B | 13 | 0 | 0.0002441 |
| I50 | CLIPSeg_rerun vs VLMaps_A | 20 | 1 | 2.098e-05 |
| I50 | CLIPSeg_rerun vs VLMaps_B | 12 | 1 | 0.003418 |
| I50 | VLMaps_A vs VLMaps_B | 0 | 8 | 0.007812 |
| O20 | CLIPSeg_autor vs CLIPSeg_rerun | 0 | 0 | 1 |
| O20 | CLIPSeg_autor vs VLMaps_A | 20 | 1 | 2.098e-05 |
| O20 | CLIPSeg_autor vs VLMaps_B | 12 | 1 | 0.003418 |
| O20 | CLIPSeg_rerun vs VLMaps_A | 20 | 1 | 2.098e-05 |
| O20 | CLIPSeg_rerun vs VLMaps_B | 12 | 1 | 0.003418 |
| O20 | VLMaps_A vs VLMaps_B | 0 | 8 | 0.007812 |
| O50 | CLIPSeg_autor vs CLIPSeg_rerun | 0 | 1 | 1 |
| O50 | CLIPSeg_autor vs VLMaps_A | 20 | 3 | 0.0004883 |
| O50 | CLIPSeg_autor vs VLMaps_B | 13 | 4 | 0.04904 |
| O50 | CLIPSeg_rerun vs VLMaps_A | 21 | 3 | 0.0002772 |
| O50 | CLIPSeg_rerun vs VLMaps_B | 14 | 4 | 0.03088 |
| O50 | VLMaps_A vs VLMaps_B | 0 | 8 | 0.007812 |
| O80 | CLIPSeg_autor vs CLIPSeg_rerun | 0 | 4 | 0.125 |
| O80 | CLIPSeg_autor vs VLMaps_A | 19 | 5 | 0.006611 |
| O80 | CLIPSeg_autor vs VLMaps_B | 15 | 5 | 0.04139 |
| O80 | CLIPSeg_rerun vs VLMaps_A | 22 | 4 | 0.0005335 |
| O80 | CLIPSeg_rerun vs VLMaps_B | 18 | 4 | 0.004344 |
| O80 | VLMaps_A vs VLMaps_B | 0 | 4 | 0.125 |

## Percepción correcta (IC Wilson 95 %)

| Grupo | n | CLIPSeg_autor | CLIPSeg_rerun | VLMaps_A | VLMaps_B |
|---|---|---|---|---|---|
| Global | 236 | 66.9 % [60.7, 72.6] | 73.3 % [67.3, 78.5] | 5.9 % [3.6, 9.7] | 15.3 % [11.2, 20.4] |
| I0 | 40 | 85.0 % [70.9, 92.9] | 87.5 % [73.9, 94.5] | 5.0 % [1.4, 16.5] | 10.0 % [4.0, 23.1] |
| I25 | 40 | 87.5 % [73.9, 94.5] | 80.0 % [65.2, 89.5] | 10.0 % [4.0, 23.1] | 15.0 % [7.1, 29.1] |
| I50 | 40 | 77.5 % [62.5, 87.7] | 85.0 % [70.9, 92.9] | 10.0 % [4.0, 23.1] | 20.0 % [10.5, 34.8] |
| O20 | 36 | 83.3 % [68.1, 92.1] | 91.7 % [78.2, 97.1] | 5.6 % [1.5, 18.1] | 16.7 % [7.9, 31.9] |
| O50 | 40 | 45.0 % [30.7, 60.2] | 55.0 % [39.8, 69.3] | 5.0 % [1.4, 16.5] | 20.0 % [10.5, 34.8] |
| O80 | 40 | 25.0 % [14.2, 40.2] | 42.5 % [28.5, 57.8] | 0.0 % [0.0, 8.8] | 10.0 % [4.0, 23.1] |

### McNemar exacta, Percepción correcta

| Grupo | Par | solo 1.º | solo 2.º | p |
|---|---|---|---|---|
| Global | CLIPSeg_autor vs CLIPSeg_rerun | 5 | 20 | 0.004077 |
| Global | CLIPSeg_autor vs VLMaps_A | 144 | 0 | 8.968e-44 |
| Global | CLIPSeg_autor vs VLMaps_B | 132 | 10 | 2.575e-28 |
| Global | CLIPSeg_rerun vs VLMaps_A | 160 | 1 | 1.108e-46 |
| Global | CLIPSeg_rerun vs VLMaps_B | 144 | 7 | 2.27e-34 |
| Global | VLMaps_A vs VLMaps_B | 6 | 28 | 0.0001951 |
| I0 | CLIPSeg_autor vs CLIPSeg_rerun | 0 | 1 | 1 |
| I0 | CLIPSeg_autor vs VLMaps_A | 32 | 0 | 4.657e-10 |
| I0 | CLIPSeg_autor vs VLMaps_B | 31 | 1 | 1.537e-08 |
| I0 | CLIPSeg_rerun vs VLMaps_A | 33 | 0 | 2.328e-10 |
| I0 | CLIPSeg_rerun vs VLMaps_B | 32 | 1 | 7.916e-09 |
| I0 | VLMaps_A vs VLMaps_B | 2 | 4 | 0.6875 |
| I25 | CLIPSeg_autor vs CLIPSeg_rerun | 3 | 0 | 0.25 |
| I25 | CLIPSeg_autor vs VLMaps_A | 31 | 0 | 9.313e-10 |
| I25 | CLIPSeg_autor vs VLMaps_B | 30 | 1 | 2.98e-08 |
| I25 | CLIPSeg_rerun vs VLMaps_A | 29 | 1 | 5.774e-08 |
| I25 | CLIPSeg_rerun vs VLMaps_B | 27 | 1 | 2.161e-07 |
| I25 | VLMaps_A vs VLMaps_B | 2 | 4 | 0.6875 |
| I50 | CLIPSeg_autor vs CLIPSeg_rerun | 1 | 4 | 0.375 |
| I50 | CLIPSeg_autor vs VLMaps_A | 27 | 0 | 1.49e-08 |
| I50 | CLIPSeg_autor vs VLMaps_B | 24 | 1 | 1.55e-06 |
| I50 | CLIPSeg_rerun vs VLMaps_A | 30 | 0 | 1.863e-09 |
| I50 | CLIPSeg_rerun vs VLMaps_B | 26 | 0 | 2.98e-08 |
| I50 | VLMaps_A vs VLMaps_B | 2 | 6 | 0.2891 |
| O20 | CLIPSeg_autor vs CLIPSeg_rerun | 1 | 4 | 0.375 |
| O20 | CLIPSeg_autor vs VLMaps_A | 28 | 0 | 7.451e-09 |
| O20 | CLIPSeg_autor vs VLMaps_B | 25 | 1 | 8.047e-07 |
| O20 | CLIPSeg_rerun vs VLMaps_A | 31 | 0 | 9.313e-10 |
| O20 | CLIPSeg_rerun vs VLMaps_B | 28 | 1 | 1.118e-07 |
| O20 | VLMaps_A vs VLMaps_B | 0 | 4 | 0.125 |
| O50 | CLIPSeg_autor vs CLIPSeg_rerun | 0 | 4 | 0.125 |
| O50 | CLIPSeg_autor vs VLMaps_A | 16 | 0 | 3.052e-05 |
| O50 | CLIPSeg_autor vs VLMaps_B | 14 | 4 | 0.03088 |
| O50 | CLIPSeg_rerun vs VLMaps_A | 20 | 0 | 1.907e-06 |
| O50 | CLIPSeg_rerun vs VLMaps_B | 17 | 3 | 0.002577 |
| O50 | VLMaps_A vs VLMaps_B | 0 | 6 | 0.03125 |
| O80 | CLIPSeg_autor vs CLIPSeg_rerun | 0 | 7 | 0.01562 |
| O80 | CLIPSeg_autor vs VLMaps_A | 10 | 0 | 0.001953 |
| O80 | CLIPSeg_autor vs VLMaps_B | 8 | 2 | 0.1094 |
| O80 | CLIPSeg_rerun vs VLMaps_A | 17 | 0 | 1.526e-05 |
| O80 | CLIPSeg_rerun vs VLMaps_B | 14 | 1 | 0.0009766 |
| O80 | VLMaps_A vs VLMaps_B | 0 | 4 | 0.125 |

## Éxito E2E estricto (IC Wilson 95 %)

| Grupo | n | CLIPSeg_autor | CLIPSeg_rerun | VLMaps_A | VLMaps_B |
|---|---|---|---|---|---|
| Global | 236 | 53.8 % [47.4, 60.1] | 60.6 % [54.2, 66.6] | 5.9 % [3.6, 9.7] | 12.7 % [9.1, 17.6] |
| I0 | 40 | 70.0 % [54.6, 81.9] | 75.0 % [59.8, 85.8] | 5.0 % [1.4, 16.5] | 7.5 % [2.6, 19.9] |
| I25 | 40 | 72.5 % [57.2, 83.9] | 65.0 % [49.5, 77.9] | 10.0 % [4.0, 23.1] | 12.5 % [5.5, 26.1] |
| I50 | 40 | 62.5 % [47.0, 75.8] | 67.5 % [52.0, 79.9] | 10.0 % [4.0, 23.1] | 20.0 % [10.5, 34.8] |
| O20 | 36 | 63.9 % [47.6, 77.5] | 75.0 % [58.9, 86.2] | 5.6 % [1.5, 18.1] | 13.9 % [6.1, 28.7] |
| O50 | 40 | 37.5 % [24.2, 53.0] | 47.5 % [32.9, 62.5] | 5.0 % [1.4, 16.5] | 15.0 % [7.1, 29.1] |
| O80 | 40 | 17.5 % [8.7, 31.9] | 35.0 % [22.1, 50.5] | 0.0 % [0.0, 8.8] | 7.5 % [2.6, 19.9] |

### McNemar exacta, Éxito E2E estricto

| Grupo | Par | solo 1.º | solo 2.º | p |
|---|---|---|---|---|
| Global | CLIPSeg_autor vs CLIPSeg_rerun | 4 | 20 | 0.001544 |
| Global | CLIPSeg_autor vs VLMaps_A | 114 | 1 | 5.585e-33 |
| Global | CLIPSeg_autor vs VLMaps_B | 102 | 5 | 1.376e-24 |
| Global | CLIPSeg_rerun vs VLMaps_A | 131 | 2 | 1.637e-36 |
| Global | CLIPSeg_rerun vs VLMaps_B | 114 | 1 | 5.585e-33 |
| Global | VLMaps_A vs VLMaps_B | 6 | 22 | 0.003719 |
| I0 | CLIPSeg_autor vs CLIPSeg_rerun | 0 | 2 | 0.5 |
| I0 | CLIPSeg_autor vs VLMaps_A | 26 | 0 | 2.98e-08 |
| I0 | CLIPSeg_autor vs VLMaps_B | 25 | 0 | 5.96e-08 |
| I0 | CLIPSeg_rerun vs VLMaps_A | 28 | 0 | 7.451e-09 |
| I0 | CLIPSeg_rerun vs VLMaps_B | 27 | 0 | 1.49e-08 |
| I0 | VLMaps_A vs VLMaps_B | 2 | 3 | 1 |
| I25 | CLIPSeg_autor vs CLIPSeg_rerun | 3 | 0 | 0.25 |
| I25 | CLIPSeg_autor vs VLMaps_A | 25 | 0 | 5.96e-08 |
| I25 | CLIPSeg_autor vs VLMaps_B | 24 | 0 | 1.192e-07 |
| I25 | CLIPSeg_rerun vs VLMaps_A | 23 | 1 | 2.98e-06 |
| I25 | CLIPSeg_rerun vs VLMaps_B | 21 | 0 | 9.537e-07 |
| I25 | VLMaps_A vs VLMaps_B | 2 | 3 | 1 |
| I50 | CLIPSeg_autor vs CLIPSeg_rerun | 1 | 3 | 0.625 |
| I50 | CLIPSeg_autor vs VLMaps_A | 22 | 1 | 5.722e-06 |
| I50 | CLIPSeg_autor vs VLMaps_B | 18 | 1 | 7.629e-05 |
| I50 | CLIPSeg_rerun vs VLMaps_A | 24 | 1 | 1.55e-06 |
| I50 | CLIPSeg_rerun vs VLMaps_B | 19 | 0 | 3.815e-06 |
| I50 | VLMaps_A vs VLMaps_B | 2 | 6 | 0.2891 |
| O20 | CLIPSeg_autor vs CLIPSeg_rerun | 0 | 4 | 0.125 |
| O20 | CLIPSeg_autor vs VLMaps_A | 21 | 0 | 9.537e-07 |
| O20 | CLIPSeg_autor vs VLMaps_B | 19 | 1 | 4.005e-05 |
| O20 | CLIPSeg_rerun vs VLMaps_A | 25 | 0 | 5.96e-08 |
| O20 | CLIPSeg_rerun vs VLMaps_B | 22 | 0 | 4.768e-07 |
| O20 | VLMaps_A vs VLMaps_B | 0 | 3 | 0.25 |
| O50 | CLIPSeg_autor vs CLIPSeg_rerun | 0 | 4 | 0.125 |
| O50 | CLIPSeg_autor vs VLMaps_A | 13 | 0 | 0.0002441 |
| O50 | CLIPSeg_autor vs VLMaps_B | 11 | 2 | 0.02246 |
| O50 | CLIPSeg_rerun vs VLMaps_A | 17 | 0 | 1.526e-05 |
| O50 | CLIPSeg_rerun vs VLMaps_B | 14 | 1 | 0.0009766 |
| O50 | VLMaps_A vs VLMaps_B | 0 | 4 | 0.125 |
| O80 | CLIPSeg_autor vs CLIPSeg_rerun | 0 | 7 | 0.01562 |
| O80 | CLIPSeg_autor vs VLMaps_A | 7 | 0 | 0.01562 |
| O80 | CLIPSeg_autor vs VLMaps_B | 5 | 1 | 0.2188 |
| O80 | CLIPSeg_rerun vs VLMaps_A | 14 | 0 | 0.0001221 |
| O80 | CLIPSeg_rerun vs VLMaps_B | 11 | 0 | 0.0009766 |
| O80 | VLMaps_A vs VLMaps_B | 0 | 3 | 0.25 |

## Éxito E2E y distancia final al bbox del GT

Mediana (m) de la distancia final 2D al bbox de la instancia esperada: en episodios con navegación (`navigation_status` ≠ NO_DETECTION) y en los éxitos E2E.

| Grupo | Método | E2E | n navegación | mediana d (navegación) | mediana d (E2E) | d ≤ 1,0 m (navegación) |
|---|---|---|---|---|---|---|
| Global | CLIPSeg_autor | 53.8 % [47.4, 60.1] | 199 | 0.77 | 0.73 | 151/199 |
| Global | CLIPSeg_rerun | 60.6 % [54.2, 66.6] | 200 | 0.76 | 0.74 | 164/200 |
| Global | VLMaps_A | 5.9 % [3.6, 9.7] | 84 | 2.68 | 2.13 | 13/84 |
| Global | VLMaps_B | 12.7 % [9.1, 17.6] | 120 | 2.15 | 1.42 | 18/120 |
| I0 | CLIPSeg_autor | 70.0 % [54.6, 81.9] | 38 | 0.75 | 0.74 | 32/38 |
| I0 | CLIPSeg_rerun | 75.0 % [59.8, 85.8] | 38 | 0.72 | 0.72 | 34/38 |
| I0 | VLMaps_A | 5.0 % [1.4, 16.5] | 16 | 2.70 | 3.01 | 0/16 |
| I0 | VLMaps_B | 7.5 % [2.6, 19.9] | 20 | 2.04 | 1.32 | 0/20 |
| I25 | CLIPSeg_autor | 72.5 % [57.2, 83.9] | 38 | 0.74 | 0.72 | 33/38 |
| I25 | CLIPSeg_rerun | 65.0 % [49.5, 77.9] | 36 | 0.76 | 0.72 | 33/36 |
| I25 | VLMaps_A | 10.0 % [4.0, 23.1] | 16 | 2.70 | 2.56 | 0/16 |
| I25 | VLMaps_B | 12.5 % [5.5, 26.1] | 20 | 2.54 | 2.13 | 0/20 |
| I50 | CLIPSeg_autor | 62.5 % [47.0, 75.8] | 37 | 0.78 | 0.72 | 30/37 |
| I50 | CLIPSeg_rerun | 67.5 % [52.0, 79.9] | 35 | 0.70 | 0.67 | 32/35 |
| I50 | VLMaps_A | 10.0 % [4.0, 23.1] | 16 | 2.74 | 2.46 | 1/16 |
| I50 | VLMaps_B | 20.0 % [10.5, 34.8] | 24 | 2.75 | 2.48 | 3/24 |
| O20 | CLIPSeg_autor | 63.9 % [47.6, 77.5] | 35 | 0.73 | 0.72 | 29/35 |
| O20 | CLIPSeg_rerun | 75.0 % [58.9, 86.2] | 35 | 0.75 | 0.75 | 30/35 |
| O20 | VLMaps_A | 5.6 % [1.5, 18.1] | 16 | 2.07 | 0.79 | 6/16 |
| O20 | VLMaps_B | 13.9 % [6.1, 28.7] | 24 | 1.75 | 1.43 | 6/24 |
| O50 | CLIPSeg_autor | 37.5 % [24.2, 53.0] | 29 | 0.88 | 0.71 | 18/29 |
| O50 | CLIPSeg_rerun | 47.5 % [32.9, 62.5] | 30 | 0.79 | 0.75 | 20/30 |
| O50 | VLMaps_A | 5.0 % [1.4, 16.5] | 12 | 1.97 | 0.68 | 4/12 |
| O50 | VLMaps_B | 15.0 % [7.1, 29.1] | 20 | 1.83 | 0.93 | 6/20 |
| O80 | CLIPSeg_autor | 17.5 % [8.7, 31.9] | 22 | 1.36 | 0.82 | 9/22 |
| O80 | CLIPSeg_rerun | 35.0 % [22.1, 50.5] | 26 | 0.91 | 0.77 | 15/26 |
| O80 | VLMaps_A | 0.0 % [0.0, 8.8] | 8 | 2.30 | - | 2/8 |
| O80 | VLMaps_B | 7.5 % [2.6, 19.9] | 12 | 1.16 | 1.13 | 3/12 |
