#!/bin/bash
# In-container (no /clock: replaying it made the TF buffer reset): replay each recorded run into the unchanged rf2o at two max_speed values.
# speed.sh FIRST LAST WORKERS INDEX, one isolated container per worker; outputs /evidence/speed/RUN-SPEED.{jsonl,node}
source /opt/ros/jazzy/setup.bash; source install/setup.bash
O=/evidence/speed; mkdir -p $O
read -r P C X Y Z QX QY QZ QW < <(grep -E ' lidar ' /evidence/static.txt)
one() { # run speed domain
  local n=$1-$2 a b c; export ROS_DOMAIN_ID=$3; set -m
  sed "s/max_speed: .*/max_speed: $2.0/; s/use_sim_time: true/use_sim_time: false/" /evidence/params.yaml > $O/$n.yaml
  ros2 run tf2_ros static_transform_publisher --x $X --y $Y --z $Z --qx $QX --qy $QY --qz $QZ --qw $QW --frame-id $P --child-frame-id $C > /dev/null 2>&1 & a=$!
  install/rf2o_laser_odometry/lib/rf2o_laser_odometry/rf2o_laser_odometry_node --ros-args -r __node:=rf2o_laser_odometry --params-file $O/$n.yaml > $O/$n.node 2>&1 & b=$!
  rm -rf $O/$n.bag; ros2 bag record -s mcap -o $O/$n.bag /scan_odom /scan_odom/quality > $O/$n.rec 2>&1 & c=$!
  sleep 2; ros2 bag play /evidence/bagged/$1.bag --topics /tf /odom /scan --delay 1 > $O/$n.play 2>&1; sleep 1
  kill -INT $c; timeout 20 tail --pid=$c -f /dev/null || kill -KILL $c; kill -INT $b; kill -INT -- -$a
  python3 /evidence/extract.py $O/$n.bag $O/$n.jsonl > $O/$n.ext 2>&1
}
W=$3 w=$4 k=0  # this container's share
for r in $(seq "$1" "$2"); do for v in 6 12; do ((k % W == w)) && one $r $v 0; k=$((k + 1)); done; done
echo "worker $w done"
