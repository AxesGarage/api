"""Read Raspberry Pi system statistics from Linux and the standard library."""

from collections import namedtuple
import os
from pathlib import Path
import re

from .util import Convert, Format

Partition = namedtuple("Partition", "device mountpoint fstype")


def get_cpu_temperature():
    return float(Path("/sys/class/thermal/thermal_zone0/temp").read_text()) / 1000


def disk_partitions():
    """Read mounts, including the octal escapes used for spaces in paths."""
    partitions = []
    for line in Path("/proc/self/mounts").read_text().splitlines():
        device, mountpoint, fstype = line.split()[:3]
        if device == "none":
            continue
        device, mountpoint = (
            re.sub(r"\\([0-7]{3})", lambda match: chr(int(match[1], 8)), value)
            for value in (device, mountpoint)
        )
        partitions.append(Partition(device, mountpoint, fstype))
    return partitions


def filesystem_stats(path):
    stats = os.statvfs(path)
    free = stats.f_bavail * stats.f_frsize
    total = stats.f_blocks * stats.f_frsize
    used = (stats.f_blocks - stats.f_bfree) * stats.f_frsize
    return {
        "mount": path,
        "usage": {
            "free_space": free,
            "used_space": used,
            "total_space": total,
            "percent_used": used / total * 100 if total else 0,
        },
    }


def generate_uptime():
    """Use kernel uptime rather than elapsed wall-clock time."""
    elapsed = int(float(Path("/proc/uptime").read_text().split()[0]))
    boot = next(
        float(line.split()[1])
        for line in Path("/proc/stat").read_text().splitlines()
        if line.startswith("btime ")
    )
    days, remaining = divmod(elapsed, 86400)
    hours, remaining = divmod(remaining, 3600)
    minutes, seconds = divmod(remaining, 60)
    return {
        "epoch": boot,
        "days": days,
        "hours": hours,
        "minutes": minutes,
        "seconds": seconds,
    }


def system_information():
    partitions = {}
    for partition in disk_partitions():
        stats = filesystem_stats(partition.mountpoint)
        if stats["usage"]["total_space"] > 0 and stats["usage"]["used_space"] > 0:
            stats.update(device=partition.device, fstype=partition.fstype)
            partitions[partition.mountpoint] = stats
    return {
        "cpu": {"temperature": Format.temperatures(Convert.temperature(get_cpu_temperature()))},
        "uptime": generate_uptime(),
        "partitions": partitions,
    }
