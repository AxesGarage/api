"""HTU21 adapter that selects the Raspberry Pi GPIO I2C bus explicitly."""

from htu21 import HTU21, HTU21DF_I2C_ADDR
from htu21.rawi2c import I2C


class HTU21OnBus(HTU21):
    def __init__(self, bus=1, start_immediately=True):
        self.i2c = I2C(HTU21DF_I2C_ADDR, bus=bus)
        if start_immediately:
            self.start_sensor()
