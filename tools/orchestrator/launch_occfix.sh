#!/usr/bin/env bash
# Launch (or resume) the occfix run as the systemd --user unit indoor-occfix,
# as night 1: systemd-inhibit (no sleep/idle), no cut-off. Resuming = the
# same command after `rm evaluation/automation/PAUSE`: finished steps are
# skipped (state.csv / probe CSVs).
#
#   bash tools/orchestrator/launch_occfix.sh
set -euo pipefail
INDOOR="$HOME/indoor"
AUT="$INDOOR/evaluation/automation"
UNIT=indoor-occfix
if [ -e "$AUT/PAUSE" ]; then
  echo "Existe $AUT/PAUSE: bórralo para retomar (rm $AUT/PAUSE)." >&2
  exit 1
fi
if systemctl --user is-active --quiet "$UNIT"; then
  echo "$UNIT ya está activa." >&2
  exit 1
fi
systemctl --user reset-failed "$UNIT" 2>/dev/null || true
mkdir -p "$AUT/occfix"
systemd-run --user --unit="$UNIT" --working-directory="$INDOOR" \
  -p StandardOutput=append:"$AUT/occfix/occfix_stdout.log" \
  -p StandardError=append:"$AUT/occfix/occfix_stdout.log" \
  /usr/bin/systemd-inhibit --what=sleep:idle --who="$UNIT" \
    --why="occfix run (6 corrected scenes)" --mode=block \
  /usr/bin/python3 tools/orchestrator/night_queue.py --plan occfix \
    --deadline none --summary "$AUT/occfix/occfix_summary.md"
echo "Lanzada $UNIT: $(date '+%Y-%m-%d %H:%M:%S %Z')"
