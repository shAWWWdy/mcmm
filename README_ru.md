# mcmm

Minecraft Mod Manager — консольная утилита для установки, управления, осмотра и поиска модов. Источник — Modrinth.

## Возможности

- **Список установленных модов** — метаданные читаются прямо из jar-файлов: поддерживаются Fabric, Quilt, Forge, NeoForge и легаси `mcmod.info` (1.7.10)
- **Определение инстанса** — версия Minecraft и модлоадер берутся из профилей лаунчера
- **Поиск и установка** модов с Modrinth: проверка SHA-512 и атомарная запись файлов
- **Установка модлоадеров** — Fabric, Forge, NeoForge, Quilt; клиент или сервер
- **Воспроизводимые сборки** — заморозьте папку mods в requirements-файл и восстановите её где угодно: параллельные загрузки, проверка хешей, идемпотентность

## Установка

### Готовый бинарник

Скачайте бинарный файл для своей ОС со страницы [Releases](https://github.com/shAWWWdy/mcmm/releases).

**Windows** — положите `mcmm.exe` в любую папку из `PATH` (или запускайте напрямую).

**Linux**
```bash
chmod +x mcmm
mv mcmm ~/.local/bin/
```

**macOS** — бинарный файл не подписан, поэтому один раз снимите флаг карантина:
```bash
xattr -d com.apple.quarantine ./mcmm
chmod +x mcmm
mv mcmm ~/.local/bin/
```

### Из исходников

Нужен Python 3.11+.

```bash
git clone https://github.com/shAWWWdy/mcmm
cd mcmm
pip install -e .
```

Или без установки (понадобятся `click` и `rich`):

```bash
cd src
python -m mcmm --help
```

## Быстрый старт

```bash
mcmm setup fabric --mc-version 1.21.1   # поставить модлоадер (нужна Java)
mcmm search sodium --suitable           # поиск по Modrinth под текущий инстанс
mcmm install sodium                     # установить мод
mcmm list                               # посмотреть, что установлено
```

## Команды

| Команда | Описание |
|---|---|
| `mcmm dir` | Показать путь к папке mods |
| `mcmm client` | Показать версию Minecraft текущего инстанса |
| `mcmm loader` | Показать модлоадер и его версию |
| `mcmm list` | Таблица установленных модов. `--raw` — только имена файлов, `-r FILE` — записать requirements-манифест, `--online` — определить id проектов на Modrinth |
| `mcmm setup <loader>` | Установить fabric / forge / neoforge / quilt. `--mc-version`, `--loader-version`, `--silent`, `--server` |
| `mcmm search <query>` | Поиск по Modrinth. `-s` — только подходящие, `-l` — лимит, `-f` — смещение |
| `mcmm install <slug>` | Установить мод. `-c` — версия Minecraft, `-v` — версия мода. Или `-r FILE` — восстановить манифест |
| `mcmm uninstall <id\|filename>` | Удалить мод по id или имени jar-файла |
| `mcmm cache <action>` | Кэш установщиков: `dir`, `list`, `remove <file>`, `purge` |

Все команды принимают `--dir / -d` для работы с другим инстансом:

```bash
mcmm list -d "E:\Games\MyInstance"
mcmm install iris -d "E:\Games\MyInstance"
```

## Воспроизводимые сборки

Заморозьте текущую папку mods в манифест:

```bash
mcmm list -r requirements.txt
mcmm list -r requirements.txt --online   # плюс id проектов Modrinth (один батч-запрос)
```

```
# mcmm requirements v1
# instance	fabric	1.21.1
# id	slug	name	version	loader	mc	side	file	sha512
sodium	AANobbMI	Sodium	mc1.21.1-0.6.0	fabric	1.21.1	client	sodium-fabric-0.6.0.jar	2785909f…
BuildCraft|Core	-	BuildCraft	7.1.44	forge	1.7.10	both	BuildCraft-7.1.44.jar	9f3ab1c2…
```

Восстановление в любой инстанс:

```bash
mcmm install -r requirements.txt -d "E:\Games\FreshInstance"
```

Поведение:

- Файлы, которые уже стоят и чей SHA-512 совпал, **пропускаются** — повторный запуск безопасен
- Версии находятся по хешам одним батч-запросом, затем качаются **параллельно** с прогресс-баром на каждый мод
- Каждый скачанный файл проверяется по хешу до того, как попадёт в `mods/`
- Если манифест собран для другого лоадера/версии MC, mcmm предупредит и спросит подтверждение
- Моды, которые не удалось достать (их нет на Modrinth), выводятся списком с именем, версией, именем файла и хешем — чтобы можно было найти их вручную

Манифест — обычный TSV: удобно диффать, коммитить, делиться.

## Как mcmm находит инстанс

mcmm читает `launcher_profiles.json` из стандартной папки `.minecraft` и сопоставляет профили по `gameDir`. Если ни один профиль не подошёл — используется `.minecraft/mods`. Сторонние лаунчеры, хранящие профили в других местах, не распознаются — укажи инстанс через `--dir`.

## Ограничения (v0.1)

- **Только Modrinth.** CurseForge и ручные источники не ищутся
- **Зависимости не ставятся автоматически.** О необходимых зависимостях сообщается — ставь их сам
- Установка серверных версий модов не поддерживается
- Определение инстанса опирается на файл профилей официального лаунчера (см. выше)

## Разработка

Тесты (из `src/`):

```bash
python -m unittest discover -s tests -v
```

Сборка бинарника (из чистого venv с `click`, `rich`, `pyinstaller`):

```bash
# Windows
pyinstaller --onefile --name mcmm --clean --noconfirm --add-data "pyproject.toml;." src/launcher.py

# Linux / macOS (обрати внимание на разделитель ':')
pyinstaller --onefile --name mcmm --clean --noconfirm --add-data "pyproject.toml:." src/launcher.py
```

Кроссплатформенные релизы собираются GitHub Actions по тегам версий.