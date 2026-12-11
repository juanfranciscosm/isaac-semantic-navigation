# Tablas finales: CLIPSeg vs VLMaps (240 episodios pareados, 60 escenas)

**Versión final (2026-12-11), 240 episodios por método.** CLIPSeg = corrida definitiva (noche 1, umbral 0,50 en todos los objetos, copias runtime con etiquetas semánticas y lightfix en electrical_panel_I25 y cargo_vehicle_I50), extinguisher_O20 tal como lo entregó el autor y las 6 escenas con oclusor corregido (occfix: extinguisher_O50, cylindrical_container_O50/O80, electrical_panel_O20/O50/O80). VLMaps = corridas upstream_post/fov anteriores con esas mismas escenas reemplazadas (lightfix, o20_as_provided, occfix). `sources.csv` dice qué corrida aporta cada escena. Los costos son los de las corridas anteriores (por escena; las escenas repetidas tienen el mismo costo).

Episodios por método antes de parear: CLIPSeg 240, VLMaps-S24 A 240, VLMaps-S24 B 240, VLMaps-Dense A 240, VLMaps-Dense B 240, VLMaps-Dense-FOV A 240, VLMaps-Dense-FOV B 240.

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
| Global | 240 | 92,1 [88,0; 94,9] | 33,3 [27,7; 39,5] | 46,7 [40,5; 53,0] | 36,7 [30,8; 42,9] | 66,7 [60,5; 72,3] | 34,6 [28,9; 40,8] | 49,2 [42,9; 55,5] |
| I0 | 40 | 97,5 [87,1; 99,6] | 30,0 [18,1; 45,4] | 40,0 [26,3; 55,4] | 40,0 [26,3; 55,4] | 70,0 [54,6; 81,9] | 40,0 [26,3; 55,4] | 52,5 [37,5; 67,1] |
| I25 | 40 | 97,5 [87,1; 99,6] | 40,0 [26,3; 55,4] | 50,0 [35,2; 64,8] | 40,0 [26,3; 55,4] | 70,0 [54,6; 81,9] | 40,0 [26,3; 55,4] | 60,0 [44,6; 73,7] |
| I50 | 40 | 97,5 [87,1; 99,6] | 40,0 [26,3; 55,4] | 60,0 [44,6; 73,7] | 40,0 [26,3; 55,4] | 70,0 [54,6; 81,9] | 40,0 [26,3; 55,4] | 57,5 [42,2; 71,5] |
| O20 | 40 | 95,0 [83,5; 98,6] | 40,0 [26,3; 55,4] | 50,0 [35,2; 64,8] | 40,0 [26,3; 55,4] | 70,0 [54,6; 81,9] | 40,0 [26,3; 55,4] | 60,0 [44,6; 73,7] |
| O50 | 40 | 90,0 [76,9; 96,0] | 30,0 [18,1; 45,4] | 50,0 [35,2; 64,8] | 40,0 [26,3; 55,4] | 60,0 [44,6; 73,7] | 37,5 [24,2; 53,0] | 40,0 [26,3; 55,4] |
| O80 | 40 | 75,0 [59,8; 85,8] | 20,0 [10,5; 34,8] | 30,0 [18,1; 45,4] | 20,0 [10,5; 34,8] | 60,0 [44,6; 73,7] | 10,0 [4,0; 23,1] | 25,0 [14,2; 40,2] |

## Percepción correcta, % [IC Wilson 95 %]

| Condición | n | CLIPSeg | VLMaps-S24 A | VLMaps-S24 B | VLMaps-Dense A | VLMaps-Dense B | VLMaps-Dense-FOV A | VLMaps-Dense-FOV B |
|---|---|---|---|---|---|---|---|---|
| Global | 240 | 70,8 [64,8; 76,2] | 7,1 [4,5; 11,0] | 17,1 [12,8; 22,4] | 26,7 [21,5; 32,6] | 23,8 [18,8; 29,5] | 27,5 [22,2; 33,5] | 30,4 [24,9; 36,5] |
| I0 | 40 | 80,0 [65,2; 89,5] | 7,5 [2,6; 19,9] | 15,0 [7,1; 29,1] | 30,0 [18,1; 45,4] | 30,0 [18,1; 45,4] | 32,5 [20,1; 48,0] | 32,5 [20,1; 48,0] |
| I25 | 40 | 80,0 [65,2; 89,5] | 5,0 [1,4; 16,5] | 15,0 [7,1; 29,1] | 25,0 [14,2; 40,2] | 25,0 [14,2; 40,2] | 30,0 [18,1; 45,4] | 37,5 [24,2; 53,0] |
| I50 | 40 | 80,0 [65,2; 89,5] | 7,5 [2,6; 19,9] | 22,5 [12,3; 37,5] | 25,0 [14,2; 40,2] | 25,0 [14,2; 40,2] | 32,5 [20,1; 48,0] | 30,0 [18,1; 45,4] |
| O20 | 40 | 85,0 [70,9; 92,9] | 10,0 [4,0; 23,1] | 15,0 [7,1; 29,1] | 40,0 [26,3; 55,4] | 32,5 [20,1; 48,0] | 37,5 [24,2; 53,0] | 42,5 [28,5; 57,8] |
| O50 | 40 | 60,0 [44,6; 73,7] | 7,5 [2,6; 19,9] | 20,0 [10,5; 34,8] | 35,0 [22,1; 50,5] | 22,5 [12,3; 37,5] | 27,5 [16,1; 42,8] | 27,5 [16,1; 42,8] |
| O80 | 40 | 40,0 [26,3; 55,4] | 5,0 [1,4; 16,5] | 15,0 [7,1; 29,1] | 5,0 [1,4; 16,5] | 7,5 [2,6; 19,9] | 5,0 [1,4; 16,5] | 12,5 [5,5; 26,1] |

## Éxito E2E estricto, % [IC Wilson 95 %]

| Condición | n | CLIPSeg | VLMaps-S24 A | VLMaps-S24 B | VLMaps-Dense A | VLMaps-Dense B | VLMaps-Dense-FOV A | VLMaps-Dense-FOV B |
|---|---|---|---|---|---|---|---|---|
| Global | 240 | 62,1 [55,8; 68,0] | 6,7 [4,1; 10,6] | 15,8 [11,8; 21,0] | 22,9 [18,1; 28,6] | 19,2 [14,7; 24,6] | 23,8 [18,8; 29,5] | 27,1 [21,9; 33,0] |
| I0 | 40 | 70,0 [54,6; 81,9] | 7,5 [2,6; 19,9] | 15,0 [7,1; 29,1] | 27,5 [16,1; 42,8] | 20,0 [10,5; 34,8] | 30,0 [18,1; 45,4] | 27,5 [16,1; 42,8] |
| I25 | 40 | 72,5 [57,2; 83,9] | 5,0 [1,4; 16,5] | 15,0 [7,1; 29,1] | 22,5 [12,3; 37,5] | 22,5 [12,3; 37,5] | 25,0 [14,2; 40,2] | 32,5 [20,1; 48,0] |
| I50 | 40 | 75,0 [59,8; 85,8] | 7,5 [2,6; 19,9] | 22,5 [12,3; 37,5] | 20,0 [10,5; 34,8] | 17,5 [8,7; 31,9] | 27,5 [16,1; 42,8] | 27,5 [16,1; 42,8] |
| O20 | 40 | 75,0 [59,8; 85,8] | 10,0 [4,0; 23,1] | 12,5 [5,5; 26,1] | 35,0 [22,1; 50,5] | 27,5 [16,1; 42,8] | 30,0 [18,1; 45,4] | 40,0 [26,3; 55,4] |
| O50 | 40 | 45,0 [30,7; 60,2] | 5,0 [1,4; 16,5] | 17,5 [8,7; 31,9] | 27,5 [16,1; 42,8] | 20,0 [10,5; 34,8] | 25,0 [14,2; 40,2] | 25,0 [14,2; 40,2] |
| O80 | 40 | 35,0 [22,1; 50,5] | 5,0 [1,4; 16,5] | 12,5 [5,5; 26,1] | 5,0 [1,4; 16,5] | 7,5 [2,6; 19,9] | 5,0 [1,4; 16,5] | 10,0 [4,0; 23,1] |

## McNemar exacta pareada: Detección

Celdas: episodios en que solo acierta el primero / solo el segundo; p.

| Par | Global | I0 | I25 | I50 | O20 | O50 | O80 |
|---|---|---|---|---|---|---|---|
| CLIPSeg vs VLMaps-S24 A | 147/6; 2,9·10^-36 | 27/0; 1,5·10^-8 | 23/0; 2,4·10^-7 | 23/0; 2,4·10^-7 | 23/1; 3,0·10^-6 | 26/2; 3,0·10^-6 | 25/3; 2,7·10^-5 |
| CLIPSeg vs VLMaps-S24 B | 115/6; 3,0·10^-27 | 23/0; 2,4·10^-7 | 19/0; 3,8·10^-6 | 15/0; 6,1·10^-5 | 19/1; 4,0·10^-5 | 18/2; 4,0·10^-4 | 21/3; 2,8·10^-4 |
| CLIPSeg vs VLMaps-Dense A | 139/6; 5,4·10^-34 | 23/0; 2,4·10^-7 | 23/0; 2,4·10^-7 | 23/0; 2,4·10^-7 | 23/1; 3,0·10^-6 | 22/2; 3,6·10^-5 | 25/3; 2,7·10^-5 |
| CLIPSeg vs VLMaps-Dense B | 69/8; 3,1·10^-13 | 11/0; 9,8·10^-4 | 11/0; 9,8·10^-4 | 11/0; 9,8·10^-4 | 11/1; 0,006 | 14/2; 0,004 | 11/5; 0,210 |
| VLMaps-S24 A vs VLMaps-Dense A | 0/8; 0,008 | 0/4; 0,125 | 0/0; 1,000 | 0/0; 1,000 | 0/0; 1,000 | 0/4; 0,125 | 0/0; 1,000 |
| VLMaps-S24 B vs VLMaps-Dense B | 4/52; 1,1·10^-11 | 0/12; 4,9·10^-4 | 0/8; 0,008 | 0/4; 0,125 | 0/8; 0,008 | 4/8; 0,388 | 0/12; 4,9·10^-4 |
| VLMaps-S24 A vs VLMaps-S24 B | 0/32; 4,7·10^-10 | 0/4; 0,125 | 0/4; 0,125 | 0/8; 0,008 | 0/4; 0,125 | 0/8; 0,008 | 0/4; 0,125 |
| VLMaps-Dense A vs VLMaps-Dense B | 4/76; 2,8·10^-18 | 0/12; 4,9·10^-4 | 0/12; 4,9·10^-4 | 0/12; 4,9·10^-4 | 0/12; 4,9·10^-4 | 4/12; 0,077 | 0/16; 3,1·10^-5 |
| CLIPSeg vs VLMaps-Dense-FOV A | 141/3; 4,5·10^-38 | 23/0; 2,4·10^-7 | 23/0; 2,4·10^-7 | 23/0; 2,4·10^-7 | 23/1; 3,0·10^-6 | 23/2; 1,9·10^-5 | 26/0; 3,0·10^-8 |
| CLIPSeg vs VLMaps-Dense-FOV B | 108/5; 2,8·10^-26 | 18/0; 7,6·10^-6 | 15/0; 6,1·10^-5 | 16/0; 3,1·10^-5 | 15/1; 5,2·10^-4 | 22/2; 3,6·10^-5 | 22/2; 3,6·10^-5 |
| VLMaps-Dense A vs VLMaps-Dense-FOV A | 5/0; 0,062 | 0/0; 1,000 | 0/0; 1,000 | 0/0; 1,000 | 0/0; 1,000 | 1/0; 1,000 | 4/0; 0,125 |
| VLMaps-Dense B vs VLMaps-Dense-FOV B | 42/0; 4,5·10^-13 | 7/0; 0,016 | 4/0; 0,125 | 5/0; 0,062 | 4/0; 0,125 | 8/0; 0,008 | 14/0; 1,2·10^-4 |

## McNemar exacta pareada: Percepción correcta

Celdas: episodios en que solo acierta el primero / solo el segundo; p.

| Par | Global | I0 | I25 | I50 | O20 | O50 | O80 |
|---|---|---|---|---|---|---|---|
| CLIPSeg vs VLMaps-S24 A | 157/4; 1,9·10^-41 | 30/1; 3,0·10^-8 | 30/0; 1,9·10^-9 | 29/0; 3,7·10^-9 | 30/0; 1,9·10^-9 | 22/1; 5,7·10^-6 | 16/2; 0,001 |
| CLIPSeg vs VLMaps-S24 B | 137/8; 1,9·10^-31 | 27/1; 2,2·10^-7 | 26/0; 3,0·10^-8 | 23/0; 2,4·10^-7 | 29/1; 5,8·10^-8 | 19/3; 8,6·10^-4 | 13/3; 0,021 |
| CLIPSeg vs VLMaps-Dense A | 118/12; 4,7·10^-23 | 21/1; 1,1·10^-5 | 23/1; 3,0·10^-6 | 24/2; 1,0·10^-5 | 20/2; 1,2·10^-4 | 15/5; 0,041 | 15/1; 5,2·10^-4 |
| CLIPSeg vs VLMaps-Dense B | 124/11; 2,3·10^-25 | 21/1; 1,1·10^-5 | 23/1; 3,0·10^-6 | 23/1; 3,0·10^-6 | 22/1; 5,7·10^-6 | 19/4; 0,003 | 16/3; 0,004 |
| VLMaps-S24 A vs VLMaps-Dense A | 3/50; 5,5·10^-12 | 1/10; 0,012 | 0/8; 0,008 | 0/7; 0,016 | 0/12; 4,9·10^-4 | 0/11; 9,8·10^-4 | 2/2; 1,000 |
| VLMaps-S24 B vs VLMaps-Dense B | 25/41; 0,064 | 4/10; 0,180 | 3/7; 0,344 | 4/5; 1,000 | 4/11; 0,118 | 5/6; 1,000 | 5/2; 0,453 |
| VLMaps-S24 A vs VLMaps-S24 B | 2/26; 3,0·10^-6 | 0/3; 0,250 | 0/4; 0,125 | 0/6; 0,031 | 2/4; 0,688 | 0/5; 0,062 | 0/4; 0,125 |
| VLMaps-Dense A vs VLMaps-Dense B | 16/9; 0,230 | 3/3; 1,000 | 2/2; 1,000 | 2/2; 1,000 | 3/0; 0,250 | 5/0; 0,062 | 1/2; 1,000 |
| CLIPSeg vs VLMaps-Dense-FOV A | 117/13; 4,3·10^-22 | 21/2; 6,6·10^-5 | 21/1; 1,1·10^-5 | 22/3; 1,6·10^-4 | 21/2; 6,6·10^-5 | 17/4; 0,007 | 15/1; 5,2·10^-4 |
| CLIPSeg vs VLMaps-Dense-FOV B | 109/12; 9,9·10^-21 | 21/2; 6,6·10^-5 | 18/1; 7,6·10^-5 | 20/0; 1,9·10^-6 | 18/1; 7,6·10^-5 | 18/5; 0,011 | 14/3; 0,013 |
| VLMaps-Dense A vs VLMaps-Dense-FOV A | 5/7; 0,774 | 1/2; 1,000 | 0/2; 0,500 | 0/3; 0,250 | 1/0; 1,000 | 3/0; 0,250 | 0/0; 1,000 |
| VLMaps-Dense B vs VLMaps-Dense-FOV B | 9/25; 0,009 | 3/4; 1,000 | 0/5; 0,062 | 3/5; 0,727 | 1/5; 0,219 | 2/4; 0,688 | 0/2; 0,500 |

## McNemar exacta pareada: Éxito E2E estricto

Celdas: episodios en que solo acierta el primero / solo el segundo; p.

| Par | Global | I0 | I25 | I50 | O20 | O50 | O80 |
|---|---|---|---|---|---|---|---|
| CLIPSeg vs VLMaps-S24 A | 136/3; 1,3·10^-36 | 26/1; 4,2·10^-7 | 27/0; 1,5·10^-8 | 27/0; 1,5·10^-8 | 26/0; 3,0·10^-8 | 16/0; 3,1·10^-5 | 14/2; 0,004 |
| CLIPSeg vs VLMaps-S24 B | 118/7; 4,0·10^-27 | 23/1; 3,0·10^-6 | 24/1; 1,5·10^-6 | 21/0; 9,5·10^-7 | 25/0; 6,0·10^-8 | 14/3; 0,013 | 11/2; 0,022 |
| CLIPSeg vs VLMaps-Dense A | 108/14; 3,7·10^-19 | 19/2; 2,2·10^-4 | 22/2; 3,6·10^-5 | 23/1; 3,0·10^-6 | 20/4; 0,002 | 11/4; 0,118 | 13/1; 0,002 |
| CLIPSeg vs VLMaps-Dense B | 114/11; 9,6·10^-23 | 21/1; 1,1·10^-5 | 22/2; 3,6·10^-5 | 23/0; 2,4·10^-7 | 21/2; 6,6·10^-5 | 13/3; 0,021 | 14/3; 0,013 |
| VLMaps-S24 A vs VLMaps-Dense A | 4/43; 2,8·10^-9 | 1/9; 0,021 | 0/7; 0,016 | 1/6; 0,125 | 0/10; 0,002 | 0/9; 0,004 | 2/2; 1,000 |
| VLMaps-S24 B vs VLMaps-Dense B | 24/32; 0,350 | 4/6; 0,754 | 3/6; 0,508 | 4/2; 0,688 | 3/9; 0,146 | 5/6; 1,000 | 5/3; 0,727 |
| VLMaps-S24 A vs VLMaps-S24 B | 2/24; 1,0·10^-5 | 0/3; 0,250 | 0/4; 0,125 | 0/6; 0,031 | 2/3; 1,000 | 0/5; 0,062 | 0/3; 0,250 |
| VLMaps-Dense A vs VLMaps-Dense B | 19/10; 0,136 | 6/3; 0,508 | 2/2; 1,000 | 4/3; 1,000 | 3/0; 0,250 | 3/0; 0,250 | 1/2; 1,000 |
| CLIPSeg vs VLMaps-Dense-FOV A | 109/17; 1,3·10^-17 | 20/4; 0,002 | 20/1; 2,1·10^-5 | 22/3; 1,6·10^-4 | 21/3; 2,8·10^-4 | 13/5; 0,096 | 13/1; 0,002 |
| CLIPSeg vs VLMaps-Dense-FOV B | 98/14; 1,1·10^-16 | 19/2; 2,2·10^-4 | 17/1; 1,4·10^-4 | 20/1; 2,1·10^-5 | 17/3; 0,003 | 13/5; 0,096 | 12/2; 0,013 |
| VLMaps-Dense A vs VLMaps-Dense-FOV A | 7/9; 0,804 | 1/2; 1,000 | 1/2; 1,000 | 0/3; 0,250 | 2/0; 0,500 | 3/2; 1,000 | 0/0; 1,000 |
| VLMaps-Dense B vs VLMaps-Dense-FOV B | 7/26; 0,001 | 1/4; 0,375 | 1/5; 0,219 | 1/5; 0,219 | 1/6; 0,125 | 2/4; 0,688 | 1/2; 1,000 |

## Distancia final del robot al bbox del GT (m)

Mediana [P25; P75] sobre los episodios que navegaron (navigation_status ≠ NO_DETECTION), y entre paréntesis cuántos quedaron a ≤ 1,0 m del bbox / episodios que navegaron.

| Condición | CLIPSeg | VLMaps-S24 A | VLMaps-S24 B | VLMaps-Dense A | VLMaps-Dense B | VLMaps-Dense-FOV A | VLMaps-Dense-FOV B |
|---|---|---|---|---|---|---|---|
| Global | 0,79 [0,66; 1,00] (167/221) | 2,09 [1,06; 3,12] (18/80) | 1,79 [1,04; 3,16] (24/112) | 1,04 [0,81; 1,31] (42/88) | 1,59 [0,85; 4,36] (48/160) | 1,04 [0,82; 1,29] (40/83) | 1,13 [0,82; 1,48] (44/118) |
| I0 | 0,76 [0,62; 0,90] (31/39) | 2,27 [1,75; 2,71] (1/12) | 1,94 [1,06; 2,89] (1/16) | 1,28 [0,86; 1,36] (7/16) | 1,56 [0,89; 3,35] (8/28) | 1,27 [0,88; 1,36] (7/16) | 1,34 [0,96; 1,58] (6/21) |
| I25 | 0,76 [0,62; 0,91] (33/39) | 2,32 [1,89; 2,88] (1/16) | 2,18 [1,55; 3,56] (3/20) | 1,28 [0,82; 1,36] (6/16) | 1,42 [0,83; 3,40] (9/28) | 1,16 [0,84; 1,36] (6/16) | 1,30 [0,79; 1,51] (9/24) |
| I50 | 0,72 [0,57; 0,93] (31/39) | 2,48 [1,58; 2,79] (3/16) | 1,78 [1,00; 3,19] (6/24) | 1,12 [0,83; 1,29] (5/16) | 1,30 [0,71; 3,18] (9/28) | 1,08 [0,78; 1,22] (6/16) | 1,12 [0,73; 1,41] (9/23) |
| O20 | 0,76 [0,67; 0,88] (35/38) | 1,91 [0,77; 4,10] (7/16) | 1,77 [1,04; 3,15] (5/20) | 0,89 [0,76; 1,06] (10/16) | 1,24 [0,85; 4,33] (10/28) | 0,97 [0,80; 1,07] (10/16) | 1,05 [0,83; 1,34] (10/24) |
| O50 | 0,89 [0,76; 2,45] (22/36) | 1,82 [0,67; 3,22] (4/12) | 1,26 [0,89; 2,35] (7/20) | 0,88 [0,76; 0,92] (14/16) | 2,23 [0,88; 4,30] (8/24) | 0,89 [0,86; 1,04] (11/15) | 1,06 [0,90; 1,71] (7/16) |
| O80 | 1,10 [0,85; 4,90] (15/30) | 1,59 [1,22; 3,19] (2/8) | 1,42 [1,03; 2,35] (2/12) | 2,89 [1,25; 10,60] (0/8) | 4,12 [1,14; 12,14] (4/24) | 1,38 [1,19; 1,57] (0/4) | 1,08 [1,01; 1,39] (3/10) |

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

## Reproducibilidad de CLIPSeg: corrida del autor frente al rerun (240 episodios)

| Métrica | Autor | Rerun | solo autor / solo rerun | p |
|---|---|---|---|---|
| Detección | 83,3 [78,1; 87,5] | 92,1 [88,0; 94,9] | 0/21 | 9,5·10^-7 |
| Percepción correcta | 66,2 [60,1; 71,9] | 70,8 [64,8; 76,2] | 13/24 | 0,099 |
| Éxito E2E estricto | 53,3 [47,0; 59,5] | 62,1 [55,8; 68,0] | 10/31 | 0,001 |
