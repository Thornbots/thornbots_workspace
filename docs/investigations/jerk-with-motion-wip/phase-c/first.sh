#!/bin/bash
source "$(dirname "$0")/env.sh"; note "phase c build"
"$AC/agent_container.sh" up jerk201 -w "$R/now/src" -e "$R/out" -c 10 -m 20g -i "$IMAGE" || exit 1
ex env MAKEFLAGS=-j6 colcon build --base-paths "${PKGS[@]/#/src/}" --parallel-workers 3 --cmake-args -DBUILD_TESTING=ON -DCMAKE_BUILD_TYPE=Release > "$R/out/build-now.log" 2>&1; rc=$?
note "build rc=$rc"; [ $rc = 0 ] || { tail -20 "$R/out/build-now.log"; exit 1; }
for s in odom_stuck scan_degraded; do ex bash /evidence/recbag.sh $s 1 4 scenario:=$s real_time_factor:=2.2; done
note "recorded"
