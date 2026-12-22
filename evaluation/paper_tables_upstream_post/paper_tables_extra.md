# Ablación del post-proceso de la consulta VLMaps (mapa dense, 236 episodios pareados)

- **merge2m**: script del autor (componentes 8-vecinas, fusión a 2,0 m, centro por mediana).
- **upstream_post**: funciones del VLMaps publicado (`get_pos`, `filter_small_objects`, isla más cercana, punto más cercano + 0,8 m). Variante principal.
- **fov**: upstream_post solo sobre los vóxeles visibles en el primer frame del episodio (tolerancia de profundidad 0,30 m, reglas fijadas antes de correr).
- Mismo mapa, misma puntuación [consulta, other], mismo runner y Nav2. B reutiliza A donde la consulta es igual.


## Detección, % [IC Wilson 95 %]

| Condición | n | merge2m A | upstream_post A | fov A | merge2m B | upstream_post B | fov B |
|---|---|---|---|---|---|---|---|
| Global | 236 | 39,0 [33,0; 45,3] | 37,3 [31,4; 43,6] | 35,2 [29,4; 41,5] | 69,5 [63,3; 75,0] | 67,8 [61,6; 73,4] | 50,0 [43,7; 56,3] |
| I0 | 40 | 40,0 [26,3; 55,4] | 40,0 [26,3; 55,4] | 40,0 [26,3; 55,4] | 70,0 [54,6; 81,9] | 70,0 [54,6; 81,9] | 52,5 [37,5; 67,1] |
| I25 | 40 | 40,0 [26,3; 55,4] | 40,0 [26,3; 55,4] | 40,0 [26,3; 55,4] | 70,0 [54,6; 81,9] | 70,0 [54,6; 81,9] | 60,0 [44,6; 73,7] |
| I50 | 40 | 40,0 [26,3; 55,4] | 40,0 [26,3; 55,4] | 40,0 [26,3; 55,4] | 70,0 [54,6; 81,9] | 70,0 [54,6; 81,9] | 57,5 [42,2; 71,5] |
| O20 | 36 | 44,4 [29,5; 60,4] | 44,4 [29,5; 60,4] | 44,4 [29,5; 60,4] | 77,8 [61,9; 88,3] | 77,8 [61,9; 88,3] | 66,7 [50,3; 79,8] |
| O50 | 40 | 40,0 [26,3; 55,4] | 40,0 [26,3; 55,4] | 37,5 [24,2; 53,0] | 70,0 [54,6; 81,9] | 60,0 [44,6; 73,7] | 40,0 [26,3; 55,4] |
| O80 | 40 | 30,0 [18,1; 45,4] | 20,0 [10,5; 34,8] | 10,0 [4,0; 23,1] | 60,0 [44,6; 73,7] | 60,0 [44,6; 73,7] | 25,0 [14,2; 40,2] |

## Percepción correcta, % [IC Wilson 95 %]

| Condición | n | merge2m A | upstream_post A | fov A | merge2m B | upstream_post B | fov B |
|---|---|---|---|---|---|---|---|
| Global | 236 | 14,8 [10,9; 19,9] | 27,1 [21,8; 33,1] | 28,0 [22,6; 34,0] | 15,3 [11,2; 20,4] | 24,2 [19,1; 30,0] | 30,9 [25,4; 37,1] |
| I0 | 40 | 22,5 [12,3; 37,5] | 30,0 [18,1; 45,4] | 32,5 [20,1; 48,0] | 25,0 [14,2; 40,2] | 30,0 [18,1; 45,4] | 32,5 [20,1; 48,0] |
| I25 | 40 | 12,5 [5,5; 26,1] | 25,0 [14,2; 40,2] | 30,0 [18,1; 45,4] | 22,5 [12,3; 37,5] | 25,0 [14,2; 40,2] | 37,5 [24,2; 53,0] |
| I50 | 40 | 12,5 [5,5; 26,1] | 25,0 [14,2; 40,2] | 32,5 [20,1; 48,0] | 7,5 [2,6; 19,9] | 25,0 [14,2; 40,2] | 30,0 [18,1; 45,4] |
| O20 | 36 | 22,2 [11,7; 38,1] | 44,4 [29,5; 60,4] | 41,7 [27,1; 57,8] | 19,4 [9,8; 35,0] | 36,1 [22,5; 52,4] | 47,2 [32,0; 63,0] |
| O50 | 40 | 20,0 [10,5; 34,8] | 35,0 [22,1; 50,5] | 27,5 [16,1; 42,8] | 15,0 [7,1; 29,1] | 22,5 [12,3; 37,5] | 27,5 [16,1; 42,8] |
| O80 | 40 | 0,0 [0,0; 8,8] | 5,0 [1,4; 16,5] | 5,0 [1,4; 16,5] | 2,5 [0,4; 12,9] | 7,5 [2,6; 19,9] | 12,5 [5,5; 26,1] |

## Éxito E2E estricto, % [IC Wilson 95 %]

| Condición | n | merge2m A | upstream_post A | fov A | merge2m B | upstream_post B | fov B |
|---|---|---|---|---|---|---|---|
| Global | 236 | 14,0 [10,1; 19,0] | 23,3 [18,4; 29,1] | 24,2 [19,1; 30,0] | 14,0 [10,1; 19,0] | 19,5 [14,9; 25,0] | 27,5 [22,2; 33,6] |
| I0 | 40 | 22,5 [12,3; 37,5] | 27,5 [16,1; 42,8] | 30,0 [18,1; 45,4] | 22,5 [12,3; 37,5] | 20,0 [10,5; 34,8] | 27,5 [16,1; 42,8] |
| I25 | 40 | 12,5 [5,5; 26,1] | 22,5 [12,3; 37,5] | 25,0 [14,2; 40,2] | 20,0 [10,5; 34,8] | 22,5 [12,3; 37,5] | 32,5 [20,1; 48,0] |
| I50 | 40 | 12,5 [5,5; 26,1] | 20,0 [10,5; 34,8] | 27,5 [16,1; 42,8] | 7,5 [2,6; 19,9] | 17,5 [8,7; 31,9] | 27,5 [16,1; 42,8] |
| O20 | 36 | 22,2 [11,7; 38,1] | 38,9 [24,8; 55,1] | 33,3 [20,2; 49,7] | 16,7 [7,9; 31,9] | 30,6 [18,0; 46,9] | 44,4 [29,5; 60,4] |
| O50 | 40 | 15,0 [7,1; 29,1] | 27,5 [16,1; 42,8] | 25,0 [14,2; 40,2] | 15,0 [7,1; 29,1] | 20,0 [10,5; 34,8] | 25,0 [14,2; 40,2] |
| O80 | 40 | 0,0 [0,0; 8,8] | 5,0 [1,4; 16,5] | 5,0 [1,4; 16,5] | 2,5 [0,4; 12,9] | 7,5 [2,6; 19,9] | 10,0 [4,0; 23,1] |

## McNemar exacta pareada (global)

Celdas: solo el primero / solo el segundo; p.

| Par | Detección | Percepción correcta | Éxito E2E estricto |
|---|---|---|---|
| upstream_post A vs merge2m A | 0/4; 0,125 | 29/0; 3,7·10^-9 | 24/2; 1,0·10^-5 |
| fov A vs upstream_post A | 0/5; 0,062 | 7/5; 0,774 | 9/7; 0,804 |
| upstream_post B vs merge2m B | 0/4; 0,125 | 26/5; 1,9·10^-4 | 20/7; 0,019 |
| fov B vs upstream_post B | 0/42; 4,5·10^-13 | 25/9; 0,009 | 26/7; 0,001 |

## Tiempo de consulta (localize A, dense), s por escena

| Variante | escenas | media | máx. |
|---|---|---|---|
| merge2m | 59 | 4,3 | 4,4 |
| upstream_post | 59 | 4,7 | 4,9 |
| fov | 59 | 9,0 | 21,5 |

## Éxito E2E por objeto (episodios, todas las condiciones)

| objeto | n | merge2m A | upstream_post A | fov A | merge2m B | upstream_post B | fov B |
|---|---|---|---|---|---|---|---|
| boxes | 24 | 0 | 0 | 0 | 3 | 3 | 18 |
| cargo_vehicle | 24 | 0 | 0 | 0 | 0 | 0 | 0 |
| chair | 24 | 0 | 7 | 11 | 0 | 7 | 11 |
| computer | 24 | 0 | 0 | 0 | 6 | 5 | 6 |
| cylindrical_container | 24 | 0 | 0 | 0 | 0 | 0 | 0 |
| door | 24 | 2 | 14 | 15 | 0 | 5 | 8 |
| drinks_machine | 24 | 15 | 14 | 14 | 8 | 6 | 5 |
| electrical_panel | 24 | 0 | 0 | 0 | 0 | 0 | 0 |
| extinguisher | 20 | 0 | 0 | 0 | 0 | 0 | 0 |
| medical_bag | 24 | 16 | 20 | 17 | 16 | 20 | 17 |

# Diagnóstico 2D: LSeg frente a CLIPSeg por objeto

3 vistas del mapeo dense por objeto (escena I0), re-renderizadas en Isaac, con GT exacto de `/instance_segmentation`. Recall = % de píxeles GT del objeto etiquetados como el objeto, ponderado por píxeles; entre paréntesis, cuántas de las 3 vistas superan el 50 %. LSeg A: [prompt CLIPSeg, other]; B: [nombre corto, other]; vocab: mp3dcat + nombres. CLIPSeg: prompt y umbral del benchmark. Detalle e imágenes: `automation/diagnostics/lseg_2d_exact/`.

| objeto | LSeg A | LSeg B | LSeg vocab | CLIPSeg |
|---|---|---|---|---|
| boxes | 0 (0/3) | 1 (0/3) | 1 (0/3) | 64 (1/3) |
| cargo_vehicle | 0 (0/3) | 0 (0/3) | 0 (0/3) | 60 (2/3) |
| chair | 96 (3/3) | 96 (3/3) | 94 (3/3) | 63 (2/3) |
| computer | 0 (0/3) | 8 (0/3) | 0 (0/3) | 89 (3/3) |
| cylindrical_container | 0 (0/3) | 0 (0/3) | 0 (0/3) | 17 (0/3) |
| door | 77 (1/3) | 82 (1/3) | 82 (1/3) | 75 (1/3) |
| drinks_machine | 0 (0/3) | 0 (0/3) | 0 (0/3) | 21 (0/3) |
| electrical_panel | 0 (0/3) | 0 (0/3) | 0 (0/3) | 0 (0/3) |
| extinguisher | 0 (0/3) | 0 (0/3) | 0 (0/3) | 0 (0/3) |
| medical_bag | 6 (0/3) | 6 (0/3) | 4 (0/3) | 66 (2/3) |

# Asimetrías de diseño: ajuste por objeto

CLIPSeg usa un prompt y un umbral por objeto (`benchmark_prompts.yaml`, commit del autor a565db0; el repo no registra el proceso de ajuste). VLMaps A usa el mismo prompt como consulta; B, un nombre corto fijado a priori (2026-11-26). VLMaps no tiene umbral (argmax frente a "other") y todos sus parámetros de mapeo y consulta son globales.

| objeto | prompt CLIPSeg (= consulta VLMaps A) | umbral CLIPSeg | consulta VLMaps B | umbral VLMaps |
|---|---|---|---|---|
| boxes | large stack of pink plastic crates on the bottom shelf | 0,50 | box | – |
| cargo_vehicle | yellow forklift | 0,50 | forklift | – |
| chair | chair | 0,70 | chair (= A) | – |
| computer | office computer monitor screen | 0,70 | computer monitor | – |
| cylindrical_container | cylindrical container | 0,70 | cylindrical container (= A) | – |
| door | wood door | 0,70 | door | – |
| drinks_machine | vending machine fridge | 0,70 | vending machine | – |
| electrical_panel | electrical panel | 0,70 | electrical panel (= A) | – |
| extinguisher | extinguisher | 0,70 | extinguisher (= A) | – |
| medical_bag | medical bag | 0,70 | medical bag (= A) | – |
