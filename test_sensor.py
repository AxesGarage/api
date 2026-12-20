#!/usr/bin/env python3
"""Read the HTU21/Si7021 sensor without connecting to the database."""

import math

from axe.util import Htu21


def main():
    data = Htu21.read()
    temperature = data['temp_c']
    humidity = data['humidity_relative']
    if not math.isfinite(temperature) or not math.isfinite(humidity):
        raise RuntimeError("The sensor returned a non-finite reading")
    print(f"Temperature: {temperature:.2f} °C")
    print(f"Humidity: {humidity:.2f} %RH")


if __name__ == "__main__":
    main()
