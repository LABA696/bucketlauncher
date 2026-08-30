# BucketLauncher

Прототип Minecraft launcher для Arch Linux без входа в Microsoft и без конфликтов с Prism Launcher.

Что уже сделано:
- список доступных версий Minecraft;
- установка и удаление версий;
- изолированные папки для каждой версии в ~/.bucketlauncher/instances/<version>/;
- отдельные миры внутри каждой версии: worlds/ не пересекаются между сборками;
- флаг NVIDIA PRIME в настройках каждой версии;
- запуск через `prime-run` при включённом флажке;
- отсутствие привязки к Microsoft account на этом этапе.

Структура экземпляра:
- ~/.bucketlauncher/instances/<version>/game
- ~/.bucketlauncher/instances/<version>/worlds
- ~/.bucketlauncher/instances/<version>/mods
- ~/.bucketlauncher/instances/<version>/config
- ~/.bucketlauncher/instances/<version>/settings.json

Запуск GUI-прототипа:

```bash
cd /workspaces/bucketlauncher
python3 app.py
```

Если нужно, можно быстро проверить модель состояния:

```bash
cd /workspaces/bucketlauncher
python3 -m unittest discover -s tests -v
```

Примечание:
- это пока прототип, без настоящего загрузчика Minecraft и без авторизации;
- позже можно добавить реальные загрузку клиента, список бет/альф, управление версиями и профильными настройками.
