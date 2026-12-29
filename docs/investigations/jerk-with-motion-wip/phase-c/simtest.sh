#!/bin/bash
source "$(dirname "$0")/env.sh"; note "sim package tests start"
rsync -a "$R/out/src-pace/" "$R/now/src/sim/"
ex env MAKEFLAGS=-j8 colcon build --packages-select sim --base-paths src/sim --cmake-args -DBUILD_TESTING=ON -DCMAKE_BUILD_TYPE=Release > "$R/out/build-pace2.log" 2>&1; note "build rc=$?"
ex colcon test --packages-select sim --base-paths src/sim --return-code-on-test-failure > "$R/out/test-pace.log" 2>&1; note "sim tests rc=$?"
ex colcon test-result --test-result-base build/sim --verbose > "$R/out/test-pace.txt" 2>&1; tail -1 "$R/out/test-pace.txt"
