# Verificación de las copias runtime (renders del primer frame)

## Etiquetas semánticas (copia `labels/` vs USD original)

Referencia: el mismo USD original renderizado en dos sesiones (n = 196 imágenes): diferencia media 1.19 (máx. por imagen 2.06) en 8 bits; píxeles con diferencia > 10: 0.42 % (máx. 1.67 %); |Δ luminancia| máx. 0.56.

| Escena | Pos | dif. media | % px > 10 | lum. original | lum. copia | px GT copia | px GT etiquetas en memoria |
|---|---|---|---|---|---|---|---|
| chair_I0 | P1 | 1.64 | 1.27 | 134.83 | 134.76 | 11019 | 11019 |
| chair_I0 | P2 | 1.39 | 0.67 | 127.94 | 127.95 | 20336 | 20338 |
| chair_I0 | P3 | 1.34 | 0.58 | 127.10 | 127.29 | 25980 | 25978 |
| chair_I0 | P4 | 1.39 | 0.68 | 135.65 | 135.73 | 13119 | 13121 |
| computer_I0 | P1 | 1.18 | 0.41 | 134.92 | 134.77 | 18433 | 18432 |
| computer_I0 | P2 | 1.14 | 0.46 | 127.98 | 128.02 | 28365 | 28365 |
| computer_I0 | P3 | 1.16 | 0.46 | 127.11 | 127.15 | 14611 | 14610 |
| computer_I0 | P4 | 1.16 | 0.42 | 135.74 | 135.74 | 20156 | 20159 |
| door_I0 | P1 | 1.38 | 0.88 | 134.79 | 134.91 | 76150 | 76149 |
| door_I0 | P2 | 1.30 | 0.63 | 127.98 | 127.97 | 106289 | 106292 |
| door_I0 | P3 | 1.26 | 0.54 | 127.21 | 127.12 | 90197 | 90196 |
| door_I0 | P4 | 1.27 | 0.55 | 135.68 | 135.75 | 65742 | 65669 |
| drinks_machine_I0 | P1 | 1.53 | 1.07 | 134.79 | 134.85 | 108591 | 108596 |
| drinks_machine_I0 | P2 | 1.30 | 0.48 | 127.97 | 128.01 | 75102 | 75101 |
| drinks_machine_I0 | P3 | 1.28 | 0.55 | 127.27 | 127.17 | 79350 | 79350 |
| drinks_machine_I0 | P4 | 1.36 | 0.74 | 135.78 | 135.76 | 66940 | 66940 |
| medical_bag_I0 | P1 | 1.14 | 0.33 | 134.94 | 134.77 | 14599 | 14599 |
| medical_bag_I0 | P2 | 1.22 | 0.56 | 127.98 | 127.98 | 38034 | 38034 |
| medical_bag_I0 | P3 | 1.17 | 0.43 | 127.15 | 127.08 | 27352 | 27352 |
| medical_bag_I0 | P4 | 1.35 | 0.94 | 135.80 | 135.77 | 8335 | 8338 |

## Lightfix (luminancia respecto a I0, misma posición)

| Escena | Pos | I0 | original | lightfix | original / I0 | lightfix / I0 |
|---|---|---|---|---|---|---|
| electrical_panel_I25 | P1 | 162.56 | 161.48 | 145.38 | 0.993 | 0.894 |
| electrical_panel_I25 | P2 | 155.93 | 155.35 | 138.91 | 0.996 | 0.891 |
| electrical_panel_I25 | P3 | 159.00 | 159.06 | 142.89 | 1.000 | 0.899 |
| electrical_panel_I25 | P4 | 164.38 | 164.16 | 148.13 | 0.999 | 0.901 |
| *resto de I25* | n = 36 | | | | | mediana 0.878 [0.842, 0.887] |
| cargo_vehicle_I50 | P1 | 120.04 | 103.58 | 81.93 | 0.863 | 0.683 |
| cargo_vehicle_I50 | P2 | 116.50 | 100.30 | 78.53 | 0.861 | 0.674 |
| cargo_vehicle_I50 | P3 | 122.21 | 107.16 | 86.57 | 0.877 | 0.708 |
| cargo_vehicle_I50 | P4 | 125.36 | 108.72 | 87.04 | 0.867 | 0.694 |
| *resto de I50* | n = 36 | | | | | mediana 0.719 [0.644, 0.761] |

Referencia de las capturas S24 (24 frames, `luminance_table.md`): I25/I0 ≈ 0.87, I50/I0 ≈ 0.71.
