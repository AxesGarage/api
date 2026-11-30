"""API contract tests without reading host hardware or contacting a database."""

from types import SimpleNamespace
import unittest
from unittest.mock import patch

from axe.api import app


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_system_response_preserves_the_existing_contract(self):
        files = {
            "/sys/class/thermal/thermal_zone0/temp": "45000\n",
            "/proc/uptime": "93784.99 123456.00\n",
            "/proc/stat": "cpu 1 2 3\nbtime 1700000000\n",
            "/proc/self/mounts": "/dev/root / ext4 rw 0 0\nproc /proc proc rw 0 0\n",
        }

        def read_text(path):
            return files[str(path)]

        def statvfs(path):
            if path == "/":
                return SimpleNamespace(f_bavail=500, f_frsize=4096, f_blocks=1000, f_bfree=600)
            return SimpleNamespace(f_bavail=0, f_frsize=4096, f_blocks=0, f_bfree=0)

        with patch("axe.system.Path.read_text", autospec=True, side_effect=read_text), patch(
            "axe.system.os.statvfs", side_effect=statvfs
        ):
            response = self.client.get("/system")

        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(set(data), {"cpu", "uptime", "partitions"})
        self.assertEqual(data["cpu"]["temperature"]["celsius"], {"value": 45.0, "symbol": "°C"})
        self.assertEqual(data["cpu"]["temperature"]["fahrenheit"]["value"], 113.0)
        self.assertEqual(data["cpu"]["temperature"]["kelvin"]["value"], 318.15)
        self.assertAlmostEqual(data["cpu"]["temperature"]["rankine"]["value"], 572.67)
        self.assertEqual(
            data["uptime"],
            {"epoch": 1700000000.0, "days": 1, "hours": 2, "minutes": 3, "seconds": 4},
        )
        self.assertEqual(set(data["partitions"]), {"/"})
        root = data["partitions"]["/"]
        self.assertEqual((root["device"], root["fstype"], root["mount"]), ("/dev/root", "ext4", "/"))
        self.assertEqual(
            root["usage"],
            {"free_space": 2048000, "used_space": 1638400, "total_space": 4096000, "percent_used": 40.0},
        )
        self.assertEqual(response.headers["Access-Control-Allow-Origin"], "*")

    def test_retired_routes_are_unavailable(self):
        for route in ("/sensor", "/history", "/history/10", "/garage", "/logInRequest"):
            with self.subTest(route=route):
                self.assertEqual(self.client.get(route).status_code, 404)

    def test_system_is_read_only(self):
        self.assertEqual(self.client.post("/system").status_code, 405)
        response = self.client.options("/system")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["Access-Control-Allow-Methods"], "GET, OPTIONS")


if __name__ == "__main__":
    unittest.main()
