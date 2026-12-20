"""Check sensor startup variants and conversion timing without hardware."""

import unittest
from unittest.mock import Mock, call, patch

from htu21.rawi2c import CRC8Error

from axe.htu21_bus import HTU21OnBus


class SensorAdapterTests(unittest.TestCase):
    def setUp(self):
        self.bus = Mock()
        factory = patch("axe.htu21_bus.I2C", return_value=self.bus)
        self.factory = factory.start()
        self.addCleanup(factory.stop)
        sleeper = patch("axe.htu21_bus.time.sleep")
        self.sleep = sleeper.start()
        self.addCleanup(sleeper.stop)

    def test_supported_sensors_use_their_conversion_delay_and_check_crc(self):
        for register, delay in ((0x02, 0.016), (0x3A, 0.05)):
            with self.subTest(register=register):
                self.bus.reset_mock()
                self.sleep.reset_mock()
                self.bus.read_int.side_effect = [register, 0x6003]
                sensor = HTU21OnBus()
                self.assertAlmostEqual(sensor.read_humidity(), 40.875)
                self.factory.assert_called_with(0x40, bus=1)
                self.assertEqual(self.sleep.call_args_list, [call(0.05), call(delay)])
                self.assertEqual(self.bus.write.call_args_list, [call(0xFE), call(0xE7), call(0xF5)])
                self.assertEqual(self.bus.read_int.call_args_list, [call(), call(2, crc8=True)])

    def test_unknown_reset_value_closes_bus_and_fails(self):
        self.bus.read_int.return_value = 0x00
        with self.assertRaisesRegex(OSError, "reset register: 0x00"):
            HTU21OnBus()
        self.bus.close.assert_called_once_with()

    def test_startup_io_error_closes_bus(self):
        self.bus.write.side_effect = OSError("bus error")
        with self.assertRaisesRegex(OSError, "bus error"):
            HTU21OnBus()
        self.bus.close.assert_called_once_with()

    def test_deferred_startup_does_not_reset_sensor(self):
        HTU21OnBus(bus=2, start_immediately=False)
        self.factory.assert_called_once_with(0x40, bus=2)
        self.bus.write.assert_not_called()

    def test_crc_failure_resets_sensor_and_retries_measurement(self):
        self.bus.read_int.side_effect = [0x3A, CRC8Error("bad checksum"), 0x3A, 0x6000]
        sensor = HTU21OnBus()
        self.assertAlmostEqual(sensor.read_humidity(), 40.875)
        self.assertEqual(self.bus.write.call_args_list.count(call(0xFE)), 2)
        self.assertEqual(self.bus.write.call_args_list.count(call(0xF5)), 2)


if __name__ == "__main__":
    unittest.main()
