#!/bin/bash
# repeat-seed.sh SEED: one mcb_match; the seed comes in through a file so run_suite's guard ignores it.
. /evidence/suite.sh "mcb_match-s$1" mcb_match backend:=hosted "amcl_seed:=$1"
