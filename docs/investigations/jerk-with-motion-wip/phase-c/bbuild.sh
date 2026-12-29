#!/bin/bash
source "$(dirname "$0")/env.sh"; note "b6 build start"
up b6 || exit 1
ex b6 env MAKEFLAGS=-j4 colcon build --base-paths "${PKGS[@]/#/src/}" --parallel-workers 2 --cmake-args -DBUILD_TESTING=ON -DCMAKE_BUILD_TYPE=Release > "$R/out/build-b6.log" 2>&1; rc=$?; note "build b6 rc=$rc"; tail -4 "$R/out/build-b6.log"; exit $rc
