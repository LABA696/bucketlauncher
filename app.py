import os
import tkinter as tk
from tkinter import ttk, messagebox

from launcher import LauncherState


class BucketLauncherApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("BucketLauncher")
        self.geometry("920x640")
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

        toolbar = tk.Frame(self, bg="#111827")
        toolbar.pack(fill="x", padx=18, pady=(0, 12))

        self.version_var = tk.StringVar(value=self.available_versions[0] if self.available_versions else "")
        self.version_dropdown = ttk.Combobox(
            toolbar,
            textvariable=self.version_var,
            values=self.available_versions,
            state="readonly",
            width=20,
        )
        self.version_dropdown.pack(side="left")

        ttk.Button(toolbar, text="Установить", command=self.install_selected).pack(side="left", padx=(10, 0))
        ttk.Button(toolbar, text="Отменить", command=self.cancel_selected).pack(side="left", padx=(8, 0))
        ttk.Button(toolbar, text="Обновить", command=self.refresh_versions).pack(side="left", padx=(8, 0))

        content = tk.Frame(self, bg="#111827")
        content.pack(fill="both", expand=True, padx=18, pady=(0, 14))

        self.tree = ttk.Treeview(
            content,
            columns=("version", "status", "worlds", "prime"),
            show="headings",
            height=15,
        )
        self.tree.heading("version", text="Версия")
        self.tree.heading("status", text="Статус")
        self.tree.heading("worlds", text="Миры")
        self.tree.heading("prime", text="NVIDIA PRIME")
        self.tree.column("version", width=180)
        self.tree.column("status", width=150)
        self.tree.column("worlds", width=120)
        self.tree.column("prime", width=140)
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

        detail_frame = tk.Frame(content, bg="#111827")
        detail_frame.pack(fill="x", pady=(12, 0))

        tk.Label(
            detail_frame,
            text="Дополнительные параметры",
            font=("Segoe UI", 11, "bold"),
            fg="#f9fafb",
            bg="#111827",
        ).pack(anchor="w")

        self.prime_var = tk.BooleanVar(value=False)
        self.prime_check = tk.Checkbutton(
            detail_frame,
            text="ИСПОЛЬЗОВАТЬ NVIDIA PRIME",
            variable=self.prime_var,
            command=self.apply_prime_setting,
            bg="#111827",
            fg="#f9fafb",
            activebackground="#111827",
            activeforeground="#f9fafb",
            selectcolor="#1f2937",
        )
        self.prime_check.pack(anchor="w", pady=(6, 0))

        footer = tk.Frame(self, bg="#111827")
        footer.pack(fill="x", padx=18, pady=(0, 18))

        ttk.Button(footer, text="Запустить Minecraft", command=self.run_selected).pack(side="left")
        ttk.Button(footer, text="Удалить версию", command=self.delete_selected).pack(side="left", padx=(10, 0))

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

    def _selected_version(self):
        item = self.tree.selection()
        if not item:
            return None
        version = item[0].replace("-missing", "")
        return version if version in self.available_versions else None

    def on_select(self, _event):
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
        if not version:
            self.status_var.set("Выберите версию для установки")
            return
        if version in self.state.get_installed_versions():
            self.status_var.set(f"Версия {version} уже установлена")
            return

        self.status_var.set(f"Скачивание {version} из Mojang...")
        result = self.state.install_version(version)
        if result.get("ok"):
            self.status_var.set(f"Версия {version} установлена")
        else:
            self.status_var.set(result.get("error", f"Не удалось установить {version}"))
            messagebox.showerror("Ошибка установки", result.get("error", "Unknown error"))
        self.refresh_versions()

    def cancel_selected(self):
        version = self.version_var.get()
        if not version:
            self.status_var.set("Выберите версию")
            return
        if version in self.state.get_installed_versions():
            self.status_var.set("Эту версию можно только удалить. Установка уже завершена.")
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
