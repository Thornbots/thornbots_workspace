#!/usr/bin/env bash
# Nightly Mac mini tests and image publication: docs/CI.md#nightly-tests.
# run: update the dedicated checkout, test, publish on PASS, dispatch GitHub CI.
# install: write and load the 02:17 launchd LaunchAgent.
# Env: NIGHTLY_CI_ROOT (~/ros2_ws/nightly-ci), NIGHTLY_REF (nightly), NIGHTLY_URL,
# NIGHTLY_DISPATCH_REF (nightly; empty skips), NIGHTLY_PUBLISH (1; 0 skips).
# Exit status includes local tests and publication. Needs macOS bash 3.2.
set -uo pipefail
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"

ROOT="${NIGHTLY_CI_ROOT:-$HOME/ros2_ws/nightly-ci}"
REF="${NIGHTLY_REF:-nightly}"
DEFAULT_URL=https://github.com/Thornbots/thornbots_workspace.git
URL="${NIGHTLY_URL:-$DEFAULT_URL}"
DISPATCH_REF="${NIGHTLY_DISPATCH_REF-nightly}"
PUBLISH="${NIGHTLY_PUBLISH:-1}"
GH=/opt/homebrew/bin/gh
KEEP=14
TASK=nightly-ci
LABEL=com.thornbots.nightly-ci
SRC="$ROOT/src"
PORTABLE="thornbots_pkg sim sentry_localization rf2o_laser_odometry ros2_dji_serial_bridge Realsense_ROI_Depth_Rectifier sllidar_ros2 nav_pkg"
# Repos with a `CI` workflow; MCBV3 also has firmware.yml.
CI_REPOS="thornbots_workspace $PORTABLE realsense-yolov8-nitros-bridge isaac_ros_common isaac-ros-startup MCBV3"

log() { echo "[$(date '+%F %T')] $*"; }

# True if some container on the (already running) Colima VM runs a sim stack.
other_stack() {
    local c
    colima status >/dev/null 2>&1 || return 1
    [ -S "$HOME/.colima/default/docker.sock" ] && export DOCKER_HOST="unix://$HOME/.colima/default/docker.sock"
    for c in $(docker ps -q 2>/dev/null); do
        if docker top "$c" -eo args 2>/dev/null | grep -Eq 'gz sim|gz_server|ros2 launch|MCB-project|e2e_suite'; then
            docker inspect -f '{{.Name}}' "$c"; return 0
        fi
    done
    return 1
}

update_checkout() {
    if [ ! -d "$SRC/.git" ]; then
        git clone -q --no-checkout "$URL" "$SRC" || return 1
    fi
    cd "$SRC" || return 1
    git remote set-url origin "$URL"
    # Recursing would fail on a submodule whose tracked branch was deleted
    # upstream; `submodule update` below fetches the pinned SHAs itself.
    git fetch -q --no-recurse-submodules origin "$REF" || return 1
    git checkout -q --force --detach FETCH_HEAD || return 1
    git submodule foreach --recursive --quiet 'git reset -q --hard; git clean -ffdxq' >/dev/null 2>&1
    git clean -ffdxq
    git submodule sync -q --recursive
    # shellcheck disable=SC2086 # PORTABLE is an intentional package list.
    git submodule update -q --init --checkout --force --depth 1 -- \
        $PORTABLE robot_localization isaac_ros_common firmware/MCBV3 || return 1
    git -C firmware/MCBV3 submodule update -q --init --checkout --force --depth 1 taproot-scripts || return 1
}

shas() { # "name sha" lines: the workspace, then each initialized submodule
    echo "workspace $(git -C "$SRC" rev-parse --short=9 HEAD)"
    git -C "$SRC" submodule status | sed 's/^[-+U ]//' | awk '{print $2, substr($1, 1, 9)}'
}

# Newest dispatched run of a workflow on DISPATCH_REF.
latest_run() { # repo workflow
    "$GH" run list -R "Thornbots/$1" -w "$2" --branch "$DISPATCH_REF" -e workflow_dispatch \
        -L 1 --json url -q '.[0].url' 2>/dev/null
}

# Dispatch GitHub CI on nightly; record URLs; never fails the run.
dispatch_ci() { # outfile
    local out="$1" repo wf url before try
    [ -x "$GH" ] || { echo "ci dispatch skipped: no gh" >>"$out"; return; }
    for repo in $CI_REPOS; do
        for wf in CI $([ "$repo" = MCBV3 ] && echo firmware.yml); do
            # A new run takes a while to list; never record the previous one.
            if ! before="$(latest_run "$repo" "$wf")"; then before=unknown; fi
            if "$GH" workflow run "$wf" -R "Thornbots/$repo" --ref "$DISPATCH_REF" >/dev/null 2>&1; then
                url=
                for try in 1 2 3 4 5; do
                    [ "$before" != unknown ] || break
                    sleep 4
                    url="$(latest_run "$repo" "$wf")"
                    [ "$url" = "$before" ] && url=
                    [ -z "$url" ] || break
                done
                echo "ci $repo $wf ${url:-dispatched}" >>"$out"
            else
                echo "ci $repo $wf DISPATCH-FAILED" >>"$out"
            fi
        done
    done
}

# The inner runner writes exactly these stages, including dependency SKIPs.
validate_status() {
    awk -F '\t' '
        BEGIN { split("setup firmware build test e2e_mcb_parked e2e_mcb_drive", stages, " ") }
        {
            if (NR > 6 || NF != 3 || $1 != stages[NR] ||
                $2 !~ /^(PASS|FAIL|SKIP)$/ || $3 !~ /^[0-9]+$/) {
                print "invalid status record " NR > "/dev/stderr"; bad=1; next
            }
            outcome[$1]=$2
            parts=parts " " $1 "=" $2
        }
        END {
            if (NR != 6) { print "incomplete status: expected six stages" > "/dev/stderr"; bad=1 }
            for (i=1; i<=6; i++) {
                blocked=(i>1 && outcome["setup"] != "PASS") ||
                    (i>3 && outcome["build"] != "PASS") ||
                    (i>4 && outcome["firmware"] != "PASS")
                if ((outcome[stages[i]] == "SKIP") != blocked) {
                    print "invalid dependency outcome: " stages[i] > "/dev/stderr"; bad=1
                }
            }
            if (bad) exit 1
            print parts
        }
    ' "$1"
}

LOCK="$ROOT/.lockfile"
cmd_run() {
    local rc=0
    mkdir -p "$ROOT/results"
    # A kernel lock on fd 9: taken atomically and dropped when this shell exits.
    # Never delete the file, or two runs could lock different inodes.
    exec 9>>"$LOCK" || exit 1
    lockf -s -t 0 9 || rc=$?
    case "$rc" in
        0) ;;
        75) log "another nightly run is active"; exit 0 ;;
        *) log "cannot lock $LOCK (lockf exit $rc)"; exit 1 ;;
    esac
    # Wait for the work before exiting on a signal, so the lock covers it.
    trap 'exit 143' TERM
    trap 'exit 129' HUP
    # Without fd 9, so a daemon the work starts (Colima, git) cannot keep the lock.
    (exec 9>&-; run_locked)
}

run_locked() {
    local day out n
    day="$(date +%F)"; out="$ROOT/results/$day"
    [ ! -e "$out" ] || out="$ROOT/results/$day-$(date +%H%M)"
    mkdir -p "$out"
    exec > >(tee -a "$out/run.log") 2>&1
    local t0; t0=$(date +%s)
    log "nightly tests for $URL $REF -> $out"

    if n="$(other_stack)"; then
        log "SKIP: sim stack running in container $n"
        echo "SKIP $day publish=SKIP: sim stack running in $n" >"$out/summary.txt"
        exit 0
    fi

    local verdict=PASS
    if ! update_checkout; then
        log "checkout update failed"
        echo "FAIL $day publish=SKIP: checkout update failed (see run.log)" >"$out/summary.txt"
        exit 1
    fi
    shas >"$out/shas.txt"
    local acm="$SRC/isaac_ros_common/scripts/agent_container.sh"
    if [ ! -x "$acm" ]; then
        echo "FAIL $day publish=SKIP: $REF has no isaac_ros_common/scripts/agent_container.sh" >"$out/summary.txt"
        exit 1
    fi
    # A leftover from a crashed night has our task name and label.
    "$acm" down "$TASK" >/dev/null 2>&1
    : >"$out/status.tsv"
    local runner_rc
    "$acm" run "$TASK" -w "$SRC" -e "$out" -- bash src/.github/scripts/nightly_tests_inside.sh
    runner_rc=$?
    log "container run exit $runner_rc; container and Colima cleanup done by agent_container.sh"

    local parts
    if ! parts="$(validate_status "$out/status.tsv")"; then
        parts=" invalid-status"; verdict=FAIL
    fi
    case "$parts" in *"=FAIL"*) verdict=FAIL ;; esac
    if [ "$runner_rc" -ne 0 ]; then
        parts="$parts runner=FAIL($runner_rc)"; verdict=FAIL
    fi
    local publish=SKIP
    if [ "$verdict" = PASS ] && [ "$PUBLISH" != 0 ]; then
        if bash "$SRC/.github/scripts/nightly_publish.sh" >"$out/publish.log" 2>&1; then
            publish=PASS
        else
            publish=FAIL; verdict=FAIL
        fi
        cat "$out/publish.log"
    fi
    echo "$verdict $day$parts publish=$publish | $(awk '{printf "%s@%s ", $1, $2}' "$out/shas.txt")| $(( ($(date +%s) - t0) / 60 )) min" >"$out/summary.txt"
    if [ -f "$out/publish.log" ]; then
        grep -F 'Publish auth failed:' "$out/publish.log" >>"$out/summary.txt" || true
    fi
    # Sorted to oldest-first; drop all but the newest $KEEP.
    # shellcheck disable=SC2012 # Result directories use generated date names.
    ls -1d "$ROOT"/results/2* 2>/dev/null | sort | awk -v k="$KEEP" '{a[NR]=$0} END{for(i=1;i<=NR-k;i++) print a[i]}' \
        | while read -r d; do rm -rf "$d"; done

    [ -z "$DISPATCH_REF" ] || dispatch_ci "$out/summary.txt"
    log "$(head -1 "$out/summary.txt")"
    [ "$verdict" = PASS ]
}

# True if the URL may hold a token or password. An ssh user name is not one.
url_has_secret() {
    case "$1" in
        ssh://*:*@* | git+ssh://*:*@* | ssh+git://*:*@*) return 0 ;;
        ssh://* | git+ssh://* | ssh+git://*) return 1 ;;
        *://*@* | *://*\?*) return 0 ;;
    esac
    return 1
}

cmd_install() {
    local plist="$HOME/Library/LaunchAgents/$LABEL.plist" script
    script="$SRC/.github/scripts/nightly_tests.sh"
    if url_has_secret "$URL"; then
        echo "install refused: NIGHTLY_URL has embedded credentials; use a git credential helper" >&2
        return 1
    fi
    mkdir -p "$ROOT/results" "$(dirname "$plist")"
    {
        cat <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
	<key>Label</key><string>$LABEL</string>
	<key>ProgramArguments</key>
	<array><string>/bin/bash</string><string>$script</string><string>run</string></array>
	<key>EnvironmentVariables</key>
	<dict>
		<key>PATH</key><string>$PATH</string>
		<key>NIGHTLY_CI_ROOT</key><string>$ROOT</string>
EOF
        [ "$PUBLISH" = 1 ] || printf '\t\t<key>NIGHTLY_PUBLISH</key><string>%s</string>\n' "$PUBLISH"
        [ "$URL" = "$DEFAULT_URL" ] || printf '\t\t<key>NIGHTLY_URL</key><string>%s</string>\n' \
            "$(printf '%s' "$URL" | sed 's/&/\&amp;/g; s/</\&lt;/g; s/>/\&gt;/g')"
        [ "$REF" = nightly ] || echo "		<key>NIGHTLY_REF</key><string>$REF</string>"
        [ "$DISPATCH_REF" = nightly ] || echo "		<key>NIGHTLY_DISPATCH_REF</key><string>$DISPATCH_REF</string>"
        cat <<EOF
	</dict>
	<key>StartCalendarInterval</key>
	<dict><key>Hour</key><integer>2</integer><key>Minute</key><integer>17</integer></dict>
	<key>ProcessType</key><string>Background</string>
	<key>StandardOutPath</key><string>$ROOT/results/launchd.log</string>
	<key>StandardErrorPath</key><string>$ROOT/results/launchd.log</string>
</dict>
</plist>
EOF
    } >"$plist"
    plutil -lint "$plist" || return 1
    launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null
    launchctl bootstrap "gui/$(id -u)" "$plist" && echo "loaded $plist"
}

# The whole file is parsed before this line runs, and nothing after it is
# read, so the checkout step may rewrite this script mid-run.
case "${1:-run}" in run) cmd_run ;; install) cmd_install ;; *) echo "usage: $0 run|install" >&2; exit 2 ;; esac; exit $?
