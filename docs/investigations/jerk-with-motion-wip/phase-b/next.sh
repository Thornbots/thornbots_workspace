#!/bin/bash
# After long.sh: rebuild sim with the two-silence reboot scenario, ekf 4-13, reboot 4-6,
# rf2o on/off replay, ROS_LOCALHOST_ONLY=1, mmm stops. One thing at a time.
source "$(dirname "$0")/env.sh"; B=$R/bin
note "next start"
for s in rf2o-old rf2o-new; do
  cp "$R/incoming/localization_suite.cpp" "$R/sides/$s/src/sim/test/localization/"
  ex $s env MAKEFLAGS=-j8 colcon build --base-paths "${PKGS[@]/#/src/}" --packages-select sim --cmake-args -DBUILD_TESTING=ON -DCMAKE_BUILD_TYPE=Release > "$R/out/build-reboot2-$s.log" 2>&1; rc=$?
  note "sim build $s rc=$rc"; [ $rc = 0 ] || { tail -20 "$R/out/build-reboot2-$s.log"; exit 1; }
done
"$B/ab.sh" reboot_while_driving 4 6 rf2o-old rf2o-new
"$B/ab.sh" ekf 4 13 rf2o-old rf2o-new
python3 "$B/ekf_pairs.py" "$R/out" 4 13 | tee "$R/out/ekf-pairs.txt"
cp "$B/onoff.sh" "$B/onoff_cmp.py" "$B/mmm_stop.py" "$R/out/"
ex rf2o-new bash /evidence/onoff.sh 1 2>&1 | tee "$R/out/onoff-1.txt"
echo EKF DONE
one() { # label side scenario-args...
  local n=$1 s=$2 t=$SECONDS; shift 2
  ex "$s" env ROS_LOCALHOST_ONLY=1 src/sim/tools/run_suite.sh localization_drift headless:=true foxglove:=false "log_dir:=/evidence/$n" "$@" > "$R/out/$n.console" 2>&1
  note "$n rc=$? $((SECONDS - t))s"; }
one lo-old-baseline rf2o-old scenario:=baseline
one lo-new-baseline localhost scenario:=baseline
one lo-new-full localhost
echo LOCALHOST DONE
ex localhost python3 /evidence/mmm_stop.py 400 /evidence/mmm 2>&1 | tee "$R/out/mmm.txt"
ex rf2o-new colcon test --base-paths "${PKGS[@]/#/src/}" --packages-select sim --return-code-on-test-failure > "$R/out/test-reboot2.log" 2>&1; note "sim tests with new reboot scenario rc=$?"
ex rf2o-new colcon test-result --test-result-base build/sim | tee "$R/out/test-reboot2.txt"
note "next end"
