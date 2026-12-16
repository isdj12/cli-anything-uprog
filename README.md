# cli-anything-uprog

Утилита и MCP-сервер для работы с конфигуратором **UProg** (НВП «Болид», ИСО «Орион») и файлами `.cnu` на Windows. Можно управлять программой через ИИ-агента, а можно просто вызывать команды из консоли или скриптов — сам инструмент работает локально, в интернет ничего не шлёт и без нейросети тоже работает (`--json`).

## Что нужно для работы

- Windows 10 или 11
- Установленный **UProg** (`UProg.exe`)
- **Python 3.11+** и **Git**
- Клиент с поддержкой MCP (например, **Kiro** или **Ollama + Cline / LM Studio**) — если хотите управлять через ИИ

Ничего лишнего вроде Node.js ставить не нужно.

<details>
<summary>Почему минимум Python 3.11+ (разбор по трём пакетам)</summary>

Минимальная версия окружения — **Python 3.11+** (в `winget` ниже ставится 3.12 как актуальная проверенная сборка):

- **`click` (CLI-фреймворк):** требует минимум **Python 3.11** (после завершения поддержки Python 3.10 в октябре 2026 года, PR #3920):
  1. Убраны ветки `if t.TYPE_CHECKING: / else:` в `src/click/types.py`, так как наследование `TypedDict` от `Generic` перестало вызывать `TypeError` в рантайме с Python 3.11.
  2. Отказ от стороннего пакета `typing_extensions` — в Python 3.11 `Self`, `ParamSpec`, `Concatenate` и `assert_type` вошли в стандартный модуль `typing`.
  3. Переход на встроенный `enum.StrEnum` в тестах вместо monkey-patch для версий ниже 3.11.
- **`pywinauto` (управление окном UProg):** сам пакет умеет работать и со старыми версиями Python (3.7+), но в проекте минимально используется **Python 3.11**, так как он работает в одном окружении с `click`.
- **`MCP` (`mcp_server.py` и экосистема MCP):** наш встроенный `mcp_server.py` написан на стандартной библиотеке Python и запускается из общего CLI на базе `click` (поэтому тоже требует 3.11+). При этом и официальный `modelcontextprotocol/python-sdk` (пакет `mcp` v2+) перешёл на `requires-python = ">=3.11"` ради современной рантайм-типизации для автогенерации JSON-схем, улучшенного `asyncio` и ускорения интерпретатора в 3.11 на stdio/HTTP-транспортах.

</details>

## Подготовка Windows

Откройте командную строку (`cmd`) и поставьте Python и Git:

```cmd
winget install -e --id Python.Python.3.12 && winget install -e --id Git.Git
```

После установки **закройте окно `cmd` и откройте его заново**, иначе `python` и `git` не подхватятся.

Если при запуске `python` открывается Microsoft Store, зайдите в **Пуск → Управление псевдонимами выполнения приложений** и выключите там `python.exe` и `python3.exe`.

## Установка

В новом окне `cmd` выполните:

```cmd
python -m pip install git+https://github.com/isdj12/cli-anything-uprog.git
```

Это установит и консольную утилиту, и MCP-сервер.

## Подключение к ИИ

Если ИИ вам не нужен и вы будете пользоваться только консолью, этот блок можно пропустить.

Сначала сгенерируйте конфиг — команда выведет JSON с точным путём к вашему `python.exe`:

```cmd
python -m cli_anything.uprog.uprog_cli mcp-config
```

Дальше выберите, как будете запускать модель.

### Вариант 1. Kiro IDE (облачная модель)

**Kiro** — бесплатный редактор со встроенным ИИ-агентом.

1. Скачайте установщик для Windows с [kiro.dev](https://kiro.dev) и поставьте программу.
2. Скопируйте JSON из команды `mcp-config` в файл `C:\Users\<Ваше_Имя>\.kiro\settings\mcp.json` (если файла или папки нет, создайте их).
3. Перезапустите Kiro.
4. Откройте **UProg**, затем в Kiro нажмите `Ctrl+Shift+L` и напишите в чат:
   `Проверь статус UProg и покажи доступные шаблоны .cnu`

*(Если пользуетесь другим клиентом: для Cursor это `.cursor/mcp.json`, для Claude Desktop — `claude_desktop_config.json`, для Claude Code — `claude mcp add cli-anything-uprog -- python -m cli_anything.uprog.uprog_cli mcp`, для Antigravity 2.0 — Plugins → + Create.)*

### Вариант 2. Локальная модель (без интернета и облака)

Если важно, чтобы всё крутилось на вашем компьютере, ставим локальный движок **Ollama** и подключаем к нему клиент с поддержкой MCP (например, VS Code с расширением Cline или LM Studio).

1. Поставьте Ollama и скачайте модель, которая умеет вызывать инструменты (tool calling):
   ```cmd
   winget install -e --id Ollama.Ollama
   ollama pull qwen2.5:7b
   ```
   Убедитесь, что Ollama запущена (сервер слушает `http://localhost:11434/v1`).

2. На примере **VS Code + Cline**:
   - Поставьте VS Code (`winget install -e --id Microsoft.VisualStudioCode`) и найдите в его магазине расширение **Cline**.
   - В настройках Cline выберите провайдер **Ollama**, адрес `http://localhost:11434` и модель `qwen2.5:7b`.
   - Откройте в Cline **MCP Servers → Configure MCP Servers** (`cline_mcp_settings.json`) и вставьте свой JSON из `mcp-config`:
     ```json
     {
       "mcpServers": {
         "cli-anything-uprog": {
           "command": "C:\\Program Files\\Python312\\python.exe",
           "args": ["-m", "cli_anything.uprog.uprog_cli", "mcp"]
         }
       }
     }
     ```
   *(Вместо VS Code + Cline подойдёт **LM Studio**: загрузите `Qwen2.5-7B-Instruct` и добавьте тот же JSON во вкладку Program / Integrations → `mcp.json`.)*

3. Запустите **UProg**, откройте чат в Cline или LM Studio и напишите:
   `Проверь статус UProg и покажи доступные шаблоны .cnu`

## Что умеет инструмент

- Работа с `.cnu` напрямую без окна программы: список шаблонов `BASED.CNU`, создание и чтение файлов (`uprog_cnu_templates`, `uprog_cnu_create`, `uprog_cnu_read`).
- Запуск UProg, открытие и сохранение конфигураций (`uprog_status`, `uprog_launch`, `uprog_open`, `uprog_save`).
- Управление интерфейсом окна: просмотр элементов, клики, ввод текста и горячих клавиш, включая кириллицу и пути через буфер обмена (`uprog_inspect`, `uprog_click`, `uprog_set_text`, `uprog_type`, `uprog_read`, `uprog_keys`).
- Встроенная справка по сценариям работы: `uprog_guide`.

## Работа вручную из консоли

Все команды поддерживают флаг `--json` и работают автономно без ИИ:

```powershell
cli-anything-uprog --json guide
cli-anything-uprog --json status
cli-anything-uprog --json launch

cli-anything-uprog --json cnu templates
cli-anything-uprog --json cnu create virtual_board.cnu --type 14 --address 1 --version 123
cli-anything-uprog --json cnu read virtual_board.cnu

cli-anything-uprog --json open "C:\Users\Public\virtual_board.cnu"
cli-anything-uprog --json inspect
cli-anything-uprog --json double-click --name "COM1"
cli-anything-uprog --json type --enter "C:\Users\Public\virtual_board.cnu"
cli-anything-uprog --json save "C:\Users\Public\virtual_board.cnu"
```