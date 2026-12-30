#!/bin/bash
# Old side in full, then the new side from a copy with sim rebuilt from nothing.
source "$(dirname "$0")/env.sh"; mkdir -p "$R/out"; note "build start"
"$AC/agent_container.sh" up ekf211-old -w "$R/old/src" -e "$R/out" -c "$CPUS" -m 16g -i "$IMAGE" || exit 1
b() { local s=$1; shift; ex "$s" env MAKEFLAGS=-j"$((CPUS/2))" colcon build --base-paths "${PKGS[@]/#/src/}" --parallel-workers 2 "$@" --cmake-args -DBUILD_TESTING=ON -DCMAKE_BUILD_TYPE=Release > "$R/out/build-$s.log" 2>&1; local rc=$?; note "build $s rc=$rc"; return $rc; }
b old || exit 1
"$AC/agent_container.sh" up ekf211-new -w "$R/new/src" -e "$R/out" -c "$CPUS" -m 16g -i "$IMAGE" || exit 1
for v in build install; do docker run --rm --label thornbots.agent-helper=ekf211 --cpus 4 --memory 2g -v "isaac-agent-ekf211-old-$v:/a:ro" -v "isaac-agent-ekf211-new-$v:/b" --entrypoint bash "$IMAGE" -c 'cp -a /a/. /b/' || exit 1; done
ex new rm -rf build/sim install/sim; find "$R/new/src/sim" -type f -exec touch {} +
b new --packages-select sim || exit 1
for s in old new; do echo "$s $(ex $s sha256sum install/sim/lib/sim/pose_emulator install/sim/lib/sim/localization_suite install/sentry_localization/lib/sentry_localization/passthrough_odom_publisher | awk '{print substr($1,1,12)}' | paste -sd' ')"; done | tee "$R/out/sides.txt"
[ "$(awk '{print $3}' "$R/out/sides.txt" | uniq | wc -l)" -ge 1 ] && [ "$(awk '{print $2}' "$R/out/sides.txt" | sort -u | wc -l)" = 2 ] || { echo "SIDES THE SAME"; exit 1; }
echo BUILT
