# Tablas finales: CLIPSeg vs VLMaps (236 episodios pareados, 59 escenas)

Episodios por método antes de parear: CLIPSeg 236, VLMaps-S24 A 236, VLMaps-S24 B 236, VLMaps-Dense A 236, VLMaps-Dense B 236, VLMaps-Dense-FOV A 236, VLMaps-Dense-FOV B 236.

- CLIPSeg: rerun en esta máquina, con el mismo Isaac 5.1, Nav2 y runner que VLMaps.
- VLMaps-S24: mapeo con las 24 poses fijas del autor. VLMaps-Dense: 696 poses (grilla de 2 m × 6 orientaciones).
- A: prompt exacto de CLIPSeg. B: nombre de categoría corto (igual a A en chair, cylindrical_container, electrical_panel, extinguisher y medical_bag).
- E2E estricto: detección, objetivo correcto y llegada a la meta (0,25 m de la meta publicada por el método).
- Intervalos de Wilson al 95 % entre corchetes; McNemar exacta bilateral sobre los pares discordantes.
- Post-proceso de la consulta VLMaps: **upstream_post** (fiel al VLMaps publicado: get_pos, filtro de objetos pequeños, isla más cercana, sin fusión a 2 m).
- VLMaps-Dense-FOV: el mismo mapa dense, pero en cada episodio solo cuentan los puntos del mapa visibles en la primera imagen de la cámara en la posición de inicio, es decir, la misma vista inicial con la que empieza CLIPSeg. Visible = dentro de la imagen y a ≤ 0,30 m de la profundidad medida (no tapado). El resto de la consulta y la navegación son iguales a VLMaps-Dense. No es un mapa construido con una sola imagen.


## Detección, % [IC Wilson 95 %]

| Condición | n | CLIPSeg | VLMaps-S24 A | VLMaps-S24 B | VLMaps-Dense A | VLMaps-Dense B | VLMaps-Dense-FOV A | VLMaps-Dense-FOV B |
|---|---|---|---|---|---|---|---|---|
| Global | 236 | 84,7 [79,6; 88,8] | 33,9 [28,2; 40,2] | 47,5 [41,2; 53,8] | 37,3 [31,4; 43,6] | 67,8 [61,6; 73,4] | 35,2 [29,4; 41,5] | 50,0 [43,7; 56,3] |
| I0 | 40 | 95,0 [83,5; 98,6] | 30,0 [18,1; 45,4] | 40,0 [26,3; 55,4] | 40,0 [26,3; 55,4] | 70,0 [54,6; 81,9] | 40,0 [26,3; 55,4] | 52,5 [37,5; 67,1] |
| I25 | 40 | 90,0 [76,9; 96,0] | 40,0 [26,3; 55,4] | 50,0 [35,2; 64,8] | 40,0 [26,3; 55,4] | 70,0 [54,6; 81,9] | 40,0 [26,3; 55,4] | 60,0 [44,6; 73,7] |
| I50 | 40 | 87,5 [73,9; 94,5] | 40,0 [26,3; 55,4] | 60,0 [44,6; 73,7] | 40,0 [26,3; 55,4] | 70,0 [54,6; 81,9] | 40,0 [26,3; 55,4] | 57,5 [42,2; 71,5] |
| O20 | 36 | 97,2 [85,8; 99,5] | 44,4 [29,5; 60,4] | 55,6 [39,6; 70,5] | 44,4 [29,5; 60,4] | 77,8 [61,9; 88,3] | 44,4 [29,5; 60,4] | 66,7 [50,3; 79,8] |
| O50 | 40 | 75,0 [59,8; 85,8] | 30,0 [18,1; 45,4] | 50,0 [35,2; 64,8] | 40,0 [26,3; 55,4] | 60,0 [44,6; 73,7] | 37,5 [24,2; 53,0] | 40,0 [26,3; 55,4] |
| O80 | 40 | 65,0 [49,5; 77,9] | 20,0 [10,5; 34,8] | 30,0 [18,1; 45,4] | 20,0 [10,5; 34,8] | 60,0 [44,6; 73,7] | 10,0 [4,0; 23,1] | 25,0 [14,2; 40,2] |

## Percepción correcta, % [IC Wilson 95 %]

| Condición | n | CLIPSeg | VLMaps-S24 A | VLMaps-S24 B | VLMaps-Dense A | VLMaps-Dense B | VLMaps-Dense-FOV A | VLMaps-Dense-FOV B |
|---|---|---|---|---|---|---|---|---|
| Global | 236 | 73,3 [67,3; 78,5] | 7,2 [4,5; 11,2] | 17,4 [13,1; 22,7] | 27,1 [21,8; 33,1] | 24,2 [19,1; 30,0] | 28,0 [22,6; 34,0] | 30,9 [25,4; 37,1] |
| I0 | 40 | 87,5 [73,9; 94,5] | 7,5 [2,6; 19,9] | 15,0 [7,1; 29,1] | 30,0 [18,1; 45,4] | 30,0 [18,1; 45,4] | 32,5 [20,1; 48,0] | 32,5 [20,1; 48,0] |
| I25 | 40 | 80,0 [65,2; 89,5] | 5,0 [1,4; 16,5] | 15,0 [7,1; 29,1] | 25,0 [14,2; 40,2] | 25,0 [14,2; 40,2] | 30,0 [18,1; 45,4] | 37,5 [24,2; 53,0] |
| I50 | 40 | 85,0 [70,9; 92,9] | 7,5 [2,6; 19,9] | 22,5 [12,3; 37,5] | 25,0 [14,2; 40,2] | 25,0 [14,2; 40,2] | 32,5 [20,1; 48,0] | 30,0 [18,1; 45,4] |
| O20 | 36 | 91,7 [78,2; 97,1] | 11,1 [4,4; 25,3] | 16,7 [7,9; 31,9] | 44,4 [29,5; 60,4] | 36,1 [22,5; 52,4] | 41,7 [27,1; 57,8] | 47,2 [32,0; 63,0] |
| O50 | 40 | 55,0 [39,8; 69,3] | 7,5 [2,6; 19,9] | 20,0 [10,5; 34,8] | 35,0 [22,1; 50,5] | 22,5 [12,3; 37,5] | 27,5 [16,1; 42,8] | 27,5 [16,1; 42,8] |
| O80 | 40 | 42,5 [28,5; 57,8] | 5,0 [1,4; 16,5] | 15,0 [7,1; 29,1] | 5,0 [1,4; 16,5] | 7,5 [2,6; 19,9] | 5,0 [1,4; 16,5] | 12,5 [5,5; 26,1] |

## Éxito E2E estricto, % [IC Wilson 95 %]

| Condición | n | CLIPSeg | VLMaps-S24 A | VLMaps-S24 B | VLMaps-Dense A | VLMaps-Dense B | VLMaps-Dense-FOV A | VLMaps-Dense-FOV B |
|---|---|---|---|---|---|---|---|---|
| Global | 236 | 60,6 [54,2; 66,6] | 6,8 [4,2; 10,7] | 16,1 [12,0; 21,3] | 23,3 [18,4; 29,1] | 19,5 [14,9; 25,0] | 24,2 [19,1; 30,0] | 27,5 [22,2; 33,6] |
| I0 | 40 | 75,0 [59,8; 85,8] | 7,5 [2,6; 19,9] | 15,0 [7,1; 29,1] | 27,5 [16,1; 42,8] | 20,0 [10,5; 34,8] | 30,0 [18,1; 45,4] | 27,5 [16,1; 42,8] |
| I25 | 40 | 65,0 [49,5; 77,9] | 5,0 [1,4; 16,5] | 15,0 [7,1; 29,1] | 22,5 [12,3; 37,5] | 22,5 [12,3; 37,5] | 25,0 [14,2; 40,2] | 32,5 [20,1; 48,0] |
| I50 | 40 | 67,5 [52,0; 79,9] | 7,5 [2,6; 19,9] | 22,5 [12,3; 37,5] | 20,0 [10,5; 34,8] | 17,5 [8,7; 31,9] | 27,5 [16,1; 42,8] | 27,5 [16,1; 42,8] |
| O20 | 36 | 75,0 [58,9; 86,2] | 11,1 [4,4; 25,3] | 13,9 [6,1; 28,7] | 38,9 [24,8; 55,1] | 30,6 [18,0; 46,9] | 33,3 [20,2; 49,7] | 44,4 [29,5; 60,4] |
| O50 | 40 | 47,5 [32,9; 62,5] | 5,0 [1,4; 16,5] | 17,5 [8,7; 31,9] | 27,5 [16,1; 42,8] | 20,0 [10,5; 34,8] | 25,0 [14,2; 40,2] | 25,0 [14,2; 40,2] |
| O80 | 40 | 35,0 [22,1; 50,5] | 5,0 [1,4; 16,5] | 12,5 [5,5; 26,1] | 5,0 [1,4; 16,5] | 7,5 [2,6; 19,9] | 5,0 [1,4; 16,5] | 10,0 [4,0; 23,1] |

## McNemar exacta pareada: Detección

Celdas: episodios en que solo acierta el primero / solo el segundo; p.

| Par | Global | I0 | I25 | I50 | O20 | O50 | O80 |
|---|---|---|---|---|---|---|---|
| CLIPSeg vs VLMaps-S24 A | 130/10; 8,9·10^-28 | 26/0; 3,0·10^-8 | 21/1; 1,1·10^-5 | 20/1; 2,1·10^-5 | 20/1; 2,1·10^-5 | 21/3; 2,8·10^-4 | 22/4; 5,3·10^-4 |
| CLIPSeg vs VLMaps-S24 B | 99/11; 7,4·10^-19 | 22/0; 4,8·10^-7 | 17/1; 1,4·10^-4 | 12/1; 0,003 | 16/1; 2,7·10^-4 | 14/4; 0,031 | 18/4; 0,004 |
| CLIPSeg vs VLMaps-Dense A | 123/11; 4,1·10^-25 | 22/0; 4,8·10^-7 | 21/1; 1,1·10^-5 | 20/1; 2,1·10^-5 | 20/1; 2,1·10^-5 | 18/4; 0,004 | 22/4; 5,3·10^-4 |
| CLIPSeg vs VLMaps-Dense B | 57/17; 3,4·10^-6 | 10/0; 0,002 | 9/1; 0,021 | 8/1; 0,039 | 8/1; 0,039 | 12/6; 0,238 | 10/8; 0,815 |
| VLMaps-S24 A vs VLMaps-Dense A | 0/8; 0,008 | 0/4; 0,125 | 0/0; 1,000 | 0/0; 1,000 | 0/0; 1,000 | 0/4; 0,125 | 0/0; 1,000 |
| VLMaps-S24 B vs VLMaps-Dense B | 4/52; 1,1·10^-11 | 0/12; 4,9·10^-4 | 0/8; 0,008 | 0/4; 0,125 | 0/8; 0,008 | 4/8; 0,388 | 0/12; 4,9·10^-4 |
| VLMaps-S24 A vs VLMaps-S24 B | 0/32; 4,7·10^-10 | 0/4; 0,125 | 0/4; 0,125 | 0/8; 0,008 | 0/4; 0,125 | 0/8; 0,008 | 0/4; 0,125 |
| VLMaps-Dense A vs VLMaps-Dense B | 4/76; 2,8·10^-18 | 0/12; 4,9·10^-4 | 0/12; 4,9·10^-4 | 0/12; 4,9·10^-4 | 0/12; 4,9·10^-4 | 4/12; 0,077 | 0/16; 3,1·10^-5 |
| CLIPSeg vs VLMaps-Dense-FOV A | 124/7; 8,7·10^-29 | 22/0; 4,8·10^-7 | 21/1; 1,1·10^-5 | 20/1; 2,1·10^-5 | 20/1; 2,1·10^-5 | 19/4; 0,003 | 22/0; 4,8·10^-7 |
| CLIPSeg vs VLMaps-Dense-FOV B | 92/10; 9,4·10^-18 | 17/0; 1,5·10^-5 | 13/1; 0,002 | 13/1; 0,002 | 12/1; 0,003 | 18/4; 0,004 | 19/3; 8,6·10^-4 |
| VLMaps-Dense A vs VLMaps-Dense-FOV A | 5/0; 0,062 | 0/0; 1,000 | 0/0; 1,000 | 0/0; 1,000 | 0/0; 1,000 | 1/0; 1,000 | 4/0; 0,125 |
| VLMaps-Dense B vs VLMaps-Dense-FOV B | 42/0; 4,5·10^-13 | 7/0; 0,016 | 4/0; 0,125 | 5/0; 0,062 | 4/0; 0,125 | 8/0; 0,008 | 14/0; 1,2·10^-4 |

## McNemar exacta pareada: Percepción correcta

Celdas: episodios en que solo acierta el primero / solo el segundo; p.

| Par | Global | I0 | I25 | I50 | O20 | O50 | O80 |
|---|---|---|---|---|---|---|---|
| CLIPSeg vs VLMaps-S24 A | 160/4; 2,5·10^-42 | 33/1; 4,1·10^-9 | 30/0; 1,9·10^-9 | 31/0; 9,3·10^-10 | 29/0; 3,7·10^-9 | 20/1; 2,1·10^-5 | 17/2; 7,3·10^-4 |
| CLIPSeg vs VLMaps-S24 B | 140/8; 2,8·10^-32 | 30/1; 3,0·10^-8 | 26/0; 3,0·10^-8 | 25/0; 6,0·10^-8 | 28/1; 1,1·10^-7 | 17/3; 0,003 | 14/3; 0,013 |
| CLIPSeg vs VLMaps-Dense A | 118/9; 2,3·10^-25 | 23/0; 2,4·10^-7 | 23/1; 3,0·10^-6 | 24/0; 1,2·10^-7 | 18/1; 7,6·10^-5 | 13/5; 0,096 | 17/2; 7,3·10^-4 |
| CLIPSeg vs VLMaps-Dense B | 126/10; 1,1·10^-26 | 24/1; 1,5·10^-6 | 23/1; 3,0·10^-6 | 24/0; 1,2·10^-7 | 21/1; 1,1·10^-5 | 17/4; 0,007 | 17/3; 0,003 |
| VLMaps-S24 A vs VLMaps-Dense A | 3/50; 5,5·10^-12 | 1/10; 0,012 | 0/8; 0,008 | 0/7; 0,016 | 0/12; 4,9·10^-4 | 0/11; 9,8·10^-4 | 2/2; 1,000 |
| VLMaps-S24 B vs VLMaps-Dense B | 25/41; 0,064 | 4/10; 0,180 | 3/7; 0,344 | 4/5; 1,000 | 4/11; 0,118 | 5/6; 1,000 | 5/2; 0,453 |
| VLMaps-S24 A vs VLMaps-S24 B | 2/26; 3,0·10^-6 | 0/3; 0,250 | 0/4; 0,125 | 0/6; 0,031 | 2/4; 0,688 | 0/5; 0,062 | 0/4; 0,125 |
| VLMaps-Dense A vs VLMaps-Dense B | 16/9; 0,230 | 3/3; 1,000 | 2/2; 1,000 | 2/2; 1,000 | 3/0; 0,250 | 5/0; 0,062 | 1/2; 1,000 |
| CLIPSeg vs VLMaps-Dense-FOV A | 116/9; 7,8·10^-25 | 23/1; 3,0·10^-6 | 21/1; 1,1·10^-5 | 21/0; 9,5·10^-7 | 19/1; 4,0·10^-5 | 15/4; 0,019 | 17/2; 7,3·10^-4 |
| CLIPSeg vs VLMaps-Dense-FOV B | 112/12; 1,7·10^-21 | 24/2; 1,0·10^-5 | 18/1; 7,6·10^-5 | 22/0; 4,8·10^-7 | 17/1; 1,4·10^-4 | 16/5; 0,027 | 15/3; 0,008 |
| VLMaps-Dense A vs VLMaps-Dense-FOV A | 5/7; 0,774 | 1/2; 1,000 | 0/2; 0,500 | 0/3; 0,250 | 1/0; 1,000 | 3/0; 0,250 | 0/0; 1,000 |
| VLMaps-Dense B vs VLMaps-Dense-FOV B | 9/25; 0,009 | 3/4; 1,000 | 0/5; 0,062 | 3/5; 0,727 | 1/5; 0,219 | 2/4; 0,688 | 0/2; 0,500 |

## McNemar exacta pareada: Éxito E2E estricto

Celdas: episodios en que solo acierta el primero / solo el segundo; p.

| Par | Global | I0 | I25 | I50 | O20 | O50 | O80 |
|---|---|---|---|---|---|---|---|
| CLIPSeg vs VLMaps-S24 A | 131/4; 6,3·10^-34 | 28/1; 1,1·10^-7 | 24/0; 1,2·10^-7 | 25/1; 8,0·10^-7 | 23/0; 2,4·10^-7 | 17/0; 1,5·10^-5 | 14/2; 0,004 |
| CLIPSeg vs VLMaps-S24 B | 112/7; 1,8·10^-25 | 25/1; 8,0·10^-7 | 21/1; 1,1·10^-5 | 19/1; 4,0·10^-5 | 22/0; 4,8·10^-7 | 14/2; 0,004 | 11/2; 0,022 |
| CLIPSeg vs VLMaps-Dense A | 106/18; 2,3·10^-16 | 21/2; 6,6·10^-5 | 21/4; 9,1·10^-4 | 22/3; 1,6·10^-4 | 17/4; 0,007 | 11/3; 0,057 | 14/2; 0,004 |
| CLIPSeg vs VLMaps-Dense B | 112/15; 1,6·10^-19 | 23/1; 3,0·10^-6 | 21/4; 9,1·10^-4 | 21/1; 1,1·10^-5 | 19/3; 8,6·10^-4 | 14/3; 0,013 | 14/3; 0,013 |
| VLMaps-S24 A vs VLMaps-Dense A | 4/43; 2,8·10^-9 | 1/9; 0,021 | 0/7; 0,016 | 1/6; 0,125 | 0/10; 0,002 | 0/9; 0,004 | 2/2; 1,000 |
| VLMaps-S24 B vs VLMaps-Dense B | 24/32; 0,350 | 4/6; 0,754 | 3/6; 0,508 | 4/2; 0,688 | 3/9; 0,146 | 5/6; 1,000 | 5/3; 0,727 |
| VLMaps-S24 A vs VLMaps-S24 B | 2/24; 1,0·10^-5 | 0/3; 0,250 | 0/4; 0,125 | 0/6; 0,031 | 2/3; 1,000 | 0/5; 0,062 | 0/3; 0,250 |
| VLMaps-Dense A vs VLMaps-Dense B | 19/10; 0,136 | 6/3; 0,508 | 2/2; 1,000 | 4/3; 1,000 | 3/0; 0,250 | 3/0; 0,250 | 1/2; 1,000 |
| CLIPSeg vs VLMaps-Dense-FOV A | 107/21; 4,5·10^-15 | 22/4; 5,3·10^-4 | 19/3; 8,6·10^-4 | 20/4; 0,002 | 19/4; 0,003 | 13/4; 0,049 | 14/2; 0,004 |
| CLIPSeg vs VLMaps-Dense-FOV B | 94/16; 1,3·10^-14 | 21/2; 6,6·10^-5 | 16/3; 0,004 | 17/1; 1,4·10^-4 | 15/4; 0,019 | 13/4; 0,049 | 12/2; 0,013 |
| VLMaps-Dense A vs VLMaps-Dense-FOV A | 7/9; 0,804 | 1/2; 1,000 | 1/2; 1,000 | 0/3; 0,250 | 2/0; 0,500 | 3/2; 1,000 | 0/0; 1,000 |
| VLMaps-Dense B vs VLMaps-Dense-FOV B | 7/26; 0,001 | 1/4; 0,375 | 1/5; 0,219 | 1/5; 0,219 | 1/6; 0,125 | 2/4; 0,688 | 1/2; 1,000 |

## Distancia final del robot al bbox del GT (m)

Mediana [P25; P75] sobre los episodios que navegaron (navigation_status ≠ NO_DETECTION), y entre paréntesis cuántos quedaron a ≤ 1,0 m del bbox / episodios que navegaron.

| Condición | CLIPSeg | VLMaps-S24 A | VLMaps-S24 B | VLMaps-Dense A | VLMaps-Dense B | VLMaps-Dense-FOV A | VLMaps-Dense-FOV B |
|---|---|---|---|---|---|---|---|
| Global | 0,76 [0,64; 0,94] (164/200) | 2,09 [1,06; 3,12] (18/80) | 1,79 [1,04; 3,16] (24/112) | 1,04 [0,81; 1,31] (42/88) | 1,59 [0,85; 4,36] (48/160) | 1,04 [0,82; 1,29] (40/83) | 1,13 [0,82; 1,48] (44/118) |
| I0 | 0,72 [0,60; 0,90] (34/38) | 2,27 [1,75; 2,71] (1/12) | 1,94 [1,06; 2,89] (1/16) | 1,28 [0,86; 1,36] (7/16) | 1,56 [0,89; 3,35] (8/28) | 1,27 [0,88; 1,36] (7/16) | 1,34 [0,96; 1,58] (6/21) |
| I25 | 0,76 [0,60; 0,90] (33/36) | 2,32 [1,89; 2,88] (1/16) | 2,18 [1,55; 3,56] (3/20) | 1,28 [0,82; 1,36] (6/16) | 1,42 [0,83; 3,40] (9/28) | 1,16 [0,84; 1,36] (6/16) | 1,30 [0,79; 1,51] (9/24) |
| I50 | 0,70 [0,60; 0,81] (32/35) | 2,48 [1,58; 2,79] (3/16) | 1,78 [1,00; 3,19] (6/24) | 1,12 [0,83; 1,29] (5/16) | 1,30 [0,71; 3,18] (9/28) | 1,08 [0,78; 1,22] (6/16) | 1,12 [0,73; 1,41] (9/23) |
| O20 | 0,75 [0,57; 0,88] (30/35) | 1,91 [0,77; 4,10] (7/16) | 1,77 [1,04; 3,15] (5/20) | 0,89 [0,76; 1,06] (10/16) | 1,24 [0,85; 4,33] (10/28) | 0,97 [0,80; 1,07] (10/16) | 1,05 [0,83; 1,34] (10/24) |
| O50 | 0,79 [0,74; 1,21] (20/30) | 1,82 [0,67; 3,22] (4/12) | 1,26 [0,89; 2,35] (7/20) | 0,88 [0,76; 0,92] (14/16) | 2,23 [0,88; 4,30] (8/24) | 0,89 [0,86; 1,04] (11/15) | 1,06 [0,90; 1,71] (7/16) |
| O80 | 0,91 [0,74; 2,70] (15/26) | 1,59 [1,22; 3,19] (2/8) | 1,42 [1,03; 2,35] (2/12) | 2,89 [1,25; 10,60] (0/8) | 4,12 [1,14; 12,14] (4/24) | 1,38 [1,19; 1,57] (0/4) | 1,08 [1,01; 1,39] (3/10) |

## Costo computacional (RTX 3090, 31 GB de RAM)

Media por escena sobre las escenas medidas (máximo entre paréntesis). Picos medidos a 1 Hz por proceso. VLMaps: la consulta y la VRAM/RAM de la consulta son del protocolo A (B es igual). Captura y build se comparten con merge2m; la VRAM/RAM pico de la consulta se midió por proceso solo en merge2m (misma carga del mapa y de CLIP).

| Bloque | Medida | Unidad | CLIPSeg | VLMaps-S24 | VLMaps-Dense |
|---|---|---|---|---|---|
| Mapeo offline (por escena) | Captura (paso completo) | min | – | 2,7 (3,0) | 39,3 (39,5) |
|  | Build del mapa | min | – | 0,6 (2,1) | 9,4 (9,7) |
|  | Dataset en disco | GB | – | 0,11 (0,11) | 3,19 (3,20) |
|  | Mapa en disco | GB | – | 0,25 (0,26) | 1,03 (1,06) |
|  | VRAM pico del build (proceso) | GiB | – | 6,2 (6,2) | 6,2 (6,2) |
|  | RAM pico del build | GiB | – | 5,5 (5,8) | 7,1 (7,7) |
| Consulta / percepción | Consulta VLMaps (carga + CLIP + índice + clustering) | s | – | 4,0 (4,1) | 4,7 (4,9) |
|  | VRAM pico de la consulta | GiB | – | 0,83 (1,14) | 1,13 (1,14) |
|  | RAM pico de la consulta | GiB | – | 2,62 (3,09) | 3,47 (4,33) |
|  | Latencia CLIPSeg /rgb→máscara, mediana | ms | 45 (56) | – | – |
|  | Latencia CLIPSeg, p95 | ms | 62 (74) | – | – |
|  | Tasa de máscaras CLIPSeg | Hz | 1,67 (1,81) | – | – |
|  | VRAM pico de clipseg_node | GiB | 1,19 (1,19) | – | – |
|  | RAM pico de clipseg_node | GiB | 1,49 (1,51) | – | – |
|  | RAM pico del provider VLMaps | GiB | – | 0,08 (0,09) | 0,10 (0,11) |
| Evaluación (4 episodios) | Tiempo de pared del paso eval | min | 8,1 (16,2) | 5,5 (7,2) | 5,5 (8,0) |
| Total | Tiempo de máquina, todas las escenas (incluye eval A y B) | h | 7,9 (59 esc.) | 11,3 (59 esc.) | 57,1 (59 esc.) |
| | Disco (datasets + mapas) | GB | 0,0 | 21,3 | 249,2 |

VLMaps-Dense-FOV usa el mapa de VLMaps-Dense (mismos costos de captura, build y disco). Su consulta tarda 9,0 s por escena (máx. 21,5), frente a 4,7 s de VLMaps-Dense, y necesita además una sesión de Isaac por escena para guardar la profundidad de la primera imagen de cada episodio (unos 1,3 min por escena: 1 h 04 min para 49 escenas).

## Reproducibilidad de CLIPSeg: corrida del autor frente al rerun (236 episodios)

| Métrica | Autor | Rerun | solo autor / solo rerun | p |
|---|---|---|---|---|
| Detección | 84,3 [79,1; 88,4] | 84,7 [79,6; 88,8] | 4/5 | 1,000 |
| Percepción correcta | 66,9 [60,7; 72,6] | 73,3 [67,3; 78,5] | 5/20 | 0,004 |
| Éxito E2E estricto | 53,8 [47,4; 60,1] | 60,6 [54,2; 66,6] | 4/20 | 0,002 |
