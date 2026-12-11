# Variante `fov`: reglas fijadas antes de correr (2026-12-02)

Este documento se escribió y commiteó **antes** de generar cualquier
target o eval de `fov`. Si algo cambia después, se anota abajo, en
"Cambios", con fecha y motivo.

## Qué es

`fov` es una variante adicional de la consulta de VLMaps. No reemplaza a
`merge2m` (la corrida principal) ni a `upstream_post`, y tiene carpetas y
etiqueta propias:

- `evaluation/vlmaps_targets_fov[_dense]/`
- `evaluation/vlmaps_results_fov[_dense]/`
- `evaluation/automation/fov/<mapeo>/`
- sufijo `_fov` en los CSV del runner

Está montada **sobre `upstream_post`**. La única diferencia es que, en cada
episodio, solo cuentan los vóxeles positivos que la cámara del robot ve en
el primer frame del episodio. Así VLMaps parte de la misma información
visual inicial que CLIPSeg, pero conserva su mapa para la geometría.

## Reglas

1. **Mapa y puntuación.** Se usan los mismos mapas (sparse24 y dense) y la
   misma máscara 3D [consulta, other] que en `upstream_post`. Protocolos A y
   B como siempre: B reutiliza A donde `same_as_a`.

2. **Frame inicial.** Es el primer frame RGB-D de la cámara del robot cuya
   marca de tiempo es posterior al settle de 3,0 s de simulación, tras el
   teleport a Pk.
   - La secuencia es la de `evaluation_runner.prepare_episode`: PAUSED,
     `set_entity_state` con la pose de `<objeto>_positions.yaml` y twist
     nulo sobre `/World/jackal_basic/base_link`, PLAYING y settle.
   - En el runner, ese es el momento en que se llama a `reset_target` y
     CLIPSeg empieza a percibir.
   - Lo registra `tools/orchestrator/start_frame_visibility.py`
     (`container/start_frame_probe.py`), en una sesión de Isaac aparte
     con el mismo USD que la eval. La salida va a
     `~/vlmaps_data_diagnostics/start_frames/<escena>_<P>_{depth.npz,camera.json}`.
   - Se registra: `/depth` (32FC1), las K de `/camera_info`, los TF
     `odom→Camera` y `odom→base_link` en la marca del depth, y la pose
     World de `base_link` (`/get_entity_state`).
   - **Supuesto.** La pose del robot tras el settle es la misma en la sesión
     de la sonda y en la eval: mismo USD, misma pose, misma física.
     Diferencias del orden de milímetros no cambian la visibilidad con la
     tolerancia de la regla 4.

3. **Pose de la cámara en el odom del mapeo.**

   `T_map←cam = (World←odom_mapeo)⁻¹ · World←base_link · (odom←base_link)⁻¹ · odom←Camera`

   `World←odom_mapeo` sale de `<escena>_mapping_world_odom.yaml`.

4. **Visibilidad de un vóxel positivo.** Se usa su centro,
   `pcd_min + grid · cs`, en el odom del mapeo, llevado a la cámara.
   Cuenta como visible si se cumplen las cuatro condiciones:
   - `z_cam > 0,1 m`;
   - se proyecta con las K de `/camera_info` dentro de la imagen: píxel
     `(⌊u⌋, ⌊v⌋)`, `0 ≤ u < 1280` y `0 ≤ v < 720`;
   - el depth en ese píxel es finito y > 0;
   - **`|z_cam − depth| ≤ 0,30 m`**, es decir, no está tapado ni detrás de
     otra superficie.

   No hay límite de distancia máxima: cuenta lo que la cámara ve. La
   tolerancia de 0,30 m queda fija para todas las escenas y protocolos, y
   no se ajusta.

5. **Resto de `upstream_post`, solo sobre los vóxeles visibles.** Se usan
   las funciones del fork sin modificarlas:
   - `VLMap.get_pos`: pool a 2D, recorte, `binary_closing(3)`,
     `gaussian(0,8) > 0,5`, dilatación e islas;
   - `filter_small_objects(area > 10 celdas)`;
   - `select_nearest_obj` desde la posición nominal de inicio;
   - target = centro de la isla elegida, con z = mediana de sus vóxeles
     positivos;
   - meta = punto de la isla más cercano al robot más un standoff de
     0,8 m, que el provider recalcula con la pose real.

   La máscara filtrada entra en `get_pos` sustituyendo `index_map` en la
   instancia cargada de `VLMap`.

6. **Sin detección.** Si no queda ningún vóxel visible, o ninguna isla
   supera el filtro, el episodio no tiene entrada en el YAML y el runner
   registra `NO_DETECTION`.

7. **Ejecución y reporte.**
   - Mismo runner, Nav2, provider, criterios y regla de `target_correct`.
   - Corrida inicial: las 10 escenas I0, sparse24 y dense, A en las 10 y B
     en boxes, cargo_vehicle, computer, door y drinks_machine.
   - Se reporta junto a `merge2m` y `upstream_post`.

## Cambios

(ninguno)
