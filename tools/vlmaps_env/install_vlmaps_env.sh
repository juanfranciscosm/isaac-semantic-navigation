#!/usr/bin/env bash
# Creates the "vlmaps" conda environment used by the VLMaps baseline
# (map construction and target localization) on the host.
#
# Deviations from the fork's install.bash (documented in docs/AUTOMATION.md):
#   - habitat-sim and Hierarchical-Localization are NOT installed: neither
#     tools/build_vlmaps_scene_map.sh nor tools/localize_vlmaps_target.py
#     import them.
#   - torch 1.13.1+cu117 / torchvision 0.14.1 are installed explicitly
#     (commented out in requirements.txt). They support the RTX 3090 (sm_86).
#   - torch-encoding==1.2.1 is attempted separately and skipped if it does
#     not build (no nvcc on this host); it is not imported by the mapping or
#     localization code path.
#   - conda-forge is used (with --override-channels) to avoid the Anaconda
#     "defaults" channel terms-of-service prompt.
set -euo pipefail

# Do not let a sourced ROS 2 (e.g. /opt/ros/humble, Python 3.10) leak into
# the Python 3.8 environment.
unset PYTHONPATH AMENT_PREFIX_PATH COLCON_PREFIX_PATH CMAKE_PREFIX_PATH

REPO="${VLMAPS_REPO:-$HOME/vlmaps_ws/vlmaps}"
ENV_NAME="${VLMAPS_ENV:-vlmaps}"

CONDA_BASE="$(conda info --base 2>/dev/null || echo "$HOME/miniconda3")"
set +u
source "$CONDA_BASE/etc/profile.d/conda.sh"
set -u

if ! conda env list | awk '{print $1}' | grep -qx "$ENV_NAME"; then
    conda create -y -n "$ENV_NAME" -c conda-forge --override-channels python=3.8
fi

set +u
conda activate "$ENV_NAME"
set -u

python -m pip install --upgrade "pip<24.1" "setuptools<70" wheel

python -m pip install \
    torch==1.13.1+cu117 torchvision==0.14.1+cu117 torchaudio==0.13.1 \
    --extra-index-url https://download.pytorch.org/whl/cu117

CONSTRAINTS="$(mktemp)"
# sentry-sdk<2: wandb==0.13.7 (imported by timm) uses sentry_sdk.Hub,
# removed in sentry-sdk 2.x.
printf 'torch==1.13.1+cu117\ntorchvision==0.14.1+cu117\nsentry-sdk<2\n' > "$CONSTRAINTS"

REQS="$(mktemp)"
grep -v -E '^\s*torch-encoding' "$REPO/requirements.txt" > "$REQS"

python -m pip install -r "$REQS" -c "$CONSTRAINTS" \
    --extra-index-url https://download.pytorch.org/whl/cu117

if ! python -m pip install "torch-encoding==1.2.1" -c "$CONSTRAINTS" \
        --extra-index-url https://download.pytorch.org/whl/cu117; then
    echo "WARNING: torch-encoding no se pudo instalar (no se usa en build/localize)."
fi

# Editable install of the fork (setup.py only declares the vlmaps package).
python -m pip install --no-deps -e "$REPO"

python - <<'PY'
import torch
print("torch", torch.__version__, "cuda", torch.version.cuda,
      "available", torch.cuda.is_available(),
      "arch_list", torch.cuda.get_arch_list())
from vlmaps.map.vlmap import VLMap  # noqa: F401
print("VLMap import OK")
PY

rm -f "$CONSTRAINTS" "$REQS"
