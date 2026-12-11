# Resultados: CLIPSeg frente a VLMaps en el benchmark de navegación semántica

Resultados por episodio de CLIPSeg (repetido en nuestra máquina) y de seis variantes de VLMaps, sobre los mismos episodios, el mismo Nav2 y los mismos criterios de éxito que el paper. Todas las variantes VLMaps eligen el objetivo con el procedimiento del VLMaps publicado (instancia más cercana).

## Archivos

- `tablas.html`: Tablas 6, 7 y 8 en el formato del paper (la columna «Paper (corrida original, 240 ep.)» reproduce los valores publicados) y la tabla de costos.
- `tablas.md`: las mismas tablas de `tablas.html` en Markdown, con una primera línea que da el E2E global de cada método.
- `prompts.csv`: prompt de CLIPSeg, umbral usado (0.50) y umbral del yaml del autor, y consultas A y B de VLMaps por objeto.
- `episodios.csv`: una fila por episodio y método (7 × 240).
- `resumen_por_objeto.csv`: n y % de detección, objetivo correcto y E2E por método y objeto.
- `resumen_por_condicion.csv`: lo mismo por método y condición, con una fila Global.
- `costos.csv`: costo computacional; media por escena y máximo entre paréntesis (A y B comparten mapa). VLMaps-Dense-FOV va en la nota de `tablas.html`: usa el mapa Dense, su consulta tarda ~9 s y necesita una sesión extra de Isaac de ~1.3 min por escena.
- `episodios_completos/`: CSV completos del runner, uno por método (`clipseg.csv`, `vlmaps_s24_A.csv`, …, `vlmaps_dense_fov_B.csv`), con la corrida y el CSV de origen de cada episodio (`source_run`, `source_csv`) y el umbral (`threshold`). Su columna `scenario` usa nombres internos (escena + método + variante).

## Figuras

- `figuras/episodio_exito_medical_bag_I25_P2.jpg`: episodio CLIPSeg (medical_bag · I25 · P2 · éxito E2E); RGB inicial, máscara en la detección y vista final. Regla: mejor caso, el éxito E2E con mayor IoU de máscara (no es un episodio típico).
- `figuras/episodio_oclusion_cargo_vehicle_O50_P1.jpg`: episodio CLIPSeg (cargo_vehicle · O50 · P1 · instancia equivocada); RGB inicial, máscara en la detección y vista final. Regla: WRONG_TARGET_INSTANCE en O50/O80; objeto con más casos (cargo_vehicle), primero por condición y posición.
- `figuras/episodio_drinks_machine_drinks_machine_I0_P2.jpg`: episodio CLIPSeg (drinks_machine · I0 · P2 · llegó fuera de la región meta); RGB inicial, máscara en la detección y vista final. Regla: fallo más frecuente de drinks_machine (SUCCEEDED_OUTSIDE_GOAL_REGION), primero por condición y posición.
- `figuras/oclusiones_P1.png`: primer frame desde P1 en I0, O20, O50 y O80 de extinguisher, cylindrical_container y electrical_panel, con el oclusor entregado y con el corregido (occfix), y boxes como referencia; bajo cada imagen, la fracción visible del objeto (píxeles GT frente a I0).
- `figuras/lseg_vs_clipseg_2d.jpg`: test 2D con GT exacto en I0, una fila por objeto (la vista con más píxeles GT): RGB + GT, LSeg con la consulta A y con el nombre corto (B), y CLIPSeg con el prompt y el umbral del yaml del autor; recall en píxeles a la izquierda. Las vistas salen del mapeo dense a la altura de la cámara: en electrical_panel solo se ve el conducto (el GT del test es la malla completa, panel y conducto), y extinguisher y cylindrical_container ocupan pocos píxeles.

## Métodos

- **CLIPSeg**: CLIPSeg sobre la imagen actual de la cámara (mismo código, prompts y episodios que el paper).
- **VLMaps-S24-A**: mapa VLMaps construido con 24 imágenes RGB-D (poses fijas); consulta A = prompt de CLIPSeg.
- **VLMaps-S24-B**: el mismo mapa; consulta B = nombre corto de la categoría.
- **VLMaps-Dense-A**: mapa construido con 696 imágenes (grilla de 2 m × 6 orientaciones); consulta A.
- **VLMaps-Dense-B**: el mismo mapa Dense; consulta B.
- **VLMaps-Dense-FOV-A**: mapa Dense, pero solo cuentan los puntos visibles en la primera imagen del episodio; consulta A.
- **VLMaps-Dense-FOV-B**: lo mismo con la consulta B.

## Columnas de episodios.csv

- `method`: uno de los 7 métodos.
- `object`: objeto buscado (10 objetos).
- `condition`: I0, I25, I50 (iluminación) u O20, O50, O80 (oclusión).
- `position`: posición inicial del robot (P1–P4).
- `prompt`: texto que recibió el método.
- `threshold`: umbral de CLIPSeg usado en el episodio (0.50); vacío en VLMaps.
- `detected`: 1 si el método entregó un objetivo.
- `target_correct`: 1 si detectó y el punto estimado cae, en planta (x, y), en el bbox del objeto esperado ± 0.2 m; 0 en otro caso, también si no hubo detección.
- `goal_reached`: 1 si el robot terminó a ≤ 0.25 m de la meta publicada por el método; 0 en otro caso, también si no se navegó.
- `e2e_success`: 1 si `detected`, `target_correct` y `goal_reached` valen 1.
- `failure_type`: WRONG_TARGET_INSTANCE, NO_DETECTION, SUCCEEDED_OUTSIDE_GOAL_REGION o TIMEOUT; vacío si hubo éxito E2E.
- `mask_iou`: solo CLIPSeg; IoU entre la máscara de CLIPSeg (la última válida antes de habilitar Nav2) y la segmentación de instancias del objeto esperado en la misma imagen; vacío si no hubo máscara y en VLMaps (no produce máscara 2D).
- `localization_error_3d_m`: distancia 3D (m) del punto estimado al centro del objeto esperado; vacía si no hubo detección.
- `final_distance_to_bbox_m`: distancia 2D final (m) del robot al bbox del objeto esperado; vacía si no hubo detección o no se navegó.
- `navigation_time_s`: tiempo de navegación en tiempo simulado; 0 si no navegó.
- `run`: corrida que aporta el episodio (noche 1 (final), anterior (tablas previas), lightfix, o20_as_provided u occfix).

## Notas

1. Son 240 episodios por método (10 objetos × 6 condiciones × 4 posiciones), incluida la escena extinguisher_O20 tal como la entregó el autor.
2. Oclusores corregidos (aprobado por el autor): extinguisher_O50, cylindrical_container_O50/O80 y electrical_panel_O20/O50/O80 se corrieron con los USD `warehouse_<escena>_occfix.usd` (archivos nuevos junto a los originales; solo cambia el oclusor, ver `README_occfix.md`). La caja cubre el L = 20/50/80 % inferior de la altura del objeto; en electrical_panel la altura es la de la caja del panel, sin el conducto.
3. Luz corregida (lightfix): electrical_panel_I25 y cargo_vehicle_I50 se corrieron con los USD `warehouse_<escena>_lightfix.usd` (archivos nuevos junto a los originales; solo cambia la intensidad de la RectLight principal, 3750 y 2500, como las demás I25 / I50; ver `README_lightfix.md`).
4. Umbral de CLIPSeg 0.50 en todos los objetos (columna `threshold`); el umbral del yaml del autor va en `prompts.csv`.
5. Sin ruido en odometría ni en profundidad: odometría y profundidad del simulador, sin ruido añadido.
6. Hardware: GPU RTX 3090, Isaac Sim 5.1 y ROS 2 Jazzy en Docker.
