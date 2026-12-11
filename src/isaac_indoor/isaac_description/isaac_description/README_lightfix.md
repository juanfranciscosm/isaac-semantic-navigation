# Escenas con luz corregida (lightfix)

Archivos NUEVOS; los USD originales no se modifican. Cada `warehouse_<escena>_lightfix.usd` es una copia byte a byte del USD usado en las corridas (`evaluation/automation/runtime_usd/lightfix/<escena>/`, mismo md5). Respecto de su fuente (columna Fuente) solo cambia un atributo: la intensidad de la luz principal, `/World/Warehouse_Empty_small_realtime/RectLight.inputs:intensity`. Se usa el valor de las demás escenas de la misma condición: I25 = 3750 e I50 = 2500. Se verificó spec a spec; el script es `tools/orchestrator/usd_runtime_variant.py` y su reporte, `variant_report.json`.

| Escena | Fuente (md5) | Cambio | md5 del archivo nuevo |
|---|---|---|---|
| electrical_panel_I25 | `evaluation/benchmark_clipseg_results/electrical_panel/I25/scene/warehouse_electrical_panel_I25.usd` (d65e9c082f688073e02293c0172cfeeb), escena usada en las corridas del paper | RectLight intensity: sin valor en la capa (queda la de I0) → 3750 | c0e092b385d17f935fead227b511a55a |
| cargo_vehicle_I50 | `src/isaac_indoor/isaac_description/isaac_description/warehouse_cargo_vehicle_I50.usd` (da1af19895a07b94ae11b6ad67a8dcfd) | RectLight intensity: 3750 → 2500 | d14739ada015cd59b78d73bbbd147e46 |

Nota sobre electrical_panel_I25: el `warehouse_electrical_panel_I25.usd` de esta carpeta (4f2a4bbfd717931e709344cf530639b3) ya tiene la RectLight a 3750. La escena usada en las corridas del paper no la tenía. Frente a ese archivo, la copia lightfix solo difiere en dos metadatos de edición de la capa, sin efecto en el render: `customLayerData.cameraSettings.Perspective.target` (diferencia ~1e-6) y `omni_layer.authoring_layer` (`./warehouse_electrical_panel_I0.usd` en la copia).

El robot se carga como payload relativo `./rover/graphs_diff_drive.usd`, igual que en los originales, y resuelve desde esta carpeta.
