#!/bin/bash
# Builds and package tests, one container active at a time (8 CPUs, 16 GB).
source "$(dirname "$0")/env.sh"; mkdir -p "$R/out"
cb() { local s=$1; shift; ex "$s" env MAKEFLAGS=-j4 colcon build --base-paths "${PKGS[@]/#/src/}" --parallel-workers 2 "$@" --cmake-args -DBUILD_TESTING=ON -DCMAKE_BUILD_TYPE=Release > "$R/out/build-$s.log" 2>&1; local rc=$?; note "build $s rc=$rc"; tail -4 "$R/out/build-$s.log"; return $rc; }
seed() { # side, colcon package names that differ
  local s=$1 v; shift; up "$s" >/dev/null || return 1
  for v in build install; do docker run --rm --label thornbots.agent-helper=drift --cpus 4 --memory 2g -v "isaac-agent-drift-jerk-new-$v:/a:ro" -v "isaac-agent-drift-$s-$v:/b" --entrypoint bash "$IMAGE" -c 'cp -a /a/. /b/'; done
  for v in "$@"; do ex "$s" rm -rf "build/$v" "install/$v"; done
  cb "$s" --packages-select "$@"; }
ct() { local s=$1; shift; ex "$s" colcon test --base-paths "${PKGS[@]/#/src/}" --packages-select "$@" --executor sequential --return-code-on-test-failure > "$R/out/test-$s.log" 2>&1; note "test $s [$*] rc=$?"; ex "$s" colcon test-result --verbose > "$R/out/test-$s.txt" 2>&1; tail -1 "$R/out/test-$s.txt"; }
note "builds start"
up jerk-new && cb jerk-new || exit 1
seed jerk-old sim || exit 1
seed rf2o-old sim rf2o_laser_odometry || exit 1
seed rf2o-new sim rf2o_laser_odometry || exit 1
seed localhost sim thornbots_pkg || exit 1
echo BUILDS DONE
# Three containers at once: share the 8 CPUs and 16 GB between them.
cap() { local s; for s in rf2o-new localhost jerk-new; do docker update --cpus "$1" --memory "$2" --memory-swap "$2" "isaac-agent-drift-$s" >/dev/null; done; }
cap 2.6 5g
ct rf2o-new rf2o_laser_odometry sim & ct localhost sim thornbots_pkg & ct jerk-new sim & wait
cap 8 16g
note "tests done"
