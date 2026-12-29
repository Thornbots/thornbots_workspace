#!/bin/bash
# ab.sh SCENARIO|ekf|all FIRST LAST OLD NEW [launch args]: alternate old/new, one at a time; the
# side that goes first swaps every pair. One line per run in out/results-c.txt.
source "$(dirname "$0")/env.sh"
S=$1 A=$2 Z=$3 OLD=$4 NEW=$5; shift 5
one() { # label side index [args]
  local l=$1 c=$2 i=$3 suite=localization_drift n t; shift 3; n=c-$S-$l-$i; t=$SECONDS
  local a=(headless:=true foxglove:=false "log_dir:=/evidence/$n" "$@")
  case $S in ekf) suite=ekf ;; all) ;; *) a+=("scenario:=$S") ;; esac
  local before; before=$(cut -d' ' -f1 /proc/loadavg)
  ex "$c" src/sim/tools/run_suite.sh $suite "${a[@]}" > "$R/out/$n.console" 2>&1
  local rc=$?
  echo "$(date '+%F %T') $S $l $i rc=$rc $((SECONDS - t))s load=$before users=$(who | wc -l) contact=$(grep -c 'WALL CONTACT' "$R/out/$n.console") rule=$(cat "$R/out/$n/localization-logs/"*.log "$R/out/$n/launch.log" 2>/dev/null | grep -c 'not motion; continuing') $(grep -m1 -oE '[0-9]/8 trials passed' "$R/out/$n.console") rtf=$(awk '/   total/ {v=$NF} END {print v}' "$R/out/$n.console")" | tee -a "$R/out/results-c.txt"
}
note "$S $A-$Z start"
for i in $(seq "$A" "$Z"); do
  if ((i % 2)); then one old "$OLD" "$i" "$@"; one new "$NEW" "$i" "$@"
  else one new "$NEW" "$i" "$@"; one old "$OLD" "$i" "$@"; fi
done
note "$S $A-$Z end"
