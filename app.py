import os
import tkinter as tk
from tkinter import ttk, messagebox

from launcher import LauncherState


class BucketLauncherApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("BucketLauncher")
        self.geometry("930x640")
        self.minsize(860, 540)
        self.configure(bg="#111827")

        self.state = LauncherState(base_dir=os.path.expanduser("~/.bucketlauncher"))
        self.available_versions = self.state.fetch_available_versions()

        self.create_widgets()
        self.refresh_versions()

    def create_widgets(self):
        self.header = tk.Label(
            self,
            text="BucketLauncher",
            font=("Segoe UI", 20, "bold"),
            fg="#f9fafb",
            bg="#111827",
        )
        self.header.pack(pady=(18, 12))

        panel = tk.Frame(self, bg="#111827")
        panel.pack(fill="both", expand=True, padx=18, pady=(0, 14))

        self.tree = ttk.Treeview(panel, columns=("version", "status", "worlds", "prime"), show="headings", height=13)
        self.tree.heading("version", text="Версия")
        self.tree.heading("status", text="Статус")
        self.tree.heading("worlds", text="Миры")
        self.tree.heading("prime", text="NVIDIA PRIME")
        self.tree.column("version", width=180)
        self.tree.column("status", width=160)
        self.tree.column("worlds", width=110)
        self.tree.column("prime", width=140)
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

        action_frame = tk.Frame(panel, bg="#111827")
        action_frame.pack(fill="x", pady=(12, 0))

        self.selected_label = tk.Label(
            action_frame,
            text="Выбрана версия: —",
            font=("Segoe UI", 11, "bold"),
            fg="#f9fafb",
            bg="#111827",
        )
        self.selected_label.pack(anchor="w")

        self.action_btn = ttk.Button(action_frame, text="Установить", command=self.primary_action)
        self.action_btn.pack(anchor="w", pady=(8, 0))

        self.progress_var = tk.DoubleVar(value=0)
        self.progress_bar = ttk.Progressbar(action_frame, variable=self.progress_var, maximum=100)
        self.progress_bar.pack(fill="x", pady=(10, 0))

        self.details = tk.Frame(panel, bg="#111827")
        self.details.pack(fill="x", pady=(12, 0))

        self.prime_var = tk.BooleanVar(value=False)
        self.prime_check = tk.Checkbutton(
            self.details,
            text="ИСПОЛЬЗОВАТЬ NVIDIA PRIME",
            variable=self.prime_var,
            command=self.apply_prime_setting,
            bg="#111827",
            fg="#f9fafb",
            activebackground="#111827",
            activeforeground="#f9fafb",
            selectcolor="#1f2937",
        )
        self.prime_check.pack(anchor="w")

        footer = tk.Frame(self, bg="#111827")
        footer.pack(fill="x", padx=18, pady=(0, 18))

        ttk.Button(footer, text="Удалить версию", command=self.delete_selected).pack(side="left")

        self.status_var = tk.StringVar(value="Готово")
        tk.Label(
            footer,
            textvariable=self.status_var,
            bg="#111827",
            fg="#dbeafe",
            anchor="w",
            justify="left",
        ).pack(side="left", padx=(18, 0), fill="x", expand=True)

    def refresh_versions(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

        installed = set(self.state.get_installed_versions())
        for version in self.available_versions:
            if version in installed:
                settings = self.state.get_settings(version)
                worlds = 0
                worlds_path = self.state.instances_dir / version / "worlds"
                if worlds_path.exists():
                    worlds = len([p for p in worlds_path.iterdir() if p.is_dir()])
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
        self.update_action_button()

    def _selected_version(self):
        item = self.tree.selection()
        if not item:
            return None
        version = item[0].replace("-missing", "")
        return version if version in self.available_versions else None

    def update_action_button(self):
        version = self._selected_version()
        if version is None:
            self.selected_label.config(text="Выбрана версия: —")
            self.action_btn.config(text="Установить", state="disabled")
            return

        self.selected_label.config(text=f"Выбрана версия: {version}")
        is_installed = version in self.state.get_installed_versions()
        if is_installed:
            self.action_btn.config(text="Запустить Minecraft", state="normal")
        else:
            self.action_btn.config(text="Установить Minecraft", state="normal")

    def on_select(self, _event):
        version = self._selected_version()
        if version is None:
            self.prime_var.set(False)
            self.prime_check.config(state="disabled")
            self.update_action_button()
            return

        installed = version in self.state.get_installed_versions()
        self.prime_check.config(state="normal" if installed else "disabled")
        if installed:
            self.prime_var.set(self.state.get_settings(version).get("use_nvidia_prime", False))
        else:
            self.prime_var.set(False)
        self.update_action_button()

    def set_progress(self, value):
        self.progress_var.set(value)
        self.update_idletasks()

    def install_selected(self, version):
        if version is None:
            return
        if version in self.state.get_installed_versions():
            self.status_var.set(f"Версия {version} уже установлена")
            return

        self.status_var.set(f"Загрузка {version} из Mojang..." )
        self.action_btn.config(state="disabled")
        self.set_progress(0)

        result = self.state.install_version(version, progress_callback=self.set_progress)
        if result.get("ok"):
            self.status_var.set(f"Версия {version} установлена. Можно запускать.")
            self.set_progress(100)
            self.refresh_versions()
            self.update_action_button()
        else:
            self.status_var.set(result.get("error", f"Не удалось установить {version}"))
            messagebox.showerror("Ошибка установки", result.get("error", "Unknown error"))
            self.set_progress(0)
            self.action_btn.config(state="normal")

    def primary_action(self):
        version = self._selected_version()
        if version is None:
            return
        if version in self.state.get_installed_versions():
            self.run_selected(version)
        else:
            self.install_selected(version)

    def apply_prime_setting(self):
        version = self._selected_version()
        if version is None:
            return
        self.state.set_use_nvidia_prime(version, bool(self.prime_var.get()))
        self.status_var.set(
            f"Для {version} {'включён' if self.prime_var.get() else 'отключён'} NVIDIA PRIME"
        )
        self.refresh_versions()

    def run_selected(self, version=None):
        version = version or self._selected_version()
        if version is None:
            self.status_var.set("Сначала выберите версию")
            return
        if version not in self.state.get_installed_versions():
            self.status_var.set(f"Версия {version} не установлена")
            return

        result = self.state.run_version(version)
        if result["ok"]:
            self.status_var.set(f"Minecraft {version} запускается через {' '.join(result['command'])}")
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
