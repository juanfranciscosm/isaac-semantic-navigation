# Tablas 6–8 en el formato del paper, con nuestras columnas

Generado por `tools/analysis/final_release.py` (funciones de `paper_tables_author_format.py`).

## TABLE 6. Resultados por etapa del experimento.

| Stage | Paper | CLIPSeg (rerun) | VLMaps-S24 A | VLMaps-S24 B | VLMaps-Dense A | VLMaps-Dense B | VLMaps-Dense-FOV A | VLMaps-Dense-FOV B |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Episodes | 240 | 240 | 240 | 240 | 240 | 240 | 240 | 240 |
| Successful detections | 200 / 240 (83.3%) | 221 / 240 (92.1%) | 80 / 240 (33.3%) | 112 / 240 (46.7%) | 88 / 240 (36.7%) | 160 / 240 (66.7%) | 83 / 240 (34.6%) | 118 / 240 (49.2%) |
| Semantically correct targets | 159 / 240 (66.3%) | 170 / 240 (70.8%) | 17 / 240 (7.1%) | 41 / 240 (17.1%) | 64 / 240 (26.7%) | 57 / 240 (23.8%) | 66 / 240 (27.5%) | 73 / 240 (30.4%) |
| Strict E2E success | 128 / 240 (53.3%) | 149 / 240 (62.1%) | 16 / 240 (6.7%) | 38 / 240 (15.8%) | 55 / 240 (22.9%) | 46 / 240 (19.2%) | 57 / 240 (23.8%) | 65 / 240 (27.1%) |

*240 episodios por método (10 objetos × 6 condiciones × 4 posiciones), incluida extinguisher_O20 tal como la entregó el autor. Oclusor corregido (aprobado por el autor) en extinguisher_O50, cylindrical_container O50/O80 y electrical_panel O20/O50/O80 (src/.../README_occfix.md); luz corregida (lightfix) en electrical_panel_I25 y cargo_vehicle_I50 (src/.../README_lightfix.md).*  
*Todas las columnas VLMaps eligen el objetivo con el procedimiento del VLMaps publicado (instancia más cercana, sin fusionar instancias). Escenas repetidas (lightfix, extinguisher_O20, occfix): ver sources.csv.*  
*Columnas: **Paper**: valores publicados por el autor (CLIPSeg, 240 episodios). **CLIPSeg (rerun)**: CLIPSeg repetido en nuestra máquina (Isaac Sim 5.1, mismos Nav2, prompts y runner), umbral 0.50 en todos los objetos, corrida definitiva (noche 1) con las escenas corregidas. **VLMaps-S24**: mapa VLMaps construido con 24 imágenes RGB-D (poses fijas). **VLMaps-Dense**: mapa VLMaps construido con 696 imágenes (grilla de 2 m × 6 orientaciones). **VLMaps-Dense-FOV**: mismo mapa Dense, pero en cada episodio solo cuentan los puntos del mapa visibles en la primera imagen de la cámara (la vista con la que empieza CLIPSeg). **A / B**: consulta de VLMaps: A = prompt exacto de CLIPSeg; B = nombre corto del objeto (igual a A en chair, cylindrical_container, electrical_panel, extinguisher y medical_bag).*

## TABLE 7a. Resultados por condición de evaluación: Detection.

| Condition | Paper | CLIPSeg (rerun) | VLMaps-S24 A | VLMaps-S24 B | VLMaps-Dense A | VLMaps-Dense B | VLMaps-Dense-FOV A | VLMaps-Dense-FOV B |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| I0 | 95.0% | 97.5% | 30.0% | 40.0% | 40.0% | 70.0% | 40.0% | 52.5% |
| I25 | 95.0% | 97.5% | 40.0% | 50.0% | 40.0% | 70.0% | 40.0% | 60.0% |
| I50 | 92.5% | 97.5% | 40.0% | 60.0% | 40.0% | 70.0% | 40.0% | 57.5% |
| O20 | 90.0% | 95.0% | 40.0% | 50.0% | 40.0% | 70.0% | 40.0% | 60.0% |
| O50 | 72.5% | 90.0% | 30.0% | 50.0% | 40.0% | 60.0% | 37.5% | 40.0% |
| O80 | 55.0% | 75.0% | 20.0% | 30.0% | 20.0% | 60.0% | 10.0% | 25.0% |

*240 episodios por método (10 objetos × 6 condiciones × 4 posiciones), incluida extinguisher_O20 tal como la entregó el autor. Oclusor corregido (aprobado por el autor) en extinguisher_O50, cylindrical_container O50/O80 y electrical_panel O20/O50/O80 (src/.../README_occfix.md); luz corregida (lightfix) en electrical_panel_I25 y cargo_vehicle_I50 (src/.../README_lightfix.md).*  
*Todas las columnas VLMaps eligen el objetivo con el procedimiento del VLMaps publicado (instancia más cercana, sin fusionar instancias). Escenas repetidas (lightfix, extinguisher_O20, occfix): ver sources.csv.*  
*Columnas: **Paper**: valores publicados por el autor (CLIPSeg, 240 episodios). **CLIPSeg (rerun)**: CLIPSeg repetido en nuestra máquina (Isaac Sim 5.1, mismos Nav2, prompts y runner), umbral 0.50 en todos los objetos, corrida definitiva (noche 1) con las escenas corregidas. **VLMaps-S24**: mapa VLMaps construido con 24 imágenes RGB-D (poses fijas). **VLMaps-Dense**: mapa VLMaps construido con 696 imágenes (grilla de 2 m × 6 orientaciones). **VLMaps-Dense-FOV**: mismo mapa Dense, pero en cada episodio solo cuentan los puntos del mapa visibles en la primera imagen de la cámara (la vista con la que empieza CLIPSeg). **A / B**: consulta de VLMaps: A = prompt exacto de CLIPSeg; B = nombre corto del objeto (igual a A en chair, cylindrical_container, electrical_panel, extinguisher y medical_bag).*

## TABLE 7b. Resultados por condición de evaluación: Semantic correct.

| Condition | Paper | CLIPSeg (rerun) | VLMaps-S24 A | VLMaps-S24 B | VLMaps-Dense A | VLMaps-Dense B | VLMaps-Dense-FOV A | VLMaps-Dense-FOV B |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| I0 | 85.0% | 80.0% | 7.5% | 15.0% | 30.0% | 30.0% | 32.5% | 32.5% |
| I25 | 87.5% | 80.0% | 5.0% | 15.0% | 25.0% | 25.0% | 30.0% | 37.5% |
| I50 | 77.5% | 80.0% | 7.5% | 22.5% | 25.0% | 25.0% | 32.5% | 30.0% |
| O20 | 77.5% | 85.0% | 10.0% | 15.0% | 40.0% | 32.5% | 37.5% | 42.5% |
| O50 | 45.0% | 60.0% | 7.5% | 20.0% | 35.0% | 22.5% | 27.5% | 27.5% |
| O80 | 25.0% | 40.0% | 5.0% | 15.0% | 5.0% | 7.5% | 5.0% | 12.5% |

*240 episodios por método (10 objetos × 6 condiciones × 4 posiciones), incluida extinguisher_O20 tal como la entregó el autor. Oclusor corregido (aprobado por el autor) en extinguisher_O50, cylindrical_container O50/O80 y electrical_panel O20/O50/O80 (src/.../README_occfix.md); luz corregida (lightfix) en electrical_panel_I25 y cargo_vehicle_I50 (src/.../README_lightfix.md).*  
*Todas las columnas VLMaps eligen el objetivo con el procedimiento del VLMaps publicado (instancia más cercana, sin fusionar instancias). Escenas repetidas (lightfix, extinguisher_O20, occfix): ver sources.csv.*  
*Columnas: **Paper**: valores publicados por el autor (CLIPSeg, 240 episodios). **CLIPSeg (rerun)**: CLIPSeg repetido en nuestra máquina (Isaac Sim 5.1, mismos Nav2, prompts y runner), umbral 0.50 en todos los objetos, corrida definitiva (noche 1) con las escenas corregidas. **VLMaps-S24**: mapa VLMaps construido con 24 imágenes RGB-D (poses fijas). **VLMaps-Dense**: mapa VLMaps construido con 696 imágenes (grilla de 2 m × 6 orientaciones). **VLMaps-Dense-FOV**: mismo mapa Dense, pero en cada episodio solo cuentan los puntos del mapa visibles en la primera imagen de la cámara (la vista con la que empieza CLIPSeg). **A / B**: consulta de VLMaps: A = prompt exacto de CLIPSeg; B = nombre corto del objeto (igual a A en chair, cylindrical_container, electrical_panel, extinguisher y medical_bag).*

## TABLE 7c. Resultados por condición de evaluación: E2E.

| Condition | Paper | CLIPSeg (rerun) | VLMaps-S24 A | VLMaps-S24 B | VLMaps-Dense A | VLMaps-Dense B | VLMaps-Dense-FOV A | VLMaps-Dense-FOV B |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| I0 | 70.0% | 70.0% | 7.5% | 15.0% | 27.5% | 20.0% | 30.0% | 27.5% |
| I25 | 72.5% | 72.5% | 5.0% | 15.0% | 22.5% | 22.5% | 25.0% | 32.5% |
| I50 | 62.5% | 75.0% | 7.5% | 22.5% | 20.0% | 17.5% | 27.5% | 27.5% |
| O20 | 60.0% | 75.0% | 10.0% | 12.5% | 35.0% | 27.5% | 30.0% | 40.0% |
| O50 | 37.5% | 45.0% | 5.0% | 17.5% | 27.5% | 20.0% | 25.0% | 25.0% |
| O80 | 17.5% | 35.0% | 5.0% | 12.5% | 5.0% | 7.5% | 5.0% | 10.0% |

*240 episodios por método (10 objetos × 6 condiciones × 4 posiciones), incluida extinguisher_O20 tal como la entregó el autor. Oclusor corregido (aprobado por el autor) en extinguisher_O50, cylindrical_container O50/O80 y electrical_panel O20/O50/O80 (src/.../README_occfix.md); luz corregida (lightfix) en electrical_panel_I25 y cargo_vehicle_I50 (src/.../README_lightfix.md).*  
*Todas las columnas VLMaps eligen el objetivo con el procedimiento del VLMaps publicado (instancia más cercana, sin fusionar instancias). Escenas repetidas (lightfix, extinguisher_O20, occfix): ver sources.csv.*  
*Columnas: **Paper**: valores publicados por el autor (CLIPSeg, 240 episodios). **CLIPSeg (rerun)**: CLIPSeg repetido en nuestra máquina (Isaac Sim 5.1, mismos Nav2, prompts y runner), umbral 0.50 en todos los objetos, corrida definitiva (noche 1) con las escenas corregidas. **VLMaps-S24**: mapa VLMaps construido con 24 imágenes RGB-D (poses fijas). **VLMaps-Dense**: mapa VLMaps construido con 696 imágenes (grilla de 2 m × 6 orientaciones). **VLMaps-Dense-FOV**: mismo mapa Dense, pero en cada episodio solo cuentan los puntos del mapa visibles en la primera imagen de la cámara (la vista con la que empieza CLIPSeg). **A / B**: consulta de VLMaps: A = prompt exacto de CLIPSeg; B = nombre corto del objeto (igual a A en chair, cylindrical_container, electrical_panel, extinguisher y medical_bag).*

## TABLE 7d. Resultados por condición de evaluación: 3D error.

| Condition | Paper | CLIPSeg (rerun) | VLMaps-S24 A | VLMaps-S24 B | VLMaps-Dense A | VLMaps-Dense B | VLMaps-Dense-FOV A | VLMaps-Dense-FOV B |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| I0 | 0.450 m | 0.449 m | 0.503 m | 0.541 m | 0.425 m | 0.423 m | 0.499 m | 0.374 m |
| I25 | 0.438 m | 0.482 m | 0.661 m | 0.610 m | 0.344 m | 0.380 m | 0.448 m | 0.445 m |
| I50 | 0.479 m | 0.507 m | 0.904 m | 0.584 m | 0.348 m | 0.403 m | 0.481 m | 0.402 m |
| O20 | 0.444 m | 0.486 m | 0.635 m | 0.448 m | 0.368 m | 0.345 m | 0.381 m | 0.367 m |
| O50 | 0.573 m | 0.429 m | 0.367 m | 1.201 m | 0.513 m | 0.396 m | 0.570 m | 0.918 m |
| O80 | 0.713 m | 0.688 m | 0.408 m | 1.721 m | 0.557 m | 1.248 m | 0.438 m | 1.584 m |

*3D error: media de localization_error_3d_center_m sobre las detecciones semánticamente correctas; "–" si no hay ninguna.*  
*240 episodios por método (10 objetos × 6 condiciones × 4 posiciones), incluida extinguisher_O20 tal como la entregó el autor. Oclusor corregido (aprobado por el autor) en extinguisher_O50, cylindrical_container O50/O80 y electrical_panel O20/O50/O80 (src/.../README_occfix.md); luz corregida (lightfix) en electrical_panel_I25 y cargo_vehicle_I50 (src/.../README_lightfix.md).*  
*Todas las columnas VLMaps eligen el objetivo con el procedimiento del VLMaps publicado (instancia más cercana, sin fusionar instancias). Escenas repetidas (lightfix, extinguisher_O20, occfix): ver sources.csv.*  
*Columnas: **Paper**: valores publicados por el autor (CLIPSeg, 240 episodios). **CLIPSeg (rerun)**: CLIPSeg repetido en nuestra máquina (Isaac Sim 5.1, mismos Nav2, prompts y runner), umbral 0.50 en todos los objetos, corrida definitiva (noche 1) con las escenas corregidas. **VLMaps-S24**: mapa VLMaps construido con 24 imágenes RGB-D (poses fijas). **VLMaps-Dense**: mapa VLMaps construido con 696 imágenes (grilla de 2 m × 6 orientaciones). **VLMaps-Dense-FOV**: mismo mapa Dense, pero en cada episodio solo cuentan los puntos del mapa visibles en la primera imagen de la cámara (la vista con la que empieza CLIPSeg). **A / B**: consulta de VLMaps: A = prompt exacto de CLIPSeg; B = nombre corto del objeto (igual a A en chair, cylindrical_container, electrical_panel, extinguisher y medical_bag).*

## TABLE 8. Distribución de tipos de fallo.

| Failure type | Paper: Episodes (%) | CLIPSeg (rerun): Episodes (%) | VLMaps-S24 A: Episodes (%) | VLMaps-S24 B: Episodes (%) | VLMaps-Dense A: Episodes (%) | VLMaps-Dense B: Episodes (%) | VLMaps-Dense-FOV A: Episodes (%) | VLMaps-Dense-FOV B: Episodes (%) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Wrong target instance | 41 (36.6%) | 51 (56.0%) | 63 (28.1%) | 71 (35.1%) | 24 (13.0%) | 103 (53.1%) | 17 (9.3%) | 45 (25.7%) |
| No detection | 40 (35.7%) | 19 (20.9%) | 160 (71.4%) | 128 (63.4%) | 152 (82.2%) | 80 (41.2%) | 157 (85.8%) | 122 (69.7%) |
| Outside goal region | 28 (25.0%) | 18 (19.8%) | 1 (0.4%) | 3 (1.5%) | 8 (4.3%) | 8 (4.1%) | 9 (4.9%) | 8 (4.6%) |
| Timeout | 3 (2.7%) | 3 (3.3%) | 0 (0.0%) | 0 (0.0%) | 1 (0.5%) | 3 (1.5%) | 0 (0.0%) | 0 (0.0%) |

*Fallos totales (episodios sin éxito E2E), base del porcentaje: Paper 112, CLIPSeg (rerun) 91, VLMaps-S24 A 224, VLMaps-S24 B 202, VLMaps-Dense A 185, VLMaps-Dense B 194, VLMaps-Dense-FOV A 183, VLMaps-Dense-FOV B 175.*  
*240 episodios por método (10 objetos × 6 condiciones × 4 posiciones), incluida extinguisher_O20 tal como la entregó el autor. Oclusor corregido (aprobado por el autor) en extinguisher_O50, cylindrical_container O50/O80 y electrical_panel O20/O50/O80 (src/.../README_occfix.md); luz corregida (lightfix) en electrical_panel_I25 y cargo_vehicle_I50 (src/.../README_lightfix.md).*  
*Todas las columnas VLMaps eligen el objetivo con el procedimiento del VLMaps publicado (instancia más cercana, sin fusionar instancias). Escenas repetidas (lightfix, extinguisher_O20, occfix): ver sources.csv.*  
*Columnas: **Paper**: valores publicados por el autor (CLIPSeg, 240 episodios). **CLIPSeg (rerun)**: CLIPSeg repetido en nuestra máquina (Isaac Sim 5.1, mismos Nav2, prompts y runner), umbral 0.50 en todos los objetos, corrida definitiva (noche 1) con las escenas corregidas. **VLMaps-S24**: mapa VLMaps construido con 24 imágenes RGB-D (poses fijas). **VLMaps-Dense**: mapa VLMaps construido con 696 imágenes (grilla de 2 m × 6 orientaciones). **VLMaps-Dense-FOV**: mismo mapa Dense, pero en cada episodio solo cuentan los puntos del mapa visibles en la primera imagen de la cámara (la vista con la que empieza CLIPSeg). **A / B**: consulta de VLMaps: A = prompt exacto de CLIPSeg; B = nombre corto del objeto (igual a A en chair, cylindrical_container, electrical_panel, extinguisher y medical_bag).*
