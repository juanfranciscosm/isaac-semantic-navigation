# Corrección occfix: fracción visible en el primer frame

Corrección aprobada por el autor (2026-12-11). Regla única (tools/orchestrator/occfix.py): la caja de cada instancia GT ocupa su huella (bounds x, y) y va de zmin − 0.05 m a zmin + L·(zmax − zmin), L = 0.20 / 0.50 / 0.80, con la altura del objeto mismo; en electrical_panel solo la caja del panel, sin el conducto que baja al suelo (object_bounds.csv), igual en O20, O50 y O80. La cumplen las escenas O bien escaladas (runtime_usd/occfix/rule_check.csv).

Fracción visible = píxeles GT de la instancia esperada / píxeles GT en I0, posiciones P1 / P2 / P3 / P4.

## Rango de las otras escenas de cada condición

| Condición | n frames | mín | mediana | máx |
|---|---:|---:|---:|---:|
| O20 | 36 | 0.69 | 0.81 | 0.94 |
| O50 | 28 | 0.27 | 0.51 | 0.67 |
| O80 | 32 | 0.04 | 0.17 | 0.48 |

## Escenas corregidas

| Escena | Oclusor entregado (alto) | Visible entregado | Oclusor corregido (alto; prim con su nombre original) | Visible corregido | Rango condición | ¿Dentro? |
|---|---|---|---|---|---|---|
| extinguisher_O50 | Occluder_Extinguisher_O20 (0.185 m) | 0.73 / 0.73 / 0.71 / 0.69 | regla L=0.50: 0.387 m | 0.37 / 0.36 / 0.34 / 0.32 | 0.27–0.67 | sí |
| cylindrical_container_O50 | Occluder_Cylindrical_A01_O20 (0.230 m), Occluder_Cylindrical_A03_O20 (0.230 m) | 0.78 / 0.80 / 0.84 / 0.80 | regla L=0.50: 0.501 m (2 cajas) | 0.47 / 0.49 / 0.56 / 0.48 | 0.27–0.67 | sí |
| cylindrical_container_O80 | Occluder_Cylindrical_A01_O20 (0.230 m), Occluder_Cylindrical_A03_O20 (0.230 m) | 0.78 / 0.80 / 0.84 / 0.80 | regla L=0.80: 0.771 m (2 cajas) | 0.16 / 0.17 / 0.19 / 0.17 | 0.04–0.48 | sí |
| electrical_panel_O20 | Occluder_ElectricalPanel_O20 (0.392 m) | 0.95 / 0.95 / 0.95 / 0.95 | regla L=0.20: 0.170 m | 0.77 / 0.78 / 0.79 / 0.78 | 0.69–0.94 | sí |
| electrical_panel_O50 | Occluder_ElectricalPanel_O20 (0.392 m) | 0.95 / 0.95 / 0.95 / 0.95 | regla L=0.50: 0.349 m | 0.52 / 0.53 / 0.54 / 0.54 | 0.27–0.67 | sí |
| electrical_panel_O80 | Occluder_ElectricalPanel_O50 (0.906 m) | 0.87 / 0.88 / 0.87 / 0.86 | regla L=0.80: 0.529 m | 0.27 / 0.29 / 0.29 / 0.30 | 0.04–0.48 | sí |

Fuentes: start_frame_visibility/<objeto>/ (render original), labelled/ (objetos sin etiquetas en su USD), run_o20_as_provided/ y run_occfix/ (copias runtime). Alto = extensión vertical de la caja aplicada.
