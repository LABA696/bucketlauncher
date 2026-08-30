import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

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

    def test_download_version_uses_mojang_manifest_urls(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            base = Path(tmp_dir)
            state = LauncherState(base_dir=base)

            manifest = {
                "versions": [
                    {"id": "1.20.4", "url": "https://launchermeta.mojang.com/v1/packages/abc/1.20.4.json"}
                ]
            }
            version_json = {
                "downloads": {
                    "client": {
                        "url": "https://launcher.mojang.com/v1/objects/abc/client.jar",
                        "sha1": "abc",
                        "size": 10,
                    }
                }
            }

            class FakeResponse:
                def __init__(self, payload):
                    self.payload = json.dumps(payload).encode("utf-8")

                def __enter__(self):
                    return self

                def __exit__(self, exc_type, exc, tb):
                    return False

                def read(self):
                    return self.payload

            with patch("launcher.urlopen", side_effect=[FakeResponse(manifest), FakeResponse(version_json)]) as mocked:
                with patch("launcher._download_file", return_value=True):
                    result = state.download_version("1.20.4")

            self.assertTrue(result["ok"])
            self.assertIn("launchermeta.mojang.com", result["manifest_url"])
            mocked.assert_called()

    def test_partial_install_is_not_considered_installed(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            base = Path(tmp_dir)
            state = LauncherState(base_dir=base)
            version_dir = base / "instances" / "1.12.2"
            version_dir.mkdir(parents=True)
            (version_dir / "settings.json").write_text('{"version": "1.12.2"}')

            self.assertNotIn("1.12.2", state.get_installed_versions())


if __name__ == "__main__":
    unittest.main()
