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

## Шаг 2. Подключение и работа с ИИ (выберите один вариант)

Если вы хотите управлять `UProg` только вручную из консоли — пропустите этот раздел и перейдите к разделу **«Использование через CLI»**.

Сначала в обоих вариантах получите готовый JSON-конфиг с точным полным путём к вашему `python.exe`:

```cmd
python -m cli_anything.uprog.uprog_cli mcp-config
```

---

### Вариант 1. Облачная модель в Kiro IDE

**Kiro** — бесплатный редактор со встроенным облачным ИИ-агентом.

1. **Установка Kiro:** скачайте установщик для Windows с **[kiro.dev](https://kiro.dev)** и установите программу.
2. **Подключение MCP:** вставьте JSON, который вывела команда `mcp-config`, в файл:
   ```text
   C:\Users\<Ваше_Имя>\.kiro\settings\mcp.json
   ```
   *(Если файла или папки нет — создайте их.)*
3. **Перезапустите Kiro.**
4. **Запуск и проверка:**
   - Запустите **UProg**.
   - В Kiro нажмите `Ctrl+Shift+L` (открыть чат с ИИ) и напишите:
     > **«Проверь статус UProg и покажи доступные шаблоны .cnu»**
   - Агент сам вызовет `uprog_status` и `uprog_cnu_templates` и покажет результат.

*(Другие облачные клиенты: **Cursor** — `.cursor/mcp.json`, **Claude Desktop** — `claude_desktop_config.json`, **Claude Code** — `claude mcp add cli-anything-uprog -- python -m cli_anything.uprog.uprog_cli mcp`, **Antigravity 2.0** — **Plugins → + Create**.)*

---

### Вариант 2. Локальная модель (полностью оффлайн, без Kiro и облака)

Этот вариант запускает нейросеть **локально на вашем ПК** — данные никуда не отправляются. Установка и запуск здесь отличаются от Kiro: нужен локальный движок моделей (**Ollama**) и клиент с поддержкой MCP (**LM Studio** или **VS Code + Cline**).

1. **Установка Ollama и загрузка модели с поддержкой tool calling:**
   ```cmd
   winget install -e --id Ollama.Ollama
   ollama pull qwen2.5:7b
   ```
   *(После установки убедитесь, что Ollama запущена — её локальный сервер слушает `http://localhost:11434/v1`.)*

2. **Установка клиента и подключение MCP (на примере VS Code + Cline):**
   - Установите **VS Code** (`winget install -e --id Microsoft.VisualStudioCode`) и внутри него установите расширение **Cline** (из Marketplace).
   - В настройках **Cline** выберите API-провайдер **Ollama**, адрес `http://localhost:11434` и модель `qwen2.5:7b`.
   - В самом Cline откройте **MCP Servers → Configure MCP Servers** (файл `cline_mcp_settings.json`) и вставьте JSON из команды `mcp-config`:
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
   *(Альтернатива вместо VS Code + Cline: **LM Studio** — загрузите модель `Qwen2.5-7B-Instruct` и вставьте тот же JSON во вкладку **Program / Integrations → mcp.json**.)*

3. **Запуск и проверка:**
   - Запустите **UProg**.
   - Откройте чат **Cline** (или **LM Studio**) и отправьте:
     > **«Проверь статус UProg и покажи доступные шаблоны .cnu»**
   - Локальная модель сама вызовет инструменты `uprog_status` и `uprog_cnu_templates` через локальный MCP.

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