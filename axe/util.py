import json
import time 
import math
from datetime import datetime

class Convert:
    '''Conversion functions'''

    @staticmethod
    def temperature(celsius):
        """Convert the celsius passed temperature to all 4 major scales"""
        fahrenheit = ((9.0 / 5.0) * celsius) + 32
        rankine = fahrenheit + 459.67
        kelvin = celsius + 273.15
        return {
            'celsius': celsius,
            'fahrenheit': fahrenheit,
            'rankine': rankine,
            'kelvin': kelvin,
        }

    @staticmethod
    def calculateDewPoint(celsius, rh):
        """calculate the Dew Point from the current temperature and relative humidity"""
        a = 8.1332
        b = 1762.39
        c = 235.66
        pp_t = pow(10, (a - (b / (celsius + c))))
        t_d = - ((b / (math.log10(rh * (pp_t / 100)) - a)) + c)
        return {'dewPoint': Format.temperatures(Convert.temperature(t_d))}

class Format:

    @staticmethod
    def temperatures(temps):
        """format the temperature array returned in temperature() with additional information"""
        return {
            'celsius': {'value': temps['celsius'], 'symbol': '°C'},
            'fahrenheit': {'value': temps['fahrenheit'], 'symbol': '°F'},
            'rankine': {'value': temps['rankine'], 'symbol': '°R'},
            'kelvin': {'value': temps['kelvin'], 'symbol': 'K'}
        }

    @staticmethod
    def humidity(celsius, rh):
        humidity = {'relative': {'value': rh, 'symbol': '%RH'}}
        humidity.update(Convert.calculateDewPoint(celsius, rh))
        return humidity

    @staticmethod
    def float(float_val):
        return round(float_val, 2)

class File:
    @staticmethod
    def read(filename):
        with open(filename, "r") as read_file:
            return json.load(read_file)

    @staticmethod
    def write(data, filename):
        with open(filename, "w") as write_file:
            json.dump(data, write_file)


class Htu21:
    @staticmethod
    def read():
        """Read the HTU21's temperature and humidity sensor values"""
        # Keep the API install independent of the attached-sensor driver.
        from axe.htu21_bus import HTU21OnBus

        last_error = None
        for attempt in range(5):
            htu = None
            try:
                htu = HTU21OnBus()
                temp = htu.read_temperature()
                humid = htu.read_humidity()
                if temp is None or humid is None:
                    raise OSError("HTU21 returned an incomplete reading")
                return {'temp_c': temp, 'humidity_relative': humid}
            except OSError as error:
                last_error = error
                if attempt < 4:
                    time.sleep(0.1)
            finally:
                if htu is not None:
                    htu.i2c.close()

        raise OSError("Unable to read the HTU21 sensor after 5 attempts") from last_error

class TimeStamp:
    @staticmethod
    def epoch():
        return math.floor(time.time())
    
    def isoFormat():
        theDate = datetime.now()
        return str(theDate.isoformat())
    
    def timestamps():
        return {
            'iso8601': TimeStamp.isoFormat(),
            'epoch': TimeStamp.epoch()
        }
