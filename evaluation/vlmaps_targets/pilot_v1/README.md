# Piloto v1 (CHECKPOINT B, 2026-11-26)

Primer piloto VLMaps de `boxes_I0`, con el prompt exacto de CLIPSeg (hoy
protocolo A) y la meta calculada desde la mediana del cluster (regla
anterior). Resultado: 0 vóxeles semánticos, 4 × `NO_DETECTION`. Los
resultados están en `evaluation/vlmaps_results/pilot_v1/boxes/I0/csv/`.

Se conserva solo como registro. El benchmark usa
`evaluation/vlmaps_targets/<A|B>/<escena>.yaml`, generado por
`tools/orchestrator/vlmaps_localize.py`, con la meta hacia el punto más
cercano de la instancia (ver `docs/AUTOMATION.md`).
