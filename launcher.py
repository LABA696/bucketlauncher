import json
import shutil
import subprocess
from pathlib import Path


class LauncherState:
    AVAILABLE_VERSIONS = ["1.20.4", "1.19.2", "1.18.2", "1.17.1", "1.16.5"]

    def __init__(self, base_dir: str | Path | None = None):
        self.base_dir = Path(base_dir) if base_dir is not None else Path.home() / ".bucketlauncher"
        self.instances_dir = self.base_dir / "instances"
        self.instances_dir.mkdir(parents=True, exist_ok=True)

    def get_installed_versions(self):
        versions = []
        if self.instances_dir.exists():
            for child in sorted(self.instances_dir.iterdir()):
                if child.is_dir() and (child / "settings.json").exists():
                    versions.append(child.name)
        return versions

    def install_version(self, version: str):
        if version not in self.AVAILABLE_VERSIONS:
            raise ValueError(f"Unsupported version: {version}")

        target_dir = self.instances_dir / version
        target_dir.mkdir(parents=True, exist_ok=True)

        for folder in ("game", "worlds", "mods", "config"):
            (target_dir / folder).mkdir(exist_ok=True)

        settings = {
            "version": version,
            "use_nvidia_prime": False,
            "accountless": True,
            "instance_dir": str(target_dir),
            "worlds_dir": str(target_dir / "worlds"),
            "game_dir": str(target_dir / "game"),
        }
        (target_dir / "settings.json").write_text(json.dumps(settings, indent=2))
        return target_dir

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
        game_dir.mkdir(exist_ok=True)

        jar_path = game_dir / "minecraft.jar"
        if not jar_path.exists():
            return {
                "ok": False,
                "error": (
                    f"Клиент {version} установлен, но jar-файл ещё не скачан. "
                    "Для прототипа это ожидаемо: позже сюда будет вставлена реальная загрузка клиента."
                ),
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
