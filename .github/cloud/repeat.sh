#!/bin/bash
# repeat.sh SUITE N TAG: N fresh runs of a hosted suite, one after another; keeps every result.
suite=$1 n=$2 tag=$3; rc=0
for i in $(seq "$n"); do
  name=$suite-$tag-r$i
  bash /evidence/suite.sh "$name" "$suite" backend:=hosted; r=$?; [ $r = 0 ] || rc=1
  why=$(grep -hoE 'lockstep timeout: .*' /evidence/$name/run/stack.log 2>/dev/null | head -1)
  echo "RESULT $tag $suite $i rc=$r $why" | tee -a /evidence/repeats.txt
done
exit $rc
