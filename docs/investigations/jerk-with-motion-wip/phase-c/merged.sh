#!/bin/bash
# Merged pacing head: launch-argument tests, then reboot_while_driving with no speed argument.
source "$(dirname "$0")/env.sh"; note "merged build"
rsync -a --delete "$R/out/src-pace/" "$R/now/src/sim/"
"$AC/agent_container.sh" up jerk201 -w "$R/now/src" -e "$R/out" -c 10 -m 20g -i "$IMAGE" || exit 1
ex env MAKEFLAGS=-j6 colcon build --base-paths "${PKGS[@]/#/src/}" --parallel-workers 3 --cmake-args -DBUILD_TESTING=ON -DCMAKE_BUILD_TYPE=Release > "$R/out/build-merged.log" 2>&1; rc=$?
note "merged build rc=$rc"; [ $rc = 0 ] || exit 1
ex colcon test --packages-select sim --base-paths src/sim --return-code-on-test-failure > "$R/out/test-merged.log" 2>&1; note "merged sim tests rc=$?"
ex colcon test-result --test-result-base build/sim | tail -1
ex colcon test-result --all --test-result-base build/sim | grep launch_args
ex src/sim/tools/run_suite.sh localization_drift headless:=true foxglove:=false log_dir:=/evidence/merged/reboot-1 scenario:=reboot_while_driving use_rf2o:=true > "$R/out/merged-reboot.console" 2>&1; echo "reboot rc=$? rtf=$(awk '/   total/ {v=$NF} END {print v}' "$R/out/merged-reboot.console")"
"$AC/agent_container.sh" down jerk201 | tail -1
