#!/bin/bash
# sim#201 step 3: max_speed 6 (b6) against B, max_good_speed 12 (bB); same tree otherwise. Fixed plan, no reruns.
source "$(dirname "$0")/env.sh"; B=$R/bin
"$R/sides/b6/src/scripts/agent_job.sh" wait bbuild -t 2400 -p 1200 | tail -2
grep -q 'build b6 rc=0' "$R/out/host.txt" || exit 1
up bB >/dev/null || exit 1
for v in build install; do docker run --rm --label thornbots.agent-helper=drift --cpus 4 --memory 2g -v "isaac-agent-drift-b6-$v:/a:ro" -v "isaac-agent-drift-bB-$v:/b" --entrypoint bash "$IMAGE" -c 'cp -a /a/. /b/' || exit 1; done
ex bB env MAKEFLAGS=-j8 colcon build --base-paths "${PKGS[@]/#/src/}" --packages-select rf2o_laser_odometry sentry_localization --cmake-args -DBUILD_TESTING=ON -DCMAKE_BUILD_TYPE=Release > "$R/out/build-bB.log" 2>&1; rc=$?
note "build bB rc=$rc"; [ $rc = 0 ] || exit 1
for s in b6 bB; do echo "$s $(ex $s bash -c 'grep -hE "max_(good_)?speed" install/sentry_localization/share/sentry_localization/config/rf2o.yaml | tr -s " " | tr "\n" ";"; strings install/rf2o_laser_odometry/lib/rf2o_laser_odometry/rf2o_laser_odometry_node | grep -c max_good_speed')"; done | tee "$R/out/sides-c.txt"
"$B/abc.sh" jerk_with_motion 1 30 b6 bB real_time_factor:=2.2; echo JERK DONE
"$B/abc.sh" reboot_while_driving 1 3 b6 bB real_time_factor:=2.2
"$B/abc.sh" ekf 1 3 b6 bB real_time_factor:=2.2; echo SHORT DONE
"$B/abc.sh" all 1 6 b6 bB real_time_factor:=2.2
note "loop end"
