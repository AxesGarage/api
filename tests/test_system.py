"""Linux mount and space handling at the API's system boundary."""

from types import SimpleNamespace
import unittest
from unittest.mock import patch

from axe.system import disk_partitions, filesystem_stats


class SystemTests(unittest.TestCase):
    def test_mount_paths_decode_kernel_escapes(self):
        mounts = "/dev/root / ext4 rw 0 0\n"
        mounts += "/dev/sda1 /media/My" + chr(92) + "040Drive ext4 rw 0 0\n"
        mounts += "none /unused tmpfs rw 0 0\n"
        with patch("axe.system.Path.read_text", return_value=mounts):
            partitions = disk_partitions()
        self.assertEqual([part.mountpoint for part in partitions], ["/", "/media/My Drive"])
        self.assertEqual(partitions[1].device, "/dev/sda1")

    def test_zero_size_filesystem_does_not_divide_by_zero(self):
        stats = SimpleNamespace(f_bavail=0, f_frsize=4096, f_blocks=0, f_bfree=0)
        with patch("axe.system.os.statvfs", return_value=stats):
            result = filesystem_stats("/proc")
        self.assertEqual(result["usage"]["percent_used"], 0)
        self.assertEqual(result["usage"]["total_space"], 0)


if __name__ == "__main__":
    unittest.main()
