"""Run smoke.sh --sim against inert docker, dexec.sh and kill_launch.sh stubs."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


SMOKE = Path(__file__).resolve().parents[2] / '.claude/skills/isaac-ros-docker/smoke.sh'
STUBS = {
    'bin/docker': '''case "$*" in
  *State.Running*) echo true ;;
  *Config.Image*) echo thornbots-mac ;;
  *Mounts*) echo /src/isaac_ros-dev ;;
esac''',
    'bin/sleep': ':',
    'isaac_ros_common/scripts/container.sh': 'CONTAINER=stub CONTAINER_USER=root',
    'isaac_ros_common/scripts/dexec.sh': '''case "$*" in
  -d*) echo "started detached in stub (log: /tmp/dexec_42.log)" ;;
  *"topic echo"*/clock*) [ "$STUB_CLOCK" = 1 ] ;;
  *"topic list"*) printf '/parameter_events\\n/rosout\\n' ;;
  *"tail -n 40 /tmp/dexec_42.log"*) echo "launch traceback" ;;
esac''',
    'isaac_ros_common/scripts/kill_launch.sh': '''case "$1" in
  -l) [ "$STUB_LAUNCH" != 1 ] || [ -e "$STATE/killed" ] || echo "77 ros2 launch sim" ;;
  *) echo "$1" > "$STATE/killed" ;;
esac''',
}


class SmokeSimTest(unittest.TestCase):
    def smoke(self, clock, launch):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for path, body in STUBS.items():
                stub = root / path
                stub.parent.mkdir(parents=True, exist_ok=True)
                stub.write_text(f'#!/bin/bash\n{body}\n')
                stub.chmod(0o755)
            script = root / '.claude/skills/isaac-ros-docker/smoke.sh'
            script.parent.mkdir(parents=True)
            shutil.copy(SMOKE, script)
            result = subprocess.run(
                ['bash', str(script), '--sim'], capture_output=True, text=True, timeout=60,
                env=dict(os.environ, PATH=f'{root / "bin"}{os.pathsep}{os.environ["PATH"]}',
                         STATE=tmp, STUB_CLOCK=str(int(clock)), STUB_LAUNCH=str(int(launch))))
            return result, (root / 'killed').exists()

    def test_running_sim_passes_and_is_torn_down(self):
        result, killed = self.smoke(clock=True, launch=True)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertTrue(killed)

    def test_sim_that_never_starts_fails_with_its_log(self):
        for clock, launch in [(False, False), (False, True), (True, False)]:
            with self.subTest(clock=clock, launch=launch):
                result, killed = self.smoke(clock, launch)
                self.assertEqual(1, result.returncode, result.stdout + result.stderr)
                self.assertIn('/tmp/dexec_42.log', result.stderr)
                self.assertIn('launch traceback', result.stderr)
                self.assertEqual(launch, killed)


if __name__ == '__main__':
    unittest.main()
