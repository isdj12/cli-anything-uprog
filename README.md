# cli-anything-uprog

CLI-инструмент и MCP-сервер для управления программой **UProg** (НВП «Болид», ИСО «Орион») и файлами конфигураций `.cnu` в Windows — как **через ИИ-агента (MCP)**, так и **вручную через консоль (CLI)**.

Сам `cli-anything-uprog` работает **полностью локально**, не отправляет данные в облако и может использоваться вообще без LLM — напрямую через CLI с флагом `--json`.

---

## Что необходимо и достаточно

Для работы нужны только:
- Windows 10 / 11
- Установленный **UProg** (`UProg.exe`) от НВП «Болид»
- **Python 3.10+** (рекомендуемый протестированный стандарт — **3.12**) и **Git**
- ИИ-клиент с поддержкой MCP (облачный вроде **Kiro** или локальный **Ollama + Cline / LM Studio / OpenCode**) — *только если планируете управлять через ИИ*

Никаких дополнительных сред вроде Node.js ставить не нужно.

---

## Почему именно Python 3.10+ (и стандарт 3.12+)

- **Реальный минимум по коду и зависимостям (`pyproject.toml`):** `requires-python = ">=3.10"`.
  - В модулях (`core.py`, `uprog_cli.py`, `cnu.py`, `mcp_server.py`) используется аннотация типов PEP 604 (`str | None`) и `sys.stdout.reconfigure(encoding="utf-8")`.
  - Единственные внешние зависимости — `click >= 8.0` и `pywinauto >= 0.6.8` (на Windows); сам MCP-сервер (`mcp_server.py`) написан на стандартной библиотеке Python без тяжёлых внешних пакетов (`pydantic`, `fastmcp`).
  - Ветки Python 3.8–3.9 уже сняты с поддержки (EOL) и не поддерживаются в `requires-python`.
- **Почему в инструкции ставится Python 3.12:** жёсткой синтаксической привязки к 3.12 в коде нет, но именно **Python 3.12** является протестированным стандартом проекта на Windows 10/11 (готовые бинарные колёса `pywin32` и `comtypes` для `pywinauto 0.6.9`, быстрый запуск, актуальная диагностика ошибок и установка в одну команду через `winget`).

---

## Шаг 0. Подготовка Windows (сделать один раз)

Откройте командную строку (`cmd`) и установите Python 3.12 и Git:

```cmd
winget install -e --id Python.Python.3.12 && winget install -e --id Git.Git
```

> **ВАЖНО: После установки обязательно ЗАКРОЙТЕ и ОТКРОЙТЕ ЗАНОВО окно терминала (`cmd`), иначе команды `python` и `git` не заработают!**

*Подсказка:* если при вводе `python` открывается Microsoft Store, откройте меню **Пуск → «Управление псевдонимами выполнения приложений»** и отключите `python.exe` и `python3.exe`.

---

## Шаг 1. Установка `cli-anything-uprog`

В новом окне `cmd` выполните:

```cmd
python -m pip install git+https://github.com/isdj12/cli-anything-uprog.git
```

Эта команда ставит и CLI, и встроенный MCP-сервер.

---

## Шаг 2. Подключение к ИИ-клиенту

Если вы хотите управлять `UProg` только вручную из консоли — этот шаг можно пропустить и сразу перейти к разделу **«Использование через CLI»**.

Сначала получите готовый JSON-конфиг с точным полным путём к вашему `python.exe`:

```cmd
python -m cli_anything.uprog.uprog_cli mcp-config
```

### Вариант А: Облачный клиент (на примере Kiro)

**Kiro** — бесплатный редактор со встроенным ИИ-агентом.

1. Скачайте и установите Kiro с **[kiro.dev](https://kiro.dev)**.
2. Вставьте полученный JSON в `C:\Users\<Ваше_Имя>\.kiro\settings\mcp.json` (если файла нет — создайте) и перезапустите Kiro.

*(Другие клиенты: **Cursor** — `.cursor/mcp.json`, **Claude Desktop** — `claude_desktop_config.json`, **Claude Code** — `claude mcp add cli-anything-uprog -- python -m cli_anything.uprog.uprog_cli mcp`, **Antigravity 2.0** — **Plugins → + Create**.)*

### Вариант Б: Работа с локальной моделью (Ollama / LM Studio / локальный MCP-клиент)

Этот вариант работает **полностью оффлайн на вашем ПК**, без отправки данных в облачные API:

1. **Установите Ollama и скачайте модель с поддержкой вызова инструментов (tool calling):**
   ```cmd
   winget install -e --id Ollama.Ollama
   ollama pull qwen2.5:7b
   ```
   *(Убедитесь, что Ollama запущена — её локальный API доступен по адресу `http://localhost:11434/v1`.)*

2. **Подключите локальную модель и наш MCP-сервер в клиент:**
   - **Cline (расширение в VS Code / Cursor):** в настройках провайдера выберите **Ollama** (`http://localhost:11434`, модель `qwen2.5:7b`), а в **MCP Servers → Configure MCP Servers** вставьте JSON из команды `mcp-config`:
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
   - **LM Studio:** загрузите локальную модель (например, `Qwen2.5-7B-Instruct`), откройте вкладку **Program / Integrations (mcp.json)** и добавьте тот же блок `mcpServers`.
   - **OpenCode:** укажите локальный провайдер Ollama и добавьте `cli-anything-uprog` в `opencode.json`.

3. **Тестовый запрос в чате локального клиента:**
   > **«Проверь статус UProg и покажи доступные шаблоны .cnu»**

---

## Шаг 3. Проверка

1. Запустите **UProg**.
2. Откройте подключённый ИИ-клиент (в Kiro нажмите `Ctrl+Shift+L`) и отправьте тестовую фразу:

> **«Проверь статус UProg и покажи доступные шаблоны .cnu»**

Агент сам вызовет `uprog_status` и `uprog_cnu_templates` и покажет результат.

---

## Возможности

- **`.cnu` без GUI:** шаблоны `BASED.CNU`, создание и чтение (`uprog_cnu_templates`, `uprog_cnu_create`, `uprog_cnu_read`).
- **Управление UProg:** запуск, открытие и сохранение файлов (`uprog_status`, `uprog_launch`, `uprog_open`, `uprog_save`).
- **Управление окном:** осмотр элементов, клики, ввод текста и клавиш, в том числе кириллицы и путей через буфер обмена (`uprog_inspect`, `uprog_click`, `uprog_set_text`, `uprog_type`, `uprog_read`, `uprog_keys`).
- **Встроенный справочник:** `uprog_guide`.

## Использование через CLI

Все команды принимают флаг `--json` и работают полностью автономно без LLM.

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