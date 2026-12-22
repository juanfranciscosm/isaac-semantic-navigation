# chair_I0, sparse24, protocolo B (`chair`, igual a A) (2026-11-30)

Salida de `vlmaps_instance_attribution.py` y `vlmaps_instance_breakdown.py`
para el mapa sparse24. El análisis y la comparación con dense están en
`../chair_I0_dense_B/README.md`.

En resumen:

- Hay 865 positivos en CPU (864 en localize), en 2 instancias.
- La instancia 0, elegida en P1, P2 y P4, fusiona las dos sillas con la
  pared este (41,5 %), el suelo y los props vecinos.
- La instancia 1, elegida en P3, son 5 vóxeles de pared.
