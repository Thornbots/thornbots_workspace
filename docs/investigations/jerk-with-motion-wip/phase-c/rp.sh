#!/bin/bash
# In-container: rp.sh OUT STATIC|- BAG...: every bag at 6 and 12 (nightly) and as prototype B, 8 at once.
source /opt/ros/jazzy/setup.bash; export ROS_LOG_DIR=/tmp/rl; O=/evidence/rp/$1 S=$2; shift 2; mkdir -p "$O"; [ "$S" = - ] && S=
P="--ros-args --params-file /evidence/params2.yaml"
for b in "$@"; do n=$(basename "${b%.*}"); [ -d "$b" ] && b=$(ls "$b"/*.mcap)
  echo "/evidence/replay/b-nightly/replay $b $O/$n.6.jsonl $S $P"
  echo "/evidence/replay/b-nightly/replay $b $O/$n.12.jsonl $S $P -p max_speed:=12.0"
  echo "/evidence/replay/b-proto/replay $b $O/$n.B.jsonl $S $P -p max_good_speed:=12.0"
  echo "/evidence/replay/b-proto/replay $b $O/$n.B0.jsonl $S $P"
done | ROS_AUTOMATIC_DISCOVERY_RANGE=OFF xargs -P 8 -I{} bash -c '{} > /tmp/rp.$$ 2>&1 || { echo "FAILED {}"; tail -3 /tmp/rp.$$; }; rm -f /tmp/rp.$$'
