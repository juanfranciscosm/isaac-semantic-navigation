# rerun vs noche1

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
