#!/usr/bin/env bash
# Builds the VLMap of ONE dataset directory with exactly the commands of
# the fork's tools/build_vlmaps_scene_map.sh (same checks, same
# ~/vlmaps_build_root/scene symlink, same create_map.py overrides). The
# only difference: the dataset is passed as an absolute path instead of
# being fixed to ~/vlmaps_data_benchmark/<scenario>, so the `dense`
# mapping protocol (~/vlmaps_data_benchmark_dense/<scenario>) can use it.
#
#   tools/orchestrator/vlmaps_build_dataset.sh <dataset_dir>
set -euo pipefail

if [ "$#" -ne 1 ]; then
    echo "Uso: $0 <dataset_dir>"
    exit 1
fi

DATA="$(realpath -m "$1")"
REPO="$HOME/vlmaps_ws/vlmaps"
BUILD_ROOT="$HOME/vlmaps_build_root"
MAP="$DATA/vlmap_cam/vlmaps_cam.h5df"

if [ ! -d "$DATA" ]; then
    echo "ERROR: dataset no existe:"
    echo "$DATA"
    exit 1
fi
if [ -e "$MAP" ]; then
    echo "ERROR: mapa ya existe:"
    echo "$MAP"
    exit 1
fi

cd "$REPO"
if ! grep -q '^skip_frame: 1$' config/map_config/vlmaps_jackal.yaml; then
    echo "ERROR: skip_frame debe ser 1"
    exit 1
fi

mkdir -p "$BUILD_ROOT"
if [ -L "$BUILD_ROOT/scene" ]; then
    unlink "$BUILD_ROOT/scene"
elif [ -e "$BUILD_ROOT/scene" ]; then
    echo "ERROR: scene existe y no es un enlace simbolico"
    exit 1
fi
ln -s "$DATA" "$BUILD_ROOT/scene"

if command -v conda >/dev/null 2>&1; then
    CONDA_BASE="$(conda info --base)"
elif [ -d "$HOME/anaconda3" ]; then
    CONDA_BASE="$HOME/anaconda3"
elif [ -d "$HOME/miniconda3" ]; then
    CONDA_BASE="$HOME/miniconda3"
else
    echo "ERROR: conda no encontrado"
    exit 1
fi
set +u
source "$CONDA_BASE/etc/profile.d/conda.sh"
conda activate vlmaps
set -u
export PYTHONPATH="$REPO:${PYTHONPATH:-}"

echo "BUILDING VLMAP $DATA"
python application/create_map.py \
    data_paths=jackal_benchmark_build \
    map_config=vlmaps_jackal \
    scene_id=0

if [ ! -s "$MAP" ]; then
    echo "ERROR: VLMap no fue generado"
    exit 1
fi
ls -lh "$MAP"
