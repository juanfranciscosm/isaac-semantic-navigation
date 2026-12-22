# piloto vs noche1

Episodios pareados: 4 (solo en piloto: 0, solo en noche1: 20)

| Episodio | det | correcto | nav | meta | fallo | igual | err. centro 3D | err. bbox 3D | IoU | err. final meta | t. nav (sim) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| boxes_I0_P1 | 1 | 1 | SUCCEEDED | 0 → 1 | SUCCEEDED_OUTSIDE_GOAL_REGION → – | **no** | 0.327 → 0.316 (Δ -0.011) | 0.000 → 0.000 (Δ +0.000) | 0.571 → 0.560 (Δ -0.011) | 0.263 → 0.236 (Δ -0.027) | 59.383 → 59.017 (Δ -0.366) |
| boxes_I0_P2 | 1 | 1 | SUCCEEDED | 1 |  | sí | 0.543 → 0.529 (Δ -0.014) | 0.042 → 0.045 (Δ +0.003) | 0.631 → 0.708 (Δ +0.077) | 0.243 → 0.180 (Δ -0.063) | 23.500 → 32.700 (Δ +9.200) |
| boxes_I0_P3 | 1 | 0 | SUCCEEDED | 0 | WRONG_TARGET_INSTANCE | sí | 1.029 → 1.163 (Δ +0.134) | 0.258 → 0.370 (Δ +0.112) | 0.472 → 0.573 (Δ +0.101) | 0.267 → 0.310 (Δ +0.043) | 36.933 → 28.300 (Δ -8.633) |
| boxes_I0_P4 | 1 | 1 | SUCCEEDED | 1 |  | sí | 1.042 → 1.177 (Δ +0.135) | 0.292 → 0.114 (Δ -0.178) | 0.334 → 0.405 (Δ +0.072) | 0.110 → 0.216 (Δ +0.106) | 32.033 → 36.267 (Δ +4.234) |

Resultado idéntico (detección, objetivo correcto, estado de navegación, región de meta, motivo de fallo): 3/4

CSV usados:
- piloto: `~/indoor/evaluation/clipseg_pilot_results/boxes/I0/csv/boxes_I0_clipseg_final_20261209_064026.csv`
- noche1: `~/indoor/evaluation/clipseg_final_results/boxes/I0/csv/boxes_I0_clipseg_final_20261209_090042.csv`
