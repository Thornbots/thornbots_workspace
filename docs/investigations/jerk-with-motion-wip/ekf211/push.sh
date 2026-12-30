#!/bin/bash
set -e; cd /tmp/ekf211
one() { local h=$1 c=$2 D=thornbots-agents/ekf211
  ssh "$h" "mkdir -p ~/$D/bin ~/$D/out ~/$D/jobs"
  rsync -a side/src "$h:$D/old/"; rsync -a side/src "$h:$D/new/"; rsync -a --delete side/new-sim/ "$h:$D/new/src/sim/"
  scp -q k/*.sh k/plan.md k/fault.py "$h:$D/bin/"
  [ "$h" = beatrice ] && ssh "$h" "cd ~/$D; for s in old new; do python3 bin/fault.py \$s/src/sentry_localization; done; grep -c FAULT_OFFSET old/src/sentry_localization/src/passthrough_odom_publisher.cpp new/src/sentry_localization/src/passthrough_odom_publisher.cpp"
  ssh "$h" "export AGENT_JOB_ROOT=~/$D/jobs; cd ~/$D; diff -rq old/src new/src; CPUS=$c old/src/scripts/agent_job.sh start build -- bash bin/build.sh"; }
one bigarch 12 & one beatrice 8 & wait
