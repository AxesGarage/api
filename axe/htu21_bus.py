"""HTU21/Si7021 adapter for the Raspberry Pi GPIO I2C bus."""

import time

from htu21 import HTU21, HTU21DF_I2C_ADDR
from htu21.rawi2c import I2C


RESET_COMMAND = 0xFE
READ_USER_REGISTER_COMMAND = 0xE7
READ_HUMIDITY_COMMAND = 0xF5
HTU21_RESET_REGISTER = 0x02
SI7021_RESET_REGISTER = 0x3A
RESET_DELAY_SECONDS = 0.05
HTU21_HUMIDITY_DELAY_SECONDS = 0.016
SI7021_HUMIDITY_DELAY_SECONDS = 0.05
MEASUREMENT_DATA_MASK = 0xFFFC


class HTU21OnBus(HTU21):
    def __init__(self, bus=1, start_immediately=True):
        self.i2c = I2C(HTU21DF_I2C_ADDR, bus=bus)
        self._humidity_delay = SI7021_HUMIDITY_DELAY_SECONDS
        try:
            if start_immediately:
                self.start_sensor()
        except Exception:
            self.i2c.close()
            raise

    def reset(self):
        self.i2c.write(RESET_COMMAND)
        time.sleep(RESET_DELAY_SECONDS)
        self.i2c.write(READ_USER_REGISTER_COMMAND)
        register = self.i2c.read_int()
        if register == HTU21_RESET_REGISTER:
            self._humidity_delay = HTU21_HUMIDITY_DELAY_SECONDS
        elif register == SI7021_RESET_REGISTER:
            # Si7021 humidity conversion also performs a temperature conversion.
            self._humidity_delay = SI7021_HUMIDITY_DELAY_SECONDS
        else:
            raise OSError("Unsupported HTU21/Si7021 reset register: 0x{:02x}".format(register))

    @HTU21.data_retry_warpper
    def read_humidity(self):
        self.i2c.write(READ_HUMIDITY_COMMAND)
        time.sleep(self._humidity_delay)
        raw = self.i2c.read_int(2, crc8=True)
        return ((raw & MEASUREMENT_DATA_MASK) * 125 / 65536) - 6
