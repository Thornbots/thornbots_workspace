#!/bin/bash
# Rebuild sim with the emulator reset fix, reboot 7-9 a side, then the sim package tests.
source "$(dirname "$0")/env.sh"; B=$R/bin
note "reboot2 start"
for s in rf2o-old rf2o-new; do
  cp "$R/incoming/pose_emulator.cpp" "$R/sides/$s/src/sim/src/"
  ex $s env MAKEFLAGS=-j8 colcon build --base-paths "${PKGS[@]/#/src/}" --packages-select sim --cmake-args -DBUILD_TESTING=ON -DCMAKE_BUILD_TYPE=Release > "$R/out/build-reboot3-$s.log" 2>&1; rc=$?
  note "sim build $s rc=$rc"; [ $rc = 0 ] || { tail -20 "$R/out/build-reboot3-$s.log"; exit 1; }
done
"$B/ab.sh" reboot_while_driving 7 9 rf2o-old rf2o-new
ex rf2o-new colcon test --base-paths "${PKGS[@]/#/src/}" --packages-select sim --return-code-on-test-failure > "$R/out/test-reboot3.log" 2>&1; note "sim tests rc=$?"
ex rf2o-new colcon test-result --test-result-base build/sim | tee "$R/out/test-reboot3.txt"
note "reboot2 end"
