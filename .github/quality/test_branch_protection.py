"""The printed branch-protection policy matches what CI runs; no GitHub calls."""

from pathlib import Path
import re
import sys
import unittest

GITHUB = Path(__file__).parents[1]
sys.path.insert(0, str(GITHUB / 'scripts'))
import configure_branch_protection as protection  # noqa: E402


class BranchProtectionTests(unittest.TestCase):
    def test_every_portable_package_of_the_ros_workflow_is_protected(self):
        workflow = (GITHUB / 'workflows/ros.yml').read_text()
        packages = re.search(r'^\s+workspace\|(\S+)\) ;;$', workflow, re.M)[1].split('|')
        self.assertEqual(set(packages), protection.PORTABLE)
        self.assertLessEqual(set(packages), set(protection.REPOS))

    def test_workspace_requires_the_ros_build_on_both_branches(self):
        for branch in ('main', 'nightly'):
            with self.subTest(branch=branch):
                contexts = protection.policy('thornbots_workspace', branch)[
                    'required_status_checks']['contexts']
                self.assertIn('ros / portable', contexts)
                self.assertEqual(branch == 'main', 'Robot image build and tests' in contexts)


if __name__ == '__main__':
    unittest.main()
