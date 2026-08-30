import json
import shutil
import subprocess
from pathlib import Path
from urllib.request import urlopen


def _download_file(url: str, target_path: Path, progress_callback=None, total_bytes=None):
    target_path.parent.mkdir(parents=True, exist_ok=True)
    with urlopen(url) as response:
        data = response.read()
        if progress_callback is not None:
            if total_bytes is None:
                total_bytes = max(len(data), 1)
            progress_callback(100)
    target_path.write_bytes(data)
    return True


class LauncherState:
    AVAILABLE_VERSIONS = ["1.20.4", "1.19.2", "1.18.2", "1.17.1", "1.16.5"]
    VERSION_MANIFEST_URL = "https://launchermeta.mojang.com/mc/game/version_manifest_v2.json"

    def __init__(self, base_dir: str | Path | None = None):
        self.base_dir = Path(base_dir) if base_dir is not None else Path.home() / ".bucketlauncher"
        self.instances_dir = self.base_dir / "instances"
        self.instances_dir.mkdir(parents=True, exist_ok=True)

    def fetch_available_versions(self):
        try:
            manifest = self.get_version_manifest()
        except Exception:
            return self.AVAILABLE_VERSIONS

        versions = []
        for item in manifest.get("versions", []):
            version_type = item.get("type")
            if version_type in {"release", "snapshot", "old_alpha", "old_beta"}:
                versions.append(item.get("id"))
        return versions or self.AVAILABLE_VERSIONS

    def get_installed_versions(self):
        versions = []
        if self.instances_dir.exists():
            for child in sorted(self.instances_dir.iterdir()):
                if child.is_dir() and (child / "settings.json").exists():
                    versions.append(child.name)
        return versions

    def get_version_manifest(self):
        with urlopen(self.VERSION_MANIFEST_URL) as response:
            return json.loads(response.read().decode("utf-8"))

    def get_version_details(self, version: str):
        manifest = self.get_version_manifest()
        for item in manifest.get("versions", []):
            if item.get("id") == version:
                return item
        raise FileNotFoundError(f"Version metadata for {version} not found in Mojang manifest")

    def download_version(self, version: str, progress_callback=None):
        try:
            details = self.get_version_details(version)
        except Exception as exc:
            return {"ok": False, "error": f"Не удалось получить manifest для {version}: {exc}"}

        version_url = details.get("url")
        if not version_url:
            return {"ok": False, "error": f"У версии {version} нет URL в Mojang manifest"}

        try:
            with urlopen(version_url) as response:
                version_json = json.loads(response.read().decode("utf-8"))
        except Exception as exc:
            return {"ok": False, "error": f"Не удалось загрузить JSON версии {version}: {exc}"}

        client_entry = version_json.get("downloads", {}).get("client")
        if not client_entry:
            return {"ok": False, "error": f"У версии {version} нет клиента в Mojang metadata"}

        client_url = client_entry.get("url")
        if not client_url:
            return {"ok": False, "error": f"У версии {version} нет client.jar URL"}

        target_dir = self.instances_dir / version
        target_dir.mkdir(parents=True, exist_ok=True)
        for folder in ("game", "worlds", "mods", "config"):
            (target_dir / folder).mkdir(exist_ok=True)

        jar_path = target_dir / "game" / "minecraft.jar"
        if progress_callback is not None:
            progress_callback(40)
        ok = _download_file(client_url, jar_path, progress_callback=progress_callback)
        if not ok:
            return {"ok": False, "error": f"Не удалось скачать client.jar для {version}"}

        settings = {
            "version": version,
            "use_nvidia_prime": False,
            "accountless": True,
            "instance_dir": str(target_dir),
            "worlds_dir": str(target_dir / "worlds"),
            "game_dir": str(target_dir / "game"),
            "manifest_url": version_url,
            "client_url": client_url,
        }
        (target_dir / "settings.json").write_text(json.dumps(settings, indent=2))
        if progress_callback is not None:
            progress_callback(100)
        return {"ok": True, "version": version, "manifest_url": version_url, "client_url": client_url}

    def install_version(self, version: str, progress_callback=None):
        target_dir = self.instances_dir / version
        target_dir.mkdir(parents=True, exist_ok=True)
        for folder in ("game", "worlds", "mods", "config"):
            (target_dir / folder).mkdir(exist_ok=True)

        settings_path = target_dir / "settings.json"
        default_settings = {
            "version": version,
            "use_nvidia_prime": False,
            "accountless": True,
            "instance_dir": str(target_dir),
            "worlds_dir": str(target_dir / "worlds"),
            "game_dir": str(target_dir / "game"),
        }
        if not settings_path.exists():
            settings_path.write_text(json.dumps(default_settings, indent=2))

        if version in self.get_installed_versions():
            return {"ok": True, "version": version, "already_installed": True}

        result = self.download_version(version, progress_callback=progress_callback)
        if not result.get("ok"):
            return result

        settings = json.loads(settings_path.read_text())
        settings.update({
            "manifest_url": result.get("manifest_url"),
            "client_url": result.get("client_url"),
        })
        settings_path.write_text(json.dumps(settings, indent=2))
        return {"ok": True, "version": version, "installed": True}

    def cancel_install_version(self, version: str):
        target_dir = self.instances_dir / version
        if target_dir.exists() and version not in self.get_installed_versions():
            shutil.rmtree(target_dir, ignore_errors=True)
        return not target_dir.exists()

    def set_use_nvidia_prime(self, version: str, enabled: bool):
        settings_path = self.instances_dir / version / "settings.json"
        if not settings_path.exists():
            raise FileNotFoundError(f"Version {version!r} is not installed")

        settings = json.loads(settings_path.read_text())
        settings["use_nvidia_prime"] = enabled
        settings_path.write_text(json.dumps(settings, indent=2))

    def uninstall_version(self, version: str):
        target_dir = self.instances_dir / version
        if target_dir.exists():
            shutil.rmtree(target_dir, ignore_errors=True)

    def get_settings(self, version: str):
        settings_path = self.instances_dir / version / "settings.json"
        if not settings_path.exists():
            raise FileNotFoundError(f"Version {version!r} is not installed")
        return json.loads(settings_path.read_text())

    def run_version(self, version: str):
        settings = self.get_settings(version)
        game_dir = self.instances_dir / version / "game"
        jar_path = game_dir / "minecraft.jar"

        if not jar_path.exists():
            return {
                "ok": False,
                "error": f"Клиент {version} ещё не скачан. Сначала установите версию.",
            }

        cmd = ["java", "-jar", str(jar_path)]
        if settings.get("use_nvidia_prime"):
            cmd = ["prime-run", *cmd]

        try:
            subprocess.Popen(cmd, cwd=str(game_dir), start_new_session=True)
            return {"ok": True, "command": cmd}
        except FileNotFoundError:
            return {"ok": False, "error": "Java не найдена в PATH или отсутствует prime-run."}


def _build_demo_data():
    state = LauncherState(base_dir=Path("/tmp/bucketlauncher-demo"))
    for version in ["1.20.4", "1.19.2", "1.18.2"]:
        if version not in state.get_installed_versions():
            state.install_version(version)
    return state


if __name__ == "__main__":
    state = _build_demo_data()
    print(json.dumps({"installed": state.get_installed_versions()}, indent=2))
