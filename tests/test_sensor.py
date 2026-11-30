"""Preserve the existing sensor read/retry contract using a simulated driver."""

import unittest
from unittest.mock import Mock, patch

from axe.util import Htu21


class SensorTests(unittest.TestCase):
    def test_success_returns_reading_and_closes_bus(self):
        sensor = Mock()
        sensor.read_temperature.return_value = 21.5
        sensor.read_humidity.return_value = 48.0
        with patch("axe.htu21_bus.HTU21OnBus", return_value=sensor):
            self.assertEqual(Htu21.read(), {"temp_c": 21.5, "humidity_relative": 48.0})
        sensor.i2c.close.assert_called_once_with()

    def test_transient_failure_retries_and_closes_each_bus(self):
        failed = Mock()
        failed.read_temperature.side_effect = OSError("busy")
        success = Mock()
        success.read_temperature.return_value = 21.5
        success.read_humidity.return_value = 48.0
        with patch("axe.htu21_bus.HTU21OnBus", side_effect=[failed, success]) as factory, patch(
            "axe.util.time.sleep"
        ) as sleep:
            self.assertEqual(Htu21.read()["temp_c"], 21.5)
        self.assertEqual(factory.call_count, 2)
        sleep.assert_called_once_with(0.1)
        failed.i2c.close.assert_called_once_with()
        success.i2c.close.assert_called_once_with()

    def test_missing_reading_raises_after_five_attempts(self):
        sensor = Mock()
        sensor.read_temperature.return_value = None
        sensor.read_humidity.return_value = 48.0
        with patch("axe.htu21_bus.HTU21OnBus", return_value=sensor) as factory, patch(
            "axe.util.time.sleep"
        ) as sleep:
            with self.assertRaisesRegex(OSError, "after 5 attempts"):
                Htu21.read()
        self.assertEqual(factory.call_count, 5)
        self.assertEqual(sleep.call_count, 4)
        self.assertEqual(sensor.i2c.close.call_count, 5)


if __name__ == "__main__":
    unittest.main()
