# piloto vs noche1

Episodios pareados: 4 (solo en piloto: 0, solo en noche1: 20)

| Episodio | det | correcto | nav | meta | fallo | igual | err. centro 3D | err. bbox 3D | IoU | err. final meta | t. nav (sim) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| cargo_vehicle_I0_P1 | 1 | 1 | SUCCEEDED | 1 |  | sí | 0.717 → 0.735 (Δ +0.018) | 0.000 → 0.000 (Δ +0.000) | 0.691 → 0.689 (Δ -0.002) | 0.079 → 0.093 (Δ +0.014) | 61.017 → 56.883 (Δ -4.134) |
| cargo_vehicle_I0_P2 | 1 | 1 | SUCCEEDED | 1 |  | sí | 0.683 → 1.247 (Δ +0.564) | 0.000 → 0.000 (Δ +0.000) | 0.684 → 0.669 (Δ -0.015) | 0.139 → 0.113 (Δ -0.026) | 61.033 → 61.883 (Δ +0.850) |
| cargo_vehicle_I0_P3 | 1 | 1 | SUCCEEDED | 1 |  | sí | 0.896 → 0.967 (Δ +0.071) | 0.000 → 0.000 (Δ +0.000) | 0.471 → 0.550 (Δ +0.079) | 0.159 → 0.236 (Δ +0.077) | 48.033 → 58.433 (Δ +10.400) |
| cargo_vehicle_I0_P4 | 1 | 1 | SUCCEEDED | 1 |  | sí | 1.697 → 1.493 (Δ -0.204) | 0.040 → 0.004 (Δ -0.036) | 0.603 → 0.509 (Δ -0.095) | 0.131 → 0.034 (Δ -0.097) | 32.400 → 35.333 (Δ +2.933) |

Resultado idéntico (detección, objetivo correcto, estado de navegación, región de meta, motivo de fallo): 4/4

CSV usados:
- piloto: `~/indoor/evaluation/clipseg_pilot_results/cargo_vehicle/I0/csv/cargo_vehicle_I0_clipseg_final_20261209_064815.csv`
- noche1: `~/indoor/evaluation/clipseg_final_results/cargo_vehicle/I0/csv/cargo_vehicle_I0_clipseg_final_20261209_094716.csv`
