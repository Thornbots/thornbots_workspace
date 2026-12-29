#!/bin/bash
# Host, with $OUT mounted as /evidence in both containers: ab.sh SCENARIO|ekf FIRST LAST OLD_CONTAINER NEW_CONTAINER [launch args] -- alternate old/new, one at a time
# per call. Which side goes first swaps every pair. Results: $OUT/results.txt
S=$1 A=$2 Z=$3 OLD=$4 NEW=$5; shift 5
W=${W:?workspace src holding the skill}; OUT=${OUT:?results dir}
one() { # side container i
  local d=/evidence/$S-$1-$3 suite=localization_drift; local a=("headless:=true" "foxglove:=false" "log_dir:=$d" "${@:4}")
  case $S in ekf) suite=ekf;; all) ;; *) a+=("scenario:=$S");; esac
  ISAAC_ROS_CONTAINER=isaac-agent-$2 "$W/isaac_ros_common/scripts/dexec.sh" -- \
    src/sim/tools/run_suite.sh $suite "${a[@]}" > "$OUT/$S-$1-$3.console" 2>&1
  local rc=$?
  echo "$(date +%T) $S $1 $3 rc=$rc contact=$(grep -c 'WALL CONTACT' "$OUT/$S-$1-$3.console") steps=$(cat "$OUT/$S-$1-$3/localization-logs/"*.log 2>/dev/null | grep -c 'not motion; continuing') $(grep -oE '[0-9]/8 trials passed' "$OUT/$S-$1-$3.console" | head -1)" | tee -a "$OUT/results.txt"
}
for i in $(seq "$A" "$Z"); do
  if (( i % 2 )); then one old "$OLD" "$i" "$@"; one new "$NEW" "$i" "$@"
  else one new "$NEW" "$i" "$@"; one old "$OLD" "$i" "$@"; fi
done
