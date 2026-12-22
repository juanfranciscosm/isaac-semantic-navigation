# Costos y recursos

## Costos por escena y método

Copiados de `evaluation/paper_tables_upstream_post/paper_tables.md` (corridas anteriores, todas las escenas; las escenas repetidas con lightfix, O20 y occfix tienen el mismo costo por escena).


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


## Mediciones de recursos controladas (noche 1, fase c)

Fuente: `evaluation/automation/final/resources_bench/summary.csv` (una escena, calentamiento y 5 repeticiones).

| Métrica | Valor | Unidad | n | Notas |
|---|---:|---|---:|---|
| lseg_latency_ms_mean | 262.83 | ms | 120 | 24 frames x 5 pasadas, 5 de calentamiento |
| lseg_latency_ms_median | 262.62 | ms | 120 |  |
| lseg_latency_ms_p95 | 266.57 | ms | 120 |  |
| lseg_torch_max_allocated_mib | 3436.2 | MiB | 1 | torch |
| lseg_vram_peak_mib_nvidia_smi | 6344.0 | MiB | 1 | proceso, nvidia-smi 1 Hz (incluye contexto CUDA) |
| clipseg_latency_ms_mean | 26.73 | ms | 120 | 24 frames x 5 pasadas, 5 de calentamiento |
| clipseg_latency_ms_median | 26.57 | ms | 120 |  |
| clipseg_latency_ms_p95 | 28.01 | ms | 120 |  |
| clipseg_torch_max_allocated_mib | 875.6 | MiB | 1 | torch |
| clipseg_vram_peak_mib_nvidia_smi | 1220.0 | MiB | 1 | proceso, nvidia-smi 1 Hz (incluye contexto CUDA) |
| build_sparse24_wall_s_mean | 32.3 | s | 5 | 24 frames; mín 31.6 máx 33.0 |
| build_sparse24_wall_s_sd | 0.6 | s | 5 |  |
| build_sparse24_vram_peak_mib | 6344.0 | MiB | 5 | create_map.py, nvidia-smi 1 Hz |
| build_sparse24_map_size_bytes | 247404488 | B | 1 |  |
| build_dense_wall_s_mean | 552.4 | s | 5 | 696 frames; mín 545.5 máx 558.1 |
| build_dense_wall_s_sd | 4.8 | s | 5 |  |
| build_dense_vram_peak_mib | 6344.0 | MiB | 5 | create_map.py, nvidia-smi 1 Hz |
| build_dense_map_size_bytes | 995491848 | B | 1 |  |
| context | escena boxes_I0; umbral CLIPSeg 0.5; NVIDIA GeForce RTX 3090, 580.196.07 |  |  | 2026-12-10 05:56:40 |
