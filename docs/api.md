# System API

The only application endpoint is `GET /system` (without a trailing slash).
Flask also supplies `HEAD` and `OPTIONS` for that route. The response is JSON.
It does not read the attached HTU21 sensor or connect to the logger database.

```json
{
  "cpu": {
    "temperature": {
      "celsius": {"value": 45.0, "symbol": "°C"},
      "fahrenheit": {"value": 113.0, "symbol": "°F"},
      "kelvin": {"value": 318.15, "symbol": "K"},
      "rankine": {"value": 572.67, "symbol": "°R"}
    }
  },
  "uptime": {
    "epoch": 1700000000.0,
    "days": 1,
    "hours": 2,
    "minutes": 3,
    "seconds": 4
  },
  "partitions": {
    "/": {
      "mount": "/",
      "device": "/dev/mmcblk0p2",
      "fstype": "ext4",
      "usage": {
        "free_space": 2000000000,
        "used_space": 1000000000,
        "total_space": 3200000000,
        "percent_used": 31.25
      }
    }
  }
}
```

The values above are illustrative. Temperature is read from
`/sys/class/thermal/thermal_zone0/temp` and converted to the four existing scales.
`uptime.epoch` is the boot time as Unix seconds from `/proc/stat`; elapsed uptime
comes from `/proc/uptime` and is split into whole days, hours, minutes, and
seconds.

Partitions are keyed by mount path. Space values are bytes. `free_space` is space
available to an ordinary user, while `used_space` excludes all free blocks,
including reserved blocks. Consequently, free plus used can be less than total.
`percent_used` is `used_space / total_space * 100`. As before, mounts with zero
total space or zero used space are omitted. Mount paths containing spaces are
decoded from the kernel's mount table.

Responses include `Access-Control-Allow-Origin: *` and advertise `GET, OPTIONS`.
The system API has no authentication and binds to `0.0.0.0:5000` by default;
keep the existing network access restrictions or choose an appropriate
`API_BIND` for the installation.

`/sensor`, `/history`, `/garage`, and `/logInRequest` are not registered and
return 404. The old authentication and history environment variables are no
longer used. Sensor contention is not addressed by this API, because only the
separate logger reads the attached sensor.
