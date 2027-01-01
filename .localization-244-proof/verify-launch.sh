#!/usr/bin/env bash
set -eo pipefail
probe_dir=src/.localization-244-proof
for package in sim sentry_localization robot_localization; do
    test "$(ros2 pkg prefix "$package")" = "/workspaces/isaac_ros-dev/install/$package"
done
if ros2 launch sim e2e.launch.py amcl_seed:=17 > "$probe_dir/suite-seed-guard.log" 2>&1; then
    echo 'A scored run unexpectedly accepted a custom AMCL seed' >&2
    exit 1
fi
grep 'Custom amcl_seed requires run_tests:=false' "$probe_dir/suite-seed-guard.log"
python3 "$probe_dir/observe.py" 17 seed17-first
python3 "$probe_dir/observe.py" 17 seed17-repeat
python3 "$probe_dir/observe.py" 29 seed29
python3 - "$probe_dir" <<'PY'
import json
import math
from pathlib import Path
import sys

base = Path(sys.argv[1])
first, repeat, changed = [json.loads((base / f'{name}.json').read_text()) for name in
                          ('seed17-first', 'seed17-repeat', 'seed29')]
assert first['backend'].keys() == repeat['backend'].keys()
assert [row[:2] for row in first['map']] == [row[:2] for row in repeat['map']]
max_backend_delta = max(math.dist(row, repeat['backend'][stamp])
                        for stamp, row in first['backend'].items())
max_map_delta = max(math.dist(a[2:], b[2:]) for a, b in zip(first['map'], repeat['map']))
assert max_backend_delta <= 1e-6 and max_map_delta <= 1e-6, (max_backend_delta, max_map_delta)
first_scan = next(iter(first['backend']))
seed_delta = math.dist(first['backend'][first_scan], changed['backend'][first_scan])
assert seed_delta > 1e-6, seed_delta
print(f'Repeated seed max deltas: AMCL {max_backend_delta:.12g}, map {max_map_delta:.12g}; '
      f'changed seed first pose delta {seed_delta:.12g}')
PY
