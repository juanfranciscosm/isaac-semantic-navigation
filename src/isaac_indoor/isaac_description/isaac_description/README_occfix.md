# Escenas con oclusor corregido (occfix)

Archivos NUEVOS; los USD originales no se modifican. Cada `warehouse_<escena>_occfix.usd` es una copia byte a byte del USD usado en las corridas (columna Fuente) en la que solo cambia el oclusor: los prims Cube de /World/Occluders (mismas rutas y material) pasan a xformOpOrder = [translate, scale] con la caja de la regla, y se elimina xformOp:transform si lo había. Verificado spec a spec (tools/orchestrator/occfix.py).

Regla: para cada instancia GT, caja con la huella x, y del objeto y z de zmin − 0.05 m a zmin + L·(zmax − zmin), con L = 0.20 / 0.50 / 0.80. Altura del objeto = la del objeto mismo; en electrical_panel solo la caja del panel, sin el conducto que baja al suelo (aclaración del autor, 2026-12-11), igual en O20, O50 y O80.

| Escena | Fuente (md5) | Oclusor anterior → corregido | md5 del archivo nuevo |
|---|---|---|---|
| extinguisher_O50 | `evaluation/benchmark_clipseg_results/extinguisher/O50/scene/warehouse_extinguisher_O50.usd` (cc4d9b165af3e17d222dbd7dd453a66e) | Occluder_Extinguisher_O20 alto 0.185 m → Occluder_Extinguisher_O20: z 1.075–1.461 m (alto 0.387 m, L = 0.50) | 9b0f3afff3b7119071c05ef678e1ed79 |
| cylindrical_container_O50 | `evaluation/benchmark_clipseg_results/cylindrical_container/O50/scene/warehouse_cylindrical_container_O50.usd` (0d5e0d0a6e1d212452ba988a897628ef) | Occluder_Cylindrical_A01_O20 alto 0.230 m, Occluder_Cylindrical_A03_O20 alto 0.230 m → Occluder_Cylindrical_A01_O20: z 1.250–1.750 m (alto 0.501 m, L = 0.50); Occluder_Cylindrical_A03_O20: z 1.254–1.755 m (alto 0.501 m, L = 0.50) | 02614cfc8004f04d54c9cf0c93960beb |
| cylindrical_container_O80 | `evaluation/benchmark_clipseg_results/cylindrical_container/O80/scene/warehouse_cylindrical_container_O80.usd` (35172dc63851bd664da2953c3077bc10) | Occluder_Cylindrical_A01_O20 alto 0.230 m, Occluder_Cylindrical_A03_O20 alto 0.230 m → Occluder_Cylindrical_A01_O20: z 1.250–2.021 m (alto 0.771 m, L = 0.80); Occluder_Cylindrical_A03_O20: z 1.254–2.025 m (alto 0.771 m, L = 0.80) | bbcfb81fe0e190a00aa0f62cee6a2062 |
| electrical_panel_O20 | `src/isaac_indoor/isaac_description/isaac_description/warehouse_electrical_panel_O20.usd` (57164b1ed76b95643292f4a11b54143d) | Occluder_ElectricalPanel_O20 alto 0.392 m → Occluder_ElectricalPanel_O20: z 1.063–1.233 m (alto 0.170 m, L = 0.20) | 52b171db6b9773f9d7a0ae3921009a35 |
| electrical_panel_O50 | `evaluation/benchmark_clipseg_results/electrical_panel/O50/scene/warehouse_electrical_panel_O50.usd` (fd2d8c79cd34be8d285ed1230d418582) | Occluder_ElectricalPanel_O20 alto 0.392 m → Occluder_ElectricalPanel_O20: z 1.063–1.412 m (alto 0.349 m, L = 0.50) | 228697c3e2fbcd367dfee02feceb72a9 |
| electrical_panel_O80 | `evaluation/benchmark_clipseg_results/electrical_panel/O80/scene/warehouse_electrical_panel_O80.usd` (c028ac395fbcebb0663484406ebf1d88) | Occluder_ElectricalPanel_O50 alto 0.906 m → Occluder_ElectricalPanel_O50: z 1.063–1.592 m (alto 0.529 m, L = 0.80) | 3830249ef6e3572cfb2fa887b2e5b0ce |

Altura del objeto usada:

| Objeto | Instancia | zmin GT | zmin usado | zmax | alto |
|---|---|---|---|---|---|
| cylindrical_container | SM_BarelPlastic_A_01 | 1.2996 | 1.2996 | 2.201 | 0.9014 |
| cylindrical_container | SM_BarelPlastic_A_03 | 1.3042 | 1.3042 | 2.2055 | 0.9014 |
| electrical_panel | SM_FuseBox_24 | 0.0 | 1.113 | 1.7114 | 0.5985 |
| extinguisher | SM_FireExtinguisher_24 | 1.1245 | 1.1245 | 1.7981 | 0.6736 |

Specs cambiados por escena: evaluation/automation/runtime_usd/occfix/manifest.csv (columna changes). Las corridas usan las copias runtime de evaluation/automation/runtime_usd/occfix/<escena>/, con el mismo md5.
