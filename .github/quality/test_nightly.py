"""Nightly scripts against stubbed docker, git, colima and launchctl."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
BASE_TAG = 'ghcr.io/thornbots/isaac-ros:base-layer'

# Loaded through BASH_ENV: functions win over the PATH the scripts set.
# Linux has no lockf(1), so flock(1) takes the same lock on the descriptor there.
STUBS = r'''
pause() {
    [ "${PAUSE:-}" = 1 ] || return 0
    : >"$T/paused.$WHO"
    while [ ! -e "$T/resume.$WHO" ]; do command sleep 0.05; done
}
lockf() {
    if [ -x /usr/bin/lockf ]; then /usr/bin/lockf "$@" || return
    else flock -n 9 || return 75; fi
    pause
}
mkdir() {
    command mkdir "$@" || return
    case "$*" in */.lock) pause ;; esac
}
colima() { return "${COLIMA_RC:-0}"; }
launchctl() { echo "$*" >>"$T/launchctl.log"; }
plutil() { :; }
'''

PUBLISH_STUBS = r'''
git() {
    case "$1" in
        clone) for dest; do :; done; command mkdir -p "$dest"; cp -R "$REPO/." "$dest" ;;
        rev-parse) echo 0123abc ;;
    esac
}
docker() {
    echo "$*" >>"$T/docker.log"
    case "$1 $2" in
        "pull -q") return 1 ;;
        "manifest inspect")
            [ -z "$MANIFEST_ERROR" ] || { echo "$MANIFEST_ERROR" >&2; return 1; }
            echo '{}' ;;
    esac
}
'''


class Sandbox(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.t = Path(temporary.name).resolve()
        self.home = self.t / 'home'
        self.home.mkdir()

    def environment(self, stubs, **extra):
        path = self.t / 'stubs.sh'
        path.write_text(STUBS + stubs)
        return {'PATH': os.environ['PATH'], 'HOME': str(self.home), 'T': str(self.t),
                'BASH_ENV': str(path), 'COLIMA_RC': '0', **extra}


class BasePublishTests(Sandbox):
    def publish(self, manifest_error):
        repo = self.t / 'ws/src'
        shutil.rmtree(repo.parent, ignore_errors=True)
        (self.t / 'docker.log').unlink(missing_ok=True)
        fakes = {
            'agent_container.sh': '', 'dexec.sh': '', 'build_robot_overlay.sh': '',
            'build_robot_image.sh': '[ -z "${DRY_RUN:-}" ] || printf "cli\\nnv/layer:latest\\n"',
        }
        (repo / '.github/scripts').mkdir(parents=True)
        (repo / 'isaac_ros_common/scripts').mkdir(parents=True)
        shutil.copy(SCRIPTS / 'nightly_publish.sh', repo / '.github/scripts')
        for name, body in fakes.items():
            path = repo / 'isaac_ros_common/scripts' / name
            path.write_text(f'#!/usr/bin/env bash\n{body}\n')
            path.chmod(0o755)
        env = self.environment(PUBLISH_STUBS, REPO=str(repo), MANIFEST_ERROR=manifest_error)
        result = subprocess.run(
            ['/bin/bash', str(repo / '.github/scripts/nightly_publish.sh')], env=env,
            capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        calls = (self.t / 'docker.log').read_text().splitlines()
        return result.stdout, [call.split()[1] for call in calls if call.startswith('push ')]

    def test_absent_base_is_pushed(self):
        for error in ('manifest unknown', f'no such manifest: {BASE_TAG}'):
            with self.subTest(error=error):
                self.assertIn(BASE_TAG, self.publish(error)[1])

    def test_existing_base_is_kept(self):
        pushed = self.publish('')[1]
        self.assertNotIn(BASE_TAG, pushed)
        self.assertEqual(len(pushed), 2)

    def test_indeterminate_lookup_skips_the_base(self):
        for error in ('received unexpected HTTP status: 503 Service Unavailable',
                      'Get "https://ghcr.io/v2/": net/http: TLS handshake timeout',
                      'Get "https://ghcr.io/v2/thornbots/x/manifests/y": denied',
                      'unauthorized: authentication required'):
            with self.subTest(error=error):
                output, pushed = self.publish(error)
                self.assertNotIn(BASE_TAG, pushed)
                self.assertEqual(len(pushed), 2)
                self.assertIn(f'cannot confirm {BASE_TAG} is absent: {error}', output)


if __name__ == '__main__':
    unittest.main()
