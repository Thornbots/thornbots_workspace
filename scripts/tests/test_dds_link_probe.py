"""ROS-free checks of the two-machine DDS probe."""
import importlib.util
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('dds_link_probe', ROOT / 'dds_link_probe.py')
PROBE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PROBE)

STOCK = """<profiles><!-- 100.64.0.9 in a comment -->
<maxInitialPeersRange>32</maxInitialPeersRange><initialPeersList>
<locator><udpv4><address>239.255.0.1</address></udpv4></locator>
<locator><udpv4><address>100.64.0.1</address></udpv4></locator>
</initialPeersList></profiles>"""


class ProfileTest(unittest.TestCase):
    def test_replaces_every_unicast_peer_and_nothing_else(self):
        text = PROBE.set_peers(STOCK, ['100.64.0.7'])
        self.assertEqual(re.findall(r'\d+(?:\.\d+){3}', text), ['239.255.0.1', '100.64.0.7'])
        self.assertIn('<maxInitialPeersRange>32<', text)

    def test_refuses_a_profile_without_a_peer_list(self):
        with self.assertRaises(ValueError):
            PROBE.set_peers('<profiles/>', [])


class TallyTest(unittest.TestCase):
    def test_reports_gaps_duplicates_and_changed_data(self):
        tally = PROBE.Tally()
        body = b'abc'
        for seq in (0, 1, 1, 4, 3):
            tally.add(PROBE.tag(seq, 1000, body), 1000, body, 2_001_000)
        tally.add(PROBE.tag(5, 1000, body), 999, b'abd', 2_001_000)
        report = tally.report(6)
        self.assertEqual((report['received'], report['missing']), (5, [2]))
        self.assertEqual((report['duplicates'], report['out_of_order']), (1, 1))
        self.assertEqual((report['bad_stamp'], report['bad_body']), (1, 1))

    def test_empty_tally_is_all_missing(self):
        report = PROBE.Tally().report(2)
        self.assertEqual((report['received'], report['missing']), (0, [0, 1]))
        self.assertIsNone(report['delay_ms_min_median_max'])


if __name__ == '__main__':
    unittest.main()
