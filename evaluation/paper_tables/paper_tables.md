# Tablas finales: CLIPSeg vs VLMaps (236 episodios pareados, 59 escenas)

Episodios por método antes de parear: CLIPSeg 236, VLMaps-S24 A 236, VLMaps-S24 B 236, VLMaps-Dense A 236, VLMaps-Dense B 236.

- CLIPSeg: rerun en esta máquina, con el mismo Isaac 5.1, Nav2 y runner que VLMaps.
- VLMaps-S24: mapeo con las 24 poses fijas del autor. VLMaps-Dense: 696 poses (grilla de 2 m × 6 orientaciones).
- A: prompt exacto de CLIPSeg. B: nombre de categoría corto (igual a A en chair, cylindrical_container, electrical_panel, extinguisher y medical_bag).
- E2E estricto: detección, objetivo correcto y llegada a la meta (0,25 m de la meta publicada por el método).
- Intervalos de Wilson al 95 % entre corchetes; McNemar exacta bilateral sobre los pares discordantes.


## Detección, % [IC Wilson 95 %]

| Condición | n | CLIPSeg | VLMaps-S24 A | VLMaps-S24 B | VLMaps-Dense A | VLMaps-Dense B |
|---|---|---|---|---|---|---|
| Global | 236 | 84,7 [79,6; 88,8] | 35,6 [29,8; 41,9] | 50,8 [44,5; 57,2] | 39,0 [33,0; 45,3] | 69,5 [63,3; 75,0] |
| I0 | 40 | 95,0 [83,5; 98,6] | 40,0 [26,3; 55,4] | 50,0 [35,2; 64,8] | 40,0 [26,3; 55,4] | 70,0 [54,6; 81,9] |
| I25 | 40 | 90,0 [76,9; 96,0] | 40,0 [26,3; 55,4] | 50,0 [35,2; 64,8] | 40,0 [26,3; 55,4] | 70,0 [54,6; 81,9] |
| I50 | 40 | 87,5 [73,9; 94,5] | 40,0 [26,3; 55,4] | 60,0 [44,6; 73,7] | 40,0 [26,3; 55,4] | 70,0 [54,6; 81,9] |
| O20 | 36 | 97,2 [85,8; 99,5] | 44,4 [29,5; 60,4] | 66,7 [50,3; 79,8] | 44,4 [29,5; 60,4] | 77,8 [61,9; 88,3] |
| O50 | 40 | 75,0 [59,8; 85,8] | 30,0 [18,1; 45,4] | 50,0 [35,2; 64,8] | 40,0 [26,3; 55,4] | 70,0 [54,6; 81,9] |
| O80 | 40 | 65,0 [49,5; 77,9] | 20,0 [10,5; 34,8] | 30,0 [18,1; 45,4] | 30,0 [18,1; 45,4] | 60,0 [44,6; 73,7] |

## Percepción correcta, % [IC Wilson 95 %]

| Condición | n | CLIPSeg | VLMaps-S24 A | VLMaps-S24 B | VLMaps-Dense A | VLMaps-Dense B |
|---|---|---|---|---|---|---|
| Global | 236 | 73,3 [67,3; 78,5] | 5,9 [3,6; 9,7] | 15,3 [11,2; 20,4] | 14,8 [10,9; 19,9] | 15,3 [11,2; 20,4] |
| I0 | 40 | 87,5 [73,9; 94,5] | 5,0 [1,4; 16,5] | 10,0 [4,0; 23,1] | 22,5 [12,3; 37,5] | 25,0 [14,2; 40,2] |
| I25 | 40 | 80,0 [65,2; 89,5] | 10,0 [4,0; 23,1] | 15,0 [7,1; 29,1] | 12,5 [5,5; 26,1] | 22,5 [12,3; 37,5] |
| I50 | 40 | 85,0 [70,9; 92,9] | 10,0 [4,0; 23,1] | 20,0 [10,5; 34,8] | 12,5 [5,5; 26,1] | 7,5 [2,6; 19,9] |
| O20 | 36 | 91,7 [78,2; 97,1] | 5,6 [1,5; 18,1] | 16,7 [7,9; 31,9] | 22,2 [11,7; 38,1] | 19,4 [9,8; 35,0] |
| O50 | 40 | 55,0 [39,8; 69,3] | 5,0 [1,4; 16,5] | 20,0 [10,5; 34,8] | 20,0 [10,5; 34,8] | 15,0 [7,1; 29,1] |
| O80 | 40 | 42,5 [28,5; 57,8] | 0,0 [0,0; 8,8] | 10,0 [4,0; 23,1] | 0,0 [0,0; 8,8] | 2,5 [0,4; 12,9] |

## Éxito E2E estricto, % [IC Wilson 95 %]

| Condición | n | CLIPSeg | VLMaps-S24 A | VLMaps-S24 B | VLMaps-Dense A | VLMaps-Dense B |
|---|---|---|---|---|---|---|
| Global | 236 | 60,6 [54,2; 66,6] | 5,9 [3,6; 9,7] | 12,7 [9,1; 17,6] | 14,0 [10,1; 19,0] | 14,0 [10,1; 19,0] |
| I0 | 40 | 75,0 [59,8; 85,8] | 5,0 [1,4; 16,5] | 7,5 [2,6; 19,9] | 22,5 [12,3; 37,5] | 22,5 [12,3; 37,5] |
| I25 | 40 | 65,0 [49,5; 77,9] | 10,0 [4,0; 23,1] | 12,5 [5,5; 26,1] | 12,5 [5,5; 26,1] | 20,0 [10,5; 34,8] |
| I50 | 40 | 67,5 [52,0; 79,9] | 10,0 [4,0; 23,1] | 20,0 [10,5; 34,8] | 12,5 [5,5; 26,1] | 7,5 [2,6; 19,9] |
| O20 | 36 | 75,0 [58,9; 86,2] | 5,6 [1,5; 18,1] | 13,9 [6,1; 28,7] | 22,2 [11,7; 38,1] | 16,7 [7,9; 31,9] |
| O50 | 40 | 47,5 [32,9; 62,5] | 5,0 [1,4; 16,5] | 15,0 [7,1; 29,1] | 15,0 [7,1; 29,1] | 15,0 [7,1; 29,1] |
| O80 | 40 | 35,0 [22,1; 50,5] | 0,0 [0,0; 8,8] | 7,5 [2,6; 19,9] | 0,0 [0,0; 8,8] | 2,5 [0,4; 12,9] |

## McNemar exacta pareada: Detección

Celdas: episodios en que solo acierta el primero / solo el segundo; p.

| Par | Global | I0 | I25 | I50 | O20 | O50 | O80 |
|---|---|---|---|---|---|---|---|
| CLIPSeg vs VLMaps-S24 A | 126/10; 1,1·10^-26 | 22/0; 4,8·10^-7 | 21/1; 1,1·10^-5 | 20/1; 2,1·10^-5 | 20/1; 2,1·10^-5 | 21/3; 2,8·10^-4 | 22/4; 5,3·10^-4 |
| CLIPSeg vs VLMaps-S24 B | 91/11; 8,0·10^-17 | 18/0; 7,6·10^-6 | 17/1; 1,4·10^-4 | 12/1; 0,003 | 12/1; 0,003 | 14/4; 0,031 | 18/4; 0,004 |
| CLIPSeg vs VLMaps-Dense A | 119/11; 4,7·10^-24 | 22/0; 4,8·10^-7 | 21/1; 1,1·10^-5 | 20/1; 2,1·10^-5 | 20/1; 2,1·10^-5 | 18/4; 0,004 | 18/4; 0,004 |
| CLIPSeg vs VLMaps-Dense B | 53/17; 1,9·10^-5 | 10/0; 0,002 | 9/1; 0,021 | 8/1; 0,039 | 8/1; 0,039 | 8/6; 0,791 | 10/8; 0,815 |
| VLMaps-S24 A vs VLMaps-Dense A | 0/8; 0,008 | 0/0; 1,000 | 0/0; 1,000 | 0/0; 1,000 | 0/0; 1,000 | 0/4; 0,125 | 0/4; 0,125 |
| VLMaps-S24 B vs VLMaps-Dense B | 0/44; 1,1·10^-13 | 0/8; 0,008 | 0/8; 0,008 | 0/4; 0,125 | 0/4; 0,125 | 0/8; 0,008 | 0/12; 4,9·10^-4 |
| VLMaps-S24 A vs VLMaps-S24 B | 0/36; 2,9·10^-11 | 0/4; 0,125 | 0/4; 0,125 | 0/8; 0,008 | 0/8; 0,008 | 0/8; 0,008 | 0/4; 0,125 |
| VLMaps-Dense A vs VLMaps-Dense B | 0/72; 4,2·10^-22 | 0/12; 4,9·10^-4 | 0/12; 4,9·10^-4 | 0/12; 4,9·10^-4 | 0/12; 4,9·10^-4 | 0/12; 4,9·10^-4 | 0/12; 4,9·10^-4 |

## McNemar exacta pareada: Percepción correcta

Celdas: episodios en que solo acierta el primero / solo el segundo; p.

| Par | Global | I0 | I25 | I50 | O20 | O50 | O80 |
|---|---|---|---|---|---|---|---|
| CLIPSeg vs VLMaps-S24 A | 160/1; 1,1·10^-46 | 33/0; 2,3·10^-10 | 29/1; 5,8·10^-8 | 30/0; 1,9·10^-9 | 31/0; 9,3·10^-10 | 20/0; 1,9·10^-6 | 17/0; 1,5·10^-5 |
| CLIPSeg vs VLMaps-S24 B | 144/7; 2,3·10^-34 | 32/1; 7,9·10^-9 | 27/1; 2,2·10^-7 | 26/0; 3,0·10^-8 | 28/1; 1,1·10^-7 | 17/3; 0,003 | 14/1; 9,8·10^-4 |
| CLIPSeg vs VLMaps-Dense A | 138/0; 5,7·10^-42 | 26/0; 3,0·10^-8 | 27/0; 1,5·10^-8 | 29/0; 3,7·10^-9 | 25/0; 6,0·10^-8 | 14/0; 1,2·10^-4 | 17/0; 1,5·10^-5 |
| CLIPSeg vs VLMaps-Dense B | 142/5; 6,2·10^-36 | 26/1; 4,2·10^-7 | 24/1; 1,5·10^-6 | 31/0; 9,3·10^-10 | 27/1; 2,2·10^-7 | 17/1; 1,4·10^-4 | 17/1; 1,4·10^-4 |
| VLMaps-S24 A vs VLMaps-Dense A | 8/29; 7,5·10^-4 | 2/9; 0,065 | 2/3; 1,000 | 2/3; 1,000 | 2/8; 0,109 | 0/6; 0,031 | 0/0; 1,000 |
| VLMaps-S24 B vs VLMaps-Dense B | 25/25; 1,000 | 3/9; 0,146 | 3/6; 0,508 | 5/0; 0,062 | 5/6; 1,000 | 6/4; 0,754 | 3/0; 0,250 |
| VLMaps-S24 A vs VLMaps-S24 B | 6/28; 2,0·10^-4 | 2/4; 0,688 | 2/4; 0,688 | 2/6; 0,289 | 0/4; 0,125 | 0/6; 0,031 | 0/4; 0,125 |
| VLMaps-Dense A vs VLMaps-Dense B | 12/13; 1,000 | 3/4; 1,000 | 0/4; 0,125 | 3/1; 0,625 | 2/1; 1,000 | 4/2; 0,688 | 0/1; 1,000 |

## McNemar exacta pareada: Éxito E2E estricto

Celdas: episodios en que solo acierta el primero / solo el segundo; p.

| Par | Global | I0 | I25 | I50 | O20 | O50 | O80 |
|---|---|---|---|---|---|---|---|
| CLIPSeg vs VLMaps-S24 A | 131/2; 1,6·10^-36 | 28/0; 7,5·10^-9 | 23/1; 3,0·10^-6 | 24/1; 1,5·10^-6 | 25/0; 6,0·10^-8 | 17/0; 1,5·10^-5 | 14/0; 1,2·10^-4 |
| CLIPSeg vs VLMaps-S24 B | 114/1; 5,6·10^-33 | 27/0; 1,5·10^-8 | 21/0; 9,5·10^-7 | 19/0; 3,8·10^-6 | 22/0; 4,8·10^-7 | 14/1; 9,8·10^-4 | 11/0; 9,8·10^-4 |
| CLIPSeg vs VLMaps-Dense A | 121/11; 1,4·10^-24 | 23/2; 1,9·10^-5 | 24/3; 4,9·10^-5 | 25/3; 2,7·10^-5 | 22/3; 1,6·10^-4 | 13/0; 2,4·10^-4 | 14/0; 1,2·10^-4 |
| CLIPSeg vs VLMaps-Dense B | 120/10; 4,3·10^-25 | 24/3; 4,9·10^-5 | 22/4; 5,3·10^-4 | 24/0; 1,2·10^-7 | 22/1; 5,7·10^-6 | 14/1; 9,8·10^-4 | 14/1; 9,8·10^-4 |
| VLMaps-S24 A vs VLMaps-Dense A | 8/27; 0,002 | 2/9; 0,065 | 2/3; 1,000 | 2/3; 1,000 | 2/8; 0,109 | 0/4; 0,125 | 0/0; 1,000 |
| VLMaps-S24 B vs VLMaps-Dense B | 23/26; 0,775 | 3/9; 0,146 | 3/6; 0,508 | 5/0; 0,062 | 5/6; 1,000 | 4/4; 1,000 | 3/1; 0,625 |
| VLMaps-S24 A vs VLMaps-S24 B | 6/22; 0,004 | 2/3; 1,000 | 2/3; 1,000 | 2/6; 0,289 | 0/3; 0,250 | 0/4; 0,125 | 0/3; 0,250 |
| VLMaps-Dense A vs VLMaps-Dense B | 10/10; 1,000 | 3/3; 1,000 | 0/3; 0,250 | 3/1; 0,625 | 2/0; 0,500 | 2/2; 1,000 | 0/1; 1,000 |

## Distancia final del robot al bbox del GT (m)

Mediana [P25; P75] sobre los episodios que navegaron (navigation_status ≠ NO_DETECTION), y entre paréntesis cuántos quedaron a ≤ 1,0 m del bbox / episodios que navegaron.

| Condición | CLIPSeg | VLMaps-S24 A | VLMaps-S24 B | VLMaps-Dense A | VLMaps-Dense B |
|---|---|---|---|---|---|
| Global | 0,76 [0,64; 0,94] (164/200) | 2,68 [1,79; 3,20] (13/84) | 2,15 [1,29; 3,24] (18/120) | 1,51 [1,07; 2,04] (22/92) | 2,28 [1,15; 4,50] (35/164) |
| I0 | 0,72 [0,60; 0,90] (34/38) | 2,70 [1,91; 3,00] (0/16) | 2,04 [1,63; 3,35] (0/20) | 1,86 [1,40; 2,12] (3/16) | 2,16 [1,40; 4,22] (6/28) |
| I25 | 0,76 [0,60; 0,90] (33/36) | 2,70 [2,08; 3,09] (0/16) | 2,54 [2,06; 3,40] (0/20) | 1,54 [0,95; 2,16] (5/16) | 2,52 [0,95; 4,73] (8/28) |
| I50 | 0,70 [0,60; 0,81] (32/35) | 2,74 [2,07; 3,13] (1/16) | 2,75 [1,89; 3,39] (3/24) | 1,47 [1,12; 2,21] (2/16) | 2,30 [1,00; 4,23] (7/28) |
| O20 | 0,75 [0,57; 0,88] (30/35) | 2,07 [0,79; 3,48] (6/16) | 1,75 [0,98; 2,93] (6/24) | 1,26 [1,14; 1,74] (2/16) | 2,10 [1,24; 4,81] (4/28) |
| O50 | 0,79 [0,74; 1,21] (20/30) | 1,97 [0,91; 3,51] (4/12) | 1,83 [0,95; 3,09] (6/20) | 1,38 [0,78; 1,82] (7/16) | 2,22 [0,89; 4,18] (8/28) |
| O80 | 0,91 [0,74; 2,70] (15/26) | 2,30 [1,06; 3,88] (2/8) | 1,16 [1,06; 2,05] (3/12) | 1,39 [1,07; 2,07] (3/12) | 2,60 [1,26; 4,52] (2/24) |

## Costo computacional (RTX 3090, 31 GB de RAM)

Media por escena sobre las escenas medidas (máximo entre paréntesis). Picos medidos a 1 Hz por proceso. VLMaps: la consulta y la VRAM/RAM de la consulta son del protocolo A (B es igual).

| Bloque | Medida | Unidad | CLIPSeg | VLMaps-S24 | VLMaps-Dense |
|---|---|---|---|---|---|
| Mapeo offline (por escena) | Captura (paso completo) | min | – | 2,7 (3,0) | 39,3 (39,5) |
|  | Build del mapa | min | – | 0,6 (2,1) | 9,4 (9,7) |
|  | Dataset en disco | GB | – | 0,11 (0,11) | 3,19 (3,20) |
|  | Mapa en disco | GB | – | 0,25 (0,26) | 1,03 (1,06) |
|  | VRAM pico del build (proceso) | GiB | – | 6,2 (6,2) | 6,2 (6,2) |
|  | RAM pico del build | GiB | – | 5,5 (5,8) | 7,1 (7,7) |
| Consulta / percepción | Consulta VLMaps (carga + CLIP + índice + clustering) | s | – | 3,9 (5,2) | 4,3 (4,4) |
|  | VRAM pico de la consulta | GiB | – | 0,83 (1,14) | 1,13 (1,14) |
|  | RAM pico de la consulta | GiB | – | 2,62 (3,09) | 3,47 (4,33) |
|  | Latencia CLIPSeg /rgb→máscara, mediana | ms | 45 (56) | – | – |
|  | Latencia CLIPSeg, p95 | ms | 62 (74) | – | – |
|  | Tasa de máscaras CLIPSeg | Hz | 1,67 (1,81) | – | – |
|  | VRAM pico de clipseg_node | GiB | 1,19 (1,19) | – | – |
|  | RAM pico de clipseg_node | GiB | 1,49 (1,51) | – | – |
|  | RAM pico del provider VLMaps | GiB | – | 0,08 (0,08) | 0,10 (0,11) |
| Evaluación (4 episodios) | Tiempo de pared del paso eval | min | 8,1 (16,2) | 5,5 (7,4) | 5,4 (6,6) |
| Total | Tiempo de máquina, todas las escenas (incluye eval A y B) | h | 7,9 (59 esc.) | 11,3 (59 esc.) | 56,7 (59 esc.) |
| | Disco (datasets + mapas) | GB | 0,0 | 21,3 | 249,2 |

## Reproducibilidad de CLIPSeg: corrida del autor frente al rerun (236 episodios)

| Métrica | Autor | Rerun | solo autor / solo rerun | p |
|---|---|---|---|---|
| Detección | 84,3 [79,1; 88,4] | 84,7 [79,6; 88,8] | 4/5 | 1,000 |
| Percepción correcta | 66,9 [60,7; 72,6] | 73,3 [67,3; 78,5] | 5/20 | 0,004 |
| Éxito E2E estricto | 53,8 [47,4; 60,1] | 60,6 [54,2; 66,6] | 4/20 | 0,002 |
