# Tablas finales (2026-12-11)

**Versión final (2026-12-11), 240 episodios por método.** CLIPSeg = corrida definitiva (noche 1, umbral 0,50 en todos los objetos, copias runtime con etiquetas semánticas y lightfix en electrical_panel_I25 y cargo_vehicle_I50), extinguisher_O20 tal como lo entregó el autor y las 6 escenas con oclusor corregido (occfix: extinguisher_O50, cylindrical_container_O50/O80, electrical_panel_O20/O50/O80). VLMaps = corridas upstream_post/fov anteriores con esas mismas escenas reemplazadas (lightfix, o20_as_provided, occfix). `sources.csv` dice qué corrida aporta cada escena. Los costos son los de las corridas anteriores (por escena; las escenas repetidas tienen el mismo costo).

- `paper_tables/`: tablas completas (Wilson 95 %, McNemar exacta), episodios pareados y costos.
- `author_format_tables.{md,tex,html}`: Tablas 6, 7 y 8 en el formato del autor.
- `costos_y_recursos.md`: costos por escena y recursos controlados (fase c).
- `variabilidad_entre_corridas.md`: boxes y cargo_vehicle.
- `episodes/`, `sources.csv`: episodios de cada método y la corrida que aporta cada escena.

| Método | Éxito E2E estricto (Tabla 6) |
|---|---:|
| Paper | 128 / 240 (53.3%) |
| CLIPSeg (rerun) | 149 / 240 (62.1%) |
| VLMaps-S24 A | 16 / 240 (6.7%) |
| VLMaps-S24 B | 38 / 240 (15.8%) |
| VLMaps-Dense A | 55 / 240 (22.9%) |
| VLMaps-Dense B | 46 / 240 (19.2%) |
| VLMaps-Dense-FOV A | 57 / 240 (23.8%) |
| VLMaps-Dense-FOV B | 65 / 240 (27.1%) |
