"""Nightly scripts against stubbed docker, git, colima and launchctl."""

import os
from pathlib import Path
import plistlib
import shutil
import signal
import subprocess
import tempfile
import time
import unittest

import yaml


SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
BASE_TAG = 'ghcr.io/thornbots/isaac-ros:base-layer'
DEFAULT_URL = 'https://github.com/Thornbots/thornbots_workspace.git'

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

NIGHTLY_GIT = r'''
git() {
    case "$1" in
        remote) echo "$4" >"$T/origin.$WHO" ;;
        fetch)
            : >"$T/checkout.$WHO"
            if [ "${DAEMON:-}" = 1 ]; then
                command sleep 60 >/dev/null 2>&1 &
                echo $! >"$T/daemon.pid"
            fi
            while [ ! -e "$T/release.$WHO" ]; do command sleep 0.05; done
            return 1 ;;
    esac
}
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


class NightlySandbox(Sandbox):
    def setUp(self):
        super().setUp()
        self.root = self.t / 'ci'
        (self.root / 'src/.git').mkdir(parents=True)
        # A test label, so no stub failure could reach the real LaunchAgent.
        text = (SCRIPTS / 'nightly_tests.sh').read_text()
        self.script = self.t / 'nightly_tests.sh'
        self.script.write_text(text.replace('com.thornbots.nightly-ci', 'test.invalid.nightly'))
        self.processes = []
        self.addCleanup(self.stop)

    def stop(self):
        for process in self.processes:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass
            process.wait(timeout=10)

    def start(self, who, **extra):
        env = self.environment(NIGHTLY_GIT, WHO=who, COLIMA_RC='1',
                               NIGHTLY_CI_ROOT=str(self.root), NIGHTLY_DISPATCH_REF='', **extra)
        with (self.t / f'output.{who}').open('w') as output:
            process = subprocess.Popen(
                ['/bin/bash', str(self.script), 'run'], env=env, stdout=output,
                stderr=subprocess.STDOUT, start_new_session=True)
        self.processes.append(process)
        return process

    def wait_for(self, condition):
        deadline = time.monotonic() + 20
        while not condition():
            self.assertLess(time.monotonic(), deadline, 'timed out')
            time.sleep(0.02)

    def touch(self, name):
        (self.t / name).touch()

    def reached_checkout(self):
        return sorted(path.suffix[1:] for path in self.t.glob('checkout.*'))


class LockTests(NightlySandbox):
    def assert_refused(self, who):
        self.touch(f'release.{who}')
        self.assertEqual(self.start(who).wait(timeout=20), 0)
        self.assertIn('another nightly run', (self.t / f'output.{who}').read_text())
        self.assertNotIn(who, self.reached_checkout())

    def assert_acquires(self, who):
        self.touch(f'release.{who}')
        self.start(who).wait(timeout=20)
        self.assertIn(who, self.reached_checkout())

    def test_contender_between_acquisition_and_first_write(self):
        first = self.start('A', PAUSE='1')
        self.wait_for((self.t / 'paused.A').exists)
        self.assert_refused('B')
        self.touch('resume.A')
        self.wait_for((self.t / 'checkout.A').exists)
        self.assert_refused('C')
        self.touch('release.A')
        first.wait(timeout=20)

    def test_two_contenders_on_a_stale_lock(self):
        (self.root / '.lock').mkdir()
        (self.root / '.lock/pid').write_text('99999999\n')
        (self.root / '.lockfile').write_text('99999999\n')
        both = [self.start('A'), self.start('B')]
        self.wait_for(lambda: self.reached_checkout()
                      and any(process.poll() is not None for process in both))
        self.assertEqual(len(self.reached_checkout()), 1)

    def test_recovery_after_the_owner_dies(self):
        owner = self.start('A')
        self.wait_for((self.t / 'checkout.A').exists)
        os.killpg(owner.pid, signal.SIGKILL)
        owner.wait(timeout=10)
        self.assert_acquires('B')

    def test_surviving_daemon_does_not_keep_the_lock(self):
        self.touch('release.A')
        self.start('A', DAEMON='1').wait(timeout=20)
        os.kill(int((self.t / 'daemon.pid').read_text()), 0)
        self.assert_acquires('B')

    def test_terminated_owner_keeps_the_lock_while_its_work_runs(self):
        owner = self.start('A')
        self.wait_for((self.t / 'checkout.A').exists)
        os.kill(owner.pid, signal.SIGTERM)
        time.sleep(0.2)
        self.assert_refused('B')
        self.touch('release.A')
        owner.wait(timeout=20)
        self.assert_acquires('C')


class InstallTests(NightlySandbox):
    def install(self, **extra):
        env = self.environment('', NIGHTLY_CI_ROOT=str(self.root), **extra)
        result = subprocess.run(['/bin/bash', str(self.script), 'install'], env=env,
                                capture_output=True, text=True, timeout=30)
        plist = self.home / 'Library/LaunchAgents/test.invalid.nightly.plist'
        return result, plist

    def test_custom_url_reaches_the_scheduled_fetch(self):
        url = 'https://example.com/a&b<c>/alternate.git'
        result, plist = self.install(NIGHTLY_URL=url, NIGHTLY_REF='fork-only',
                                     NIGHTLY_PUBLISH='0')
        self.assertEqual(result.returncode, 0, result.stderr)
        job = plistlib.loads(plist.read_bytes())['EnvironmentVariables']
        self.assertEqual(job.get('NIGHTLY_URL'), url)
        self.touch('release.J')
        env = self.environment(NIGHTLY_GIT, WHO='J', COLIMA_RC='1', **job)
        env['NIGHTLY_DISPATCH_REF'] = ''
        subprocess.run(['/bin/bash', str(self.script), 'run'], env=env,
                       capture_output=True, timeout=30)
        self.assertEqual((self.t / 'origin.J').read_text().strip(), url)

    def test_default_install_has_no_url(self):
        for extra in ({}, {'NIGHTLY_URL': DEFAULT_URL}):
            result, plist = self.install(**extra)
            self.assertEqual(result.returncode, 0, result.stderr)
            job = plistlib.loads(plist.read_bytes())['EnvironmentVariables']
            self.assertEqual(sorted(job), ['NIGHTLY_CI_ROOT', 'PATH'])

    def test_url_with_credentials_is_refused_unwritten(self):
        for url in ('https://user:s3cret@example.com/r.git',
                    'https://s3cret@example.com/r.git',
                    'https://example.com/r.git?access_token=s3cret',
                    'ssh://git:s3cret@example.com/r.git'):
            with self.subTest(url=url):
                result, plist = self.install(NIGHTLY_URL=url)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(plist.exists())
                self.assertFalse((self.t / 'launchctl.log').exists())
                self.assertNotIn('s3cret', result.stdout + result.stderr)

    def test_ssh_user_names_are_not_credentials(self):
        for url in ('ssh://git@example.com/r.git', 'git@example.com:org/r.git'):
            with self.subTest(url=url):
                result, plist = self.install(NIGHTLY_URL=url)
                self.assertEqual(result.returncode, 0, result.stderr)
                job = plistlib.loads(plist.read_bytes())['EnvironmentVariables']
                self.assertEqual(job.get('NIGHTLY_URL'), url)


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
        for name in ('nightly_publish.sh', 'base_absent.sh'):
            shutil.copy(SCRIPTS / name, repo / '.github/scripts')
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


class WorkflowBasePublishTests(Sandbox):
    """Run publish-robot-image.yml's own pull and push steps against stubs."""

    def publish(self, manifest_error):
        workflow = yaml.safe_load(
            (SCRIPTS.parent / 'workflows/publish-robot-image.yml').read_text())
        steps = {step.get('name'): step for step in workflow['jobs']['publish']['steps']}
        src = self.t / 'src'
        (src / '.github/scripts').mkdir(parents=True, exist_ok=True)
        (src / 'isaac_ros_common/scripts').mkdir(parents=True, exist_ok=True)
        shutil.copy(SCRIPTS / 'base_absent.sh', src / '.github/scripts')
        (src / 'isaac_ros_common/scripts/build_robot_image.sh').write_text(
            'printf "cli\\nnv/layer:latest\\n"\n')
        (self.t / 'docker.log').unlink(missing_ok=True)
        (self.t / 'github.env').write_text('')
        env = self.environment(PUBLISH_STUBS, MANIFEST_ERROR=manifest_error,
                               GITHUB_ENV=str(self.t / 'github.env'))

        def run(name):
            result = subprocess.run(
                ['/bin/bash', '-e', '-c', steps[name]['run']], cwd=src, env=env,
                capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(steps[name]['working-directory'], 'ws/src')
            return result.stdout

        run('Pull cached base layers')
        env.update(line.split('=', 1) for line in
                   (self.t / 'github.env').read_text().splitlines())
        output = run('Cache new base layers')
        calls = (self.t / 'docker.log').read_text().splitlines()
        return output, [call for call in calls if call.split()[0] in ('tag', 'push')]

    def test_absent_base_is_pushed(self):
        self.assertEqual(self.publish('manifest unknown')[1],
                         [f'tag nv/layer:latest {BASE_TAG}', f'push -q {BASE_TAG}'])

    def test_failed_pull_never_replaces_the_shared_base(self):
        for error in ('', 'received unexpected HTTP status: 503 Service Unavailable',
                      'toomanyrequests: retry-after: 1s', 'denied'):
            with self.subTest(error=error):
                output, writes = self.publish(error)
                self.assertEqual(writes, [])
                if error:
                    self.assertIn(f'cannot confirm {BASE_TAG} is absent: {error}', output)


if __name__ == '__main__':
    unittest.main()
