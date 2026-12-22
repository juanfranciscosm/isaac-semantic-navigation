# Tablas 6–8 en el formato del paper, con nuestras columnas

Generado por `tools/analysis/paper_tables_author_format.py`.

## TABLE 6. Resultados por etapa del experimento.

| Stage | Paper | CLIPSeg (rerun) | VLMaps-S24 A | VLMaps-S24 B | VLMaps-Dense A | VLMaps-Dense B | VLMaps-Dense-FOV A | VLMaps-Dense-FOV B |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Episodes | 240 | 236 | 236 | 236 | 236 | 236 | 236 | 236 |
| Successful detections | 200 / 240 (83.3%) | 200 / 236 (84.7%) | 80 / 236 (33.9%) | 112 / 236 (47.5%) | 88 / 236 (37.3%) | 160 / 236 (67.8%) | 83 / 236 (35.2%) | 118 / 236 (50.0%) |
| Semantically correct targets | 159 / 240 (66.3%) | 173 / 236 (73.3%) | 17 / 236 (7.2%) | 41 / 236 (17.4%) | 64 / 236 (27.1%) | 57 / 236 (24.2%) | 66 / 236 (28.0%) | 73 / 236 (30.9%) |
| Strict E2E success | 128 / 240 (53.3%) | 143 / 236 (60.6%) | 16 / 236 (6.8%) | 38 / 236 (16.1%) | 55 / 236 (23.3%) | 46 / 236 (19.5%) | 57 / 236 (24.2%) | 65 / 236 (27.5%) |

*Nuestras columnas usan 236 episodios porque falta la escena extinguisher_O20 (O20 tiene 36).*  
*Todas las columnas VLMaps eligen el objetivo con el procedimiento del VLMaps publicado (instancia más cercana, sin fusionar instancias).*  
*Columnas: **Paper**: valores publicados por el autor (CLIPSeg, 240 episodios). **CLIPSeg (rerun)**: el mismo sistema CLIPSeg repetido en nuestra máquina (Isaac Sim 5.1, mismos Nav2, prompts y runner). **VLMaps-S24**: mapa VLMaps construido con 24 imágenes RGB-D (poses fijas). **VLMaps-Dense**: mapa VLMaps construido con 696 imágenes (grilla de 2 m × 6 orientaciones). **VLMaps-Dense-FOV**: mismo mapa Dense, pero en cada episodio solo cuentan los puntos del mapa visibles en la primera imagen de la cámara (la vista con la que empieza CLIPSeg). **A / B**: consulta de VLMaps: A = prompt exacto de CLIPSeg; B = nombre corto del objeto (igual a A en chair, cylindrical_container, electrical_panel, extinguisher y medical_bag).*

## TABLE 7a. Resultados por condición de evaluación: Detection.

| Condition | Paper | CLIPSeg (rerun) | VLMaps-S24 A | VLMaps-S24 B | VLMaps-Dense A | VLMaps-Dense B | VLMaps-Dense-FOV A | VLMaps-Dense-FOV B |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| I0 | 95.0% | 95.0% | 30.0% | 40.0% | 40.0% | 70.0% | 40.0% | 52.5% |
| I25 | 95.0% | 90.0% | 40.0% | 50.0% | 40.0% | 70.0% | 40.0% | 60.0% |
| I50 | 92.5% | 87.5% | 40.0% | 60.0% | 40.0% | 70.0% | 40.0% | 57.5% |
| O20 | 90.0% | 97.2% | 44.4% | 55.6% | 44.4% | 77.8% | 44.4% | 66.7% |
| O50 | 72.5% | 75.0% | 30.0% | 50.0% | 40.0% | 60.0% | 37.5% | 40.0% |
| O80 | 55.0% | 65.0% | 20.0% | 30.0% | 20.0% | 60.0% | 10.0% | 25.0% |

*Nuestras columnas usan 236 episodios porque falta la escena extinguisher_O20 (O20 tiene 36).*  
*Todas las columnas VLMaps eligen el objetivo con el procedimiento del VLMaps publicado (instancia más cercana, sin fusionar instancias).*  
*Columnas: **Paper**: valores publicados por el autor (CLIPSeg, 240 episodios). **CLIPSeg (rerun)**: el mismo sistema CLIPSeg repetido en nuestra máquina (Isaac Sim 5.1, mismos Nav2, prompts y runner). **VLMaps-S24**: mapa VLMaps construido con 24 imágenes RGB-D (poses fijas). **VLMaps-Dense**: mapa VLMaps construido con 696 imágenes (grilla de 2 m × 6 orientaciones). **VLMaps-Dense-FOV**: mismo mapa Dense, pero en cada episodio solo cuentan los puntos del mapa visibles en la primera imagen de la cámara (la vista con la que empieza CLIPSeg). **A / B**: consulta de VLMaps: A = prompt exacto de CLIPSeg; B = nombre corto del objeto (igual a A en chair, cylindrical_container, electrical_panel, extinguisher y medical_bag).*

## TABLE 7b. Resultados por condición de evaluación: Semantic correct.

| Condition | Paper | CLIPSeg (rerun) | VLMaps-S24 A | VLMaps-S24 B | VLMaps-Dense A | VLMaps-Dense B | VLMaps-Dense-FOV A | VLMaps-Dense-FOV B |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| I0 | 85.0% | 87.5% | 7.5% | 15.0% | 30.0% | 30.0% | 32.5% | 32.5% |
| I25 | 87.5% | 80.0% | 5.0% | 15.0% | 25.0% | 25.0% | 30.0% | 37.5% |
| I50 | 77.5% | 85.0% | 7.5% | 22.5% | 25.0% | 25.0% | 32.5% | 30.0% |
| O20 | 77.5% | 91.7% | 11.1% | 16.7% | 44.4% | 36.1% | 41.7% | 47.2% |
| O50 | 45.0% | 55.0% | 7.5% | 20.0% | 35.0% | 22.5% | 27.5% | 27.5% |
| O80 | 25.0% | 42.5% | 5.0% | 15.0% | 5.0% | 7.5% | 5.0% | 12.5% |

*Nuestras columnas usan 236 episodios porque falta la escena extinguisher_O20 (O20 tiene 36).*  
*Todas las columnas VLMaps eligen el objetivo con el procedimiento del VLMaps publicado (instancia más cercana, sin fusionar instancias).*  
*Columnas: **Paper**: valores publicados por el autor (CLIPSeg, 240 episodios). **CLIPSeg (rerun)**: el mismo sistema CLIPSeg repetido en nuestra máquina (Isaac Sim 5.1, mismos Nav2, prompts y runner). **VLMaps-S24**: mapa VLMaps construido con 24 imágenes RGB-D (poses fijas). **VLMaps-Dense**: mapa VLMaps construido con 696 imágenes (grilla de 2 m × 6 orientaciones). **VLMaps-Dense-FOV**: mismo mapa Dense, pero en cada episodio solo cuentan los puntos del mapa visibles en la primera imagen de la cámara (la vista con la que empieza CLIPSeg). **A / B**: consulta de VLMaps: A = prompt exacto de CLIPSeg; B = nombre corto del objeto (igual a A en chair, cylindrical_container, electrical_panel, extinguisher y medical_bag).*

## TABLE 7c. Resultados por condición de evaluación: E2E.

| Condition | Paper | CLIPSeg (rerun) | VLMaps-S24 A | VLMaps-S24 B | VLMaps-Dense A | VLMaps-Dense B | VLMaps-Dense-FOV A | VLMaps-Dense-FOV B |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| I0 | 70.0% | 75.0% | 7.5% | 15.0% | 27.5% | 20.0% | 30.0% | 27.5% |
| I25 | 72.5% | 65.0% | 5.0% | 15.0% | 22.5% | 22.5% | 25.0% | 32.5% |
| I50 | 62.5% | 67.5% | 7.5% | 22.5% | 20.0% | 17.5% | 27.5% | 27.5% |
| O20 | 60.0% | 75.0% | 11.1% | 13.9% | 38.9% | 30.6% | 33.3% | 44.4% |
| O50 | 37.5% | 47.5% | 5.0% | 17.5% | 27.5% | 20.0% | 25.0% | 25.0% |
| O80 | 17.5% | 35.0% | 5.0% | 12.5% | 5.0% | 7.5% | 5.0% | 10.0% |

*Nuestras columnas usan 236 episodios porque falta la escena extinguisher_O20 (O20 tiene 36).*  
*Todas las columnas VLMaps eligen el objetivo con el procedimiento del VLMaps publicado (instancia más cercana, sin fusionar instancias).*  
*Columnas: **Paper**: valores publicados por el autor (CLIPSeg, 240 episodios). **CLIPSeg (rerun)**: el mismo sistema CLIPSeg repetido en nuestra máquina (Isaac Sim 5.1, mismos Nav2, prompts y runner). **VLMaps-S24**: mapa VLMaps construido con 24 imágenes RGB-D (poses fijas). **VLMaps-Dense**: mapa VLMaps construido con 696 imágenes (grilla de 2 m × 6 orientaciones). **VLMaps-Dense-FOV**: mismo mapa Dense, pero en cada episodio solo cuentan los puntos del mapa visibles en la primera imagen de la cámara (la vista con la que empieza CLIPSeg). **A / B**: consulta de VLMaps: A = prompt exacto de CLIPSeg; B = nombre corto del objeto (igual a A en chair, cylindrical_container, electrical_panel, extinguisher y medical_bag).*

## TABLE 7d. Resultados por condición de evaluación: 3D error.

| Condition | Paper | CLIPSeg (rerun) | VLMaps-S24 A | VLMaps-S24 B | VLMaps-Dense A | VLMaps-Dense B | VLMaps-Dense-FOV A | VLMaps-Dense-FOV B |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| I0 | 0.450 m | 0.436 m | 0.503 m | 0.541 m | 0.425 m | 0.423 m | 0.499 m | 0.374 m |
| I25 | 0.438 m | 0.447 m | 0.661 m | 0.610 m | 0.344 m | 0.380 m | 0.448 m | 0.445 m |
| I50 | 0.479 m | 0.468 m | 0.904 m | 0.584 m | 0.348 m | 0.403 m | 0.481 m | 0.402 m |
| O20 | 0.444 m | 0.454 m | 0.635 m | 0.448 m | 0.368 m | 0.345 m | 0.381 m | 0.367 m |
| O50 | 0.573 m | 0.445 m | 0.367 m | 1.201 m | 0.513 m | 0.396 m | 0.570 m | 0.918 m |
| O80 | 0.713 m | 0.666 m | 0.408 m | 1.721 m | 0.557 m | 1.248 m | 0.438 m | 1.584 m |

*3D error: media de localization_error_3d_center_m sobre las detecciones semánticamente correctas; "–" si no hay ninguna.*  
*Nuestras columnas usan 236 episodios porque falta la escena extinguisher_O20 (O20 tiene 36).*  
*Todas las columnas VLMaps eligen el objetivo con el procedimiento del VLMaps publicado (instancia más cercana, sin fusionar instancias).*  
*Columnas: **Paper**: valores publicados por el autor (CLIPSeg, 240 episodios). **CLIPSeg (rerun)**: el mismo sistema CLIPSeg repetido en nuestra máquina (Isaac Sim 5.1, mismos Nav2, prompts y runner). **VLMaps-S24**: mapa VLMaps construido con 24 imágenes RGB-D (poses fijas). **VLMaps-Dense**: mapa VLMaps construido con 696 imágenes (grilla de 2 m × 6 orientaciones). **VLMaps-Dense-FOV**: mismo mapa Dense, pero en cada episodio solo cuentan los puntos del mapa visibles en la primera imagen de la cámara (la vista con la que empieza CLIPSeg). **A / B**: consulta de VLMaps: A = prompt exacto de CLIPSeg; B = nombre corto del objeto (igual a A en chair, cylindrical_container, electrical_panel, extinguisher y medical_bag).*

## TABLE 8. Distribución de tipos de fallo.

| Failure type | Paper: Episodes (%) | CLIPSeg (rerun): Episodes (%) | VLMaps-S24 A: Episodes (%) | VLMaps-S24 B: Episodes (%) | VLMaps-Dense A: Episodes (%) | VLMaps-Dense B: Episodes (%) | VLMaps-Dense-FOV A: Episodes (%) | VLMaps-Dense-FOV B: Episodes (%) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Wrong target instance | 41 (36.6%) | 27 (29.0%) | 63 (28.6%) | 71 (35.9%) | 24 (13.3%) | 103 (54.2%) | 17 (9.5%) | 45 (26.3%) |
| No detection | 40 (35.7%) | 36 (38.7%) | 156 (70.9%) | 124 (62.6%) | 148 (81.8%) | 76 (40.0%) | 153 (85.5%) | 118 (69.0%) |
| Outside goal region | 28 (25.0%) | 27 (29.0%) | 1 (0.5%) | 3 (1.5%) | 8 (4.4%) | 8 (4.2%) | 9 (5.0%) | 8 (4.7%) |
| Timeout | 3 (2.7%) | 3 (3.2%) | 0 (0.0%) | 0 (0.0%) | 1 (0.6%) | 3 (1.6%) | 0 (0.0%) | 0 (0.0%) |

*Fallos totales (episodios sin éxito E2E), base del porcentaje: Paper 112, CLIPSeg (rerun) 93, VLMaps-S24 A 220, VLMaps-S24 B 198, VLMaps-Dense A 181, VLMaps-Dense B 190, VLMaps-Dense-FOV A 179, VLMaps-Dense-FOV B 171.*  
*Nuestras columnas usan 236 episodios porque falta la escena extinguisher_O20 (O20 tiene 36).*  
*Todas las columnas VLMaps eligen el objetivo con el procedimiento del VLMaps publicado (instancia más cercana, sin fusionar instancias).*  
*Columnas: **Paper**: valores publicados por el autor (CLIPSeg, 240 episodios). **CLIPSeg (rerun)**: el mismo sistema CLIPSeg repetido en nuestra máquina (Isaac Sim 5.1, mismos Nav2, prompts y runner). **VLMaps-S24**: mapa VLMaps construido con 24 imágenes RGB-D (poses fijas). **VLMaps-Dense**: mapa VLMaps construido con 696 imágenes (grilla de 2 m × 6 orientaciones). **VLMaps-Dense-FOV**: mismo mapa Dense, pero en cada episodio solo cuentan los puntos del mapa visibles en la primera imagen de la cámara (la vista con la que empieza CLIPSeg). **A / B**: consulta de VLMaps: A = prompt exacto de CLIPSeg; B = nombre corto del objeto (igual a A en chair, cylindrical_container, electrical_panel, extinguisher y medical_bag).*
