#!/bin/bash
# In-container: diagtest.sh LABEL REPS LOAD. Alternates the original and the
# changed diagnostics test against the same ekf_node build.
source /opt/ros/jazzy/setup.bash
mkdir -p /tmp/w /out/diagtest; cd /tmp/w
P=(); for ((k = 0; k < $3; k++)); do (while :; do :; done) & P+=($!); done
trap 'kill "${P[@]}"' EXIT
for i in $(seq $2); do
  for v in base diag; do
    ( source /ws/$v/install/robot_localization/share/robot_localization/local_setup.bash
      python3 /ws/$v/src/robot_localization/test/test_filter_base_diagnostics_timestamps.launch.py ) > /out/diagtest/$1-$v-$i.log 2>&1
    echo "$1 $v $i rc=$? $(grep -oE 'FAILED  \] Filter\S+ \(.*' /out/diagtest/$1-$v-$i.log | tr '\n' ' ') load=$(cut -d' ' -f1 /proc/loadavg)"
  done
done | tee /out/diagtest/$1.txt
