"""Pending and permanent codes, CAN reply framing, readiness and freeze frame."""

import unittest

from tunertoolpro.link import obd
from tunertoolpro.link.testing import FakeElm327
from tunertoolpro.scanner import readiness


class ExtrasCase(unittest.TestCase):
    def link(self, protocol='AUTO, ISO 15765-4 (CAN 11/500)', **replies):
        fake = FakeElm327()
        fake.REPLIES = dict(fake.REPLIES, ATDP=protocol, **replies)
        elm = obd.Elm327(obd.WifiTransport('127.0.0.1', fake.port, timeout=3))
        elm.open()
        self.addCleanup(fake.close)
        self.addCleanup(elm.close)
        return elm


class CodeTests(ExtrasCase):
    def test_can_reply_skips_the_count_byte(self):
        elm = self.link(**{'03': '430203010420'})
        self.assertEqual(elm.read_dtcs(), ['P0301', 'P0420'])

    def test_can_reply_with_no_codes(self):
        self.assertEqual(self.link(**{'03': '4300'}).read_dtcs(), [])

    def test_can_reply_over_several_frames(self):
        elm = self.link(**{'03': '008\r0:430301430196\r1:02340000000000'})
        self.assertEqual(elm.read_dtcs(), ['P0143', 'P0196', 'P0234'])

    def test_can_reply_padded_to_a_full_frame(self):
        self.assertEqual(self.link(**{'03': '43010301000000'}).read_dtcs(), ['P0301'])

    def test_older_protocol_has_no_count_byte(self):
        elm = self.link('AUTO, ISO 9141-2', **{'03': '43030104200000'})
        self.assertEqual(elm.read_dtcs(), ['P0301', 'P0420'])

    def test_pending_codes(self):
        self.assertEqual(self.link(**{'07': '47010171'}).read_pending_dtcs(), ['P0171'])

    def test_permanent_codes(self):
        self.assertEqual(self.link(**{'0A': '4A010420'}).read_permanent_dtcs(), ['P0420'])

    def test_a_reply_for_another_mode_is_not_read_as_codes(self):
        with self.assertRaises(obd.OBDError):
            self.link(**{'07': '7F0711'}).read_pending_dtcs()


class ReadinessTests(ExtrasCase):
    def test_lamp_count_and_monitors(self):
        # A=0x82: lamp on, 2 codes. B=0x07: three common monitors, all done. C=0x61, D=0x20: spark engine.
        status = self.link(**{'0101': '410182076120'}).read_readiness()
        self.assertTrue(status.lamp_on)
        self.assertEqual(status.code_count, 2)
        self.assertEqual(status.monitors['Misfire'], True)
        self.assertEqual(status.monitors['Catalyst'], True)
        self.assertEqual(status.monitors['Oxygen sensor'], False)
        self.assertNotIn('Heated catalyst', status.monitors)

    def test_diesel_monitor_names(self):
        status = readiness.decode(bytes([0x00, 0x08, 0x08, 0x00]))
        self.assertEqual(status.monitors, {'Boost pressure': True})


class FreezeFrameTests(ExtrasCase):
    def test_freeze_frame(self):
        elm = self.link(**{'020200': '4202000301', '020C00': '420C001AF8', '020D00': '420D003C',
                           '020500': 'NO DATA'})
        frame = elm.read_freeze_frame(['010C', '010D', '0105'])
        self.assertEqual(frame.code, 'P0301')
        self.assertEqual(frame.values, {'010C': (1726.0, 'rpm'), '010D': (60, 'km/h')})

    def test_no_stored_frame(self):
        self.assertIsNone(self.link(**{'020200': '4202000000'}).read_freeze_frame(['010C']))


class SafetyTests(unittest.TestCase):
    def test_new_reads_are_allowed_and_writes_are_not(self):
        for command in ('07', '0A', '0101', '020200', '020C00'):
            self.assertTrue(obd.is_allowed(command), command)
        for command in ('04', '08', '0800', '02FF00', '020C01', '2E1940', '0902', 'ATDPN'):
            self.assertFalse(obd.is_allowed(command), command)


if __name__ == '__main__':
    unittest.main()
