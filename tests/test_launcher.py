import json
import tempfile
import unittest
from pathlib import Path

from launcher import LauncherState


class LauncherStateTests(unittest.TestCase):
    def test_install_creates_isolated_instance(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            base = Path(tmp_dir)
            state = LauncherState(base_dir=base)

            state.install_version("1.20.4")

            instance_dir = base / "instances" / "1.20.4"
            self.assertTrue((instance_dir / "game").is_dir())
            self.assertTrue((instance_dir / "worlds").is_dir())
            self.assertTrue((instance_dir / "settings.json").is_file())
            self.assertIn("1.20.4", state.get_installed_versions())

            settings = json.loads((instance_dir / "settings.json").read_text())
            self.assertEqual(settings["version"], "1.20.4")
            self.assertFalse(settings["use_nvidia_prime"])

    def test_prime_flag_is_persisted(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            base = Path(tmp_dir)
            state = LauncherState(base_dir=base)

            state.install_version("1.19.2")
            state.set_use_nvidia_prime("1.19.2", True)

            settings = json.loads((base / "instances" / "1.19.2" / "settings.json").read_text())
            self.assertTrue(settings["use_nvidia_prime"])

    def test_uninstall_removes_instance(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            base = Path(tmp_dir)
            state = LauncherState(base_dir=base)

            state.install_version("1.16.5")
            state.uninstall_version("1.16.5")

            self.assertNotIn("1.16.5", state.get_installed_versions())
            self.assertFalse((base / "instances" / "1.16.5").exists())


if __name__ == "__main__":
    unittest.main()
