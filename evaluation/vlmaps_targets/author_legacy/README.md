# Objetivos VLMaps del autor (legado)

`boxes_I0.yaml` es el archivo que generó el autor a mano con
`localize_vlmaps_target.py` (consulta `box`). Se conserva solo como
referencia y **no** lo usa el benchmark automatizado.

Revisión de frames (2026-11-26):

- `start`: coordenadas Isaac **World** (copiadas de `boxes_positions.yaml`),
  aunque el archivo dice `frame: odom`.
- `target`: odom **del mapeo** (el frame del mapa). Pasado a World cae
  dentro del bbox GT de `boxes`.
- `goal`: mezcla de frames (0,8 m desde el target en odom hacia el start en
  World). Con el start correcto en odom, la meta se desplaza 0,26–0,91 m
  (P1 0,357, P2 0,732, P3 0,262, P4 0,908 m).

Los archivos que genera el orquestador
(`evaluation/vlmaps_targets/<escena>.yaml`) usan las posiciones P1–P4
llevadas al odom del mapeo; ver `docs/AUTOMATION.md`.
