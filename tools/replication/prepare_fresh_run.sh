#!/usr/bin/env bash
# Prepares a FRESH clone of this repository for a from-scratch replication.
#
# The repository ships the outputs of the reference run (state.csv files
# with every step 'done', targets YAMLs, per-scene result CSVs, metrics).
# With them in place the orchestrator would skip every step, and localize
# would refuse to overwrite the targets. This script MOVES (never deletes)
# those outputs to ~/indoor_reference_results/<commit>/, keeping the same
# relative paths, so that the new run writes its own and both can be
# compared afterwards.
#
#   bash tools/replication/prepare_fresh_run.sh          # show what it moves
#   bash tools/replication/prepare_fresh_run.sh --apply  # move
#
# Safety: it refuses to run on a machine that already has VLMaps datasets
# (~/vlmaps_data_benchmark or ~/vlmaps_data_benchmark_dense), i.e. on the
# machine of the reference run, or while the orchestrator is running.
# Inputs (evaluation/config, scenes, benchmark_clipseg_results, diagnostics)
# are not touched.
set -euo pipefail

INDOOR="$HOME/indoor"
cd "$INDOOR"

for d in "$HOME/vlmaps_data_benchmark" "$HOME/vlmaps_data_benchmark_dense" \
         "$HOME/vlmaps_data_diagnostics"; do
    if [ -e "$d" ]; then
        echo "ERROR: $d existe: esta máquina ya tiene una corrida."
        echo "Este script es solo para un clon nuevo en otra máquina."
        exit 1
    fi
done
if pgrep -f tools/orchestrator/orchestrate.py >/dev/null; then
    echo "ERROR: el orquestador está corriendo."
    exit 1
fi

DEST="$HOME/indoor_reference_results/$(git rev-parse --short HEAD)"
OUTPUTS=(
    evaluation/automation/state.csv
    evaluation/automation/metrics.csv
    evaluation/automation/frames
    evaluation/automation/resources
    evaluation/automation/runtime
    evaluation/automation/logs
    evaluation/automation/dense
    evaluation/vlmaps_targets
    evaluation/vlmaps_targets_dense
    evaluation/vlmaps_results
    evaluation/vlmaps_results_dense
    evaluation/clipseg_rerun_results
    # post-processing variants (2026-12-02); FOV_PROTOCOL.md stays in place
    evaluation/automation/upstream_post/sparse24
    evaluation/automation/upstream_post/dense
    evaluation/automation/fov
    evaluation/vlmaps_targets_upstream_post
    evaluation/vlmaps_targets_upstream_post_dense
    evaluation/vlmaps_results_upstream_post
    evaluation/vlmaps_results_upstream_post_dense
    evaluation/vlmaps_targets_fov
    evaluation/vlmaps_targets_fov_dense
    evaluation/vlmaps_results_fov
    evaluation/vlmaps_results_fov_dense
    # start-frame probe: its CSVs make start_frame_visibility.py skip a
    # scene, so they must go for the depth of `fov` to be recorded again
    evaluation/automation/diagnostics/start_frame_visibility
)

if [ "${1:-}" != "--apply" ]; then
    echo "Se moverían a $DEST:"
    for p in "${OUTPUTS[@]}"; do
        [ -e "$p" ] && echo "  $p"
    done
    echo "Ejecuta con --apply para moverlos."
    exit 0
fi

if [ -e "$DEST" ]; then
    echo "ERROR: $DEST ya existe."
    exit 1
fi
mkdir -p "$DEST"
for p in "${OUTPUTS[@]}"; do
    if [ -e "$p" ]; then
        mkdir -p "$DEST/$(dirname "$p")"
        mv "$p" "$DEST/$p"
        echo "movido: $p"
    fi
done
echo "Resultados de referencia en $DEST"
