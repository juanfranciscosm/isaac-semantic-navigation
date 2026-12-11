# Noche 1: corrida definitiva

- Inicio: 2026-12-09 18:00:00 KST
- Término: 2026-12-10 05:56:45 KST
- Corte configurado: 08:45
- Motivo de término: cola completa

## Fases

| Fase | exit | min | hechos | pendientes | fallidos | reintentados |
|---|---|---|---|---|---|---|
| a_clipseg | 0 | 504.9 | 59 | 0 | 0 | 1 |
| b_s24_capture_build | 0 | 6.4 | 4 | 0 | 0 | 0 |
| b_dense_capture_build | 0 | 97.3 | 4 | 0 | 0 | 0 |
| b_start_frames | 0 | 0.0 | – | – | – | – |
| b_s24_A | 0 | 11.6 | 4 | 0 | 0 | 0 |
| b_s24_B | 0 | 5.8 | 2 | 0 | 0 | 0 |
| b_dense_A | 0 | 11.5 | 4 | 0 | 0 | 0 |
| b_dense_B | 0 | 11.0 | 2 | 0 | 0 | 1 |
| b_fov_A | 0 | 11.8 | 4 | 0 | 0 | 0 |
| b_fov_B | 0 | 5.8 | 2 | 0 | 0 | 0 |
| c_resources | 0 | 50.5 | – | – | – | – |

## Fallos técnicos reintentados

- a_clipseg: cylindrical_container_O80 eval_clipseg: 2 intentos, estado done; csv in ~/indoor/evaluation/clipseg_final_results/cylindrical_container/O80/csv
- b_dense_B: cargo_vehicle_I50 eval_vlmaps_B: 2 intentos, estado done; csv in ~/indoor/evaluation/vlmaps_results_upstream_post_dense_lightfix/B/cargo_vehicle/I50/csv

## Fallidos

- ninguno

## Pendientes (quedan en state.csv para retomar)

- ninguno

## Procesos al terminar

- Detenidos por la cola: Isaac ninguno, contenedores ninguno
- Tras la limpieza: Isaac ninguno, contenedores indoor_* ninguno

## Variabilidad entre corridas (umbral 0.50 en ambas)

boxes y cargo_vehicle, episodio por episodio, noche 1 frente al rerun anterior (driver 580.178) y frente al piloto de hoy (mismo driver 580.196, solo I0). Ojo: cargo_vehicle_I50 usa esta noche la copia lightfix (RectLight 2500) y el rerun el USD original, así que ese par no mide solo variabilidad.

### boxes: rerun vs noche1

Episodios pareados: 24 (solo en rerun: 0, solo en noche1: 0)

| Episodio | det | correcto | nav | meta | fallo | igual | err. centro 3D | err. bbox 3D | IoU | err. final meta | t. nav (sim) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| boxes_I0_P1 | 1 | 1 | SUCCEEDED | 1 |  | sí | 0.355 → 0.316 (Δ -0.039) | 0.000 → 0.000 (Δ +0.000) | 0.599 → 0.560 (Δ -0.038) | 0.238 → 0.236 (Δ -0.002) | 52.017 → 59.017 (Δ +7.000) |
| boxes_I0_P2 | 1 | 1 | SUCCEEDED | 1 |  | sí | 0.525 → 0.529 (Δ +0.004) | 0.043 → 0.045 (Δ +0.002) | 0.702 → 0.708 (Δ +0.006) | 0.178 → 0.180 (Δ +0.002) | 32.900 → 32.700 (Δ -0.200) |
| boxes_I0_P3 | 1 | 0 | SUCCEEDED | 0 | WRONG_TARGET_INSTANCE | sí | 1.161 → 1.163 (Δ +0.002) | 0.384 → 0.370 (Δ -0.014) | 0.561 → 0.573 (Δ +0.013) | 0.316 → 0.310 (Δ -0.006) | 29.183 → 28.300 (Δ -0.883) |
| boxes_I0_P4 | 1 | 1 | SUCCEEDED | 1 |  | sí | 1.098 → 1.177 (Δ +0.079) | 0.099 → 0.114 (Δ +0.015) | 0.373 → 0.405 (Δ +0.033) | 0.249 → 0.216 (Δ -0.033) | 33.450 → 36.267 (Δ +2.817) |
| boxes_I25_P1 | 1 | 1 | SUCCEEDED | 1 |  | sí | 0.317 → 0.311 (Δ -0.006) | 0.000 → 0.000 (Δ +0.000) | 0.566 → 0.564 (Δ -0.003) | 0.241 → 0.226 (Δ -0.015) | 62.283 → 57.367 (Δ -4.916) |
| boxes_I25_P2 | 1 | 1 | SUCCEEDED | 1 |  | sí | 0.630 → 0.544 (Δ -0.086) | 0.034 → 0.050 (Δ +0.016) | 0.703 → 0.626 (Δ -0.077) | 0.150 → 0.088 (Δ -0.062) | 31.700 → 40.017 (Δ +8.317) |
| boxes_I25_P3 | 1 | 0 | SUCCEEDED | 0 | WRONG_TARGET_INSTANCE | sí | 1.211 → 1.164 (Δ -0.047) | 0.255 → 0.384 (Δ +0.129) | 0.369 → 0.565 (Δ +0.196) | 0.313 → 0.312 (Δ -0.001) | 29.083 → 28.967 (Δ -0.116) |
| boxes_I25_P4 | 1 | 1 | SUCCEEDED | 1 |  | sí | 1.019 → 1.294 (Δ +0.275) | 0.077 → 0.116 (Δ +0.039) | 0.339 → 0.561 (Δ +0.222) | 0.107 → 0.106 (Δ -0.001) | 33.217 → 39.050 (Δ +5.833) |
| boxes_I50_P1 | 1 | 1 | SUCCEEDED | 1 |  | sí | 0.308 → 0.306 (Δ -0.002) | 0.000 → 0.000 (Δ +0.000) | 0.575 → 0.588 (Δ +0.013) | 0.199 → 0.226 (Δ +0.027) | 43.400 → 62.883 (Δ +19.483) |
| boxes_I50_P2 | 1 | 1 | SUCCEEDED | 1 |  | sí | 0.741 → 0.751 (Δ +0.010) | 0.039 → 0.028 (Δ -0.011) | 0.424 → 0.420 (Δ -0.004) | 0.028 → 0.016 (Δ -0.012) | 46.467 → 44.400 (Δ -2.067) |
| boxes_I50_P3 | 1 | 1 | SUCCEEDED | 1 |  | sí | 1.191 → 1.204 (Δ +0.013) | 0.117 → 0.142 (Δ +0.025) | 0.582 → 0.569 (Δ -0.012) | 0.231 → 0.217 (Δ -0.014) | 40.550 → 41.917 (Δ +1.367) |
| boxes_I50_P4 | 1 | 1 | SUCCEEDED | 1 |  | sí | 0.909 → 0.901 (Δ -0.008) | 0.039 → 0.034 (Δ -0.005) | 0.666 → 0.628 (Δ -0.038) | 0.234 → 0.211 (Δ -0.023) | 23.583 → 22.350 (Δ -1.233) |
| boxes_O20_P1 | 1 | 1 | SUCCEEDED | 1 |  | sí | 0.366 → 0.372 (Δ +0.006) | 0.000 → 0.000 (Δ +0.000) | 0.411 → 0.404 (Δ -0.007) | 0.227 → 0.199 (Δ -0.028) | 60.633 → 34.683 (Δ -25.950) |
| boxes_O20_P2 | 1 | 1 | SUCCEEDED | 1 |  | sí | 0.927 → 0.608 (Δ -0.319) | 0.044 → 0.038 (Δ -0.006) | 0.438 → 0.648 (Δ +0.210) | 0.163 → 0.074 (Δ -0.089) | 30.767 → 31.233 (Δ +0.466) |
| boxes_O20_P3 | 1 | 0 | SUCCEEDED | 0 | WRONG_TARGET_INSTANCE | sí | 1.764 → 1.113 (Δ -0.651) | 1.196 → 0.400 (Δ -0.796) | 0.127 → 0.474 (Δ +0.347) | 0.303 → 0.341 (Δ +0.038) | 21.750 → 32.267 (Δ +10.517) |
| boxes_O20_P4 | 1 | 1 | SUCCEEDED | 1 |  | sí | 1.102 → 1.164 (Δ +0.062) | 0.092 → 0.298 (Δ +0.206) | 0.408 → 0.336 (Δ -0.072) | 0.201 → 0.206 (Δ +0.005) | 22.900 → 23.000 (Δ +0.100) |
| boxes_O50_P1 | 1 | 1 | SUCCEEDED | 1 → 0 | – → SUCCEEDED_OUTSIDE_GOAL_REGION | **no** | 0.330 → 0.320 (Δ -0.010) | 0.000 → 0.000 (Δ +0.000) | 0.453 → 0.451 (Δ -0.002) | 0.206 → 0.292 (Δ +0.086) | 57.700 → 61.633 (Δ +3.933) |
| boxes_O50_P2 | 1 | 1 | SUCCEEDED | 1 |  | sí | 0.783 → 1.258 (Δ +0.475) | 0.027 → 0.006 (Δ -0.021) | 0.614 → 0.497 (Δ -0.117) | 0.246 → 0.220 (Δ -0.026) | 33.400 → 29.617 (Δ -3.783) |
| boxes_O50_P3 | 1 | 0 | SUCCEEDED | 0 → 1 | WRONG_TARGET_INSTANCE | **no** | 2.004 → 1.804 (Δ -0.200) | 0.823 → 0.819 (Δ -0.004) | 0.009 → 0.050 (Δ +0.040) | 0.335 → 0.197 (Δ -0.138) | 27.367 → 30.817 (Δ +3.450) |
| boxes_O50_P4 | 1 | 1 | SUCCEEDED | 1 |  | sí | 0.782 → 0.771 (Δ -0.011) | 0.000 → 0.086 (Δ +0.086) | 0.460 → 0.189 (Δ -0.271) | 0.194 → 0.122 (Δ -0.072) | 30.633 → 31.983 (Δ +1.350) |
| boxes_O80_P1 | 1 | 1 | SUCCEEDED | 1 |  | sí | 1.871 → 1.875 (Δ +0.004) | 0.821 → 0.825 (Δ +0.004) | 0.588 → 0.612 (Δ +0.024) | 0.248 → 0.208 (Δ -0.040) | 26.850 → 26.367 (Δ -0.483) |
| boxes_O80_P2 | 1 | 1 | SUCCEEDED | 1 |  | sí | 1.844 → 1.511 (Δ -0.333) | 0.856 → 0.841 (Δ -0.015) | 0.599 → 0.578 (Δ -0.021) | 0.132 → 0.151 (Δ +0.019) | 28.617 → 33.233 (Δ +4.616) |
| boxes_O80_P3 | 1 | 0 | SUCCEEDED | 1 | WRONG_TARGET_INSTANCE | sí | 1.752 → 1.773 (Δ +0.021) | 0.979 → 0.959 (Δ -0.020) | 0.178 → 0.132 (Δ -0.046) | 0.211 → 0.221 (Δ +0.010) | 30.233 → 36.167 (Δ +5.934) |
| boxes_O80_P4 | 1 | 1 | SUCCEEDED | 1 |  | sí | 0.909 → 1.167 (Δ +0.258) | 0.101 → 0.327 (Δ +0.226) | 0.204 → 0.154 (Δ -0.050) | 0.127 → 0.248 (Δ +0.121) | 33.383 → 31.600 (Δ -1.783) |

Resultado idéntico (detección, objetivo correcto, estado de navegación, región de meta, motivo de fallo): 22/24

CSV usados:
- rerun: `~/indoor/evaluation/clipseg_rerun_results/boxes/I0/csv/boxes_I0_clipseg_rerun_20261126_020957.csv`
- rerun: `~/indoor/evaluation/clipseg_rerun_results/boxes/I25/csv/boxes_I25_clipseg_rerun_20261126_123913.csv`
- rerun: `~/indoor/evaluation/clipseg_rerun_results/boxes/I50/csv/boxes_I50_clipseg_rerun_20261126_163341.csv`
- rerun: `~/indoor/evaluation/clipseg_rerun_results/boxes/O20/csv/boxes_O20_clipseg_rerun_20261126_164135.csv`
- rerun: `~/indoor/evaluation/clipseg_rerun_results/boxes/O50/csv/boxes_O50_clipseg_rerun_20261126_164850.csv`
- rerun: `~/indoor/evaluation/clipseg_rerun_results/boxes/O80/csv/boxes_O80_clipseg_rerun_20261126_165633.csv`
- noche1: `~/indoor/evaluation/clipseg_final_results/boxes/I0/csv/boxes_I0_clipseg_final_20261209_090042.csv`
- noche1: `~/indoor/evaluation/clipseg_final_results/boxes/I25/csv/boxes_I25_clipseg_final_20261209_090844.csv`
- noche1: `~/indoor/evaluation/clipseg_final_results/boxes/I50/csv/boxes_I50_clipseg_final_20261209_091707.csv`
- noche1: `~/indoor/evaluation/clipseg_final_results/boxes/O20/csv/boxes_O20_clipseg_final_20261209_092550.csv`
- noche1: `~/indoor/evaluation/clipseg_final_results/boxes/O50/csv/boxes_O50_clipseg_final_20261209_093228.csv`
- noche1: `~/indoor/evaluation/clipseg_final_results/boxes/O80/csv/boxes_O80_clipseg_final_20261209_094025.csv`

### cargo_vehicle: rerun vs noche1

Episodios pareados: 24 (solo en rerun: 0, solo en noche1: 0)

| Episodio | det | correcto | nav | meta | fallo | igual | err. centro 3D | err. bbox 3D | IoU | err. final meta | t. nav (sim) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| cargo_vehicle_I0_P1 | 1 | 1 | SUCCEEDED | 1 |  | sí | 0.812 → 0.735 (Δ -0.077) | 0.000 → 0.000 (Δ +0.000) | 0.689 → 0.689 (Δ -0.001) | 0.056 → 0.093 (Δ +0.037) | 65.900 → 56.883 (Δ -9.017) |
| cargo_vehicle_I0_P2 | 1 | 1 | SUCCEEDED | 1 |  | sí | 1.470 → 1.247 (Δ -0.223) | 0.000 → 0.000 (Δ +0.000) | 0.585 → 0.669 (Δ +0.085) | 0.142 → 0.113 (Δ -0.029) | 67.350 → 61.883 (Δ -5.467) |
| cargo_vehicle_I0_P3 | 1 | 1 | SUCCEEDED | 1 |  | sí | 0.972 → 0.967 (Δ -0.005) | 0.000 → 0.000 (Δ +0.000) | 0.530 → 0.550 (Δ +0.020) | 0.183 → 0.236 (Δ +0.053) | 60.167 → 58.433 (Δ -1.734) |
| cargo_vehicle_I0_P4 | 1 | 1 | SUCCEEDED | 1 |  | sí | 1.611 → 1.493 (Δ -0.118) | 0.000 → 0.004 (Δ +0.004) | 0.589 → 0.509 (Δ -0.080) | 0.233 → 0.034 (Δ -0.199) | 33.300 → 35.333 (Δ +2.033) |
| cargo_vehicle_I25_P1 | 1 | 1 | SUCCEEDED | 1 |  | sí | 0.720 → 0.702 (Δ -0.018) | 0.000 → 0.000 (Δ +0.000) | 0.696 → 0.696 (Δ +0.000) | 0.084 → 0.181 (Δ +0.097) | 66.650 → 66.200 (Δ -0.450) |
| cargo_vehicle_I25_P2 | 1 | 1 | SUCCEEDED | 1 |  | sí | 1.174 → 1.160 (Δ -0.014) | 0.000 → 0.000 (Δ +0.000) | 0.665 → 0.675 (Δ +0.010) | 0.179 → 0.159 (Δ -0.020) | 56.733 → 56.350 (Δ -0.383) |
| cargo_vehicle_I25_P3 | 1 | 1 | SUCCEEDED | 1 |  | sí | 1.015 → 1.009 (Δ -0.006) | 0.000 → 0.000 (Δ +0.000) | 0.482 → 0.459 (Δ -0.023) | 0.154 → 0.151 (Δ -0.003) | 46.850 → 47.217 (Δ +0.367) |
| cargo_vehicle_I25_P4 | 1 | 1 | SUCCEEDED | 1 |  | sí | 1.410 → 1.465 (Δ +0.055) | 0.000 → 0.000 (Δ +0.000) | 0.594 → 0.593 (Δ -0.001) | 0.236 → 0.237 (Δ +0.001) | 36.983 → 36.867 (Δ -0.116) |
| cargo_vehicle_I50_P1 | 1 | 1 | SUCCEEDED | 1 |  | sí | 0.738 → 1.086 (Δ +0.348) | 0.000 → 0.000 (Δ +0.000) | 0.693 → 0.631 (Δ -0.062) | 0.117 → 0.105 (Δ -0.012) | 66.117 → 68.350 (Δ +2.233) |
| cargo_vehicle_I50_P2 | 1 | 1 | SUCCEEDED | 1 |  | sí | 1.151 → 1.168 (Δ +0.017) | 0.000 → 0.000 (Δ +0.000) | 0.675 → 0.638 (Δ -0.037) | 0.169 → 0.149 (Δ -0.020) | 53.317 → 54.000 (Δ +0.683) |
| cargo_vehicle_I50_P3 | 1 | 1 | SUCCEEDED | 1 |  | sí | 1.002 → 1.018 (Δ +0.016) | 0.000 → 0.000 (Δ +0.000) | 0.454 → 0.487 (Δ +0.034) | 0.149 → 0.153 (Δ +0.004) | 46.750 → 46.217 (Δ -0.533) |
| cargo_vehicle_I50_P4 | 1 | 1 | SUCCEEDED | 1 |  | sí | 1.453 → 1.415 (Δ -0.038) | 0.000 → 0.000 (Δ +0.000) | 0.596 → 0.569 (Δ -0.027) | 0.240 → 0.091 (Δ -0.149) | 34.717 → 46.500 (Δ +11.783) |
| cargo_vehicle_O20_P1 | 1 | 1 | SUCCEEDED | 1 |  | sí | 1.371 → 1.356 (Δ -0.015) | 0.062 → 0.051 (Δ -0.011) | 0.384 → 0.391 (Δ +0.007) | 0.188 → 0.154 (Δ -0.034) | 73.217 → 65.250 (Δ -7.967) |
| cargo_vehicle_O20_P2 | 1 | 1 | SUCCEEDED | 1 |  | sí | 0.667 → 1.554 (Δ +0.887) | 0.000 → 0.000 (Δ +0.000) | 0.673 → 0.456 (Δ -0.218) | 0.246 → 0.191 (Δ -0.055) | 60.117 → 45.017 (Δ -15.100) |
| cargo_vehicle_O20_P3 | 1 | 1 | SUCCEEDED | 1 |  | sí | 0.967 → 0.857 (Δ -0.110) | 0.000 → 0.000 (Δ +0.000) | 0.343 → 0.301 (Δ -0.041) | 0.016 → 0.033 (Δ +0.017) | 65.333 → 65.150 (Δ -0.183) |
| cargo_vehicle_O20_P4 | 1 | 1 | SUCCEEDED | 1 |  | sí | 1.598 → 1.607 (Δ +0.009) | 0.027 → 0.019 (Δ -0.008) | 0.407 → 0.465 (Δ +0.058) | 0.126 → 0.128 (Δ +0.002) | 35.100 → 27.233 (Δ -7.867) |
| cargo_vehicle_O50_P1 | 1 | 0 | TIMEOUT | 0 | WRONG_TARGET_INSTANCE | sí | 13.979 → 13.975 (Δ -0.004) | 12.119 → 12.098 (Δ -0.021) | 0.012 → 0.009 (Δ -0.003) | 14.022 → 12.336 (Δ -1.686) | 120.000 → 120.000 (Δ +0.000) |
| cargo_vehicle_O50_P2 | 1 | 0 | ABORTED | 0 | WRONG_TARGET_INSTANCE | sí | 14.568 → 14.461 (Δ -0.107) | 12.416 → 12.313 (Δ -0.103) | 0.000 → 0.000 (Δ +0.000) | 7.438 → 7.837 (Δ +0.399) | 66.900 → 60.000 (Δ -6.900) |
| cargo_vehicle_O50_P3 | 1 | 0 | SUCCEEDED → TIMEOUT | 1 → 0 | WRONG_TARGET_INSTANCE | **no** | 17.478 → 17.648 (Δ +0.170) | 15.552 → 15.720 (Δ +0.168) | 0.008 → 0.004 (Δ -0.003) | 0.241 → 0.747 (Δ +0.506) | 100.283 → 120.000 (Δ +19.717) |
| cargo_vehicle_O50_P4 | 1 | 0 | SUCCEEDED | 1 | WRONG_TARGET_INSTANCE | sí | 11.574 → 11.565 (Δ -0.009) | 9.931 → 9.923 (Δ -0.008) | 0.000 → 0.000 (Δ +0.000) | 0.106 → 0.101 (Δ -0.005) | 59.550 → 56.900 (Δ -2.650) |
| cargo_vehicle_O80_P1 | 1 | 0 | ABORTED | 0 | WRONG_TARGET_INSTANCE | sí | 13.855 → 13.792 (Δ -0.063) | 11.806 → 11.740 (Δ -0.066) | 0.000 → 0.000 (Δ +0.000) | 7.757 → 7.333 (Δ -0.424) | 45.417 → 45.817 (Δ +0.400) |
| cargo_vehicle_O80_P2 | 1 | 0 | ABORTED → TIMEOUT | 0 | WRONG_TARGET_INSTANCE | **no** | 14.527 → 14.697 (Δ +0.170) | 12.356 → 12.524 (Δ +0.168) | 0.000 → 0.000 (Δ +0.000) | 7.856 → 7.194 (Δ -0.662) | 62.683 → 120.000 (Δ +57.317) |
| cargo_vehicle_O80_P3 | 1 | 0 | SUCCEEDED → TIMEOUT | 1 → 0 | WRONG_TARGET_INSTANCE | **no** | 17.627 → 17.606 (Δ -0.021) | 15.693 → 15.672 (Δ -0.021) | 0.000 → 0.000 (Δ +0.000) | 0.222 → 2.342 (Δ +2.120) | 115.383 → 120.000 (Δ +4.617) |
| cargo_vehicle_O80_P4 | 1 | 0 | SUCCEEDED | 1 | WRONG_TARGET_INSTANCE | sí | 11.936 → 11.320 (Δ -0.616) | 10.160 → 9.758 (Δ -0.402) | 0.002 → 0.000 (Δ -0.002) | 0.153 → 0.110 (Δ -0.043) | 47.050 → 59.050 (Δ +12.000) |

Resultado idéntico (detección, objetivo correcto, estado de navegación, región de meta, motivo de fallo): 21/24

CSV usados:
- rerun: `~/indoor/evaluation/clipseg_rerun_results/cargo_vehicle/I0/csv/cargo_vehicle_I0_clipseg_rerun_20261126_170301.csv`
- rerun: `~/indoor/evaluation/clipseg_rerun_results/cargo_vehicle/I25/csv/cargo_vehicle_I25_clipseg_rerun_20261126_171341.csv`
- rerun: `~/indoor/evaluation/clipseg_rerun_results/cargo_vehicle/I50/csv/cargo_vehicle_I50_clipseg_rerun_20261126_172339.csv`
- rerun: `~/indoor/evaluation/clipseg_rerun_results/cargo_vehicle/O20/csv/cargo_vehicle_O20_clipseg_rerun_20261126_173320.csv`
- rerun: `~/indoor/evaluation/clipseg_rerun_results/cargo_vehicle/O50/csv/cargo_vehicle_O50_clipseg_rerun_20261126_174411.csv`
- rerun: `~/indoor/evaluation/clipseg_rerun_results/cargo_vehicle/O80/csv/cargo_vehicle_O80_clipseg_rerun_20261126_180021.csv`
- noche1: `~/indoor/evaluation/clipseg_final_results/cargo_vehicle/I0/csv/cargo_vehicle_I0_clipseg_final_20261209_094716.csv`
- noche1: `~/indoor/evaluation/clipseg_final_results/cargo_vehicle/I25/csv/cargo_vehicle_I25_clipseg_final_20261209_095739.csv`
- noche1: `~/indoor/evaluation/clipseg_final_results/cargo_vehicle/I50/csv/cargo_vehicle_I50_clipseg_final_20261209_100733.csv`
- noche1: `~/indoor/evaluation/clipseg_final_results/cargo_vehicle/O20/csv/cargo_vehicle_O20_clipseg_final_20261209_101751.csv`
- noche1: `~/indoor/evaluation/clipseg_final_results/cargo_vehicle/O50/csv/cargo_vehicle_O50_clipseg_final_20261209_102814.csv`
- noche1: `~/indoor/evaluation/clipseg_final_results/cargo_vehicle/O80/csv/cargo_vehicle_O80_clipseg_final_20261209_104355.csv`

### boxes: piloto vs noche1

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

### cargo_vehicle: piloto vs noche1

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
