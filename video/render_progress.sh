#!/usr/bin/env bash
# Show a progress meter for a running leaders_war.py render.
# Usage: ./render_progress.sh [render.log] [total_seconds_of_video]
LOG=${1:-render.log}; TOTAL=${2:-59}
while true; do
  last=$(grep -E '^\[|^[0-9]+s$' "$LOG" | tail -1)
  if [[ $last == \[* ]]; then echo -ne "\r$last"
  elif [[ -n $last ]]; then s=${last%s}; p=$((s*100/TOTAL)); n=$((p*30/100))
    printf "\r[%-30s] %3d%%  (%ss of %ss rendered)" "$(printf '#%.0s' $(seq 1 $n))" "$p" "$s" "$TOTAL"; fi
  grep -q "^wrote" "$LOG" && { echo; echo "done"; break; }
  sleep 5
done
