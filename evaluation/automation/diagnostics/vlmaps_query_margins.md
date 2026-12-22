# VLMaps: por qué las consultas fijas dan 0 vóxeles (2026-11-26)

**Herramienta:** `tools/analysis/vlmaps_query_margins.py`. Solo se pasaron las consultas de los protocolos A y B; no se probaron nombres nuevos.

`index_map(query, with_init_cat=False)` del VLMaps publicado asigna cada vóxel a `argmax([query, "other"])`, con plantillas múltiples. Es lineal y en float32, así que el resultado no depende de la escala de la feature.

**localize A (29 escenas):** 0 vóxeles en todas. **localize B:** "box" da 92–1107 vóxeles, con una instancia por escena; "forklift" da 0 en las 6 escenas.

## Margen coseno (query − other) en la condición I0

| Escena | Consulta | Positivos (dentro del GT) | Margen dentro del GT, mediana | Margen fuera del GT, mediana | Norma de la feature dentro del GT, mediana |
|---|---|---|---|---|---|
| boxes_I0 | large stack of pink plastic crates on the bottom shelf | 0 | −0,290 | −0,283 | 7,07 |
| boxes_I0 | box | 849 (284) | −0,010 (máx. > 0) | −0,062 | 7,07 |
| cargo_vehicle_I0 | yellow forklift | 0 | −0,238 | −0,255 | 2,9e-16 |
| cargo_vehicle_I0 | forklift | 0 | −0,132 | −0,152 | 2,9e-16 |
| extinguisher_I0 | extinguisher | 0 | −0,104 | −0,142 | 1,6e-4 |
| electrical_panel_I0 | electrical panel | 0 | −0,089 | −0,108 | 6,5e-16 |
| cylindrical_container_I0 | cylindrical container | 0 | −0,104 | −0,100 | 1,8e-19 |

## Lectura

1. Dentro del objeto, "other" gana en todas las consultas fijas, salvo en algunos vóxeles con "box". El resultado no se debe al wrapper, que es idéntico al script del fork, ni a los frames: con "box" el target cae a 0,33 m del centro del GT, y el autor obtuvo 982 vóxeles con "box" en su propia captura.

2. La norma casi nula dentro del GT (1e-16 a 1e-19) se explica por la fusión del builder upstream (`vlmap_builder_cam.py`, ConceptFusion):
   - Un vóxel se inicializa con `feat·α`, donde `α = exp(−d²/1,2)` y d es la distancia de la cámara al punto.
   - Si un objeto solo se observa desde lejos, su feature queda escalada por un α diminuto. Por ejemplo, con d = 6 m, α ≈ 1e-13.
   - La pose de mapeo más cercana está a 5,0 m del extintor y a 5,8 m del panel eléctrico. El forklift y los barriles tienen poses a 1–2 m, pero la norma indica que tampoco quedaron en el campo de visión cercano.

   La escala no cambia el argmax. Lo que importa es que LSeg a esas distancias no separa la consulta de "other".

3. **Conclusión:** es el comportamiento de VLMaps publicado, con el protocolo de mapeo del autor (24 poses). No se corrigió ni se ajustó nada.
