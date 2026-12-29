#!/bin/bash
# rf2o #38, old against new: ekf 3 a side, reboot 3 a side, full drift 6 a side.
D=$(dirname "$0")
"$D/ab.sh" ekf 1 3 rf2o-old rf2o-new
"$D/ab.sh" reboot_while_driving 1 3 rf2o-old rf2o-new
echo SHORT DONE
"$D/ab.sh" all 1 6 rf2o-old rf2o-new
