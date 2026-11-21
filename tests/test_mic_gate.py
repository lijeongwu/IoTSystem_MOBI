import struct
import unittest

from mobi.audio_live import MicNoiseGate


class MicGateTests(unittest.TestCase):
    def test_quiet_input_keeps_timing_as_silence(self):
        pcm = struct.pack('<1280h', *([100] * 1280))
        self.assertEqual(MicNoiseGate(600).process(pcm), bytes(len(pcm)))

    def test_loud_input_and_short_pause_pass(self):
        gate = MicNoiseGate(600)
        loud = struct.pack('<1280h', *([1000] * 1280))
        quiet = struct.pack('<1280h', *([100] * 1280))
        self.assertEqual(gate.process(loud), loud)
        for _ in range(4):
            self.assertEqual(gate.process(quiet), quiet)
        self.assertEqual(gate.process(quiet), bytes(len(quiet)))

    def test_disabled_gate(self):
        self.assertEqual(MicNoiseGate(0).process(b'\x01\x00'), b'\x01\x00')


if __name__ == '__main__':
    unittest.main()
