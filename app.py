import json
import os
import subprocess
import tkinter as tk
from tkinter import ttk, messagebox

from launcher import LauncherState


class BucketLauncherApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("BucketLauncher")
        self.geometry("900x620")
        self.minsize(800, 520)

        self.state = LauncherState(base_dir=os.path.expanduser("~/.bucketlauncher"))
        self.available_versions = self.state.AVAILABLE_VERSIONS

        self.create_widgets()
        self.refresh_versions()

    def create_widgets(self):
        self.configure(bg="#1a1a1a")

        self.header = tk.Label(
            self,
            text="BucketLauncher",
            font=("Segoe UI", 18, "bold"),
            fg="#f4f4f4",
            bg="#1a1a1a",
        )
        self.header.pack(pady=(18, 8))

        self.top_bar = ttk.Frame(self)
        self.top_bar.pack(fill="x", padx=18, pady=(0, 10))

        self.version_var = tk.StringVar(value=self.available_versions[0])
        self.version_combo = ttk.Combobox(
            self.top_bar,
            textvariable=self.version_var,
            values=self.available_versions,
            state="readonly",
            width=18,
        )
        self.version_combo.pack(side="left")

        self.install_btn = ttk.Button(self.top_bar, text="Установить", command=self.install_selected)
        self.install_btn.pack(side="left", padx=(8, 0))

        self.cancel_btn = ttk.Button(self.top_bar, text="Отменить", command=self.cancel_selected)
        self.cancel_btn.pack(side="left", padx=(8, 0))

        self.refresh_btn = ttk.Button(self.top_bar, text="Обновить", command=self.refresh_versions)
        self.refresh_btn.pack(side="left", padx=(8, 0))

        self.main = ttk.Frame(self)
        self.main.pack(fill="both", expand=True, padx=18, pady=(0, 18))

        self.tree = ttk.Treeview(self.main, columns=("version", "status", "worlds", "prime"), show="headings")
        self.tree.heading("version", text="Версия")
        self.tree.heading("status", text="Статус")
        self.tree.heading("worlds", text="Миры")
        self.tree.heading("prime", text="NVIDIA PRIME")
        self.tree.column("version", width=160)
        self.tree.column("status", width=180)
        self.tree.column("worlds", width=140)
        self.tree.column("prime", width=140)
        self.tree.pack(fill="both", expand=True)

        self.tree.bind("<<TreeviewSelect>>", self.on_select)

        self.details = ttk.Frame(self.main)
        self.details.pack(fill="x", pady=(10, 0))

        self.details_label = tk.Label(
            self.details,
            text="Дополнительные параметры",
            font=("Segoe UI", 11, "bold"),
            fg="#f4f4f4",
            bg="#1a1a1a",
        )
        self.details_label.pack(anchor="w")

        self.prime_var = tk.BooleanVar(value=False)
        self.prime_check = tk.Checkbutton(
            self.details,
            text="ИСПОЛЬЗОВАТЬ NVIDIA PRIME",
            variable=self.prime_var,
            command=self.apply_prime_setting,
            bg="#1a1a1a",
            fg="#f4f4f4",
            selectcolor="#2f2f2f",
            activebackground="#1a1a1a",
            activeforeground="#f4f4f4",
        )
        self.prime_check.pack(anchor="w", pady=(6, 0))

        self.bottom = ttk.Frame(self)
        self.bottom.pack(fill="x", padx=18, pady=(0, 18))

        self.run_btn = ttk.Button(self.bottom, text="Запустить Minecraft", command=self.run_selected)
        self.run_btn.pack(side="left")

        self.delete_btn = ttk.Button(self.bottom, text="Удалить версию", command=self.delete_selected)
        self.delete_btn.pack(side="left", padx=(8, 0))

        self.status_var = tk.StringVar(value="Готово")
        self.status_bar = tk.Label(
            self.bottom,
            textvariable=self.status_var,
            fg="#dfe8ff",
            bg="#1a1a1a",
            anchor="w",
            justify="left",
        )
        self.status_bar.pack(side="left", padx=(18, 0), fill="x", expand=True)

    def refresh_versions(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

        installed = set(self.state.get_installed_versions())
        for version in self.available_versions:
            if version in installed:
                settings = self.state.get_settings(version)
                worlds = len(list((self.state.instances_dir / version / "worlds").iterdir()))
                self.tree.insert(
                    "",
                    "end",
                    values=(version, "установлена", worlds, "да" if settings.get("use_nvidia_prime") else "нет"),
                    iid=version,
                )
            else:
                self.tree.insert("", "end", values=(version, "не установлена", 0, "нет"), iid=f"{version}-missing")

        if self.tree.get_children():
            self.tree.selection_set(self.tree.get_children()[0])
            self.on_select(None)

    def _selected_version(self):
        item = self.tree.selection()
        if not item:
            return None
        item_id = item[0]
        version = item_id.replace("-missing", "")
        return version if version in self.available_versions else None

    def on_select(self, event):
        version = self._selected_version()
        if version is None:
            self.prime_var.set(False)
            self.prime_check.config(state="disabled")
            return

        installed = version in self.state.get_installed_versions()
        self.prime_check.config(state="normal" if installed else "disabled")
        if installed:
            self.prime_var.set(self.state.get_settings(version).get("use_nvidia_prime", False))
        else:
            self.prime_var.set(False)

    def install_selected(self):
        version = self.version_var.get()
        if version in self.state.get_installed_versions():
            self.status_var.set(f"Версия {version} уже установлена")
            return

        self.status_var.set(f"Установка {version}...")
        self.state.install_version(version)
        self.status_var.set(f"Версия {version} установлена в изолированную папку")
        self.refresh_versions()

    def cancel_selected(self):
        version = self.version_var.get()
        if version in self.state.get_installed_versions():
            self.status_var.set("Нельзя отменить уже установленную версию. Используйте Удалить версию.")
            return
        self.state.cancel_install_version(version)
        self.status_var.set(f"Подготовка для {version} отменена")
        self.refresh_versions()

    def apply_prime_setting(self):
        version = self._selected_version()
        if version is None:
            return
        self.state.set_use_nvidia_prime(version, bool(self.prime_var.get()))
        self.status_var.set(
            f"Для {version} {'включён' if self.prime_var.get() else 'отключён'} NVIDIA PRIME"
        )
        self.refresh_versions()

    def run_selected(self):
        version = self._selected_version()
        if version is None:
            self.status_var.set("Сначала выберите версию")
            return
        if version not in self.state.get_installed_versions():
            self.status_var.set(f"Версия {version} не установлена")
            return

        result = self.state.run_version(version)
        if result["ok"]:
            self.status_var.set(f"Minecraft {version} запускается: {' '.join(result['command'])}")
        else:
            self.status_var.set(result["error"])
            messagebox.showwarning("Запуск невозможен", result["error"])

    def delete_selected(self):
        version = self._selected_version()
        if version is None:
            self.status_var.set("Сначала выберите версию")
            return
        if version not in self.state.get_installed_versions():
            self.status_var.set(f"Версия {version} не установлена")
            return

        self.state.uninstall_version(version)
        self.status_var.set(f"Версия {version} удалена")
        self.refresh_versions()


if __name__ == "__main__":
    app = BucketLauncherApp()
    app.mainloop()
