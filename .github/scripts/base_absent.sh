# shellcheck shell=bash

# Never replace a shared base: succeed only when the registry says the tag does not exist.
base_absent() {
    local error rc=0
    error="$(docker manifest inspect "$1" 2>&1 >/dev/null)" || rc=$?
    [ "$rc" -ne 0 ] || return 1
    [ "$error" != 'manifest unknown' ] && [ "$error" != "no such manifest: $1" ] || return 0
    echo "Base push skipped, cannot confirm $1 is absent: $error"
    return 1
}
